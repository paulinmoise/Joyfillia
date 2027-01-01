"""What a folder holds that no save keeps (`history_holds`, `history.look`, `history.at_stake`), and that no copy is
removed while it holds any: a folder with a history of its own, files under a pointer saved earlier, files the rules
leave out, files marked so that git does not look at them, folders nobody may read.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a temporary file, so
the real ones are never read or changed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import part

history = part("history")
holds = part("history_holds")
copies = part("history_copies")


def git(folder, *args, check: bool = True) -> str:
    """git, run by the test itself, as an Agent or a person would."""
    return subprocess.run(["git", "-c", "user.name=Frank", "-c", "user.email=frank@example.com", "-C", str(folder), *args],
                          capture_output=True, text=True, timeout=30, check=check).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def kept(tmp_path) -> Path:
    """A folder whose history is kept, with its first save."""
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>\n", encoding="utf-8")
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")
    return path


def sub_project(place: Path, *, saved: bool = True, text: str = "the work\n") -> Path:
    """A folder with a history of its own and one file, `work.txt`; `saved`: with a save in it."""
    place.mkdir(parents=True, exist_ok=True)
    git(place, "init", "-q")
    write(place / "work.txt", text)
    if saved:
        git(place, "add", "-A")
        git(place, "commit", "-q", "-m", "inside")
    return place


def a_copy(folder: Path, name: str = "pricing") -> Path:
    return Path(copies.make_copy(str(folder), name)["path"])


def merge(folder: Path, name: str = "pricing") -> dict:
    return copies.merge_copy(str(folder), name, "The work of a worker")


def listed(folder: Path) -> dict:
    [one] = copies.copies(str(folder))["copies"]
    return one


# ── a copy is never removed while it holds what no save keeps (B1) ───────────────────────────────────────────────


@pytest.mark.parametrize("saved", [True, False], ids=["with a save in it", "with none"])
@pytest.mark.parametrize("where", ["app", "tools/inner/app"], ids=["at the top", "deeper down"])
def test_a_merge_keeps_a_copy_that_holds_a_sub_project_and_says_why(kept, where, saved):
    copy = a_copy(kept)
    sub_project(copy / where, saved=saved)
    write(copy / "prices.md", "Sponge 11\n")

    done = merge(kept)

    assert done["merged"] is True and done["removed"] is False
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"  # the rest came in
    assert (copy / where / "work.txt").read_text(encoding="utf-8") == "the work\n"
    assert done["kept_files"] == [f"{where}/"]
    assert done["note"] == (f"Merged. The copy is kept, because {where} has a history of its own, and not all that is in "
                            "it is in the folder. Move what you need into the folder, then throw the copy away.")
    assert not (kept / where).exists()  # and no pointer to a save that is nowhere else


def test_a_second_merge_of_a_kept_copy_says_that_nothing_new_came_in(kept):
    copy = a_copy(kept)
    sub_project(copy / "app")
    write(copy / "prices.md", "Sponge 11\n")
    assert merge(kept)["note"].startswith("Merged. The copy is kept, because app has")

    again = merge(kept)

    assert again["note"].startswith("There was nothing new to merge. The copy is kept, because app has")
    assert (again["merged"], again["removed"]) == (True, False)
    write(copy / "prices.md", "Sponge 12\n")
    assert merge(kept)["note"].startswith("Merged. The copy is kept")


def test_a_merge_keeps_a_copy_with_files_under_a_sub_project_the_folder_already_has(kept):
    """Nobody ran git: the folder holds a sub-project, so its copy has an empty folder there, and the worker writes in it."""
    sub_project(kept / "app")
    git(kept, "add", "-A")
    git(kept, "commit", "-q", "-m", "a pointer, as Save made one before brief 384")
    copy = a_copy(kept)
    assert os.listdir(copy / "app") == [] and listed(kept)["own_history"] == []
    write(copy / "app" / "new" / "page.html", "the work\n")

    assert listed(kept)["own_history"] == ["app"]
    done = merge(kept)

    assert done["removed"] is False and done["kept_files"] == ["app/"]
    assert (copy / "app" / "new" / "page.html").read_text(encoding="utf-8") == "the work\n"


def test_a_real_submodule_fetched_in_a_copy_is_not_lost_with_it(kept, tmp_path):
    origin = sub_project(tmp_path / "origin")
    git(kept, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(origin), "lib")
    git(kept, "commit", "-q", "-m", "a real submodule")
    copy = a_copy(kept)
    git(copy, "-c", "protocol.file.allow=always", "submodule", "update", "-q", "--init")
    assert (copy / "lib" / ".git").is_file()
    write(copy / "lib" / "work.txt", "changed in the submodule\n")

    done = merge(kept)

    assert done["removed"] is False and done["kept_files"] == ["lib/"]
    assert (copy / "lib" / "work.txt").read_text(encoding="utf-8") == "changed in the submodule\n"


def a_folder(place: Path, tmp_path: Path) -> None:
    git(place, "init", "-q")


def a_file(place: Path, tmp_path: Path) -> None:
    write(place / ".git", f"gitdir: {tmp_path / 'nowhere'}\n")


def a_link(place: Path, tmp_path: Path) -> None:
    try:
        os.symlink(sub_project(tmp_path / "elsewhere") / ".git", place / ".git", target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let a person make a link")


def an_empty_folder(place: Path, tmp_path: Path) -> None:
    (place / ".git").mkdir()


@pytest.mark.parametrize("marker", [a_folder, a_file, a_link, an_empty_folder], ids=lambda one: one.__name__)
def test_a_history_begun_in_a_folder_that_is_already_saved_keeps_the_copy(kept, tmp_path, marker):
    copy = a_copy(kept)
    marker(copy / "site", tmp_path)

    assert listed(kept)["own_history"] == ["site"]
    done = merge(kept)

    assert done["removed"] is False and "site has a history of its own, and not all that is in it is in the folder" in done["note"]
    assert (kept / "site" / "index.html").exists()  # its files are: only its history is not (brief 393, S5)
    assert os.path.lexists(copy / "site" / ".git")


def test_a_broken_history_with_nothing_beside_it_is_found_before_a_removal(kept):
    """git lists no such folder at all: only the walk before a removal meets it."""
    copy = a_copy(kept)
    sub_project(copy / "lost")
    (copy / "lost" / "work.txt").unlink()
    (copy / "lost" / ".git" / "HEAD").unlink()
    assert git(copy, "status", "--porcelain", "--ignored") == ""

    assert merge(kept)["removed"] is False
    assert (copy / "lost" / ".git" / "objects").is_dir()


def test_a_sub_project_in_a_left_out_folder_keeps_the_copy_as_a_left_out_file_does(kept):
    write(kept / ".gitignore", "out/\n")
    history.save(str(kept), "What is left out")
    copy = a_copy(kept)
    sub_project(copy / "out" / "app")

    done = merge(kept)

    assert done["removed"] is False and done["kept_files"] == ["out/app/"]
    assert (copy / "out" / "app" / "work.txt").exists()


@pytest.mark.parametrize("mark", ["--assume-unchanged", "--skip-worktree"])
def test_a_change_git_was_told_not_to_look_at_is_never_lost_with_its_copy(kept, mark):
    copy = a_copy(kept)
    write(copy / "prices.md", "Sponge 11\n")
    git(copy, "update-index", mark, "prices.md")
    assert git(copy, "status", "--porcelain") == ""

    assert listed(kept)["unsaved"] is True
    merge(kept)

    there = [one for one in (kept / "prices.md", copy / "prices.md") if one.exists()]
    assert "Sponge 11\n" in [one.read_text(encoding="utf-8") for one in there]


@pytest.mark.parametrize("mark", ["--assume-unchanged", "--skip-worktree"])
def test_a_marked_change_in_a_copy_comes_into_the_folder_as_any_other(kept, mark):
    copy = a_copy(kept)
    write(copy / "prices.md", "Sponge 11\n")
    write(copy / "site" / "index.html", "<h1>June</h1>\n")
    git(copy, "update-index", "--assume-unchanged", "site/index.html")
    git(copy, "update-index", mark, "prices.md")

    with pytest.raises(ValueError, match="This copy has unsaved changes"):
        copies.merge_copy(str(kept), "pricing")
    assert merge(kept) == {"merged": True, "removed": True, "clash": []}
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (kept / "site" / "index.html").read_text(encoding="utf-8") == "<h1>June</h1>\n"


def test_a_file_a_copy_chose_not_to_have_is_no_removal(kept):
    """`--skip-worktree` with the file gone: a part of the folder that is not there on purpose, not a file removed."""
    copy = a_copy(kept)
    git(copy, "update-index", "--skip-worktree", "prices.md")
    (copy / "prices.md").unlink()
    assert merge(kept)["removed"] is True and (kept / "prices.md").exists()


def test_a_marked_file_in_the_folder_itself_is_named_and_its_mark_stays(kept):
    write(kept / "prices.md", "my own, kept to myself\n")
    git(kept, "update-index", "--assume-unchanged", "prices.md")
    write(kept / "new.md", "new\n")
    assert history.changes(str(kept))["not_looked_at"] == ["prices.md"]
    assert history.save(str(kept), "New")["not_looked_at"] == ["prices.md"]
    assert git(kept, "ls-files", "-v", "prices.md") == "h prices.md\n"


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="a folder nobody may read is made with Linux's rights, and not for its first user")
def test_a_folder_nobody_may_read_keeps_the_copy(kept):
    copy = a_copy(kept)
    shut = write(copy / "shut" / "work.txt", "the work\n").parent
    shut.chmod(0)
    try:
        done = merge(kept)
        assert done["removed"] is False and "these folders could not be looked into: shut" in done["note"]
    finally:
        shut.chmod(0o700)
    assert (shut / "work.txt").read_text(encoding="utf-8") == "the work\n"


def broken_walk(monkeypatch):
    def refused(*_args, **_more):
        raise OSError("a name the disk refuses")
    monkeypatch.setattr(history.os, "scandir", refused)


def too_slow(monkeypatch):
    monkeypatch.setattr(history, "_WALK_MOST", -1)


def no_answer(monkeypatch):
    """git gives no list of what its history leaves out."""
    real = history._run

    def run(folder, *args, **more):
        if "--ignored" in args and ".worktrees" in folder:
            raise ValueError(history._TOO_SLOW)
        return real(folder, *args, **more)
    monkeypatch.setattr(history, "_run", run)


@pytest.mark.parametrize("fails", [broken_walk, too_slow, no_answer], ids=lambda one: one.__name__)
def test_a_look_that_fails_for_any_reason_counts_as_holding_something(kept, monkeypatch, fails):
    """The private names are replaced because no folder on a test's disk makes these three happen."""
    copy = a_copy(kept)
    write(copy / "prices.md", "Sponge 11\n")
    with monkeypatch.context() as patched:
        fails(patched)
        done = merge(kept)
    assert done["merged"] is True and done["removed"] is False and copy.is_dir()
    assert "Joyfillia could not tell all that it holds" in done["note"]
    assert merge(kept)["removed"] is True  # and once it can be told, the copy goes


def test_what_is_written_in_the_copy_while_it_is_merged_keeps_it(kept, monkeypatch):
    """A worker that writes after its work was saved and before the copy goes."""
    copy = a_copy(kept)
    write(copy / "prices.md", "Sponge 11\n")
    real = copies._writes._write

    def written(*given):
        real(*given)
        write(copy / "late.md", "written late\n")
    monkeypatch.setattr(copies._writes, "_write", written)

    done = merge(kept)

    assert done["removed"] is False and "changes that are not saved yet" in done["note"]
    assert (copy / "late.md").exists()


def test_a_copy_with_nothing_at_stake_still_goes_when_it_is_merged(kept):
    copy = a_copy(kept)
    write(copy / "a" / "b" / "c.md", "new\n")
    assert merge(kept) == {"merged": True, "removed": True, "clash": []}
    assert not copy.exists() and (kept / "a" / "b" / "c.md").exists()


def test_throwing_away_always_works_after_the_yes_whatever_the_copy_holds(kept):
    """The way out: no Agent can make a copy stay for ever. The list says first what would go."""
    copy = a_copy(kept)
    sub_project(copy / "app")
    git(copy / "site", "init", "-q")
    one = listed(kept)
    assert one["own_history"] == ["app", "site"] and (one["unmerged"], one["unsaved"], one["left_out"]) == (0, False, False)

    assert copies.throw_away(str(kept), "pricing", True) == {"thrown_away": "pricing"}
    assert not copy.exists() and copies.copies(str(kept))["copies"] == []


def test_a_copy_that_cannot_be_looked_into_is_listed_as_not_known_and_hides_no_other(kept, monkeypatch):
    a_copy(kept, "first")
    a_copy(kept, "second")
    real = history.look

    def look(folder, **more):
        if folder.endswith("first"):
            raise ValueError(history._TOO_SLOW)
        return real(folder, **more)
    monkeypatch.setattr(history, "look", look)

    told = {one["name"]: (one["unsaved"], one["left_out"], one["own_history"]) for one in copies.copies(str(kept))["copies"]}
    assert told == {"first": (None, None, None), "second": (False, False, [])}


# ── something else where a save holds only a pointer (brief 393, K1) ──────────────────────────────────────────────


def with_a_pointer(folder: Path) -> None:
    sub_project(folder / "app")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "a pointer, as Save made one before brief 384")


def a_plain_file(place: Path, tmp_path: Path) -> None:
    write(place, "the work\n")


def a_link_to(target: str):
    def make(place: Path, tmp_path: Path) -> None:
        for name in ("empty", "full"):
            (tmp_path / name).mkdir()
        write(tmp_path / "full" / "x", "x\n")
        try:
            os.symlink(tmp_path / target, place)
        except OSError:
            pytest.skip("this computer does not let a person make a link")
    make.__name__ = f"a link to {target}"
    return make


INSTEAD = [a_plain_file, a_link_to("empty"), a_link_to("full"), a_link_to("nowhere")]


@pytest.mark.parametrize("made", INSTEAD, ids=lambda one: one.__name__)
def test_what_stands_in_the_place_of_a_pointer_keeps_the_copy_and_is_named(kept, tmp_path, made):
    with_a_pointer(kept)
    copy = a_copy(kept)
    (copy / "app").rmdir()
    made(copy / "app", tmp_path)
    write(copy / "prices.md", "Sponge 11\n")
    assert listed(kept)["left_out"] is True

    done = merge(kept)

    assert (done["merged"], done["removed"], done["kept_files"]) == (True, False, ["app"])
    assert done["why"] == ("app stands where the saves have a folder with a history of its own, so no save holds it")
    assert os.path.lexists(copy / "app") and not os.path.isdir(copy / "app") or os.path.islink(copy / "app")
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"


def test_an_empty_folder_or_nothing_in_the_place_of_a_pointer_lets_the_copy_go(kept):
    with_a_pointer(kept)
    a_copy(kept)
    assert merge(kept)["removed"] is True
    (a_copy(kept) / "app").rmdir()
    assert merge(kept)["removed"] is True


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="a folder nobody may read is made with Linux's rights, and not for its first user")
def test_a_pointers_folder_nobody_may_read_counts_as_holding_something(kept):
    with_a_pointer(kept)
    place = a_copy(kept) / "app"
    place.chmod(0)
    try:
        assert merge(kept)["removed"] is False
    finally:
        place.chmod(0o700)


def test_a_save_says_what_stands_in_the_place_of_a_pointer(kept):
    with_a_pointer(kept)
    part("system").remove_tree(kept / "app")  # git's files are read-only on Windows
    write(kept / "app", "the work\n")
    assert history.changes(str(kept)) == {"history": True, "changes": [], "in_its_place": ["app"]}
    with pytest.raises(ValueError, match="app is not in your saves: they have a folder with a history of its own there"):
        history.save(str(kept), "The work")
    write(kept / "prices.md", "Sponge 11\n")
    assert history.save(str(kept), "June")["in_its_place"] == ["app"]
    assert (kept / "app").read_text(encoding="utf-8") == "the work\n"


# ── the light look, for a reading that repeats (S3), and the walk, before a removal alone ────────────────────────


def test_why_a_merged_copy_is_still_there_is_read_without_a_walk(kept, monkeypatch):
    copy = a_copy(kept)
    sub_project(copy / "app")
    write(copy / "prices.md", "Sponge 11\n")
    merge(kept)

    def walked(*_args):
        raise AssertionError("the folder was walked")
    monkeypatch.setattr(history, "_walked", walked)
    monkeypatch.setattr(history.os, "walk", walked)

    still = copies.still_holds(str(kept), "pricing")
    assert still.names() == ["app/"] and still.why().startswith("app has a history of its own")
    assert copies.kept_files(str(kept), "pricing") == ["app/"]
    assert copies.still_holds(str(kept), "nobody") is None


def test_a_light_look_that_fails_says_that_it_cannot_tell(kept, monkeypatch):
    a_copy(kept)
    monkeypatch.setattr(history, "look", no_answer_at_all)
    assert copies.still_holds(str(kept), "pricing").untold is True


def no_answer_at_all(*_args, **_more):
    raise ValueError(history._TOO_SLOW)


@pytest.mark.skipif(os.name == "nt", reason="Windows takes each of these names for `.git` itself")
@pytest.mark.parametrize("name", [".GIT", ".git.", ".git ", "GIT~1"])
def test_a_history_by_another_spelling_is_found_before_a_removal(kept, name):
    """On Windows each of them is `.git` (rule 15), and a folder made here may be brought there."""
    copy = a_copy(kept)
    (copy / "lost" / name / "objects").mkdir(parents=True)
    assert merge(kept)["removed"] is False
    assert (copy / "lost" / name / "objects").is_dir()


def test_a_copy_that_cannot_be_found_again_in_the_list_counts_as_holding_something(kept, monkeypatch):
    a_copy(kept)
    one = copies._copy(str(kept), "pricing")
    monkeypatch.setattr(copies, "_listed", lambda folder: [])
    assert copies._at_stake(str(kept), one) == holds.Held(untold=True)
    monkeypatch.setattr(copies, "_listed", no_answer_at_all)
    assert copies._at_stake(str(kept), one).untold is True


def test_a_folder_git_may_not_open_is_read_from_its_warning_and_is_left_out(kept, monkeypatch):
    warned = "warning: could not open directory 'shut/in here/': Permission denied\nwarning: something else\n"
    assert holds.read_status("", warned).unread == ["shut/in here"]
    a_copy(kept)
    real = history.look
    monkeypatch.setattr(history, "look", lambda *args, **more: (real(*args, **more)[0], holds.Held(unread=("shut",))))
    assert listed(kept)["left_out"] is True


def test_git_is_spoken_to_in_english_whatever_the_computer_speaks(kept, monkeypatch):
    for name, value in (("LANG", "de_DE.UTF-8"), ("LC_ALL", "de_DE.UTF-8"), ("LC_MESSAGES", "de_DE.UTF-8"), ("LANGUAGE", "de:fr")):
        monkeypatch.setenv(name, value)
    handed: list[dict] = []
    real = history._start_and_wait

    def start(command, environment, limit, **more):
        handed.append(environment)
        return real(command, environment, limit, **more)
    monkeypatch.setattr(history, "_start_and_wait", start)
    history.changes(str(kept))
    assert handed and all(one["LC_ALL"] == "C" for one in handed)  # above every other setting of a language


# ── names drawn for a person (S4) ────────────────────────────────────────────────────────────────────────────────

HIDDEN, DRAWN = "a\u202egnp.b\u200b", "a[U+202E]gnp.b[U+200B]"


def test_every_name_in_an_answer_is_drawn(kept):
    sub_project(kept / HIDDEN)
    write(kept / f"m{HIDDEN}", "one\n")
    history.save(str(kept), "One")
    write(kept / f"m{HIDDEN}", "two\n")
    git(kept, "update-index", "--assume-unchanged", f"m{HIDDEN}")
    write(kept / f"new{HIDDEN}", "new\n")
    answer = history.changes(str(kept))
    assert (answer["own_history"], answer["not_looked_at"]) == ([DRAWN], [f"m{DRAWN}"])
    assert [one["path"] for one in answer["changes"]] == [f"new{HIDDEN}"]  # the file's own name, for who reads the file
    assert [one["path"] for one in history.as_shown(answer)["changes"]] == [f"new{DRAWN}"]
    assert history.save(str(kept), "Two")["own_history"] == [DRAWN]


def test_what_a_copy_is_kept_for_is_drawn_in_every_answer(kept):
    copy = a_copy(kept)
    sub_project(copy / HIDDEN)
    assert listed(kept)["own_history"] == [DRAWN]
    done = merge(kept)
    assert done["kept_files"] == [f"{DRAWN}/"] and DRAWN in done["note"] and HIDDEN not in done["note"]
    assert copies.kept_files(str(kept), "pricing") == [f"{DRAWN}/"]


# ── Save leaves a sub-project out, by name ───────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("saved", [True, False], ids=["with a save in it", "with none"])
def test_a_save_leaves_a_sub_project_out_by_name_and_keeps_the_rest(kept, saved):
    sub_project(kept / "app", saved=saved)
    write(kept / "prices.md", "Sponge 11\n")

    made = history.save(str(kept), "June prices")

    assert made["line"] == "June prices" and made["own_history"] == ["app"]
    assert git(kept, "ls-files").split() == ["prices.md", "site/index.html"]
    assert git(kept, "show", "HEAD:prices.md") == "Sponge 11\n"
    assert history.changes(str(kept)) == {"history": True, "changes": [], "own_history": ["app"]}
    assert (kept / "app" / "work.txt").exists()


def test_a_save_with_only_a_sub_project_changed_says_it_is_not_in_the_saves(kept):
    sub_project(kept / "app")
    with pytest.raises(ValueError, match="Nothing has changed since the last save. app has a history of its own"):
        history.save(str(kept), "Nothing")


def test_a_first_history_leaves_a_sub_project_out_and_saves_the_rest(tmp_path):
    folder = tmp_path / "Bakery"
    write(folder / "a.md", "a\n")
    sub_project(folder / "deep" / "app", saved=False)
    assert history.ensure_history(str(folder)) is True
    assert git(folder, "ls-files").split() == ["a.md"]


def test_a_pointer_saved_earlier_stays_as_it_is_and_is_named(kept):
    sub_project(kept / "app")
    git(kept, "add", "-A")
    git(kept, "commit", "-q", "-m", "a pointer")
    pointer = git(kept, "ls-files", "-s", "app")
    write(kept / "app" / "work.txt", "more\n")
    write(kept / "prices.md", "Sponge 11\n")

    assert history.save(str(kept), "June prices")["own_history"] == ["app"]
    assert git(kept, "ls-files", "-s", "app") == pointer


def test_a_copy_and_a_merge_go_on_beside_a_sub_project_in_the_folder(kept):
    """It is no change, so it does not stop a copy or a merge; and nothing in it is touched."""
    sub_project(kept / "app")
    copy = a_copy(kept)
    write(copy / "prices.md", "Sponge 11\n")
    assert merge(kept)["removed"] is True
    assert (kept / "app" / "work.txt").read_text(encoding="utf-8") == "the work\n" and (kept / "app" / ".git").is_dir()


# ── the answer itself ────────────────────────────────────────────────────────────────────────────────────────────


def test_what_is_held_is_said_in_one_sentence_with_every_part():
    held = holds.Held(own=("app", "lib"), ignored=(".env",), unread=("shut",))
    assert held and held.names() == ["app/", "lib/", ".env", "shut/"]
    assert held.why() == ("app and lib have a history of their own, and not all that is in them is in the folder; "
                          "it holds files its history leaves out, which would be lost: .env; "
                          "these folders could not be looked into: shut")
    assert not holds.Held()


def test_many_names_are_cut_and_counted_and_hidden_signs_are_drawn():
    held = holds.Held(ignored=tuple(f"out/{number:03}" for number in range(50)))
    assert held.why().endswith("out/019 and 30 more")
    assert "[U+202E]" in holds.Held(own=("a\u202eb",)).why()


def test_the_walk_follows_no_link_out_of_the_copy(kept, tmp_path):
    outside = sub_project(tmp_path / "outside")
    copy = a_copy(kept)
    write(kept / ".git" / "info" / "exclude", "/.worktrees/\n")
    try:
        os.symlink(outside, copy / "site" / "way", target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let a person make a link")
    assert history.at_stake(str(copy)).own == ()
    shutil.rmtree(copy)
    assert (outside / "work.txt").exists()
