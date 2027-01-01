"""The history of a Workspace's folder: what changed, save, undo all, the list of saves.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
import subprocess
import threading
import types
import zlib
from datetime import UTC, datetime
from pathlib import Path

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


def test_a_history_with_no_save_yet_is_no_history_with_changes(cakes):
    """A first save cut off by a killed program (review 389): nothing was ever saved, so nothing changed since."""
    git(cakes, "init", "-q")
    assert history.changes(str(cakes)) == {"history": False, "changes": []}
    git(cakes, "add", "notes.md")
    assert history.changes(str(cakes)) == {"history": False, "changes": []}

    assert history.ensure_history(str(cakes)) is True
    assert history.changes(str(cakes)) == {"history": True, "changes": []}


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
        names = git(folder, "diff-tree", "-r", "-z", "--name-only", "--no-renames", last, target).split("\0")[:-1]
        first = names[:len(names) // 2]
        assert first and not any(other.startswith(name + "/") for name in first for other in names)
        for name in first:
            if git(folder, "ls-tree", target, "--", name):
                git(folder, "restore", f"--source={target}", "--worktree", "--", name)
            else:
                os.remove(folder / name)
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


# ── back to an older save, and forward again (brief 385) ─────────────────────


def save_ids(folder) -> list[str]:
    return [one["id"] for one in history.saves(str(folder))["saves"]]


def bring_save(folder, save: str) -> dict:
    """What the panel does: look first, then yes to what the look said."""
    return history.back_to(str(folder), save, history.look_back(str(folder), save)["seen"])


@pytest.fixture
def two(kept):
    """A folder with an old save of every kind of file, and a newer one in which each of them changed."""
    write(kept, {"crlf.txt": "one\r\ntwo\r\n", "empty.md": "", "deep/er/still/x.md": "deep", "was a folder/x.md": "x",
                 "was a file": "file", "Prix d'été.md": "é"})
    (kept / "photo.bin").write_bytes(bytes(range(256)) * 40)
    (kept / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (kept / "run.sh").chmod(0o755)
    history.save(str(kept), "The old one")
    old = everything(kept)
    write(kept, {"crlf.txt": "one\n", "empty.md": "not empty", "extra.md": "only in the newer one"})
    (kept / "photo.bin").write_bytes(b"\x00\xff")
    for gone in ("deep/er/still/x.md", "was a folder/x.md", "was a file", "run.sh"):
        (kept / gone).unlink()
    for empty in ("deep/er/still", "deep/er", "deep", "was a folder"):
        (kept / empty).rmdir()
    write(kept, {"was a folder": "now a file", "was a file/now.md": "in a folder"})
    history.save(str(kept), "The newer one")
    return kept, old, everything(kept)


def test_an_older_save_comes_back_and_the_newer_one_again_byte_for_byte(two):
    folder, old, newer = two
    newest, older, first = save_ids(folder)

    assert bring_save(folder, older) == {"back_to": older}
    assert everything(folder) == old
    if os.name != "nt":
        assert os.access(folder / "run.sh", os.X_OK)
    assert history.changes(str(folder))["changes"]  # as changes not saved yet
    assert save_ids(folder) == [newest, older, first]  # no save removed, rewritten or added

    history.save(str(folder), "Back to the old one")
    assert git(folder, "rev-parse", "HEAD^{tree}") == git(folder, "rev-parse", f"{older}^{{tree}}")
    assert save_ids(folder)[1:] == [newest, older, first]

    bring_save(folder, newest)
    assert everything(folder) == newer
    history.save(str(folder), "Forward again")
    assert git(folder, "rev-parse", "HEAD^{tree}") == git(folder, "rev-parse", f"{newest}^{{tree}}")


def test_undo_all_after_an_older_save_came_back_is_the_last_save_again(two):
    folder, old, newer = two
    bring_save(folder, save_ids(folder)[1])

    undone = history.undo_all(str(folder))
    assert everything(folder) == newer
    history.bring_back(str(folder), undone["kept"])
    assert everything(folder) == old


def test_the_look_says_how_many_files_would_change_and_changes_nothing(two):
    folder, _, newer = two
    newest, older, _ = save_ids(folder)
    differ = git(folder, "diff-tree", "-r", "--name-only", "--no-renames", newest, older).splitlines()

    assert history.look_back(str(folder), older) == {"files": len(differ), "own": [], "seen": newest}
    assert everything(folder) == newer and history.changes(str(folder))["changes"] == []


def test_a_save_the_folder_already_is_as_is_not_brought_back(two):
    folder, _, _ = two
    with pytest.raises(ValueError, match="already"):
        history.look_back(str(folder), save_ids(folder)[0])


def test_an_older_save_waits_until_the_folder_has_no_changes(two):
    folder, _, _ = two
    newest, older, _ = save_ids(folder)
    write(folder, {"empty.md": "MINE"})
    before = everything(folder)

    for act in (lambda: history.look_back(str(folder), older), lambda: history.back_to(str(folder), older, newest)):
        with pytest.raises(ValueError, match="Save or undo what changed first"):
            act()
    assert everything(folder) == before


def test_yes_to_an_older_save_is_refused_when_a_save_was_made_since_the_look(two):
    """Threat: two windows. The question said how many files change; after another save it would not be true."""
    folder, _, _ = two
    newest, older, _ = save_ids(folder)
    write(folder, {"extra.md": "saved in the other window"})
    history.save(str(folder), "Other window")
    before = everything(folder)

    for wrong in (newest, None, "", "HEAD", 7):
        with pytest.raises(ValueError, match="A newer save was made"):
            history.back_to(str(folder), older, wrong)
    assert everything(folder) == before


def test_an_id_that_is_not_a_save_of_this_folder_is_refused(two, tmp_path):
    """Threat: a hidden save, a commit of the online copy nobody brought in, a tag, a word git knows, an option."""
    folder, _, _ = two
    newest, older, _ = save_ids(folder)
    write(folder, {"extra.md": "undone"})
    hidden = history.undo_all(str(folder))["kept"]
    theirs = git(folder, "-c", "user.name=x", "-c", "user.email=x@x", "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "theirs").strip()
    git(folder, "update-ref", "refs/remotes/origin/main", theirs)
    git(folder, "-c", "user.name=x", "-c", "user.email=x@x", "tag", "-a", "-m", "a tag", "v1", older)
    tag = git(folder, "rev-parse", "refs/tags/v1").strip()
    tree = git(folder, "rev-parse", "HEAD^{tree}").strip()
    before = everything(folder)

    for wrong in (hidden, theirs, tag, tree, "0" * 40, older[:12], older.upper(), "HEAD~1", "v1", "--all", "", None, 7, [older]):
        for act in (lambda id=wrong: history.look_back(str(folder), id), lambda id=wrong: history.back_to(str(folder), id, newest)):
            with pytest.raises(LookupError, match="not a save of this folder"):
                act()
    assert everything(folder) == before


def test_an_older_save_never_writes_over_what_the_history_leaves_out(kept):
    write(kept, {"keys.txt": "old", "plans": "a file"})
    history.save(str(kept), "Old")
    (kept / "keys.txt").unlink()
    (kept / "plans").unlink()
    write(kept, {".gitignore": "keys.txt\n*.env\n", "plans/june.md": "June"})
    history.save(str(kept), "Ignored now")
    older = save_ids(kept)[1]

    write(kept, {"keys.txt": "MINE"})
    with pytest.raises(ValueError, match=r"in the way.*keys\.txt"):
        bring_save(kept, older)
    assert (kept / "keys.txt").read_text(encoding="utf-8") == "MINE"
    (kept / "keys.txt").unlink()

    write(kept, {"plans/mine.env": "MINE"})
    with pytest.raises(ValueError, match="in the way.*plans/mine.env"):
        bring_save(kept, older)
    assert (kept / "plans" / "mine.env").read_text(encoding="utf-8") == "MINE"


def test_a_file_an_older_save_held_although_it_is_left_out_is_in_the_next_save(kept):
    write(kept, {".gitignore": "*.log\n", "a.log": "held on purpose"})
    git(kept, "add", "-f", "a.log")
    history.save(str(kept), "Old")
    (kept / "a.log").unlink()
    history.save(str(kept), "Gone")

    bring_save(kept, save_ids(kept)[1])
    assert {"path": "a.log", "kind": "new"} in history.changes(str(kept))["changes"]
    history.save(str(kept), "Back")
    assert git(kept, "show", "HEAD:a.log") == "held on purpose"


def link(folder, name: str, leads: str) -> None:
    try:
        os.symlink(leads, folder / name)
    except OSError:
        pytest.skip("this account may not make links")


def test_a_save_that_holds_a_link_out_of_the_folder_is_refused_and_one_inside_comes_back(kept, tmp_path):
    git(kept, "config", "core.symlinks", "true")  # Git for Windows' own is false: a link then comes back as a plain file
    (tmp_path / "theirs").mkdir()
    for name, leads in (("out", str(tmp_path / "theirs")), ("up", "../theirs")):
        link(kept, name, leads)
        git(kept, "add", "-A")
        git(kept, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "-m", "made by another program")
        (kept / name).unlink()
        history.save(str(kept), f"Without {name}")
        with pytest.raises(ValueError, match=f"leads outside the folder.*{name}"):
            bring_save(kept, save_ids(kept)[1])
        assert not os.path.lexists(kept / name)

    link(kept, "in", "notes.md")
    history.save(str(kept), "A link inside")
    (kept / "in").unlink()
    history.save(str(kept), "Without it")
    bring_save(kept, save_ids(kept)[1])
    assert os.readlink(kept / "in") == "notes.md"


def test_nothing_is_written_through_a_link_that_leads_out(kept, tmp_path):
    write(kept, {"site/old.md": "old"})
    history.save(str(kept), "Old")
    (kept / "site" / "old.md").unlink()
    write(kept, {".gitignore": "site\n"})
    git(kept, "rm", "-rq", "--cached", "site")
    history.save(str(kept), "Left out now")
    (kept / "site" / "index.html").unlink()
    (kept / "site").rmdir()
    theirs = tmp_path / "theirs"
    theirs.mkdir()
    link(kept, "site", str(theirs))

    with pytest.raises(ValueError, match="leads outside the folder.*site"):
        bring_save(kept, save_ids(kept)[1])
    assert list(theirs.iterdir()) == []


def test_a_folder_with_a_history_of_its_own_is_left_as_it_is_and_named(kept):
    """Its files were never in the save: writing or removing it would lose them."""
    sub = kept / "app"
    sub.mkdir()
    write(sub, {"main.py": "theirs"})
    git(sub, "init", "-q")
    git(sub, "add", "-A")
    git(sub, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "-m", "theirs")
    git(kept, "-c", "advice.addEmbeddedRepo=false", "add", "-A")
    git(kept, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "-m", "holds a pointer")
    write(kept, {"notes.md": "July"})
    history.save(str(kept), "July")
    before = save_ids(kept)[2]

    assert history.look_back(str(kept), before) == {"files": 1, "own": ["app"], "seen": head(kept)}
    bring_save(kept, before)
    assert (kept / "notes.md").read_text(encoding="utf-8") == "Prices for June"
    assert (sub / "main.py").read_text(encoding="utf-8") == "theirs" and (sub / ".git").is_dir()
    assert [change["path"] for change in history.changes(str(kept))["changes"]] == ["notes.md"]


@pytest.mark.parametrize(("ended", "raised"), STOPS)
def test_after_a_stop_half_way_to_an_older_save_undo_all_goes_back_and_it_can_be_done_again(two, monkeypatch, ended, raised):
    folder, old, newer = two
    older = save_ids(folder)[1]
    seen = history.look_back(str(folder), older)["seen"]
    saves_before = save_ids(folder)
    stop_half_way(folder, monkeypatch, ended)

    with pytest.raises(raised):
        history.back_to(str(folder), older, seen)
    half = everything(folder)
    assert half not in (old, newer) and history.changes(str(folder))["changes"]

    undone = history.undo_all(str(folder))["kept"]
    assert everything(folder) == newer and save_ids(folder) == saves_before
    assert [one["kept"] for one in history.undone(str(folder))["undone"]] == [undone]
    bring_save(folder, older)
    assert everything(folder) == old


@pytest.mark.skipif(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs a folder this account may not write in")
def test_a_file_that_cannot_be_taken_away_is_said_to_stop_part_way(kept):
    write(kept, {"shut/new.md": "new", "notes.md": "July"})
    history.save(str(kept), "July")
    (kept / "shut").chmod(0o555)
    try:
        with pytest.raises(ValueError, match="Nothing is lost"):
            bring_save(kept, save_ids(kept)[1])
    finally:
        (kept / "shut").chmod(0o755)
    assert (kept / "shut" / "new.md").read_text(encoding="utf-8") == "new"


def test_a_full_disk_and_lost_content_stop_it_before_a_byte_is_written(two, monkeypatch):
    folder, _, newer = two
    older = save_ids(folder)[1]
    with monkeypatch.context() as full:
        full.setattr(history.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=1024))
        with pytest.raises(ValueError, match="not enough room"):
            bring_save(folder, older)
    blob = git(folder, "rev-parse", f"{older}:photo.bin").strip()
    lost = folder / ".git" / "objects" / blob[:2] / blob[2:]
    lost.chmod(0o644)
    lost.unlink()
    with pytest.raises(ValueError, match="no longer holds all of it.*photo.bin"):
        bring_save(folder, older)
    assert everything(folder) == newer


def test_a_copys_folder_is_not_the_folder(kept):
    copy = part("history_copies").make_copy(str(kept), "one")["path"]
    for act in (lambda: history.look_back(copy, head(kept)), lambda: history.back_to(copy, head(kept), head(kept)),
                lambda: history.undone(copy), lambda: history.let_go(copy, "0" * 40, True)):
        with pytest.raises(ValueError, match="kept in another folder"):
            act()


# ── nothing lost, no false word, no surprise (brief 391, review 389) ─────────


def git_first(monkeypatch, word: str, act) -> None:
    """`act` is done once, directly before the module's next git that has `word` among its words."""
    real = history._start_and_wait

    def watched(command, *args, **more):
        if word in command:
            monkeypatch.setattr(history, "_start_and_wait", real)
            act()
        return real(command, *args, **more)

    monkeypatch.setattr(history, "_start_and_wait", watched)


def git_then(monkeypatch, word: str, act) -> None:
    """`act` is done once, directly after the module's next git that has `word` among its words."""
    real = history._start_and_wait

    def watched(command, *args, **more):
        done = real(command, *args, **more)
        if word in command:
            monkeypatch.setattr(history, "_start_and_wait", real)
            act()
        return done

    monkeypatch.setattr(history, "_start_and_wait", watched)


def test_many_presses_beside_the_panels_reading_all_end_well(tmp_path):
    """F1: the open panel's own look held the lock of the folder's list just when it was to be written."""
    folder = tmp_path / "Many"
    write(folder, {f"d{number % 20}/f{number}.md": f"old {number}" for number in range(1200)})
    history.ensure_history(str(folder))
    write(folder, {f"d{number % 20}/f{number}.md": f"new {number}" for number in range(1200)})
    history.save(str(folder), "New")
    newer, older = save_ids(folder)
    states = {newer: "new", older: "old"}
    over, said = threading.Event(), []

    def the_panel():
        while not over.is_set():
            history.changes(str(folder))

    panels = [threading.Thread(target=the_panel) for _ in range(2)]
    for panel in panels:
        panel.start()
    try:
        for press in range(10):
            wanted = (older, newer)[press % 2]
            try:
                bring_save(folder, wanted)
            except ValueError as refused:
                said.append(str(refused))
            assert {(folder / f"d{number % 20}" / f"f{number}.md").read_text(encoding="utf-8") for number in range(1200)} == {
                f"{states[wanted]} {number}" for number in range(1200)}
            history.save(str(folder), f"Press {press}")
    finally:
        over.set()
        for panel in panels:
            panel.join()
    assert said == []


def test_no_look_of_ours_takes_a_lock_and_no_git_of_ours_follows_a_swapped_object():
    environment = history._environment()
    assert environment["GIT_OPTIONAL_LOCKS"] == "0" and environment["GIT_NO_REPLACE_OBJECTS"] == "1"


def test_when_only_the_list_could_not_be_renewed_it_is_never_said_to_have_stopped_part_way(two, monkeypatch):
    """Another program took the lock just after the files were written: every file came back, so that is what is said."""
    folder, old, _ = two
    older = save_ids(folder)[1]
    monkeypatch.setattr(history, "_LIST_WAIT", 0.01)
    git_then(monkeypatch, "-u", lambda: (folder / ".git" / "index.lock").write_bytes(b""))

    assert bring_save(folder, older) == {"back_to": older}
    assert everything(folder) == old


def test_a_lock_that_goes_in_a_moment_is_waited_for(kept, monkeypatch):
    older = with_a_file_left_out_since(kept)
    lock = kept / ".git" / "index.lock"
    git_then(monkeypatch, "-u", lambda: (lock.write_bytes(b""), threading.Timer(0.3, lock.unlink).start()))

    bring_save(kept, older)
    history.save(str(kept), "Back")
    assert "keys.txt" in git(kept, "ls-tree", "--name-only", "HEAD").split()  # the list was renewed


def test_a_file_the_next_save_will_miss_because_the_list_stayed_is_named(kept, monkeypatch):
    older = with_a_file_left_out_since(kept)
    monkeypatch.setattr(history, "_LIST_WAIT", 0.01)
    git_then(monkeypatch, "-u", lambda: (kept / ".git" / "index.lock").write_bytes(b""))

    with pytest.raises(ValueError, match=r"Every file came back.*keys\.txt") as said:
        bring_save(kept, older)
    assert "part-way" not in str(said.value)
    assert (kept / "keys.txt").read_text(encoding="utf-8") == "old keys"


def with_a_file_left_out_since(folder) -> str:
    """An older save that holds `keys.txt`; since then it is gone, and a rule no save holds leaves it out."""
    write(folder, {"keys.txt": "old keys", "notes.md": "July"})
    history.save(str(folder), "With the keys")
    (folder / "keys.txt").unlink()
    write(folder, {"notes.md": "August"})
    history.save(str(folder), "Without")
    write(folder / ".git" / "info", {"exclude": "keys.txt\n"})
    return save_ids(folder)[1]


def test_git_that_was_ended_after_its_last_file_did_not_stop_part_way(two, monkeypatch):
    folder, old, _ = two
    older = save_ids(folder)[1]
    real = history._start_and_wait

    def ended(command, environment, limit, **more):
        done = real(command, environment, limit, **more)
        if "read-tree" in command and "-u" in command:
            raise subprocess.TimeoutExpired("git", 120)
        return done

    monkeypatch.setattr(history, "_start_and_wait", ended)
    assert bring_save(folder, older) == {"back_to": older}
    assert everything(folder) == old


def test_a_left_out_file_made_after_the_checks_stops_an_older_save_before_the_first_byte(kept, monkeypatch):
    """F2: git itself writes over what the history leaves out, so what is in the way is asked directly before it."""
    older = with_a_file_left_out_since(kept)
    git_first(monkeypatch, "write-tree", lambda: write(kept, {"keys.txt": "MINE, MADE MEANWHILE"}))
    with pytest.raises(ValueError, match=r"in the way.*keys\.txt"):
        bring_save(kept, older)
    assert everything(kept)["keys.txt"] == b"MINE, MADE MEANWHILE" and everything(kept)["notes.md"] == b"August"


def test_a_left_out_file_made_after_the_checks_stops_what_undo_all_took_away_too(kept, monkeypatch):
    undone = undone_then(kept, took={"draft.log": "mine", "notes.md": "July"}, saved={".gitignore": "*.log\n"})
    git_first(monkeypatch, "write-tree", lambda: write(kept, {"draft.log": "MADE MEANWHILE"}))
    with pytest.raises(ValueError, match=r"in the way.*draft\.log"):
        history.bring_back(str(kept), undone["kept"])
    assert everything(kept)["draft.log"] == b"MADE MEANWHILE" and everything(kept)["notes.md"] == b"Prices for June"
    assert [row[0] for row in rows(kept)] == [undone["kept"]]


def merged_copy(folder) -> None:
    """Two saves made in a copy of the folder, beside a save of the folder itself, then merged into it."""
    copies = part("history_copies")
    place = Path(copies.make_copy(str(folder), "worker")["path"])
    for step in ("one", "two"):
        write(place, {f"{step}.md": step})
        git(place, "add", "-A")
        git(place, "-c", "user.name=W", "-c", "user.email=w@w", "commit", "-q", "-m", f"Step {step}")
    write(folder, {"beside.md": "saved meanwhile"})
    history.save(str(folder), "Beside it")
    assert copies.merge_copy(str(folder), "worker")["merged"] is True


def test_only_a_save_of_the_folders_own_line_is_offered_and_taken(kept):
    """F4: the folder never was as it is at a save made inside a copy, so going there takes a later save's file out."""
    merged_copy(kept)
    listed = {one["line"]: one for one in history.saves(str(kept))["saves"]}
    assert {line: one["back"] for line, one in listed.items()} == {
        "Merged the copy worker": False, "Step two": False, "Step one": False, "Beside it": True, history.FIRST_LINE: True}
    before = everything(kept)

    for line in ("Step one", "Step two"):
        for act in (lambda id=listed[line]["id"]: history.look_back(str(kept), id),
                    lambda id=listed[line]["id"]: history.back_to(str(kept), id, head(kept))):
            with pytest.raises(LookupError, match="not a save of this folder"):
                act()
    assert everything(kept) == before
    bring_save(kept, listed["Beside it"]["id"])
    assert set(everything(kept)) == {"notes.md", "site/index.html", "beside.md"}


def test_a_forged_list_of_parents_does_not_make_a_copys_save_one_of_the_folders_own(kept):
    merged_copy(kept)
    step = next(one["id"] for one in history.saves(str(kept))["saves"] if one["line"] == "Step two")
    write(kept / ".git" / "info", {"grafts": f"{head(kept)} {step}\n"})
    assert next(one["back"] for one in history.saves(str(kept))["saves"] if one["id"] == step) is False
    with pytest.raises(LookupError):
        history.look_back(str(kept), step)


def swapped(folder, one: str, other: str) -> None:
    git(folder, "replace", "-f", one, other)


def test_what_comes_back_is_what_the_save_holds_whatever_an_agent_swapped(two):
    """F5: `git replace` puts another object in the place of a save's file, of its tree or of the save itself."""
    folder, old, _ = two
    newest, older, first = save_ids(folder)
    bad = subprocess.run(["git", "-C", str(folder), "hash-object", "-w", "--stdin"], input=b"NOT WHAT WAS SAVED",
                         capture_output=True, check=True, timeout=30).stdout.decode().strip()
    swapped(folder, git(folder, "rev-parse", f"{older}:photo.bin").strip(), bad)
    swapped(folder, git(folder, "rev-parse", f"{older}:deep").strip(), git(folder, "rev-parse", f"{newest}:was a file").strip())
    swapped(folder, older, first)

    bring_save(folder, older)
    assert everything(folder) == old


def test_what_undo_all_took_comes_back_as_it_was_whatever_an_agent_swapped(kept):
    write(kept, {"notes.md": "July"})
    undone = history.undo_all(str(kept))["kept"]
    swapped(kept, git(kept, "rev-parse", f"{undone}:notes.md").strip(), git(kept, "rev-parse", "HEAD:site/index.html").strip())
    history.bring_back(str(kept), undone)
    assert everything(kept)["notes.md"] == b"July"


# What the question of an older save says about the files its rules would let in again (F6). `then`, `since`: what is
# written before the older save and after it; `there`: the files lying in the folder that no save holds.
LET_IN = {
    "a rule made since": ({}, {".gitignore": ".env\n"}, {".env": "KEY", "sub/.env": "KEY"}, [".env", "sub/.env"]),
    "a rule in a sub-folder": ({}, {"site/.gitignore": "made/\n"}, {"site/made/a.pdf": "x"}, ["site/made/a.pdf"]),
    "a rule changed": ({".gitignore": "*.log\n"}, {".gitignore": "*.log\n*.tmp\n"}, {"a.log": "x", "b.tmp": "x"}, ["b.tmp"]),
    "a rule taken back by a deeper one": ({"site/.gitignore": "*.key\n"}, {".gitignore": "*.pem\n"},
                                          {"site/a.key": "x", "site/a.pem": "x"}, ["site/a.pem"]),
    "a file of rules a rule made since leaves out": ({}, {".gitignore": "made/\n"},
                                                     {"made/.gitignore": "*.tmp\n", "made/b.tmp": "x", "made/c.md": "x"},
                                                     ["made/.gitignore", "made/c.md"]),
    "a folder that leaves itself out": ({}, {"x.md": "x"}, {".venv/.gitignore": "*\n", ".venv/lib/a.py": "x"}, []),
    "such a folder under a rule made since": ({}, {".gitignore": ".venv/\n"},
                                              {".venv/.gitignore": "*\n!keep.py\n", ".venv/keep.py": "x", ".venv/a.py": "x"},
                                              [".venv/keep.py"]),
    "the same rules": ({".gitignore": ".env\n"}, {"x.md": "x"}, {".env": "KEY"}, []),
}


@pytest.mark.parametrize("case", LET_IN)
def test_the_question_names_the_files_an_older_saves_rules_would_let_in(kept, case):
    then, since, there, wanted = LET_IN[case]
    write(kept, {**then, "then.md": "then"})
    history.save(str(kept), "Older")
    write(kept, {**since, "since.md": "since"})
    history.save(str(kept), "Newer")
    write(kept, there)
    assert history.changes(str(kept))["changes"] == []
    older = save_ids(kept)[1]

    look = history.look_back(str(kept), older)
    assert (look.get("let_in", []), look.get("let_in_count", 0)) == (wanted, len(wanted))
    # What the question said is what the panel then shows, beside what the save itself holds.
    history.back_to(str(kept), older, look["seen"])
    shown = {one["path"] for one in history.changes(str(kept))["changes"] if one["kind"] == "new"}
    assert shown == set(wanted)


def test_a_link_in_the_place_of_a_file_of_rules_is_not_followed(kept, tmp_path):
    """git follows none either, so the file shows, and is named."""
    write(kept, {".gitignore": "made/\n"})
    history.save(str(kept), "Newer")
    write(tmp_path, {"elsewhere": "*\n"})
    write(kept, {"made/a.pdf": "x"})
    link(kept, "made/.gitignore", str(tmp_path / "elsewhere"))
    assert "made/a.pdf" in history.look_back(str(kept), save_ids(kept)[1])["let_in"]


def test_a_rule_no_save_holds_still_leaves_out_what_it_leaves_out(kept):
    write(kept, {"notes.md": "July"})
    history.save(str(kept), "Newer")
    write(kept / ".git" / "info", {"exclude": "private/\n"})
    write(kept, {"private/keys.txt": "mine"})
    assert "let_in" not in history.look_back(str(kept), save_ids(kept)[1])


def test_of_many_files_let_in_five_are_named_keys_first_and_all_are_counted(kept):
    write(kept, {".gitignore": "made/\nconfig/\n"})
    history.save(str(kept), "Newer")
    write(kept, {**{f"made/f{number}.js": "x" for number in range(300)}, "config/deep/server.pem": "KEY"})
    look = history.look_back(str(kept), save_ids(kept)[1])
    assert look["let_in_count"] == 301 and len(look["let_in"]) == 5
    assert look["let_in"][0] == "config/deep/server.pem"


def test_a_file_let_in_is_named_with_every_sign_a_person_could_not_see_written_out(kept):
    write(kept, {".gitignore": "*.env\n"})
    history.save(str(kept), "Newer")
    write(kept, {"a\u202eb.env": "KEY"})
    [name] = history.look_back(str(kept), save_ids(kept)[1])["let_in"]
    assert "\u202e" not in name and name.endswith("b.env")


# What an Agent can put under the hidden saves' name, or break there.
def _ref(folder, held: str) -> None:
    write(folder / ".git" / "refs" / "joyfillia" / "undone", {"20270101T000000000000Z": held + "\n"})


def _forged(folder, tree: str, *parents: str) -> str:
    lines = [f"tree {tree}", *(f"parent {one}" for one in parents), "author a <a@a> 1 +0000", "committer a <a@a> 1 +0000", "", "x"]
    return subprocess.run(["git", "-C", str(folder), "hash-object", "-t", "commit", "-w", "--stdin", "--literally"],
                          input="\n".join(lines).encode(), capture_output=True, check=True, timeout=30).stdout.decode().strip()


def _cut_short(folder) -> str:
    body = b"tree %s\nparent %s\nauthor a <a@a> 1 +0000\ncommitter a <a@a> 1 +0000\n\n" % (
        git(folder, "rev-parse", "HEAD^{tree}").strip().encode(), head(folder).encode()) + os.urandom(9000).hex().encode()
    whole = b"commit %d\0" % len(body) + body
    name = hashlib.sha1(whole).hexdigest()
    place = folder / ".git" / "objects" / name[:2]
    place.mkdir(exist_ok=True)
    (place / name[2:]).write_bytes(zlib.compress(whole)[:600])
    return name


BROKEN = {
    "nothing git can read": lambda folder: "garbage",
    "a save that is not there": lambda folder: "1" * 40,
    "a save cut short on the disk": _cut_short,
    "a save whose own base is not there": lambda folder: _forged(folder, git(folder, "rev-parse", "HEAD^{tree}").strip(), "1" * 40),
    "a save whose files are not there": lambda folder: _forged(folder, "2" * 40, head(folder)),
    "a save with two parents": lambda folder: _forged(folder, git(folder, "rev-parse", "HEAD^{tree}").strip(), head(folder), save_ids(folder)[1]),
}


@pytest.mark.parametrize("how", BROKEN)
def test_one_broken_hidden_save_does_not_hide_the_others(kept, how):
    write(kept, {"notes.md": "July"})
    history.save(str(kept), "July")
    taken = []
    for month in ("August", "September"):
        write(kept, {"notes.md": month})
        taken.append(history.undo_all(str(kept))["kept"])
    _ref(kept, BROKEN[how](kept))

    assert rows(kept) == [(taken[1], 1, 0), (taken[0], 1, 0)]
    history.bring_back(str(kept), taken[0], head(kept))
    assert everything(kept)["notes.md"] == b"August"
    history.let_go(str(kept), taken[1], True)
    assert rows(kept) == []


def test_a_save_with_a_name_no_folder_may_hold_is_refused_before_a_byte_is_written(kept, monkeypatch):
    """`refuse_names` is asked, for the names of this computer's system."""
    blob = git(kept, "rev-parse", "HEAD:notes.md").strip()
    for name, windows, words in ((".GIT", False, "will not write"), ("aux.md", True, "Windows cannot write")):
        tree = subprocess.run(["git", "-C", str(kept), "mktree"], input=f"100644 blob {blob}\t{name}\n".encode(),
                              capture_output=True, check=True, timeout=30).stdout.decode().strip()
        older = _forged(kept, tree, head(kept))
        newest = _forged(kept, git(kept, "rev-parse", "HEAD^{tree}").strip(), older)
        git(kept, "update-ref", "HEAD", newest)
        before = everything(kept)
        with monkeypatch.context() as patched:
            if windows:
                patched.setattr(history.system, "is_windows", lambda: True)
                patched.setattr(history._back, "held_open", lambda *_: None)  # its reader of open files is Windows' own
            for act in (lambda id=older: history.look_back(str(kept), id),
                        lambda id=older, seen=newest: history.back_to(str(kept), id, seen)):
                with pytest.raises(ValueError, match=words):
                    act()
        assert everything(kept) == before


# ── what Undo all took away stays listed (brief 385) ─────────────────────────


def rows(folder) -> list[tuple]:
    return [(one["kept"], one["files"], one["again"]) for one in history.undone(str(folder))["undone"]]


def test_what_undo_all_took_away_stays_listed_after_a_save_and_a_second_undo_all(kept):
    write(kept, {"notes.md": "July", "new.md": "new"})
    first = history.undo_all(str(kept))["kept"]
    [row] = history.undone(str(kept))["undone"]
    assert row["files"] == 2 and row["again"] == 0
    assert abs((datetime.now(UTC) - datetime.fromisoformat(row["at"])).total_seconds()) < 120
    assert history.undone(str(kept))["seen"] == head(kept)

    write(kept, {"notes.md": "August"})
    history.save(str(kept), "August")
    assert rows(kept) == [(first, 2, 1)]  # one of them was saved again since

    write(kept, {"site/index.html": "<h1>Two</h1>"})
    second = history.undo_all(str(kept))["kept"]
    assert rows(kept) == [(second, 1, 0), (first, 2, 1)]

    history.bring_back(str(kept), first, history.undone(str(kept))["seen"])
    assert everything(kept) == {"notes.md": b"July", "new.md": b"new", "site/index.html": b"<h1>Cakes</h1>"}
    assert rows(kept) == [(second, 1, 0)]


def test_a_folder_with_no_history_or_nothing_undone_lists_nothing(cakes):
    assert history.undone(str(cakes)) == {"seen": None, "undone": []}
    history.ensure_history(str(cakes))
    assert history.undone(str(cakes)) == {"seen": head(cakes), "undone": []}


def test_a_hidden_save_that_undo_all_did_not_make_is_not_listed(kept):
    git(kept, "update-ref", "refs/joyfillia/undone/20270101T000000000000Z", git(kept, "rev-parse", "HEAD^{tree}").strip())
    git(kept, "update-ref", "refs/joyfillia/undone/20270102T000000000000Z", head(kept))  # a first save: it has no parent
    assert rows(kept) == []


def test_only_the_persons_own_yes_lets_one_go_and_only_that_one(kept):
    kepts = []
    for month in ("July", "August"):
        write(kept, {"notes.md": month})
        kepts.append(history.undo_all(str(kept))["kept"])
    before = everything(kept)

    for not_yes in (None, False, "true", 1):
        with pytest.raises(ValueError, match="yes"):
            history.let_go(str(kept), kepts[0], not_yes)
    for wrong in (head(kept), "0" * 40, "HEAD", None):
        with pytest.raises(LookupError):
            history.let_go(str(kept), wrong, True)
    assert len(rows(kept)) == 2

    assert history.let_go(str(kept), kepts[0], True) == {"let_go": kepts[0]}
    assert [row[0] for row in rows(kept)] == [kepts[1]]
    assert everything(kept) == before
    with pytest.raises(LookupError):
        history.bring_back(str(kept), kepts[0])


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


def test_the_list_says_when_there_are_older_saves_it_leaves_out(kept):
    write(kept, {"notes.md": "July"})
    history.save(str(kept), "July")
    assert [history.saves(str(kept), most=most)["older"] for most in (1, 2, 3)] == [True, False, False]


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


# ── a first save that fails leaves nothing half made (brief 386) ─────────────


def _too_slow(folder, monkeypatch):
    """git is stopped in the middle of the first save, its lock left as a stopped git leaves it."""
    real = history._start_and_wait

    def stopped(command, *args, **more):
        if "add" in command:
            (folder / ".git" / "index.lock").write_text("", encoding="utf-8")
            raise subprocess.TimeoutExpired(command, 120)
        return real(command, *args, **more)

    # git itself cannot be made slow on every computer: what stands in is the module's one start of a program.
    monkeypatch.setattr(history, "_start_and_wait", stopped)
    return "too large"


def _git_refuses(folder, monkeypatch):
    """git cannot take a file in. A history begun in a folder inside did this until brief 384, which leaves that folder
    out by name (`test_history_holds.py`); a file in use does it on Windows alone, so what stands in is git's answer."""
    real = history._start_and_wait

    def refused(command, *args, **more):
        return subprocess.CompletedProcess(command, 128, b"", b"fatal: adding files failed") if "add" in command \
            else real(command, *args, **more)

    monkeypatch.setattr(history, "_start_and_wait", refused)
    return "could not be saved"


def _a_link_out(folder, monkeypatch):
    (folder.parent / "elsewhere").mkdir()
    (folder.parent / "elsewhere" / "theirs.txt").write_text("x", encoding="utf-8")
    try:
        os.symlink(folder.parent / "elsewhere", folder / "out", target_is_directory=True)
    except OSError:
        pytest.skip("this computer lets no program make a link (Windows without the right to)")
    return "leads outside"


@pytest.mark.parametrize("fault", [_too_slow, _git_refuses, _a_link_out])
def test_a_first_save_that_fails_says_why_and_leaves_the_folder_as_it_was(cakes, monkeypatch, fault):
    with monkeypatch.context() as patched:
        words = fault(cakes, patched)
        before, listed = everything(cakes), sorted(os.listdir(cakes))

        with pytest.raises(ValueError, match=words) as refused:
            history.ensure_history(str(cakes))

        assert "git" not in str(refused.value).lower()
        assert everything(cakes) == before and sorted(os.listdir(cakes)) == listed
    for name in ("app", "out"):
        if (cakes / name).is_symlink():
            (cakes / name).unlink()
        elif (cakes / name).exists():
            shutil.rmtree(cakes / name)

    assert history.ensure_history(str(cakes)) is True
    assert git(cakes, "ls-files").split() == ["notes.md", "site/index.html"]
    assert sorted(os.listdir(cakes)) == [".git", "notes.md", "site"]


def test_a_history_that_was_there_before_is_never_removed_when_its_first_save_fails(cakes, monkeypatch):
    git(cakes, "init", "-q")
    git(cakes, "config", "user.name", "Keza")
    _too_slow(cakes, monkeypatch)

    with pytest.raises(ValueError):
        history.ensure_history(str(cakes))

    assert git(cakes, "config", "user.name").strip() == "Keza"


def test_a_history_put_in_the_place_of_the_one_joyfillia_started_is_not_removed(cakes, monkeypatch):
    """Only what this very call wrote a mark in is taken back: another's is left, whenever it was made."""
    real = history._start_and_wait

    def swapped(command, *args, **more):
        if "add" in command:
            shutil.rmtree(cakes / ".git")
            subprocess.run(["git", "init", "-q", str(cakes)], check=True, timeout=30)
            (cakes / ".git" / "theirs").write_text("x", encoding="utf-8")
            raise subprocess.TimeoutExpired(command, 120)
        return real(command, *args, **more)

    monkeypatch.setattr(history, "_start_and_wait", swapped)
    with pytest.raises(ValueError, match="could not be removed"):
        history.ensure_history(str(cakes))

    assert (cakes / ".git" / "theirs").is_file()


def test_a_history_joyfillia_started_that_has_a_save_by_now_is_never_taken_back(cakes, monkeypatch):
    """The first save was made, and only then git was ended: that save is the person's, so it stays."""
    real = history._start_and_wait

    def ended(command, *args, **more):
        done = real(command, *args, **more)
        if "commit" in command:
            raise subprocess.TimeoutExpired(command, 120)
        return done

    monkeypatch.setattr(history, "_start_and_wait", ended)
    with pytest.raises(ValueError):
        history.ensure_history(str(cakes))

    monkeypatch.undo()
    assert git(cakes, "-c", "safe.directory=*", "log", "--format=%s").strip() == history.FIRST_LINE


def test_a_history_that_cannot_be_moved_aside_is_left_whole_and_the_words_say_so(cakes, monkeypatch):
    _too_slow(cakes, monkeypatch)

    def in_use(*_):
        raise PermissionError("in use")

    monkeypatch.setattr(history.os, "rename", in_use)
    with pytest.raises(ValueError, match="could not be removed"):
        history.ensure_history(str(cakes))

    assert (cakes / ".git" / "HEAD").is_file() and (cakes / ".git" / "objects").is_dir()


def test_one_moved_aside_that_cannot_be_deleted_is_named_and_is_in_no_later_save(cakes, monkeypatch):
    with monkeypatch.context() as patched:
        _too_slow(cakes, patched)

        def in_use(_):
            raise PermissionError("in use")

        patched.setattr(history.system, "remove_tree", in_use)
        with pytest.raises(ValueError, match="joyfillia-unfinished-history-"):
            history.ensure_history(str(cakes))
    assert not (cakes / ".git").exists()

    assert history.ensure_history(str(cakes)) is True
    assert git(cakes, "ls-files").split() == ["notes.md", "site/index.html"]


def test_the_first_save_leaves_out_the_notes_joyfillia_writes_and_not_a_folder_of_the_persons_own(cakes):
    for name, marked in (("brain", False), ("Brain notes", True)):
        (cakes / name).mkdir()
        (cakes / name / "page.md").write_text("x", encoding="utf-8")
        if marked:
            (cakes / name / ".joyfillia-notes").write_text("", encoding="utf-8")

    history.ensure_history(str(cakes))

    assert git(cakes, "ls-files").split("\n")[:-1] == ["brain/page.md", "notes.md", "site/index.html"]
