"""A lock a stopped git left in a folder's history (`history_lock`): removed by the next change only when nobody holds it
(brief 384). A git that was ended hard in the middle of a Save left one, and every later Save was refused for ever.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a temporary file, so the
real ones are never read or changed. The clock is handed in: a lock is made old by looking at it later.
"""

from __future__ import annotations

import logging
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
lock = part("history_lock")

MOMENT = "Something else is changing this folder's history right now. Try again in a moment."
HELD = ("Another program has not finished changing this folder's history. Close it, or restart this computer, then try "
        "again.")


def git(folder, *args) -> str:
    return subprocess.run(["git", "-c", "user.name=Frank", "-c", "user.email=frank@example.com", "-C", str(folder), *args],
                          capture_output=True, text=True, timeout=30, check=True).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def kept(tmp_path) -> Path:
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>\n", encoding="utf-8")
    history.ensure_history(str(made))
    (made / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    return made


@pytest.fixture
def later(monkeypatch):
    """The clock this many seconds on."""
    def on(seconds: float) -> None:
        monkeypatch.setattr(lock, "_now", lambda: time.time() + seconds)
    return on


def left(folder: Path) -> Path:
    place = folder / ".git" / "index.lock"
    place.write_bytes(b"")
    return place


def beside(place: Path) -> list[str]:
    return [name for name in os.listdir(place.parent) if name.startswith("index.lock")]


# ── nobody holds it ───────────────────────────────────────────────────────────


def end_hard(running: subprocess.Popen) -> None:
    """With everything it started: on Windows `git` may be a starter that the real git outlives."""
    if os.name == "nt":
        part("system").end_tree(running)
    else:
        os.killpg(running.pid, signal.SIGKILL)
    running.wait()


def ended_in_the_middle(folder: Path, *command: str) -> Path:
    """A real git, ended hard while it has the lock: it waits for a file of its own that never ends."""
    place = folder / ".git" / "index.lock"
    slow = folder / "slow.sh"
    slow.write_text("#!/bin/sh\nsleep 60\n", encoding="utf-8")
    slow.chmod(0o755)
    running = subprocess.Popen(
        ["git", "-c", "user.name=F", "-c", "user.email=f@f.example", "-c", f"filter.slow.clean='{slow.as_posix()}'",
         "-C", str(folder), *command], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    until = time.monotonic() + 15
    while not place.exists():
        assert time.monotonic() < until and running.poll() is None, "git never took the lock"
        time.sleep(0.02)
    end_hard(running)
    slow.unlink()
    assert place.exists()
    return place


def test_a_save_goes_through_after_one_that_was_ended_in_the_middle(kept, later):
    (kept / ".gitattributes").write_text("*.big filter=slow\n", encoding="utf-8")
    (kept / "one.big").write_text("big\n", encoding="utf-8")
    place = ended_in_the_middle(kept, "add", "-A")

    with pytest.raises(ValueError) as refused:
        history.save(str(kept), "Dearer")
    assert str(refused.value) == MOMENT and place.exists()

    later(31)
    assert history.save(str(kept), "Dearer")["line"] == "Dearer"
    assert beside(place) == [] and history.changes(str(kept))["changes"] == []


def test_undo_all_goes_through_after_one_that_was_ended_in_the_middle(kept, later):
    (kept / ".gitattributes").write_text("*.big filter=slow\n", encoding="utf-8")
    (kept / "one.big").write_text("big\n", encoding="utf-8")
    place = ended_in_the_middle(kept, "add", "-A")
    later(31)
    history.undo_all(str(kept))
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 10\n" and beside(place) == []


def test_a_copy_has_a_lock_of_its_own_and_gets_the_same(kept, later):
    history.save(str(kept), "Dearer")
    copy = Path(copies.make_copy(str(kept), "pricing")["path"])
    (copy / "new.md").write_text("new\n", encoding="utf-8")
    place = kept / ".git" / "worktrees" / "pricing" / "index.lock"
    place.write_bytes(b"")
    with pytest.raises(ValueError, match="Try again in a moment"):
        copies.merge_copy(str(kept), "pricing", "New")
    later(31)
    assert copies.merge_copy(str(kept), "pricing", "New")["removed"] is True and (kept / "new.md").exists()


def test_a_look_never_removes_it(kept, later):
    place = left(kept)
    later(31)
    assert [one["path"] for one in history.changes(str(kept))["changes"]] == ["prices.md"]
    history.saves(str(kept))
    copies.copies(str(kept))
    assert place.exists()


def test_an_older_save_meets_a_lock_before_the_first_byte(kept, later, monkeypatch):
    """Review 389, F1: all was written, then it said "part-way", and with a lock left behind every later press failed."""
    history.save(str(kept), "Dearer")
    newest, older = [one["id"] for one in history.saves(str(kept))["saves"]]
    place = left(kept)

    def refused() -> str:
        with pytest.raises(ValueError) as said:
            history.back_to(str(kept), older, newest)
        assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n" and place.exists()
        return str(said.value)

    assert refused() == MOMENT
    with monkeypatch.context() as held:
        held.setattr(lock, "free", lambda _: lock.HELD)
        assert refused() == HELD

    later(31)
    assert history.back_to(str(kept), older, newest) == {"back_to": older}
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 10\n" and beside(place) == []


def test_what_undo_all_took_comes_back_beside_a_lock_for_it_changes_no_list(kept):
    undone = history.undo_all(str(kept))["kept"]
    place = left(kept)
    assert history.bring_back(str(kept), undone) == {"brought_back": undone}
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n" and place.exists()


# ── once in a call, and a line in the log ─────────────────────────────────────


def test_a_second_lock_met_in_the_same_call_is_told_and_stays_for_the_next(kept, later):
    later(31)
    with history.one_call():
        left(kept)
        history._run(str(kept), "add", "-A", "--", ".")  # private: the two steps of one call
        place = left(kept)
        with pytest.raises(ValueError) as refused:
            history._run(str(kept), "add", "-A", "--", ".")
        assert str(refused.value) == MOMENT and place.exists()
    assert history.save(str(kept), "Dearer")["line"] == "Dearer" and beside(place) == []


def test_the_log_names_the_folder_alone_and_how_old_the_lock_was(kept, tmp_path, later, caplog):
    caplog.set_level(logging.DEBUG)
    left(kept)
    later(100)
    history.save(str(kept), "Dearer")
    [line] = [one.getMessage() for one in caplog.records if one.name == "joyfillia.history_lock"]
    assert line in {f"a lock nobody held was removed from the history of Kigali Cakes, {age} seconds old" for age in range(99, 110)}
    assert str(tmp_path) not in caplog.text


def test_a_copys_lock_is_logged_under_the_workspaces_folder(kept, later, caplog):
    history.save(str(kept), "Dearer")
    copy = Path(copies.make_copy(str(kept), "pricing")["path"])
    (copy / "new.md").write_text("new\n", encoding="utf-8")
    (kept / ".git" / "worktrees" / "pricing" / "index.lock").write_bytes(b"")
    later(31)
    copies.merge_copy(str(kept), "pricing", "New")
    assert "removed from the history of Kigali Cakes, " in caplog.text


@pytest.mark.skipif(os.name == "nt", reason="Windows takes no such name")
def test_a_folders_name_cannot_write_a_line_of_its_own_in_the_log(tmp_path, later, caplog):
    folder = tmp_path / "Cakes\nERROR all lost"
    folder.mkdir()
    (folder / "a.md").write_text("a\n", encoding="utf-8")
    git(folder, "init", "-q")
    left(folder)
    later(31)
    assert lock.free(folder / ".git" / "index.lock", list) == lock.FREED
    [line] = [one.getMessage() for one in caplog.records if one.name == "joyfillia.history_lock"]
    assert "\n" not in line and "Cakes" in line


def test_a_lock_that_stays_leaves_no_line(kept, later, caplog):
    left(kept)
    with pytest.raises(ValueError):
        history.save(str(kept), "Dearer")
    assert "joyfillia.history_lock" not in [one.name for one in caplog.records]


# ── somebody holds it ─────────────────────────────────────────────────────────


@pytest.fixture
def editing(kept, tmp_path):
    """A commit that waits for its editor, started in one of the ways a person or a program starts it: it has the lock,
    with the file closed, for as long as the editor stands open."""
    editor = tmp_path / "editor.sh"
    editor.write_text("#!/bin/sh\nsleep 60\n", encoding="utf-8")
    editor.chmod(0o755)
    running = []

    def start(words: list[str], cwd: Path, **more: str) -> Path:
        message = kept / ".git" / "COMMIT_EDITMSG"
        message.unlink(missing_ok=True)  # the first save's own: git writes a new one after the lock is written and closed
        running.append(subprocess.Popen(
            ["git", "-c", "user.name=F", "-c", "user.email=f@f.example", *words, "commit", "-a"], cwd=cwd,
            env={**os.environ, "GIT_EDITOR": f"'{editor.as_posix()}'", **more}, start_new_session=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        until = time.monotonic() + 15
        while not (message.exists() and (kept / ".git" / "index.lock").exists()):
            assert time.monotonic() < until and running[-1].poll() is None, "the editor never opened"
            time.sleep(0.02)
        return kept / ".git" / "index.lock"

    def end() -> None:
        while running:
            end_hard(running.pop())

    start.end = end
    yield start
    end()


@pytest.mark.parametrize("way", ["named with -C", "from a folder inside", "its history named", "its history in a setting"])
def test_a_commit_with_its_editor_open_keeps_its_lock_until_it_is_ended(kept, tmp_path, editing, later, way):
    words, cwd, more = {
        "named with -C": (["-C", str(kept)], tmp_path, {}),
        "from a folder inside": ([], kept / "site", {}),
        "its history named": ([f"--git-dir={kept / '.git'}", "--work-tree", str(kept)], tmp_path, {}),
        "its history in a setting": ([], tmp_path, {"GIT_DIR": str(kept / ".git"), "GIT_WORK_TREE": str(kept)}),
    }[way]
    place = editing(words, cwd, **more)
    before = place.stat()
    later(3600)

    with pytest.raises(ValueError) as refused:
        history.save(str(kept), "Dearer")

    assert str(refused.value) == HELD
    assert place.stat().st_mtime_ns == before.st_mtime_ns and beside(place) == ["index.lock"]
    editing.end()
    assert history.save(str(kept), "Dearer")["line"] == "Dearer"


def a_git(tmp_path: Path, folder: Path, *words: str) -> subprocess.Popen:
    """A git that goes on running and waits for a word on its input."""
    return subprocess.Popen(["git", "-C", str(folder), *words], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def test_a_git_elsewhere_and_one_that_only_reads_do_not_hold_it(kept, tmp_path, later):
    other = tmp_path / "Other"
    other.mkdir()
    git(other, "init", "-q")
    running = [a_git(tmp_path, other, "hash-object", "--stdin"), a_git(tmp_path, kept, "cat-file", "--batch")]
    try:
        time.sleep(0.3)
        left(kept)
        later(31)
        assert history.save(str(kept), "Dearer")["line"] == "Dearer"
        assert all(one.poll() is None for one in running)
    finally:
        for one in running:
            one.stdin.close()
            one.wait()


# ── the decision alone ────────────────────────────────────────────────────────


@pytest.fixture
def old(kept, later) -> Path:
    place = left(kept)
    later(31)
    return place


class Program:
    """One running program, as psutil gives it."""

    def __init__(self, name="git", words=("git", "add", "-A"), cwd="/", started=0.0, settings=None, hidden=()):
        self.info = {"name": name}
        self.said = {"cmdline": list(words), "cwd": cwd, "create_time": started, "environ": settings or {}}
        self.hidden = hidden

    def __getattr__(self, asked):
        def answer():
            import psutil
            if asked in self.hidden:
                raise psutil.AccessDenied
            return self.said[asked]
        return answer


def decided(place: Path, *programs, raises: type[BaseException] | None = None) -> str:
    def running():
        if raises:
            raise raises("no list")
        return list(programs)
    return lock.free(place, running)


def test_who_holds_it_is_told_from_the_programs_running(kept, old):
    here, there = str(kept), str(kept.parent / "Other")
    assert decided(old, Program(cwd=here)) == lock.HELD
    assert decided(old, Program(cwd=there, hidden=("cwd",))) == lock.HELD  # what it does cannot be told
    assert decided(old, Program(cwd=there, hidden=("cmdline",))) == lock.HELD
    assert decided(old, Program(cwd=there, hidden=("environ",))) == lock.HELD
    assert decided(old, Program(cwd=there, hidden=("create_time",))) == lock.HELD
    assert decided(old, Program("git.exe", ("git.exe", f"--git-dir={here}/.git", "commit"), there)) == lock.HELD
    assert decided(old, Program(words=("git", "-C", "../" + kept.name, "commit"), cwd=there)) == lock.HELD
    assert decided(old, Program(words=("git", "cat-file-of-mine"), cwd=here)) == lock.HELD  # not one that only reads
    assert decided(old, raises=OSError) == lock.HELD and old.exists()
    free = [Program(cwd=there), Program("git-bash.exe", ("git-bash.exe",), here), Program("code.exe", ("code", here), here),
            Program(cwd=here, started=time.time() + 60), Program(words=("git", "-c", "a=b", "fsmonitor--daemon", "run"), cwd=here),
            Program(None, (), here)]
    assert decided(old, *free) == lock.FREED and beside(old) == []


def test_only_three_settings_of_a_program_named_git_are_read_and_none_is_said(kept, old, caplog):
    caplog.set_level(logging.DEBUG)
    asked: list[str] = []

    class Settings(dict):
        def get(self, name, default=None):
            asked.append(name)
            return super().get(name, default)

        __getitem__ = get

    every = ("cmdline", "cwd", "create_time", "environ")
    other = Program("code.exe", hidden=every)  # asking it anything would count as held
    mine = Program(cwd=str(kept.parent / "Other"), settings=Settings(A_KEY="a-private-value", GIT_COMMON_DIR=str(kept / ".git")))
    assert decided(old, other, mine) == lock.FREED
    assert set(asked) == {"GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE"} and "a-private-value" not in caplog.text


def test_a_lock_that_is_written_again_or_replaced_while_it_is_looked_at_stays(kept, old):
    def written():
        old.write_bytes(b"more")
        return []
    assert lock.free(old, written) == lock.HELD and old.read_bytes() == b"more"

    def replaced():
        old.unlink()
        old.write_bytes(b"another's")
        return []
    assert lock.free(old, replaced) == lock.HELD and old.read_bytes() == b"another's" and beside(old) == ["index.lock"]


def test_one_replaced_in_the_last_instant_is_put_back(kept, old, monkeypatch):
    move = os.rename

    def replaced_first(one, other):
        monkeypatch.setattr(lock.os, "rename", move)
        old.unlink()
        old.write_bytes(b"another's")
        move(one, other)

    monkeypatch.setattr(lock.os, "rename", replaced_first)
    assert lock.free(old, list) == lock.HELD
    assert old.read_bytes() == b"another's" and beside(old) == ["index.lock"]


@pytest.mark.skipif(os.name == "nt", reason="a link needs a right on Windows")
def test_a_link_in_its_place_is_never_removed_nor_what_it_leads_to(kept, old):
    outside = kept.parent / "mine.txt"
    outside.write_text("mine\n", encoding="utf-8")
    old.unlink()
    old.symlink_to(outside)
    assert lock.free(old, list) == lock.HELD and old.is_symlink() and outside.exists()


def test_a_folder_in_its_place_is_never_removed(kept, old):
    old.unlink()
    old.mkdir()
    (old / "a.txt").write_text("mine\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Another program has not finished"):
        history.save(str(kept), "Dearer")
    assert (old / "a.txt").exists()


def test_a_git_started_within_two_seconds_of_the_lock_may_hold_it(kept, old):
    """The disk and the list of programs do not tell the same moment alike: what is that close counts as held."""
    written = old.stat().st_mtime
    assert decided(old, Program(cwd=str(kept), started=written + 1.9)) == lock.HELD
    assert decided(old, Program(cwd=str(kept), started=written + 2.1)) == lock.FREED


def test_one_touched_while_the_programs_are_read_is_not_even_moved(kept, old, monkeypatch):
    monkeypatch.setattr(lock.os, "rename", lambda *_: pytest.fail("it was moved"))

    def touched():
        os.utime(old, (1_000_000_000, 1_000_000_000))
        return []
    assert lock.free(old, touched) == lock.HELD and old.exists()


@pytest.mark.parametrize("more", [{"index": "another"}, {"timeout": 20}], ids=["a list of its own", "a call in a hurry"])
def test_only_a_change_of_the_folders_own_list_removes_a_lock(kept, old, tmp_path, more):
    """A private list has a lock of its own, and the wall's own calls, in a hurry, never remove one."""
    if "index" in more:
        more = {"index": str(tmp_path / "index")}  # as every private list is named, so its lock has the same name
        (tmp_path / "index.lock").write_bytes(b"")
    with pytest.raises(ValueError):
        history._run(str(kept), "add", "-A", "--", ".", **more)
    assert old.exists() and beside(old) == ["index.lock"]
    history.save(str(kept), "Dearer")
    assert not old.exists()


def test_a_lock_on_another_computers_disk_stays(kept, old, monkeypatch):
    monkeypatch.setattr(lock, "elsewhere", lambda path: True)
    assert lock.free(old, list) == lock.HELD and old.exists()


def test_one_already_gone_is_no_lock(kept, old):
    old.unlink()
    assert lock.free(old, list) == lock.GONE


@pytest.mark.skipif(os.name != "nt", reason="only Windows refuses to move a file in use")
def test_a_lock_a_program_has_open_stays(kept, old):
    with open(old, "ab"):
        assert lock.free(old, list) == lock.HELD and old.exists()


def test_two_presses_at_once_make_one_save(kept, old):
    import threading
    said: list[object] = []

    def press():
        try:
            said.append(history.save(str(kept), "Dearer")["line"])
        except ValueError as refused:
            said.append(str(refused))

    both = [threading.Thread(target=press) for _ in range(2)]
    for one in both:
        one.start()
    for one in both:
        one.join()
    assert "Dearer" in said and beside(old) == []
    assert [one["line"] for one in history.saves(str(kept))["saves"]].count("Dearer") == 1
