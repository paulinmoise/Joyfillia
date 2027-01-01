"""The history of a Workspace's folder: what changed, save, undo all, the list of saves.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import logging
import os
import subprocess

import pytest
from conftest import part

history = part("history")


def git(folder, *args) -> str:
    """git, run by the test itself, to look at what the module did."""
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=30, check=True)
    return done.stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    """git's settings for the whole computer, in a temporary file with no name and no email."""
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return settings


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>", encoding="utf-8")
    (made / "notes.md").write_text("Prices for June", encoding="utf-8")
    return made


@pytest.fixture
def kept(cakes):
    """A folder whose history is kept, with its first save."""
    history.ensure_history(str(cakes))
    return cakes


def everything(folder) -> dict:
    """Every file under the folder, outside git's own, with its bytes."""
    found = {}
    for here, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if name != ".git"]
        for name in files:
            whole = os.path.join(here, name)
            with open(whole, "rb") as opened:
                found[os.path.relpath(whole, folder).replace(os.sep, "/")] = opened.read()
    return found


# ── a history for a folder with none ─────────────────────────────────────────


def test_a_folder_with_no_history_gets_one_with_a_first_save_of_what_is_there(cakes):
    assert history.changes(str(cakes)) == {"history": False, "changes": []}

    assert history.ensure_history(str(cakes)) is True

    assert git(cakes, "ls-files").split() == ["notes.md", "site/index.html"]
    [first] = history.saves(str(cakes))["saves"]
    assert first["line"] == history.FIRST_LINE and "Joyfillia" in first["line"]
    assert history.changes(str(cakes)) == {"history": True, "changes": []}


def test_a_folder_that_already_has_a_history_is_left_as_it_is(kept):
    before = git(kept, "rev-parse", "HEAD")

    assert history.ensure_history(str(kept)) is False
    assert git(kept, "rev-parse", "HEAD") == before


def test_an_empty_folder_and_a_history_with_no_save_yet_get_their_first_save(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert history.ensure_history(str(empty)) is True
    assert len(history.saves(str(empty))["saves"]) == 1

    started = tmp_path / "started"
    started.mkdir()
    (started / "a.txt").write_text("a", encoding="utf-8")
    git(started, "init", "-q")
    assert history.ensure_history(str(started)) is True
    assert git(started, "ls-files").split() == ["a.txt"]


def test_reading_never_starts_a_history(cakes):
    history.changes(str(cakes))
    history.saves(str(cakes))

    assert not (cakes / ".git").exists()


# ── what changed ─────────────────────────────────────────────────────────────


def test_each_changed_new_and_removed_file_is_listed(kept):
    (kept / "notes.md").write_text("Prices for July", encoding="utf-8")
    (kept / "site" / "index.html").unlink()
    (kept / "site" / "cake.svg").write_text("<svg/>", encoding="utf-8")

    listed = history.changes(str(kept))

    assert listed["history"] is True
    assert sorted(listed["changes"], key=lambda change: change["path"]) == [
        {"path": "notes.md", "kind": "changed"},
        {"path": "site/cake.svg", "kind": "new"},
        {"path": "site/index.html", "kind": "removed"},
    ]


# ── save ─────────────────────────────────────────────────────────────────────


def test_save_keeps_every_change_with_its_line(kept):
    (kept / "notes.md").write_text("Prices for July", encoding="utf-8")
    (kept / "price list.md").write_text("Birthday cake 25,000 RWF", encoding="utf-8")

    made = history.save(str(kept), "  June prices,\n and the price list ")

    assert made["line"] == "June prices, and the price list"
    assert history.changes(str(kept))["changes"] == []
    assert [one["line"] for one in history.saves(str(kept))["saves"]] == [made["line"], history.FIRST_LINE]


def test_save_refuses_an_empty_line_a_long_line_and_nothing_to_save(kept):
    with pytest.raises(ValueError):
        history.save(str(kept), "   ")
    with pytest.raises(ValueError):
        history.save(str(kept), 7)
    (kept / "notes.md").write_text("July", encoding="utf-8")
    with pytest.raises(ValueError):
        history.save(str(kept), "x" * 201)
    history.save(str(kept), "July")
    with pytest.raises(ValueError, match="Nothing has changed"):
        history.save(str(kept), "Again")


def test_a_save_is_made_as_joyfillia_when_git_has_no_name_and_as_the_owner_when_it_has(kept, own_git_settings):
    assert git(kept, "log", "-1", "--format=%an <%ae>").strip() == "Joyfillia <joyfillia@localhost>"

    own_git_settings.write_text("[user]\n\tname = Moses\n\temail = moses@example.com\n", encoding="utf-8")
    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.save(str(kept), "July")

    assert git(kept, "log", "-1", "--format=%an <%ae>").strip() == "Moses <moses@example.com>"
    assert history.saves(str(kept))["saves"][0]["by"] == "Moses"


# ── undo all, and bringing it back ───────────────────────────────────────────


def test_undo_all_brings_the_folder_back_to_the_last_save_new_files_included(kept):
    at_save = everything(kept)
    (kept / "notes.md").write_text("Prices for July", encoding="utf-8")
    (kept / "site" / "index.html").unlink()
    (kept / "drafts").mkdir()
    (kept / "drafts" / "cake.svg").write_text("<svg/>", encoding="utf-8")

    undone = history.undo_all(str(kept))

    assert undone["kept"]
    assert everything(kept) == at_save
    assert history.changes(str(kept))["changes"] == []


def test_undo_all_with_nothing_changed_does_nothing(kept):
    assert history.undo_all(str(kept)) == {"kept": None}
    assert git(kept, "for-each-ref", "refs/joyfillia/").strip() == ""


def test_what_undo_all_took_away_is_hidden_from_the_saves_and_can_be_brought_back(kept):
    """Threat: Undo all loses work the Owner wanted."""
    (kept / "notes.md").write_text("Prices for July", encoding="utf-8")
    (kept / "site" / "index.html").unlink()
    (kept / "site" / "cake.svg").write_text("<svg/>", encoding="utf-8")
    before_undo = everything(kept)
    saves_before = history.saves(str(kept))["saves"]

    undone = history.undo_all(str(kept))

    assert history.saves(str(kept))["saves"] == saves_before
    assert history.bring_back(str(kept), undone["kept"]) == {"brought_back": undone["kept"]}
    assert everything(kept) == before_undo
    assert git(kept, "for-each-ref", "refs/joyfillia/").strip() == ""


def test_ignored_files_are_neither_kept_nor_removed_by_undo_all(kept):
    (kept / ".gitignore").write_text("secret.env\n", encoding="utf-8")
    history.save(str(kept), "Ignore the keys file")
    (kept / "secret.env").write_text("KEY=1", encoding="utf-8")
    (kept / "notes.md").write_text("July", encoding="utf-8")

    undone = history.undo_all(str(kept))

    assert (kept / "secret.env").read_text(encoding="utf-8") == "KEY=1"
    assert "secret.env" not in git(kept, "ls-tree", "-r", "--name-only", undone["kept"]).split()


def test_bring_back_refuses_an_id_that_is_not_one_undo_all_kept(kept):
    """Threat: an id from a screen is made into something git reads as an option or a save of the Owner's."""
    head = git(kept, "rev-parse", "HEAD").strip()
    for wrong in ["--output=x", "-rf", "HEAD", "", None, 7, head, "0" * 40, head[:12]]:
        with pytest.raises((ValueError, LookupError)):
            history.bring_back(str(kept), wrong)
    assert not (kept / "x").exists()


def test_bring_back_waits_until_the_folder_has_no_changes(kept):
    (kept / "notes.md").write_text("July", encoding="utf-8")
    undone = history.undo_all(str(kept))
    (kept / "notes.md").write_text("August", encoding="utf-8")

    with pytest.raises(ValueError, match="first"):
        history.bring_back(str(kept), undone["kept"])
    assert (kept / "notes.md").read_text(encoding="utf-8") == "August"


# ── bringing back loses nothing (brief 385) ──────────────────────────────────


def undone_then(kept, *, took: dict[str, str], saved: dict[str, str]) -> dict:
    """Undo all takes `took` away; then `saved` is written and saved on top. What Undo all answered."""
    write(kept, took)
    undone = history.undo_all(str(kept))
    write(kept, saved)
    history.save(str(kept), "Saved after Undo all")
    return undone


def write(folder, files: dict[str, str]) -> None:
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8", newline="\n")


def head(folder) -> str:
    return git(folder, "rev-parse", "HEAD").strip()


def test_bringing_back_leaves_what_a_newer_save_changed_and_added(kept):
    """Threat: the whole folder is written as it was at the Undo all, so a newer save is taken out of it."""
    undone = undone_then(kept, took={"notes.md": "July"}, saved={"site/index.html": "<h1>New</h1>", "extra.md": "New too"})

    history.bring_back(str(kept), undone["kept"])

    assert everything(kept) == {"notes.md": b"July", "site/index.html": b"<h1>New</h1>", "extra.md": b"New too"}
    assert history.changes(str(kept))["changes"] == [{"path": "notes.md", "kind": "changed"}]


def test_bringing_back_never_writes_over_a_file_the_history_leaves_out(kept):
    undone = undone_then(kept, took={"keys.txt": "old"}, saved={".gitignore": "keys.txt\n"})
    write(kept, {"keys.txt": "MINE"})
    before = everything(kept)

    with pytest.raises(ValueError, match=r"keys\.txt"):
        history.bring_back(str(kept), undone["kept"])

    assert everything(kept) == before
    assert undone["kept"] in git(kept, "for-each-ref", "refs/joyfillia/undone/")


def test_bringing_back_never_replaces_a_folder_that_holds_a_file_the_history_leaves_out(kept):
    undone = undone_then(kept, took={"drafts": "a file"}, saved={".gitignore": "*.env\n"})
    write(kept, {"drafts/mine.env": "MINE"})
    before = everything(kept)

    with pytest.raises(ValueError, match="drafts/mine.env"):
        history.bring_back(str(kept), undone["kept"])

    assert everything(kept) == before


def test_bringing_back_never_takes_away_a_newer_saves_file_that_stands_in_the_way(kept):
    undone = undone_then(kept, took={"plans/june.md": "June"}, saved={"plans": "now one file"})

    with pytest.raises(ValueError, match="in the way.*plans"):
        history.bring_back(str(kept), undone["kept"])

    assert (kept / "plans").read_text(encoding="utf-8") == "now one file"


@pytest.mark.parametrize("flag", ["--assume-unchanged", "--skip-worktree"])
def test_bringing_back_never_writes_over_a_change_git_was_told_not_to_look_at(kept, flag):
    write(kept, {"notes.md": "July"})
    undone = history.undo_all(str(kept))
    git(kept, "update-index", flag, "notes.md")
    write(kept, {"notes.md": "MINE"})
    assert history.changes(str(kept))["changes"] == []

    with pytest.raises(ValueError, match=r"notes\.md"):
        history.bring_back(str(kept), undone["kept"])

    assert (kept / "notes.md").read_text(encoding="utf-8") == "MINE"


def test_a_file_saved_again_since_comes_back_only_when_the_person_was_told(kept):
    """Its older words come back as a change not saved yet; the newer ones stay in the newest save."""
    undone = undone_then(kept, took={"notes.md": "July", "site/index.html": "<h1>July</h1>"}, saved={"notes.md": "August"})

    with pytest.raises(ValueError, match="1 of them was saved again since"):
        history.bring_back(str(kept), undone["kept"])  # nobody says what the question was drawn from
    assert (kept / "notes.md").read_text(encoding="utf-8") == "August"

    history.bring_back(str(kept), undone["kept"], head(kept))
    assert everything(kept) == {"notes.md": b"July", "site/index.html": b"<h1>July</h1>"}
    assert git(kept, "show", "HEAD:notes.md") == "August"


def test_bringing_back_is_refused_when_a_save_was_made_since_the_person_was_asked(kept):
    seen = head(kept)
    undone = undone_then(kept, took={"notes.md": "July"}, saved={"extra.md": "New"})
    before = everything(kept)

    for wrong in [seen, "", 7, "HEAD"]:
        with pytest.raises(ValueError, match="A newer save was made"):
            history.bring_back(str(kept), undone["kept"], wrong)
    assert everything(kept) == before

    history.bring_back(str(kept), undone["kept"], head(kept))
    assert (kept / "notes.md").read_text(encoding="utf-8") == "July"


def test_a_file_ignored_since_comes_back_and_stays_out_of_the_next_save(kept):
    undone = undone_then(kept, took={"draft.log": "mine", "notes.md": "July"}, saved={".gitignore": "*.log\n"})

    history.bring_back(str(kept), undone["kept"])
    history.save(str(kept), "July")

    assert (kept / "draft.log").read_text(encoding="utf-8") == "mine"
    assert "draft.log" not in git(kept, "ls-tree", "-r", "--name-only", "HEAD").split()


def test_what_was_saved_since_just_as_it_was_undone_only_leaves_the_list(kept):
    undone = undone_then(kept, took={"notes.md": "July"}, saved={"notes.md": "July"})

    assert history.bring_back(str(kept), undone["kept"]) == {"brought_back": undone["kept"]}

    assert history.changes(str(kept))["changes"] == []
    assert git(kept, "for-each-ref", "refs/joyfillia/undone/") == ""


class EngineEnded(BaseException):
    """The engine was ended: nothing after that moment runs."""


def stop_half_way(folder, monkeypatch, ended: BaseException) -> None:
    """The next write of saved files into the folder stops when git wrote the first half of them, file by file as it
    does, and `ended` is raised. Every other call of git is the real one."""
    real = history._start_and_wait

    def half(command, environment, limit, **more):
        if "read-tree" not in command or "-u" not in command:
            return real(command, environment, limit, **more)
        monkeypatch.setattr(history, "_start_and_wait", real)
        last, target = command[-2:]
        names = git(folder, "diff-tree", "-r", "--name-only", "--no-renames", last, target).splitlines()
        assert len(names) > 1
        for name in names[:len(names) // 2]:
            held = git(folder, "ls-tree", target, name)
            if held:
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_text(git(folder, "show", f"{target}:{name}"), encoding="utf-8", newline="\n")
            else:
                (folder / name).unlink()
        raise ended

    monkeypatch.setattr(history, "_start_and_wait", half)


STOPS = [pytest.param(subprocess.TimeoutExpired("git", 120), ValueError, id="git is ended"),
         pytest.param(EngineEnded(), EngineEnded, id="the engine is ended")]


@pytest.mark.parametrize(("ended", "raised"), STOPS)
def test_after_a_stop_half_way_undo_all_keeps_the_half_and_the_row_still_brings_all_back(kept, monkeypatch, ended, raised):
    write(kept, {"notes.md": "July", "site/index.html": "<h1>July</h1>", "a.md": "a", "z.md": "z"})
    wanted = everything(kept)
    first = history.undo_all(str(kept))["kept"]
    at_save = everything(kept)
    stop_half_way(kept, monkeypatch, ended)

    with pytest.raises(raised) as stopped:
        history.bring_back(str(kept), first)
    if raised is ValueError:
        assert "Nothing is lost" in str(stopped.value) and "Undo all" in str(stopped.value)
    half = everything(kept)
    assert half not in (wanted, at_save)
    assert history.changes(str(kept))["changes"]  # the person sees what came back

    second = history.undo_all(str(kept))["kept"]
    assert everything(kept) == at_save
    assert {first, second} == set(git(kept, "for-each-ref", "--format=%(objectname)", "refs/joyfillia/undone/").split())

    history.bring_back(str(kept), second)
    assert everything(kept) == half
    history.undo_all(str(kept))
    history.bring_back(str(kept), first)
    assert everything(kept) == wanted


def test_a_file_written_while_it_is_brought_back_stays_as_it_was_written(kept, monkeypatch):
    """Threat: an Agent writes in between. git compares each file's time once more and stops before the first byte."""
    write(kept, {"notes.md": "July", "a.md": "a"})
    undone = history.undo_all(str(kept))
    real = history._start_and_wait

    def written_just_before(command, *args, **more):
        if "read-tree" in command and "-u" in command:
            write(kept, {"notes.md": "AN AGENT'S"})
        return real(command, *args, **more)

    monkeypatch.setattr(history, "_start_and_wait", written_just_before)
    with pytest.raises(ValueError, match="changed just now"):
        history.bring_back(str(kept), undone["kept"])
    assert everything(kept) == {"notes.md": b"AN AGENT'S", "site/index.html": b"<h1>Cakes</h1>"}


# ── the list of saves, and the online copy ───────────────────────────────────


def test_each_save_says_whether_it_is_only_on_this_computer_or_also_on_the_online_copy(kept, tmp_path):
    assert history.saves(str(kept))["online"] is False
    assert [one["shared"] for one in history.saves(str(kept))["saves"]] == [False]

    online = tmp_path / "online.git"
    subprocess.run(["git", "init", "-q", "--bare", str(online)], check=True, timeout=30)
    git(kept, "remote", "add", "origin", str(online))
    git(kept, "push", "-q", "origin", "HEAD")
    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.save(str(kept), "July")

    listed = history.saves(str(kept))
    assert listed["online"] is True
    assert [(one["line"], one["shared"]) for one in listed["saves"]] == [("July", False), (history.FIRST_LINE, True)]
    first = listed["saves"][1]
    assert len(first["id"]) >= 40 and first["by"] == "Joyfillia" and first["at"]


def test_the_list_of_saves_is_cut_at_most(kept):
    for month in ["July", "August", "September"]:
        (kept / "notes.md").write_text(month, encoding="utf-8")
        history.save(str(kept), month)

    assert [one["line"] for one in history.saves(str(kept), most=2)["saves"]] == ["September", "August"]
    for wrong in [0, 201, "5", True]:
        with pytest.raises(ValueError):
            history.saves(str(kept), most=wrong)


# ── the threat note ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["--output=x", "-rf", "*.md", ":(glob)*"])
def test_a_file_whose_name_looks_like_an_option_or_a_pattern_is_handled_as_a_file(kept, name):
    """Threat: a file name is read as an option of git."""
    if os.name == "nt" and any(sign in name for sign in "*:"):
        pytest.skip("Windows does not allow that name for a file")
    (kept / name).write_text("odd", encoding="utf-8")

    assert {"path": name, "kind": "new"} in history.changes(str(kept))["changes"]
    history.save(str(kept), "An odd name")
    assert name in git(kept, "ls-files", "-z").split("\0")
    (kept / name).write_text("odder", encoding="utf-8")
    undone = history.undo_all(str(kept))
    assert (kept / name).read_text(encoding="utf-8") == "odd"
    history.bring_back(str(kept), undone["kept"])
    assert (kept / name).read_text(encoding="utf-8") == "odder"
    assert not (kept / "x").exists()
    assert sorted(everything(kept)) == sorted(["notes.md", "site/index.html", name])


def test_a_folder_inside_a_larger_history_is_refused_so_nothing_outside_it_is_touched(tmp_path):
    """Threat: a path leads outside the folder. A save or an undo there would reach the larger history's files."""
    larger = tmp_path / "Everything"
    (larger / "Kigali Cakes").mkdir(parents=True)
    (larger / "taxes.md").write_text("2026", encoding="utf-8")
    git(larger, "init", "-q")
    inner = larger / "Kigali Cakes"
    (inner / "notes.md").write_text("June", encoding="utf-8")
    (larger / "taxes.md").write_text("2027", encoding="utf-8")

    for act in [
        lambda: history.ensure_history(str(inner)),
        lambda: history.changes(str(inner)),
        lambda: history.save(str(inner), "x"),
        lambda: history.undo_all(str(inner)),
        lambda: history.saves(str(inner)),
        lambda: history.bring_back(str(inner), "0" * 40),
    ]:
        with pytest.raises(ValueError, match="larger history"):
            act()
    assert (larger / "taxes.md").read_text(encoding="utf-8") == "2027"
    assert not (inner / ".git").exists()


def test_a_folder_that_is_not_there_is_refused(tmp_path):
    for act in [history.ensure_history, history.changes, history.undo_all, history.saves]:
        with pytest.raises(ValueError):
            act(str(tmp_path / "gone"))


def test_the_owners_git_settings_are_the_same_before_and_after(kept, own_git_settings):
    """Threat: a save is made under the Owner's own name, or changes his git settings."""
    own_git_settings.write_text("[core]\n\tautocrlf = false\n", encoding="utf-8")
    globally = own_git_settings.read_bytes()
    of_the_folder = (kept / ".git" / "config").read_bytes()

    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.save(str(kept), "July")
    (kept / "notes.md").write_text("August", encoding="utf-8")
    undone = history.undo_all(str(kept))
    history.bring_back(str(kept), undone["kept"])
    history.changes(str(kept))
    history.saves(str(kept))

    assert own_git_settings.read_bytes() == globally
    assert (kept / ".git" / "config").read_bytes() == of_the_folder


def test_a_computer_without_git_gets_a_refusal_in_words(cakes, monkeypatch):
    monkeypatch.setattr(history, "_PROGRAM", "joyfillia-no-such-program")

    with pytest.raises(ValueError, match="not on this computer"):
        history.ensure_history(str(cakes))


def test_git_that_takes_too_long_gets_a_refusal_in_words(kept, monkeypatch):
    def too_long(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="git", timeout=1)

    monkeypatch.setattr(history, "_start_and_wait", too_long)

    with pytest.raises(ValueError, match="too long"):
        history.changes(str(kept))


def test_git_is_never_run_through_a_shell_and_always_with_a_time_limit(kept, monkeypatch):
    seen = []
    limits = []
    real = subprocess.Popen
    real_wait = history._start_and_wait

    def watched(args, **kwargs):
        seen.append((args, kwargs))
        return real(args, **kwargs)

    def watched_wait(command, environment, limit):
        limits.append(limit)
        return real_wait(command, environment, limit)

    monkeypatch.setattr(history.subprocess, "Popen", watched)
    monkeypatch.setattr(history, "_start_and_wait", watched_wait)
    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.save(str(kept), "July")
    history.undo_all(str(kept))

    assert seen and limits
    for args, kwargs in seen:
        assert isinstance(args, list) and args[0] == history._PROGRAM and args[2:4] == ["-C", str(kept.resolve())]
        assert not kwargs.get("shell")
    assert all(limit > 0 for limit in limits)


def test_nothing_that_holds_a_files_content_is_printed_or_logged(kept, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    (kept / "notes.md").write_text("THE-SECRET-RECIPE", encoding="utf-8")
    history.changes(str(kept))
    undone = history.undo_all(str(kept))
    history.bring_back(str(kept), undone["kept"])
    history.save(str(kept), "Recipe")
    try:
        history.save(str(kept), "Again")
    except ValueError as refused:
        assert "THE-SECRET-RECIPE" not in str(refused)

    printed = capsys.readouterr()
    assert "THE-SECRET-RECIPE" not in printed.out + printed.err + caplog.text


# ── what an Agent can plant in the folder's own git settings (send back 1) ───


def plant_runs(marker) -> str:
    """A command that writes the marker if it is ever run, then passes what it is given through."""
    return f"echo planted >> '{marker.as_posix()}'; cat"


def every_function(folder) -> list:
    return [
        lambda: history.ensure_history(str(folder)),
        lambda: history.changes(str(folder)),
        lambda: history.save(str(folder), "Planted"),
        lambda: history.undo_all(str(folder)),
        lambda: history.bring_back(str(folder), "0" * 40),
        lambda: history.saves(str(folder)),
    ]


def plant_fsmonitor(folder, marker):
    git(folder, "config", "core.fsmonitor", plant_runs(marker))
    return lambda: git(folder, "status")


def plant_filter(folder, marker):
    git(folder, "config", "filter.x.clean", plant_runs(marker))
    (folder / ".gitattributes").write_text("*.md filter=x\n", encoding="utf-8")
    return lambda: git(folder, "add", "-A")


def plant_include(folder, marker):
    more = folder / "more.gitconfig"
    more.write_text(f'[filter "y"]\n\tclean = "{plant_runs(marker)}"\n', encoding="utf-8")
    git(folder, "config", "include.path", str(more))
    (folder / ".gitattributes").write_text("*.md filter=y\n", encoding="utf-8")
    return lambda: git(folder, "add", "-A")


@pytest.mark.parametrize("plant", [plant_fsmonitor, plant_filter, plant_include])
def test_a_folder_whose_own_git_settings_can_start_a_program_is_refused_and_nothing_runs(kept, tmp_path, plant):
    """Threat: an Agent writes the folder's .git/config with an ordinary file edit, and git runs what it names."""
    marker = tmp_path / "ran.txt"
    (kept / "notes.md").write_text("July", encoding="utf-8")
    plain_git = plant(kept, marker)
    plain_git()
    assert marker.exists(), "the plant must really run when git is used without Joyfillia's care"
    marker.unlink()

    for act in every_function(kept):
        with pytest.raises(ValueError, match="could start a program"):
            act()
    assert not marker.exists()


@pytest.mark.parametrize("key", [
    "filter.x.smudge", "diff.x.textconv", "diff.x.command", "include.path", "includeIf.gitdir:/x/.path",
    "core.fsmonitor", "core.sshCommand", "core.askPass", "credential.helper", "gpg.program", "gpg.x509.program",
    "core.hooksPath", "core.editor", "core.pager", "sequence.editor", "diff.external", "merge.x.driver",
])
def test_each_setting_that_can_start_a_program_or_pull_in_a_file_is_refused(kept, key):
    git(kept, "config", key, "anything")

    for act in every_function(kept):
        with pytest.raises(ValueError, match="could start a program"):
            act()


def test_a_folder_that_has_a_history_but_no_save_yet_is_checked_before_its_first_save(tmp_path):
    started = tmp_path / "started"
    started.mkdir()
    (started / "a.md").write_text("a", encoding="utf-8")
    git(started, "init", "-q")
    marker = tmp_path / "ran.txt"
    git(started, "config", "filter.x.clean", plant_runs(marker))
    (started / ".gitattributes").write_text("*.md filter=x\n", encoding="utf-8")

    with pytest.raises(ValueError, match="could start a program"):
        history.ensure_history(str(started))
    assert not marker.exists()


def test_the_folders_own_hooks_never_run(kept, tmp_path):
    """Threat: an Agent writes a hook into .git/hooks, and Save or Undo all runs it."""
    marker = tmp_path / "ran.txt"
    hooks = kept / ".git" / "hooks"
    for name in ["pre-commit", "commit-msg", "post-commit", "reference-transaction", "post-index-change"]:
        hook = hooks / name
        hook.write_text(f"#!/bin/sh\necho {name} >> '{marker.as_posix()}'\nexit 0\n", encoding="utf-8", newline="\n")
        hook.chmod(0o755)
    git(kept, "-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-q", "--allow-empty", "-m", "Plain git")
    assert marker.exists(), "the hooks must really run when git is used without Joyfillia's care"
    marker.unlink()

    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.ensure_history(str(kept))
    history.changes(str(kept))
    history.save(str(kept), "July")
    (kept / "notes.md").write_text("August", encoding="utf-8")
    undone = history.undo_all(str(kept))
    history.bring_back(str(kept), undone["kept"])
    history.saves(str(kept))

    assert not marker.exists()
    assert (kept / "notes.md").read_text(encoding="utf-8") == "August"


def test_every_call_turns_off_what_could_start_a_program(kept, monkeypatch):
    seen = []
    real = subprocess.Popen

    def watched(args, **kwargs):
        seen.append(args)
        return real(args, **kwargs)

    monkeypatch.setattr(history.subprocess, "Popen", watched)
    (kept / "notes.md").write_text("July", encoding="utf-8")
    history.save(str(kept), "July")

    for args in seen:
        settings = [args[at + 1] for at, word in enumerate(args) if word == "-c"]
        for wanted in ["core.fsmonitor=false", "core.sshCommand=false", "core.editor=true", "core.pager=cat", "diff.external="]:
            assert wanted in settings
        [hooks] = [one for one in settings if one.startswith("core.hooksPath=")]
        assert os.path.isdir(hooks.split("=", 1)[1]) and not os.listdir(hooks.split("=", 1)[1])
    [commit] = [args for args in seen if "commit" in args]
    assert "--no-verify" in commit


# ── send back 1 of brief 010 (review 013) ─────────────────────────────────────


def _link_folder(link, target) -> bool:
    try:
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
        return True
    except (ImportError, OSError):
        pass
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        return False


def test_a_save_refuses_a_link_that_leads_outside_the_folder_and_names_it(kept, tmp_path):
    outside = tmp_path / "Outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("not yours", encoding="utf-8")
    if not _link_folder(kept / "jn", outside):
        pytest.skip("this computer allows no link to a folder")
    with pytest.raises(ValueError, match="jn"):
        history.save(str(kept), "Take it")
    assert "secret" not in git(kept, "log", "--all", "--name-only", "--format=")


def test_a_folder_whose_own_settings_name_an_attributes_file_is_refused(kept, tmp_path):
    git(kept, "config", "core.attributesFile", str(tmp_path / "rules"))
    with pytest.raises(ValueError, match="could start a program"):
        history.changes(str(kept))


# ── send back 2 of brief 010 ──────────────────────────────────────────────────


def _outside_with_a_secret(tmp_path):
    outside = tmp_path / "Outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("not yours", encoding="utf-8")
    return outside


def test_a_first_save_refuses_a_link_that_leads_outside_the_folder_and_names_it(cakes, tmp_path):
    outside = _outside_with_a_secret(tmp_path)
    if not _link_folder(cakes / "jn", outside):
        pytest.skip("this computer allows no link to a folder")
    with pytest.raises(ValueError, match="link that leads outside it: jn"):
        history.ensure_history(str(cakes))
    no_save = subprocess.run(["git", "-C", str(cakes), "rev-parse", "--verify", "-q", "HEAD"], capture_output=True, check=False)
    assert no_save.returncode != 0
    assert (outside / "secret.txt").read_text(encoding="utf-8") == "not yours"


def test_undo_all_refuses_a_link_that_leads_outside_the_folder_and_names_it(kept, tmp_path):
    outside = _outside_with_a_secret(tmp_path)
    if not _link_folder(kept / "jn", outside):
        pytest.skip("this computer allows no link to a folder")
    with pytest.raises(ValueError, match="link that leads outside it: jn"):
        history.undo_all(str(kept))
    assert git(kept, "for-each-ref", "refs/joyfillia/") == ""
    assert "secret" not in git(kept, "log", "--all", "--name-only", "--format=")
    assert (outside / "secret.txt").read_text(encoding="utf-8") == "not yours"


# ── a call that outlives its time limit ends on time, whatever it started ─────


@pytest.fixture
def git_that_starts_a_helper(tmp_path, monkeypatch):
    """A stand-in for git that starts a helper holding the output open, and then waits, as a
    credential helper or ssh would: ending only the program that was started does not end the call."""
    import sys
    import threading

    script = tmp_path / "fakegit.py"
    script.write_text(
        "import subprocess, sys, time\n"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    if os.name == "nt":
        launcher = tmp_path / "fakegit.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        launcher = tmp_path / "fakegit"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
        launcher.chmod(0o755)
    monkeypatch.setattr(history, "_PROGRAM", str(launcher))
    monkeypatch.setattr(history, "_QUICK", 2)

    def call(**more):
        """What `_run` did, within a limit of its own: (what it raised or returned, seconds taken)."""
        import time

        outcome: list = []

        def go():
            try:
                outcome.append(history._run(str(tmp_path), "status", **more))
            except BaseException as raised:  # the test reads whatever came
                outcome.append(raised)

        started = time.monotonic()
        worker = threading.Thread(target=go, daemon=True)
        worker.start()
        worker.join(2 + 15)
        return (outcome[0] if outcome else None), time.monotonic() - started

    return call


def test_a_call_whose_helper_keeps_the_output_open_still_ends_on_time(git_that_starts_a_helper):
    outcome, taken = git_that_starts_a_helper()
    assert isinstance(outcome, ValueError), "the call did not end within its limit plus 15 seconds"
    assert str(outcome) == "The folder's history took too long to answer. Nothing more was done; try again."
    assert taken < 2 + 15


def test_a_call_still_ends_with_the_same_sentence_when_ending_the_tree_itself_times_out(git_that_starts_a_helper, monkeypatch):
    real_run = subprocess.run

    def taskkill_never_answers(command, *args, **kwargs):
        if "taskkill" in str(command[0]).lower():
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout") or 1)
        return real_run(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", taskkill_never_answers)
    monkeypatch.setattr(history, "_ENDING", 2)
    outcome, _ = git_that_starts_a_helper()
    assert isinstance(outcome, ValueError), "the call did not end within its limit plus 15 seconds"
    assert str(outcome) == "The folder's history took too long to answer. Nothing more was done; try again."
