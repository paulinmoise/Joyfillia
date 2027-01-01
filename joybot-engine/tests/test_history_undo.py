"""Undo all (`history.undo_all`): it takes away only what its hidden save holds, whatever changed in the rules of what
the history leaves out, and "Bring them back" gives every byte back (brief 384).

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a temporary file, so
the real ones are never read or changed.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import threading
from pathlib import Path

import pytest
from conftest import part

history = part("history")
holds = part("history_holds")
copies = part("history_copies")


def git(folder, *args, check: bool = True) -> str:
    return subprocess.run(["git", "-c", "user.name=Frank", "-c", "user.email=frank@example.com", "-C", str(folder), *args],
                          capture_output=True, text=True, timeout=30, check=check).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def write(folder: Path, files: dict[str, str | bytes]) -> None:
    for name, held in files.items():
        place = folder / name
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_bytes(held if isinstance(held, bytes) else held.encode("utf-8"))


def saved(tmp_path: Path, files: dict[str, str | bytes]) -> Path:
    """A folder whose last save holds these files beside three of its own."""
    folder = tmp_path / "Kigali Cakes"
    write(folder, {"prices.md": "Sponge 10\n", "site/index.html": "<h1>Cakes</h1>\n", "out": "a file\n", **files})
    history.ensure_history(str(folder))
    return folder


def everything(folder: Path) -> dict[str, bytes]:
    """Every file under the folder outside the folder's own history, those of a sub-project included."""
    found = {}
    for here, folders, files in os.walk(folder):
        if Path(here) == folder:
            folders.remove(".git")
        for name in files:
            found[(Path(here) / name).relative_to(folder).as_posix()] = (Path(here) / name).read_bytes()
    return found


def undone(folder: Path) -> list[str]:
    return git(folder, "for-each-ref", "--format=%(objectname)", "refs/joyfillia/undone/").split()


def taken(folder: Path, kept: str) -> set[str]:
    """What an Undo all says it took away: the difference between its hidden save and that save's first parent."""
    return set(git(folder, "diff", "--name-only", "--no-renames", f"{kept}^1", kept).splitlines())


PAGE = b"%PDF \x00\x01\r\nmade by an Agent\n"


# ── a rule added, taken away or changed (B2) ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("at_save, now, left", [
    ({".gitignore": "*.log\n"}, {".gitignore": "*.log\nexports/\n", "exports/r.pdf": PAGE, "a.log": "log\n"}, {"a.log"}),
    ({}, {".gitignore": "exports/\n", "exports/r.pdf": PAGE}, set()),
    ({".gitignore": "exports/\n"}, {".gitignore": "", "exports/r.pdf": PAGE, "new.md": "new\n"}, {"exports/r.pdf"}),
    ({".gitignore": "*.log\n"}, {".gitignore": "exports/\n", "exports/r.pdf": PAGE, "a.log": "log\n"}, {"a.log"}),
    ({}, {"site/.gitignore": "made/\n", "site/made/r.pdf": PAGE}, set()),
    ({"site/.gitignore": "*.log\n"}, {"site/.gitignore": "*.log\n/made/\n", "site/made/r.pdf": PAGE, "site/a.log": "l"}, {"site/a.log"}),
], ids=["added", "a new file of rules", "taken away", "changed", "in a sub-folder", "added in a sub-folder"])
def test_undo_all_goes_back_to_the_last_save_and_every_byte_comes_back_whatever_changed_in_the_rules(tmp_path, at_save, now, left):
    folder = saved(tmp_path, at_save)
    last, at_last_save = git(folder, "rev-parse", "HEAD").strip(), everything(folder)
    write(folder, {**now, "prices.md": "Sponge 11\n"})
    before = everything(folder)

    kept = history.undo_all(str(folder))["kept"]

    # Back at the last save, but for what that save's own rules leave out: neither kept nor removed.
    assert everything(folder) == {**at_last_save, **{name: before[name] for name in left}}
    assert history.changes(str(folder))["changes"] == []
    # What 385 stands on: one hidden save, its first parent the save gone back to, the difference what was taken away.
    assert undone(folder) == [kept] and git(folder, "rev-parse", f"{kept}^1").strip() == last
    assert taken(folder, kept) == {name for name in before if before.get(name) != at_last_save.get(name)} - left

    history.bring_back(str(folder), kept)
    assert everything(folder) == before


def test_a_file_a_new_rule_hides_through_the_rules_of_git_alone_is_not_touched(tmp_path):
    """`.git/info/exclude` is no part of a save: it stands before and after, so what it hides is left out of both."""
    folder = saved(tmp_path, {})
    write(folder, {".git/info/exclude": "private/\n", "private/keys.txt": "mine\n", "prices.md": "Sponge 11\n"})
    kept = history.undo_all(str(folder))["kept"]
    assert (folder / "private" / "keys.txt").read_text(encoding="utf-8") == "mine\n"
    assert taken(folder, kept) == {"prices.md"}


def test_a_saved_file_taken_out_of_the_list_and_hidden_by_a_new_rule_comes_back(tmp_path):
    folder = saved(tmp_path, {"data.csv": "old\n"})
    git(folder, "rm", "-q", "--cached", "data.csv")
    write(folder, {".gitignore": "data.csv\n", "data.csv": "new, and seen by no list\n"})
    before = everything(folder)
    kept = history.undo_all(str(folder))["kept"]
    assert (folder / "data.csv").read_text(encoding="utf-8") == "old\n" and not (folder / ".gitignore").exists()
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


@pytest.mark.parametrize("mark", ["--assume-unchanged", "--skip-worktree"])
def test_a_change_git_was_told_not_to_look_at_is_in_the_hidden_save(tmp_path, mark):
    folder = saved(tmp_path, {})
    write(folder, {"prices.md": "Sponge 11\n", "new.md": "new\n"})
    git(folder, "update-index", mark, "prices.md")
    kept = history.undo_all(str(folder))["kept"]
    assert git(folder, "show", f"{kept}:prices.md") == "Sponge 11\n"


def test_undo_all_twice_keeps_each_in_its_own_hidden_save(tmp_path):
    folder = saved(tmp_path, {})
    write(folder, {"one.md": "one\n"})
    first = history.undo_all(str(folder))["kept"]
    write(folder, {"two.md": "two\n", ".gitignore": "three/\n", "three/x": "x\n"})
    second = history.undo_all(str(folder))["kept"]
    assert undone(folder) == [first, second] and history.undo_all(str(folder)) == {"kept": None}
    assert (taken(folder, first), taken(folder, second)) == ({"one.md"}, {"two.md", ".gitignore", "three/x"})


def test_a_file_turned_into_a_folder_and_a_folder_into_a_file_come_back(tmp_path):
    folder = saved(tmp_path, {})
    (folder / "out").unlink()
    shutil.rmtree(folder / "site")
    write(folder, {".gitignore": "out/\n", "out/x.bin": PAGE, "site": "now a file\n"})
    before = everything(folder)
    kept = history.undo_all(str(folder))["kept"]
    assert (folder / "out").read_text(encoding="utf-8") == "a file\n" and (folder / "site" / "index.html").exists()
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


# ── what stands in the way is named, and nothing is touched ──────────────────────────────────────────────────────


def sub_project(place: Path) -> None:
    place.mkdir(parents=True, exist_ok=True)
    git(place, "init", "-q")
    write(place, {"work.txt": "the work\n"})


def refused(folder: Path) -> str:
    """Undo all refuses, and every file, the hidden saves and the last save are as they were."""
    before = (everything(folder), undone(folder), git(folder, "rev-parse", "HEAD"))
    with pytest.raises(ValueError) as said:
        history.undo_all(str(folder))
    assert (everything(folder), undone(folder), git(folder, "rev-parse", "HEAD")) == before
    return str(said.value)


def test_a_sub_project_beside_the_changes_is_left_alone(tmp_path):
    folder = saved(tmp_path, {})
    sub_project(folder / "app")
    write(folder, {"prices.md": "Sponge 11\n"})
    kept = history.undo_all(str(folder))["kept"]
    assert taken(folder, kept) == {"prices.md"}
    assert (folder / "app" / "work.txt").exists() and (folder / "app" / ".git" / "HEAD").exists()


def test_a_sub_project_where_the_last_save_has_a_file_stops_undo_all(tmp_path):
    folder = saved(tmp_path, {})
    (folder / "out").unlink()
    sub_project(folder / "out")
    assert refused(folder) == ("out stands where your last save has something else of that name, and no save keeps what is in "
                               "it. Move it out of the folder, then press Undo all again. Nothing was undone.")


def test_a_sub_project_in_the_place_of_a_saved_folder_stops_undo_all(tmp_path):
    """Writing the saved files back would write into it, over what nobody can see is there."""
    folder = saved(tmp_path, {})
    shutil.rmtree(folder / "site")
    sub_project(folder / "site")
    write(folder / "site", {".gitignore": "*\n", "index.html/mine.txt": "the work\n"})
    assert refused(folder).startswith("site stands where your last save has something else of that name")


@pytest.mark.parametrize("rule, gone, stands", [
    ("/out/\n", "out", "out/x.bin"), ("/site\n", "site", "site"), ("deep/\n", "deep/one", "deep/one/x.bin"),
], ids=["a folder for a file", "a file for a folder", "deep in a left-out folder"])
def test_a_left_out_file_where_the_last_save_has_something_else_stops_undo_all(tmp_path, rule, gone, stands):
    folder = saved(tmp_path, {})
    write(folder, {".gitignore": rule, "deep/one": "saved all the same\n"})
    git(folder, "add", "-f", "-A")
    git(folder, "commit", "-q", "-m", "a rule that leaves out what is saved")
    shutil.rmtree(folder / gone) if (folder / gone).is_dir() else (folder / gone).unlink()
    write(folder, {stands: PAGE})
    assert stands in refused(folder)


def test_a_hidden_file_behind_a_link_out_of_the_folder_stops_undo_all(tmp_path):
    """Seen by the last save's rules and by no list of changes: on Windows git walks into a junction."""
    folder = saved(tmp_path, {})
    outside = tmp_path / "outside"
    write(outside, {"mine.txt": "not the folder's\n"})
    try:
        os.symlink(outside, folder / "way", target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let a person make a link")
    write(folder, {".gitignore": "way\n"})
    assert "a link that leads outside it: way" in refused(folder)
    assert (outside / "mine.txt").exists()


def test_what_takes_too_long_to_keep_is_named_with_what_to_do(tmp_path, monkeypatch):
    """git's time limit, made to pass at the moment the files are kept: 120 seconds of files are not made in a test."""
    folder = saved(tmp_path, {})
    write(folder, {".gitignore": "web/node_modules/\n", "prices.md": "Sponge 11\n",
                   **{f"web/node_modules/p{number}/i.js": "x" * 2000 for number in range(30)}})
    real = history._run

    def slow(where, *args, **more):
        if "update-index" in args and "--stdin" in args:
            raise ValueError(history._TOO_SLOW)
        return real(where, *args, **more)
    monkeypatch.setattr(history, "_run", slow)
    assert refused(folder) == (
        "Undo all keeps what it takes away, and web/node_modules holds too much to keep in time (30 files). Nothing was "
        "undone. Move web/node_modules out of the folder, or delete it if it can be made again, then press Undo all again.")


# ── a folder that leaves itself out (brief 393, S1) ──────────────────────────────────────────────────────────────


def a_link_out(place: Path, outside: Path) -> None:
    try:
        os.symlink(outside, place, target_is_directory=outside.is_dir())
    except OSError:
        pytest.skip("this computer does not let a person make a link")


def test_a_folder_that_leaves_itself_out_stays_with_all_that_is_in_it_and_its_link_out(tmp_path):
    """A language's environment: its own file of rules says `*`, so no save holds it nor the file, and no list shows it."""
    folder = saved(tmp_path, {})
    outside = tmp_path / "python"
    outside.mkdir()
    write(folder, {".venv/.gitignore": "# made by the program itself\n*\n", ".venv/lib/a.py": "a\n", ".venv/lib/.gitignore": "*.pyc\n",
                   "cache/.gitignore": "/*\n", "cache/x": "x\n", "prices.md": "Sponge 11\n", "new.md": "new\n"})
    a_link_out(folder / ".venv" / "bin", outside)
    before = everything(folder)
    assert {one["path"] for one in history.changes(str(folder))["changes"]} == {"prices.md", "new.md"}

    kept = history.undo_all(str(folder))["kept"]

    assert taken(folder, kept) == {"prices.md", "new.md"}
    assert everything(folder) == {**{name: held for name, held in before.items() if name != "new.md"}, "prices.md": b"Sponge 10\n"}
    assert os.path.islink(folder / ".venv" / "bin") and history.changes(str(folder))["changes"] == []


@pytest.mark.parametrize("rules, stays", [
    ("*\n", True), ("/*\n", True), (".gitignore\nmine/\n", True), (".git*\nmine/\n", True), ("**/.gitignore\nmine/\n", True),
    ("mine/\n", False), ("*\n!.gitignore\n", False), ("# *\nmine/\n", False), ("*/\n", False),
], ids=["all", "all at the top", "by its name", "by a pattern", "at any depth", "not itself", "itself let in again", "a remark", "folders alone"])
def test_a_new_file_of_rules_counts_only_when_it_leaves_itself_out(tmp_path, rules, stays):
    folder = saved(tmp_path, {})
    write(folder, {"made/.gitignore": rules, "made/mine/x.txt": "the work\n", "prices.md": "Sponge 11\n"})
    before = everything(folder)
    shown = {one["path"] for one in history.changes(str(folder))["changes"]}
    assert ("made/.gitignore" in shown) is not stays
    kept = history.undo_all(str(folder))["kept"]
    assert (folder / "made" / "mine" / "x.txt").exists() is stays and (folder / "made" / ".gitignore").exists() is stays
    assert taken(folder, kept) == ({"prices.md"} if stays else {"prices.md", "made/.gitignore", "made/mine/x.txt"})
    assert history.changes(str(folder))["changes"] == []
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


def test_a_file_of_rules_left_out_by_one_that_stays_counts_too_and_one_left_out_by_a_new_rule_goes(tmp_path):
    folder = saved(tmp_path, {})
    write(folder, {"a/.gitignore": ".gitignore\n", "a/b/.gitignore": "private/\n", "a/b/private/x": "x\n", "a/b/seen.md": "seen\n",
                   "c/.gitignore": "d/\n", "c/d/.gitignore": "private/\n", "c/d/private/x": "x\n"})
    kept = history.undo_all(str(folder))["kept"]
    assert taken(folder, kept) == {"a/b/seen.md", "c/.gitignore", "c/d/.gitignore", "c/d/private/x"}
    assert (folder / "a" / "b" / "private" / "x").exists() and history.changes(str(folder))["changes"] == []


def test_a_folder_that_leaves_itself_out_where_the_last_save_has_a_file_stops_undo_all(tmp_path):
    folder = saved(tmp_path, {})
    (folder / "out").unlink()
    write(folder, {"out/.gitignore": "*\n", "out/mine.txt": "the work\n"})
    assert refused(folder).startswith("out/")


# ── what stands where the last save has only a pointer, and names drawn (K1, S4) ─────────────────────────────────


def test_undo_all_leaves_a_file_that_stands_where_the_last_save_has_a_pointer(tmp_path):
    folder = saved(tmp_path, {})
    sub_project(folder / "app")
    git(folder / "app", "add", "-A")
    git(folder / "app", "commit", "-q", "-m", "its own")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "a pointer, as Save made one before brief 384")
    shutil.rmtree(folder / "app", onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))
    write(folder, {"app": "the work\n", "prices.md": "Sponge 11\n"})
    kept = history.undo_all(str(folder))["kept"]
    assert (folder / "app").read_bytes() == b"the work\n" and taken(folder, kept) == {"prices.md"}


HIDDEN, DRAWN = "a\u202egnp.b\u200b", "a[U+202E]gnp.b[U+200B]"


@pytest.mark.skipif(os.name == "nt", reason="a folder in the place of a file is made here with names Windows may refuse")
def test_every_refusal_of_undo_all_draws_the_name_it_says(tmp_path, monkeypatch):
    folder = saved(tmp_path, {HIDDEN: "saved\n"})
    (folder / HIDDEN).unlink()
    sub_project(folder / HIDDEN)
    assert refused(folder).startswith(f"{DRAWN} stands where")
    shutil.rmtree(folder / HIDDEN)
    write(folder, {HIDDEN: "saved\n"})

    outside = tmp_path / "outside"
    outside.mkdir()
    write(outside, {"x": "x\n"})
    a_link_out(folder / f"way{HIDDEN}", outside)
    assert f"leads outside it: way{DRAWN}." in refused(folder)
    write(folder, {".gitignore": "way*\n"})
    assert f"leads outside it: way{DRAWN}." in refused(folder)
    (folder / f"way{HIDDEN}").unlink()
    (folder / ".gitignore").unlink()

    write(folder, {f"big{HIDDEN}/x": "x\n"})
    monkeypatch.setattr(history, "_run", _too_slow_to_keep(history._run))
    assert f"big{DRAWN}/x holds too much" in refused(folder)


def _too_slow_to_keep(real):
    def run(where, *args, **more):
        if "update-index" in args and "--add" in args:
            raise ValueError(history._TOO_SLOW)
        return real(where, *args, **more)
    return run


# ── a write while it runs, a stop in the middle, two at once ─────────────────────────────────────────────────────


def before_git(monkeypatch, word: str, act, *, also: str = "") -> None:
    """Do `act` just before the git command `word` runs. `_run` is the one door of every git (brief 279)."""
    real = history._run
    done = []

    def run(where, *args, **more):
        if word in args and also in (*args, "") and not done:
            done.append(True)
            act()
        return real(where, *args, **more)
    monkeypatch.setattr(history, "_run", run)


def test_a_file_changed_after_it_was_kept_stops_undo_all_before_anything_is_undone(tmp_path, monkeypatch):
    folder = saved(tmp_path, {})
    write(folder, {"prices.md": "Sponge 11\n", "new.md": "new\n"})
    before_git(monkeypatch, "read-tree", lambda: write(folder, {"new.md": "written late\n"}), also="-n")
    with pytest.raises(ValueError, match="A file in this folder changed while Undo all was looking, so nothing was undone"):
        history.undo_all(str(folder))
    assert undone(folder) == [] and (folder / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (folder / "new.md").read_text(encoding="utf-8") == "written late\n"


def test_a_file_made_after_the_look_is_never_removed(tmp_path, monkeypatch):
    folder = saved(tmp_path, {})
    write(folder, {"made/new.md": "new\n"})
    before_git(monkeypatch, "update-ref", lambda: write(folder, {"made/late.md": "late\n"}))
    kept = history.undo_all(str(folder))["kept"]
    assert not (folder / "made" / "new.md").exists() and (folder / "made" / "late.md").exists()
    assert taken(folder, kept) == {"made/new.md"}


class Stopped(BaseException):
    """The program ends here: nothing of its own runs after it."""


@pytest.mark.parametrize("word, also, holds_one", [("update-ref", "", 0), ("read-tree", "-u", 1)],
                         ids=["before the hidden save has its name", "before the first file is touched"])
def test_a_stop_between_two_steps_loses_nothing_and_the_next_press_finishes(tmp_path, monkeypatch, word, also, holds_one):
    folder = saved(tmp_path, {})
    write(folder, {"prices.md": "Sponge 11\n", ".gitignore": "exports/\n", "exports/r.pdf": PAGE})
    before = everything(folder)

    def stop(where, *args, **more):
        if word in args and also in (*args, "") and "-n" not in args:
            raise Stopped
        return real(where, *args, **more)
    real = history._run
    with monkeypatch.context() as patched:
        patched.setattr(history, "_run", stop)
        with pytest.raises(Stopped):
            history.undo_all(str(folder))
    assert everything(folder) == before and len(undone(folder)) == holds_one

    kept = history.undo_all(str(folder))["kept"]
    assert not (folder / "exports").exists()
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


@pytest.mark.skipif(os.name == "nt", reason="a program is stopped in the middle with Linux's own signal")
def test_git_ended_in_the_middle_of_its_write_loses_nothing(tmp_path, monkeypatch):
    """git is ended hard once its first file is gone; all it was to take away is in the hidden save already."""
    folder = saved(tmp_path, {})
    write(folder, {f"made/{number // 50}/{number}.txt": f"{number}\n" * 20 for number in range(4000)})
    before = everything(folder)
    real = history._start_and_wait

    def ended(command, environment, limit, **more):
        if "read-tree" in command and "-u" in command and "-n" not in command:
            going = subprocess.Popen(command, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
            while going.poll() is None and sum(len(files) for _, _, files in os.walk(folder / "made")) == 4000:
                pass
            if going.poll() is None:
                os.killpg(going.pid, signal.SIGKILL)
            going.wait()
            return subprocess.CompletedProcess(command, going.returncode, b"", b"")
        return real(command, environment, limit, **more)
    with monkeypatch.context() as patched:
        patched.setattr(history, "_start_and_wait", ended)
        try:
            history.undo_all(str(folder))
        except ValueError as said:
            assert "Nothing is lost" in str(said)
    [kept] = undone(folder)
    assert {name: git(folder, "show", f"{kept}:{name}").encode() for name in list(before)[:20]} == dict(list(before.items())[:20])
    assert taken(folder, kept) == {name for name in before if name.startswith("made/")}
    assert not (folder / ".git" / "index.lock").exists()

    history.undo_all(str(folder))
    assert history.changes(str(folder))["changes"] == []


def test_two_presses_at_once_keep_everything_once(tmp_path):
    folder = saved(tmp_path, {})
    write(folder, {"prices.md": "Sponge 11\n", "new.md": "new\n"})
    before, answers, gate = everything(folder), [], threading.Barrier(2)

    def press():
        gate.wait()
        try:
            with copies.one_at_a_time(str(folder)):  # as the door holds the folder
                answers.append(history.undo_all(str(folder))["kept"])
        except ValueError:
            answers.append("busy")
    presses = [threading.Thread(target=press) for _ in range(2)]
    for one in presses:
        one.start()
    for one in presses:
        one.join()
    [kept] = undone(folder)
    assert kept in answers and set(answers) <= {kept, None, "busy"}
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


# ── a folder with a history of its own, and the two roads back (brief 385) ────────────────────────────────────────


def a_project(folder: Path, name: str = "app", *, commit: bool = True) -> dict[str, bytes]:
    """A folder with a history of its own in the folder; what is in it, its `.git` included."""
    write(folder, {f"{name}/work.txt": "the work\n"})
    git(folder / name, "init", "-q")
    if commit:
        git(folder / name, "add", "-A")
        git(folder / name, "commit", "-q", "-m", "inside")
    return all_in(folder, name)


def all_in(folder: Path, name: str = "app") -> dict[str, bytes]:
    return {path: held for path, held in everything(folder).items() if path.startswith(f"{name}/")}


def back_to(folder: Path, save: str) -> dict:
    look = history.look_back(str(folder), save)
    history.back_to(str(folder), save, look["seen"])
    return look


@pytest.mark.parametrize("commit", [True, False], ids=["with a save in it", "with none"])
def test_an_older_save_comes_back_beside_a_sub_project_which_stays_as_it_is(tmp_path, commit):
    folder = saved(tmp_path, {})
    first = git(folder, "rev-parse", "HEAD").strip()
    app = a_project(folder, commit=commit)
    write(folder, {"prices.md": "Sponge 11\n"})
    history.save(str(folder), "Dearer")

    back_to(folder, first)
    assert (folder / "prices.md").read_bytes() == b"Sponge 10\n" and all_in(folder) == app

    history.undo_all(str(folder))  # and after Undo all, the same road
    assert (folder / "prices.md").read_bytes() == b"Sponge 11\n" and all_in(folder) == app
    back_to(folder, first)
    assert (folder / "prices.md").read_bytes() == b"Sponge 10\n" and all_in(folder) == app


@pytest.mark.parametrize("commit", [True, False], ids=["with a save in it", "with none"])
def test_what_undo_all_took_comes_back_beside_a_sub_project_which_stays_as_it_is(tmp_path, commit):
    folder = saved(tmp_path, {})
    app = a_project(folder, commit=commit)
    write(folder, {"prices.md": "Sponge 11\n", "new.md": "new\n"})
    before = everything(folder)
    for _ in range(2):
        kept = history.undo_all(str(folder))["kept"]
        assert not (folder / "new.md").exists() and all_in(folder) == app
        history.bring_back(str(folder), kept, history.undone(str(folder))["seen"])
        assert everything(folder) == before


def test_an_older_save_with_files_where_a_sub_project_stands_now_is_not_written_into_it(tmp_path):
    folder = saved(tmp_path, {"app/old.txt": "old\n"})
    first = git(folder, "rev-parse", "HEAD").strip()
    shutil.rmtree(folder / "app")
    write(folder, {"prices.md": "Sponge 11\n"})
    history.save(str(folder), "No app")
    app = a_project(folder)

    look = back_to(folder, first)

    assert (look["files"], look["own"]) == (1, ["app"])  # named in the question as one that stays
    assert all_in(folder) == app and (folder / "prices.md").read_bytes() == b"Sponge 10\n"


def test_what_undo_all_took_from_where_a_sub_project_stands_now_is_refused_and_still_kept(tmp_path):
    folder = saved(tmp_path, {})
    write(folder, {"app/draft.txt": "draft\n"})
    kept = history.undo_all(str(folder))["kept"]
    app = a_project(folder)

    with pytest.raises(ValueError, match="Something in the folder is in the way, so nothing was changed: app"):
        history.bring_back(str(folder), kept, history.undone(str(folder))["seen"])

    assert all_in(folder) == app and undone(folder) == [kept]
    (folder / "app").rename(tmp_path / "app")
    history.bring_back(str(folder), kept)
    assert (folder / "app" / "draft.txt").read_bytes() == b"draft\n" and undone(folder) == []


@pytest.mark.parametrize("rule", [".git/info/exclude", ".gitignore", "global"])
def test_an_edit_in_a_left_out_file_an_older_save_brought_back_is_never_lost_by_undo_all(tmp_path, rule):
    """Review 389, F3: the older save's file is left out by now, so it came into the folder's list by going back; then
    it is edited, and Undo all is pressed. Its words are in the hidden save, or the file stays."""
    folder = saved(tmp_path, {"draft.txt": "as it was saved\n"})
    older = git(folder, "rev-parse", "HEAD").strip()
    (folder / "draft.txt").unlink()
    write(folder, {"prices.md": "Sponge 11\n"})
    if rule == ".gitignore":
        write(folder, {rule: "draft.txt\n"})
    history.save(str(folder), "No draft")
    if rule == "global":
        (tmp_path / "ignore").write_text("draft.txt\n", encoding="utf-8")
        (tmp_path / "global.gitconfig").write_text(f"[core]\n\texcludesFile = {(tmp_path / 'ignore').as_posix()}\n", encoding="utf-8")
    elif rule != ".gitignore":
        write(folder, {rule: "draft.txt\n"})

    back_to(folder, older)
    assert (folder / "draft.txt").read_bytes() == b"as it was saved\n"
    write(folder, {"draft.txt": "AND MY EDIT\n"})
    kept = history.undo_all(str(folder))["kept"]

    stays = (folder / "draft.txt").exists() and (folder / "draft.txt").read_bytes() == b"AND MY EDIT\n"
    in_it = "draft.txt" in git(folder, "ls-tree", "-r", "--name-only", kept).split()
    assert stays or (in_it and git(folder, "show", f"{kept}:draft.txt") == "AND MY EDIT\n")
    assert (folder / "prices.md").read_bytes() == b"Sponge 11\n"


@pytest.mark.parametrize("letter, mark", [("h", "--assume-unchanged"), ("S", "--skip-worktree")])
def test_a_file_git_was_told_not_to_look_at_is_kept_by_undo_all_and_its_mark_stays(tmp_path, letter, mark):
    folder = saved(tmp_path, {})
    write(folder, {"prices.md": "my own, kept to myself\n", "new.md": "new\n"})
    git(folder, "update-index", mark, "prices.md")
    kept = history.undo_all(str(folder))["kept"]
    assert taken(folder, kept) == {"prices.md", "new.md"}
    assert git(folder, "show", f"{kept}:prices.md") == "my own, kept to myself\n"
    assert git(folder, "ls-files", "-v", "prices.md") == f"{letter} prices.md\n"


# ── the two small decisions ──────────────────────────────────────────────────────────────────────────────────────


def test_what_stands_in_the_way_is_found_by_its_place():
    assert holds.in_the_way(["a/b", "c"], ["a/b/x", "d"]) == "a/b/x"  # below a file of the save
    assert holds.in_the_way(["a/b", "c"], ["a"]) == "a"  # a file where the save has a folder
    assert holds.in_the_way(["a/b", "c"], ["a/x", "cc", "c2/c", "d/"]) is None
    assert holds.in_the_way(["a/b", "c"], ["a/"]) == "a/"  # a history of its own where the save has files
    assert holds.in_the_way(["Out"], ["out/x"]) is None and holds.in_the_way(["Out"], ["out/x"], fold=str.casefold) == "out/x"
    for saved_name, standing in (("Out/a", "out"), ("Out/a", "OUT/"), ("Out", "out"), ("Out/A", "out/a/x")):
        assert holds.in_the_way([saved_name], [standing]) is None
        assert holds.in_the_way([saved_name], [standing], fold=str.casefold) == standing


@pytest.mark.skipif(os.name == "nt", reason="two names that differ by their capitals alone stand side by side only elsewhere")
def test_undo_all_hands_in_how_the_disk_takes_two_names_for_the_same(tmp_path, monkeypatch):
    folder = saved(tmp_path, {".gitignore": "OUT/\n"})
    write(folder, {"OUT/mine.txt": "the work\n", "prices.md": "Sponge 11\n"})
    with monkeypatch.context() as windows:
        windows.setattr(history.system, "is_windows", lambda: True)
        assert refused(folder).startswith("OUT/")
    assert taken(folder, history.undo_all(str(folder))["kept"]) == {"prices.md"}


@pytest.mark.parametrize("sizes, most", [
    ({"web/node_modules/a/1": 10, "web/node_modules/b/1": 10, "x": 1}, "web/node_modules"),
    ({"film.mp4": 9000, "a/b": 1}, "film.mp4"), ({"a/b/only": 5}, "a/b/only"), ({"a/1": 5, "b/1": 5}, "a/1"),
])
def test_what_made_it_too_much_is_named_by_the_folder_that_holds_most_of_it(sizes, most):
    assert holds.heaviest(sizes) == most
