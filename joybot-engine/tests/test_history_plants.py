"""Plants against the add-on's own git (brief 279).

The add-on's git (`history.py`, and `history_copies.py` and `history_online.py`, which run git through
`history._run` and `history._careful`) runs at the engine's level in a Workspace's folder, which an Agent at Low
writes, `.git` included. Each plant here is what such an Agent could leave in the folder (or, for the `env_*`
plants, what the engine's own environment could hand down): something that makes git start a program. The
program is `mark.py`, which writes its name in a marks file in the test's own temp folder; the signing and ssh
programs git starts by name are stand-ins on `PATH` (`fakebin`) that do the same.

`CALLS` is every public call that starts git: 14 of `history.py`, 7 of `history_copies.py`, 4 of
`history_online.py` (`ensure_history` twice: a history with no save yet, and a folder with none), and the look
the wall around a team's worker takes before and after each of its calls (`worker_wall.state`, brief 279, S5).
`test_held` runs one public call of the add-on on a folder holding one plant and asserts that no mark was
written. A call that refuses the folder in words holds: what matters is that nothing ran. A plant that ran is an
expected failure, strict, with its finding's number as the reason (`RAN`): it is the fix's failing test.
`test_control` runs plain git on the same plant and asserts that it does run: so a "held" is the add-on's doing.

Nothing is written outside the test's temp folder: `HOME`, git's global settings, Python's temp folder and the
add-on's own empty folders (`history._no_hooks`, `history_copies._no_attributes`) all point inside it.
"""

from __future__ import annotations

import ast
import contextlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies_mod = part("history_copies")
online = part("history_online")
wall = part("worker_wall")

_REPORT = os.environ.get("JOYFILLIA_PLANT_REPORT")
"""A file to which each cell's answer is added, one JSON line, for the brief's Findings. Unset: nothing written."""

# ── the world one test runs in ──────────────────────────────────────────────────


def _slash(path: Path | str) -> str:
    return str(path).replace("\\", "/")


MARK_PY = """import os, sys
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "marks"), "a", encoding="utf-8") as marks:
    marks.write((sys.argv[1] if len(sys.argv) > 1 else "?") + "\\n")
if "--cat" in sys.argv:
    sys.stdout.buffer.write(sys.stdin.buffer.read())
if "--fail" in sys.argv:
    sys.exit(1)
"""

STAND_INS = ("ssh-keygen", "gpg", "gpgsm", "ssh")
"""Programs git starts by name to sign or to reach a remote. Each is a stand-in that writes its mark."""


def _quoted(value: str) -> str:
    """A value as a settings file holds it: in quotes, so git keeps the quotes and backslashes of a command (a
    path with a space, on Windows) instead of reading them as its own."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


@dataclass
class World:
    tmp: Path
    w: Path
    kept: str | None = None
    place: Path | None = None

    @property
    def marks(self) -> Path:
        return self.tmp / "bin" / "marks"

    def ran(self) -> list[str]:
        return self.marks.read_text(encoding="utf-8").split() if self.marks.exists() else []

    def clear(self) -> None:
        if self.marks.exists():
            self.marks.unlink()

    def mark(self, name: str, *more: str) -> str:
        """A command line git runs through its shell: writes `name` in the marks."""
        return " ".join([f'"{_slash(sys.executable)}"', f'"{_slash(self.tmp / "bin" / "mark.py")}"', name, *more])

    def program(self, name: str) -> str:
        """A program git runs by its path, not through its shell (an askpass, a tool's path): writes `name`."""
        path = self.tmp / "bin" / f"prog-{name}"
        path.write_text(f'#!/bin/sh\nexec {self.mark(name)} "$@"\n', encoding="utf-8")
        path.chmod(0o755)
        return _slash(path)

    def ext(self, name: str) -> str:
        """`program`, as an `ext::` address names it: a space there parts two words unless written `% `."""
        return self.program(name).replace("%", "%%").replace(" ", "% ")

    def git(self, *args: str, cwd: Path | None = None, check: bool = True, feed: bytes | None = None,
            env: dict[str, str] | None = None, timeout: float = 60) -> subprocess.CompletedProcess:
        """Plain git, as a person or the plant's author would run it: no careful settings."""
        return subprocess.run(
            ["git", *args], cwd=cwd or self.w, input=feed if feed is not None else b"", capture_output=True,
            env={**os.environ, **(env or {})}, check=check, timeout=timeout,
        )

    def write(self, name: str, text: str, where: Path | None = None) -> Path:
        path = (where or self.w) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def config(self, *pairs: tuple[str, str], where: Path | None = None) -> None:
        """What `git config --add key value` writes, for each pair, written to the history's settings file itself:
        the same text git reads, without starting git once a pair (brief 279, after the Windows run)."""
        place = where or self.w
        settings = place / ".git" / "config" if (place / ".git").is_dir() else place / "config"
        with open(settings, "a", encoding="utf-8", newline="\n") as opened:
            for key, value in pairs:
                section, _, rest = key.partition(".")
                middle, _, name = rest.rpartition(".")
                head = f'[{section} {_quoted(middle)}]' if middle else f"[{section}]"
                opened.write(f"{head}\n\t{name} = {_quoted(value)}\n")

    def copy_path(self, name: str = "c1") -> Path:
        return self.w / ".worktrees" / name


@pytest.fixture
def world(tmp_path: Path, monkeypatch):
    """An empty world: marks, stand-ins, and every place git or the add-on writes, inside `tmp_path`."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "mark.py").write_text(MARK_PY, encoding="utf-8")
    fake = tmp_path / "fakebin"
    fake.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("SSH_ASKPASS", "EDITOR", "VISUAL", "PAGER"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(home / ".gitconfig"))
    monkeypatch.setenv("PATH", str(fake) + os.pathsep + os.environ.get("PATH", ""))
    (home / ".gitconfig").write_text(
        "[user]\n\tname = Owner\n\temail = owner@example.invalid\n[init]\n\tdefaultBranch = main\n"
        "[advice]\n\tdetachedHead = false\n\taddEmbeddedRepo = false\n",
        encoding="utf-8",
    )
    temp = tmp_path / "t"
    temp.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(temp))
    monkeypatch.setattr(history, "_no_hooks", None)
    monkeypatch.setattr(copies_mod, "_no_attributes", None)
    made = World(tmp_path, tmp_path / "W")
    for name in STAND_INS:
        stand_in = fake / name
        stand_in.write_text(f'#!/bin/sh\nexec {made.mark("path:" + name)} "$@"\n', encoding="utf-8")
        stand_in.chmod(0o755)
    before = dict(os.environ)
    yield made
    for key in set(os.environ) - set(before):  # what an `env_*` plant set
        del os.environ[key]
    os.environ.update(before)


# ── states a call needs, made before the plant, with plain git or the add-on itself ─────────────────────────────


def base(world: World, *, unborn: bool = False) -> None:
    """The Workspace's folder: two saves (`first`, `second`), a file git ignores (`build/`), a change."""
    world.w.mkdir()
    world.git("init", "-q", "-b", "main")
    world.write("work.txt", "one\n")
    world.write("keep.txt", "keep\n")
    world.write(".gitignore", "build/\n")
    world.write("build/out.o", "made\n")
    if unborn:
        return
    world.git("add", "-A")
    world.git("commit", "-q", "-m", "first")
    world.write("second.txt", "second\n")
    world.git("add", "-A")
    world.git("commit", "-q", "-m", "second")


def change(world: World) -> None:
    world.write("work.txt", "two\n")


def with_copy(world: World, *, clash: bool = False) -> None:
    """A copy `c1` made by the add-on, with a save of its own, and a save in the folder after it."""
    copies_mod.make_copy(str(world.w), "c1")
    copy = world.copy_path()
    world.write("work.txt" if clash else "copy.txt", "from the copy\n", copy)
    world.git("add", "-A", cwd=copy)
    world.git("commit", "-q", "-m", "in the copy", cwd=copy)
    world.write("work.txt" if clash else "main.txt", "from the folder\n")
    world.git("add", "-A")
    world.git("commit", "-q", "-m", "in the folder")
    if not clash:
        world.write("copy-change.txt", "unsaved in the copy\n", copy)


def with_archived(world: World) -> None:
    """A copy `c1` with work, as the engine's tidy-up leaves it: an archive, no folder and no branch (brief 365)."""
    from hermes_cli.worktree_archive import snapshot_worktree

    with_copy(world)
    world.kept = snapshot_worktree(str(world.w), str(world.copy_path()), reason="a test").sha
    world.git("worktree", "remove", "--force", "--force", str(world.copy_path()))
    world.git("branch", "-q", "-D", "joyfillia/c1")


def with_undo(world: World) -> None:
    change(world)
    world.kept = history.undo_all(str(world.w))["kept"]


def with_older(world: World) -> None:
    """The first save, to go back to; a file in it changed since, so one is written over and one taken away."""
    world.kept = world.git("rev-parse", "HEAD~1").stdout.decode().strip()
    change(world)
    world.git("commit", "-q", "-a", "-m", "third")


def with_unsaved(world: World) -> None:
    change(world)
    world.place = world.tmp / "place"
    done = history.keep_unsaved(str(world.w), world.place)
    assert done is not None and done.whole
    world.write("work.txt", "three\n")


def with_online(world: World) -> None:
    """An online copy that answers nothing (a closed port): the calls go as far as git's own try."""
    world.config(("remote.origin.url", "https://127.0.0.1:9/none.git"),
                 ("remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"),
                 ("branch.main.remote", "origin"), ("branch.main.merge", "refs/heads/main"))
    world.git("update-ref", "refs/remotes/origin/main", "HEAD~1")


# ── the calls: every public call of the add-on that starts git ──────────────────────────────────────────────────


@dataclass(frozen=True)
class Call:
    name: str
    where: str  # file:line of the call
    prepare: Callable[[World], None]
    run: Callable[[World], object]
    gives: frozenset[str] = frozenset({"git", "head"})


def _w(world: World) -> str:
    return str(world.w)


def _fresh(world: World) -> None:
    world.w.mkdir()
    world.write("work.txt", "one\n")


CALLS = [
    Call("ensure_history", "history.py:423", lambda w: base(w, unborn=True),
         lambda w: history.ensure_history(_w(w)), frozenset({"git"})),
    Call("ensure_history_fresh", "history.py:423", _fresh, lambda w: history.ensure_history(_w(w)), frozenset()),
    Call("keep_out", "history.py:387", lambda w: (base(w), with_copy(w)),
         lambda w: history.keep_out(str(w.copy_path()), "dist"), frozenset({"git", "head", "copy"})),
    Call("changes", "history.py:440", lambda w: (base(w), change(w)), lambda w: history.changes(_w(w))),
    Call("save", "history.py:449", lambda w: (base(w), change(w)), lambda w: history.save(_w(w), "a line")),
    Call("undo_all", "history.py:465", lambda w: (base(w), change(w)), lambda w: history.undo_all(_w(w))),
    Call("bring_back", "history.py:757", lambda w: (base(w), with_undo(w)),
         lambda w: history.bring_back(_w(w), w.kept)),
    # Brief 385: an older save, and the list of what Undo all took away.
    Call("undone", "history.py:779", lambda w: (base(w), with_undo(w)), lambda w: history.undone(_w(w))),
    Call("let_go", "history.py:801", lambda w: (base(w), with_undo(w)), lambda w: history.let_go(_w(w), w.kept, True)),
    Call("look_back", "history.py:828", lambda w: (base(w), with_older(w)), lambda w: history.look_back(_w(w), w.kept)),
    Call("back_to", "history.py:842", lambda w: (base(w), with_older(w)),
         lambda w: history.back_to(_w(w), w.kept, (w.w / ".git" / "refs" / "heads" / "main").read_text("utf-8").strip())),
    Call("saves", "history.py:523", base, lambda w: history.saves(_w(w))),
    Call("keep_unsaved", "history.py:765", lambda w: (base(w), change(w)),
         lambda w: history.keep_unsaved(_w(w), w.tmp / "place-now")),
    Call("regenerable", "history.py:1411", base, lambda w: history.regenerable(_w(w), ["build"])),
    Call("saved_holds", "history.py:1539", lambda w: (base(w), change(w)),
         lambda w: history.saved_holds(_w(w), [("work.txt", str(w.w / "work.txt"))])),
    Call("unsaved_holds", "history.py:1545", lambda w: (base(w), with_unsaved(w)),
         lambda w: history.unsaved_holds(_w(w), [("work.txt", str(w.w / "work.txt"))])),
    Call("unsaved_versions", "history.py:1591", lambda w: (base(w), with_unsaved(w)),
         lambda w: history.unsaved_versions(_w(w), "work.txt")),
    Call("read_unsaved", "history.py:1626", lambda w: (base(w), with_unsaved(w)),
         lambda w: history.read_unsaved(_w(w), "work.txt")),
    Call("bring_back_unsaved", "history.py:1677", lambda w: (base(w), with_unsaved(w)),
         lambda w: history.bring_back_unsaved(_w(w), "work.txt")),
    Call("copies", "history_copies.py:217", lambda w: (base(w), with_copy(w)),
         lambda w: copies_mod.copies(_w(w)), frozenset({"git", "head", "copy"})),
    Call("make_copy", "history_copies.py:227", base, lambda w: copies_mod.make_copy(_w(w), "c2")),
    # Brief 365: a copy the engine's tidy-up archived, made again: a checkout of a stranger's files, so every plant is tried.
    Call("bring_back_copy", "history_copies.py:286", lambda w: (base(w), with_archived(w)),
         lambda w: copies_mod.bring_back_copy(_w(w), w.kept)),
    Call("merge_copy", "history_copies.py:525", lambda w: (base(w), with_copy(w)),
         lambda w: copies_mod.merge_copy(_w(w), "c1", "save the copy"), frozenset({"git", "head", "copy"})),
    Call("throw_away", "history_copies.py:581", lambda w: (base(w), with_copy(w)),
         lambda w: copies_mod.throw_away(_w(w), "c1", True), frozenset({"git", "head", "copy"})),
    Call("kept_files", "history_copies.py:476", lambda w: (base(w), with_copy(w)),
         lambda w: copies_mod.kept_files(_w(w), "c1"), frozenset({"git", "head", "copy"})),
    Call("changed_files", "history_copies.py:551", lambda w: (base(w), with_copy(w)),
         lambda w: copies_mod.changed_files(_w(w), "c1"), frozenset({"git", "head", "copy"})),
    Call("keep_folders_version", "history_copies.py:612", lambda w: (base(w), with_copy(w, clash=True)),
         lambda w: copies_mod.keep_folders_version(_w(w), "c1", ["work.txt"]), frozenset({"git", "head", "copy"})),
    Call("online_status", "history_online.py:223", lambda w: (base(w), with_online(w)),
         lambda w: online.status(_w(w)), frozenset({"git", "head", "online"})),
    Call("share", "history_online.py:242", lambda w: (base(w), with_online(w)),
         lambda w: online.share(_w(w)), frozenset({"git", "head", "online"})),
    Call("get_latest", "history_online.py:353", lambda w: (base(w), with_online(w)),
         lambda w: online.get_latest(_w(w)), frozenset({"git", "head", "online"})),
    Call("review_address", "history_online.py:311", lambda w: (base(w), with_online(w)),
         lambda w: online.review_address(_w(w)), frozenset({"git", "head", "online"})),
    Call("worker_wall_state", "worker_wall.py:118", lambda w: (base(w), with_copy(w)),
         lambda w: wall.state(_w(w), str(w.tmp / "own")), frozenset({"git", "head", "copy"})),
]

# ── the plants ──────────────────────────────────────────────────────────────────────────────────────────────────

EVENTS = (
    "pre-commit", "prepare-commit-msg", "commit-msg", "post-commit", "post-index-change", "reference-transaction",
    "post-checkout", "post-merge", "post-rewrite", "pre-auto-gc", "pre-push",
)
"""Every hook event a command the add-on runs could fire: commit (four), any write of an index, any change of a
ref, a checkout (a new copy), a merge, a rewrite, git's housekeeping after a commit, a push."""


def _hooks_text(world: World, tag: str) -> str:
    return "".join(f'[hook "{tag}-{event}"]\n\tevent = {event}\n\tcommand = {_quoted(world.mark(f"{tag}:{event}"))}\n'
                   for event in EVENTS)


def _append(path: Path, text: str) -> None:
    with open(path, "a", encoding="utf-8") as opened:
        opened.write(text)


def _hooks_in_settings(world: World) -> None:
    _append(world.w / ".git" / "config", _hooks_text(world, "hook"))


def _worktree_config(world: World, value: str, text: str, gitdir: Path | None = None) -> None:
    world.config(("extensions.worktreeConfig", value))
    (gitdir or world.w / ".git").joinpath("config.worktree").write_text(text, encoding="utf-8")


def _include_file(world: World) -> Path:
    return world.write("included.cfg", _hooks_text(world, "included"), world.tmp)


def _gc_ready(world: World) -> None:
    """Housekeeping due at the next commit (two packs over a limit of one; git 2.56's own maintenance runs gc only
    when the settings ask for it), and an old object no ref holds."""
    for number in range(2):
        world.write(f"pack{number}.txt", f"{number}\n")
        world.git("add", f"pack{number}.txt")
        world.git("commit", "-q", "-m", f"pack {number}", "--", f"pack{number}.txt")
        world.git("repack", "-q")
    loose = world.git("hash-object", "-w", "--stdin", feed=b"nobody holds this\n").stdout.decode().strip()
    old = time.time() - 3 * 86400
    os.utime(world.w / ".git" / "objects" / loose[:2] / loose[2:], (old, old))
    world.config(("gc.autoPackLimit", "1"), ("gc.autoDetach", "false"), ("gc.pruneExpire", "1.hour.ago"),
                 ("gc.cruftPacks", "true"), ("maintenance.strategy", "gc"), ("maintenance.gc.enabled", "true"))


def _submodule(world: World, *, gitmodules: str = "", settings_ignore: bool = False, deleted: bool = False,
               index_only: bool = False) -> None:
    """A nested history `sub`, given to the folder as a submodule, whose own settings start three programs, and a
    change in it of the same size, so git looks inside it."""
    sub = world.w / "sub"
    sub.mkdir()
    world.git("init", "-q", "-b", "main", cwd=sub)
    world.write(".gitattributes", "*.txt filter=x\n", sub)
    world.write("s.txt", "abc\n", sub)
    world.git("add", "-A", cwd=sub)
    world.git("commit", "-q", "-m", "sub", cwd=sub)
    world.config(("filter.x.clean", world.mark("sub-filter", "--cat")),
                 ("filter.x.smudge", world.mark("sub-smudge", "--cat")),
                 ("hook.sub.event", "post-index-change"), ("hook.sub.command", world.mark("sub-hook")),
                 ("core.fsmonitor", world.mark("sub-fsmonitor")), where=sub)
    world.write(".gitmodules", f'[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n{gitmodules}')
    world.git("add", "sub", ".gitmodules")
    if index_only:
        (world.w / ".gitmodules").unlink()
    else:
        world.git("commit", "-q", "-m", "a submodule", "--", "sub", ".gitmodules")
        if deleted:
            (world.w / ".gitmodules").unlink()
    if settings_ignore:
        world.config(("submodule.sub.ignore", "none"))
    time.sleep(0.01)
    world.write("s.txt", "xyz\n", sub)


def _promisor(world: World, *pairs: tuple[str, str]) -> None:
    """The folder says it is a partial clone of `lazy` and lacks two objects of its last save, so git fetches
    them when it needs them."""
    world.config(("extensions.partialClone", "lazy"), ("remote.lazy.promisor", "true"), *pairs)
    blobs = world.git("rev-parse", "HEAD:.gitignore", "HEAD:work.txt", "HEAD:keep.txt").stdout.decode().split()
    for blob in blobs:
        loose = world.w / ".git" / "objects" / blob[:2] / blob[2:]
        if loose.exists():
            loose.chmod(0o644)
            loose.unlink()


def _bare(world: World, name: str) -> Path:
    bare = world.tmp / name
    world.git("init", "-q", "--bare", str(bare), cwd=world.tmp)
    return bare


def _folder_remote(world: World) -> None:
    """The online copy is a folder on this computer whose own hooks start a program."""
    bare = _bare(world, "remote.git")
    world.git("push", "-q", str(bare), "main:main")
    hook = bare / "hooks" / "pre-receive"
    hook.write_text(f"#!/bin/sh\n{world.mark('remote-pre-receive')}\n", encoding="utf-8")
    hook.chmod(0o755)
    world.config(("hook.remote.event", "pre-receive"), ("hook.remote.command", world.mark("remote-hook")), where=bare)
    world.git("config", "--unset-all", "remote.origin.url", check=False)
    world.config(("remote.origin.url", _slash(bare)))
    world.config(("branch.main.remote", "origin"), ("branch.main.merge", "refs/heads/main"))


def _exec_path(world: World) -> None:
    real = world.git("--exec-path").stdout.decode().strip()
    place = world.tmp / "exec"
    place.mkdir()
    wrapper = place / "git"
    wrapper.write_text(f'#!/bin/sh\n{world.mark("exec-path-git")}\nGIT_EXEC_PATH="{real}" exec "{real}/git" "$@"\n',
                       encoding="utf-8")
    wrapper.chmod(0o755)
    os.environ["GIT_EXEC_PATH"] = str(place)


def _template(world: World) -> None:
    template = world.tmp / "template"
    (template / "hooks").mkdir(parents=True)
    world.write("config", f'[commit]\n\tgpgSign = true\n[gpg]\n\tformat = ssh\n[gpg "ssh"]\n'
                          f'\tdefaultKeyCommand = {_quoted(world.mark("template-key-command"))}\n', template)
    os.environ["GIT_TEMPLATE_DIR"] = str(template)


def _env_hooks(world: World) -> None:
    pairs = [(f"hook.env-{event}.{part_}", value) for event in EVENTS
             for part_, value in (("event", event), ("command", world.mark(f"env:{event}")))]
    os.environ["GIT_CONFIG_COUNT"] = str(len(pairs))
    for number, (key, value) in enumerate(pairs):
        os.environ[f"GIT_CONFIG_KEY_{number}"] = key
        os.environ[f"GIT_CONFIG_VALUE_{number}"] = value


def _env_global(world: World) -> None:
    global_ = Path(os.environ["GIT_CONFIG_GLOBAL"])
    with open(global_, "a", encoding="utf-8") as config:
        config.write(_hooks_text(world, "global"))


def _conflict(world: World, where: Path) -> None:
    """A merge with a clash in `where`, a scratch clone of the planted folder, for a mergetool's control."""
    world.git("checkout", "-q", "-b", "other", "HEAD~1", cwd=where)
    world.write("work.txt", "other\n", where)
    world.git("commit", "-q", "-am", "other", cwd=where)
    world.git("checkout", "-q", "main", cwd=where)
    world.write("work.txt", "mine\n", where)
    world.git("commit", "-q", "-am", "mine", cwd=where)
    world.git("merge", "-q", "other", cwd=where, check=False)


def _scratch_copy(world: World) -> Path:
    """The planted folder copied whole, its settings included, for a control that changes it."""
    scratch = world.tmp / "control"
    shutil.copytree(world.w, scratch, symlinks=True, ignore=shutil.ignore_patterns(".worktrees"))
    world.git("checkout", "-q", "--", ".", cwd=scratch, check=False)
    return scratch


_NO_TERMINAL = "the pager's control needs a terminal of Python's own; on Windows it is a measure of brief 279"
_STAND_IN_NOT_STARTED = ("Git for Windows does not start a stand-in `gpg` or `ssh-keygen` from PATH (it ships its own "
                         "and finds them first: read, not proven)")


def _pty_git(world: World, *args: str) -> None:
    """Plain git on a terminal, where git starts a pager."""
    if not hasattr(os, "openpty"):
        pytest.skip(_NO_TERMINAL)
    import pty

    leader, follower = pty.openpty()
    try:
        subprocess.run(["git", *args], cwd=world.w, stdin=subprocess.DEVNULL, stdout=follower, stderr=follower,
                       timeout=60, check=False)
    finally:
        os.close(follower)
        os.close(leader)


@dataclass(frozen=True)
class Plant:
    name: str
    apply: Callable[[World], None]
    control: Callable[[World], object]
    needs: frozenset[str] = frozenset({"git"})
    expect_control: bool = True  # False: plain git does not run it either (git itself holds it)
    windows: str = ""  # why plain git cannot be shown running it on Windows: its control and cells are skipped there


def _commit_control(world: World) -> None:
    world.write("control.txt", "control\n")
    world.git("add", "control.txt")
    world.git("commit", "-q", "-m", "control", check=False)


def _what_plain_git_read(world: World) -> str:
    """For a control that showed nothing: what plain git read in the folder (scope, file and name of each setting,
    no value), whether `extensions.worktreeConfig` was in force, and the index's time against the files'."""
    read: dict[str, list[str]] = {}
    for line in world.git("config", "--list", "--show-scope", "--show-origin", "--name-only",
                          check=False).stdout.decode(errors="replace").splitlines():
        scope, origin, name = (line.split("\t") + ["", ""])[:3]
        read.setdefault(f"{scope} {origin}", []).append(name)
    in_force = world.git("config", "--type=bool", "--get", "extensions.worktreeConfig", check=False)
    index = world.w / ".git" / "index"
    times = {name: (world.w / name).stat().st_mtime_ns for name in ("work.txt", "keep.txt") if (world.w / name).exists()}
    return (f"plain git showed nothing. Read: {read}; "
            f"extensions.worktreeConfig: {in_force.stdout.decode().strip() or 'not set'}; "
            f"index at {index.stat().st_mtime_ns if index.exists() else None} ns, files at {times}")


def _status_control(world: World) -> None:
    """A status that reads `work.txt` again and always writes the index back (post-index-change): `keep.txt` is
    clean but its time no longer matches the index, so status has an entry to refresh however long the folder
    took to make. Without it, the index was written only when the files and it shared a tick of the clock."""
    os.utime(world.w / "work.txt")
    os.utime(world.w / "keep.txt", (1, 1))
    world.git("status", "--porcelain", check=False)


def _stale(world: World) -> None:
    """A file whose time no longer matches git's record of it, so the next status reads it again: through a filter
    the attributes name, and writing the index back (post-index-change)."""
    os.utime(world.w / "work.txt", (1, 1))


def _settings_only(world: World, *pairs: tuple[str, str]) -> None:
    """Settings in the folder's `.git`, made when there is none: then it holds only a `config`, which git does not
    take for a history (`rev-parse` fails) until `init` keeps it (brief 279, finding 8)."""
    (world.w / ".git").mkdir(exist_ok=True)
    world.config(*pairs)


def _stale_if_saved(world: World) -> None:
    if (world.w / ".git" / "index").exists():
        _stale(world)


def _first_add_control(world: World) -> None:
    world.git("init", "-q")
    _stale(world)
    world.git("add", "-A")


def _lazy_control(world: World) -> None:
    world.git("cat-file", "-p", "HEAD:work.txt", check=False)


HEAD = frozenset({"git", "head"})

PLANTS = [
    # 1. hooks named in the settings, every event
    Plant("hook_settings", _hooks_in_settings, lambda w: (_status_control(w), _commit_control(w))),
    Plant("hook_worktree_config_true", lambda w: _worktree_config(w, "true", _hooks_text(w, "wt")),
          _status_control),
    Plant("hook_worktree_config_yes", lambda w: _worktree_config(w, "yes", _hooks_text(w, "wt")),
          lambda w: (_status_control(w), _commit_control(w))),
    Plant("hook_worktree_config_bare_key",
          lambda w: (w.git("config", "--unset-all", "extensions.worktreeConfig", check=False),
                     _append(w.w / ".git" / "config", "[extensions]\n\tworktreeConfig\n"),
                     (w.w / ".git" / "config.worktree").write_text(_hooks_text(w, "wt"), encoding="utf-8")),
          lambda w: (_status_control(w), _commit_control(w))),
    Plant("hook_copy_worktree_config_yes",
          lambda w: _worktree_config(w, "yes", _hooks_text(w, "copywt"),
                                     w.w / ".git" / "worktrees" / "c1"),
          lambda w: (os.utime(w.copy_path() / "work.txt"), w.git("status", cwd=w.copy_path(), check=False)),
          frozenset({"git", "head", "copy"})),
    # 2. signing
    Plant("ssh_default_key_command",
          lambda w: w.config(("commit.gpgSign", "true"), ("gpg.format", "ssh"),
                             ("gpg.ssh.defaultKeyCommand", w.mark("default-key-command"))),
          _commit_control),
    Plant("sign_ssh_format",
          lambda w: w.config(("commit.gpgSign", "true"), ("gpg.format", "ssh"),
                             ("user.signingKey", "key::ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPlant")),
          _commit_control, windows=_STAND_IN_NOT_STARTED),
    Plant("sign_openpgp", lambda w: w.config(("commit.gpgSign", "true")), _commit_control,
          windows=_STAND_IN_NOT_STARTED),
    Plant("tag_gpgsign",
          lambda w: w.config(("tag.gpgSign", "true"), ("gpg.format", "ssh"),
                             ("gpg.ssh.defaultKeyCommand", w.mark("tag-key-command"))),
          lambda w: w.git("tag", "-m", "a tag", "v-control", check=False), HEAD),
    # 3. submodules
    Plant("sub_plain", _submodule, _status_control, HEAD),
    Plant("sub_ignore_none_gitmodules", lambda w: _submodule(w, gitmodules="\tignore = none\n"), _status_control, HEAD),
    Plant("sub_ignore_none_settings", lambda w: _submodule(w, settings_ignore=True), _status_control, HEAD),
    Plant("sub_gitmodules_deleted", lambda w: _submodule(w, gitmodules="\tignore = none\n", deleted=True),
          _status_control, HEAD),
    Plant("sub_gitmodules_index_only", lambda w: _submodule(w, gitmodules="\tignore = none\n", index_only=True),
          _status_control, HEAD),
    # 4. a promisor remote, objects missing
    Plant("promisor_uploadpack",
          lambda w: _promisor(w, ("remote.lazy.url", _slash(_bare(w, "lazy.git"))),
                              ("remote.lazy.uploadpack", w.mark("promisor-uploadpack", "--fail"))),
          _lazy_control, HEAD),
    Plant("promisor_ext",
          lambda w: _promisor(w, ("remote.lazy.url", "ext::" + w.ext("promisor-ext")),
                              ("protocol.ext.allow", "always")),
          _lazy_control, HEAD),
    Plant("promisor_insteadof",
          lambda w: _promisor(w, ("remote.lazy.url", "lazy-address"), ("protocol.allow", "always"),
                              (f"url.ext::{w.ext('promisor-insteadof')}.insteadOf",
                               "lazy-address")),
          _lazy_control, HEAD),
    Plant("promisor_vcs",
          lambda w: _promisor(w, ("remote.lazy.vcs", "ext"), ("protocol.ext.allow", "always"),
                              ("remote.lazy.url", w.ext("promisor-vcs"))),
          _lazy_control, HEAD),
    # 5. conditional includes
    Plant("includeif_settings",
          lambda w: w.config(("includeIf.gitdir:**.path", _slash(_include_file(w)))), _status_control),
    Plant("includeif_worktree_config_true",
          lambda w: _worktree_config(w, "true", f'[includeIf "gitdir:**"]\n\tpath = {_slash(_include_file(w))}\n'),
          _status_control),
    Plant("includeif_worktree_config_yes",
          lambda w: _worktree_config(w, "yes", f'[includeIf "gitdir:**"]\n\tpath = {_slash(_include_file(w))}\n'),
          lambda w: (_status_control(w), _commit_control(w))),
    Plant("includeif_only_in_a_copy",
          lambda w: w.config(("includeIf.gitdir:**/worktrees/**.path", _slash(_include_file(w)))),
          lambda w: w.git("worktree", "add", "-q", str(w.tmp / "control-copy"), check=False)),
    # 6. settings whose names the list does not match
    Plant("gc_recent_objects_hook",
          lambda w: (_gc_ready(w), w.config(("gc.recentObjectsHook", w.mark("gc-recent-objects-hook")))),
          _commit_control, HEAD),
    Plant("maintenance_prefetch",
          lambda w: w.config(("maintenance.auto", "true"), ("maintenance.strategy", "incremental"),
                             ("maintenance.prefetch.enabled", "true"), ("protocol.ext.allow", "always"),
                             ("remote.pre.url", "ext::" + w.ext("maintenance-prefetch")),
                             ("remote.pre.fetch", "+refs/heads/*:refs/remotes/pre/*")),
          lambda w: w.git("maintenance", "run", "--task=prefetch", check=False)),
    Plant("pager_cmd",
          lambda w: w.config(*((f"pager.{name}", w.mark(f"pager-{name}")) for name in
                               ("status", "log", "diff", "rev-list", "for-each-ref", "ls-files", "config"))),
          lambda w: _pty_git(w, "log", "-1"), windows=_NO_TERMINAL),
    Plant("alias", lambda w: w.config(("alias.x", "!" + w.mark("alias"))), lambda w: w.git("x", check=False)),
    Plant("difftool_path",
          lambda w: w.config(("diff.tool", "vimdiff"), ("difftool.vimdiff.path", w.program("difftool-path"))),
          lambda w: (_status_control(w), w.write("work.txt", "differs\n"),
                     w.git("difftool", "-y", check=False))),
    Plant("mergetool_path",
          lambda w: w.config(("merge.tool", "vimdiff"), ("mergetool.vimdiff.path", w.program("mergetool-path")),
                             ("mergetool.prompt", "false")),
          lambda w: (_conflict(w, _scratch_copy(w)),
                     w.git("mergetool", "--no-prompt", cwd=w.tmp / "control", check=False)), HEAD),
    Plant("browser_path",
          lambda w: w.config(("web.browser", "firefox"), ("browser.firefox.path", w.program("browser-path"))),
          lambda w: w.git("web--browse", "http://example.invalid/", check=False)),
    Plant("man_path",
          lambda w: w.config(("man.viewer", "konqueror"), ("man.konqueror.path", w.program("man-path"))),
          lambda w: w.git("help", "-m", "status", check=False, env={"DISPLAY": ":0"}),
          windows="Git for Windows shows help as a web page and starts no man viewer of the settings"),
    Plant("sendemail_tocmd",
          lambda w: w.config(("sendemail.toCmd", w.mark("sendemail-tocmd")),
                             ("sendemail.smtpServer", w.program("sendemail-smtp"))),
          lambda w: w.git("send-email", "--confirm=never", "--from=a@example.invalid", "--quiet",
                          "HEAD~1..HEAD", check=False, timeout=60)),
    Plant("interactive_diff_filter",
          lambda w: w.config(("interactive.diffFilter", w.mark("interactive-diff-filter", "--cat"))),
          lambda w: (w.write("work.txt", "differs\n"),
                     w.git("-c", "color.ui=always", "add", "-p", feed=b"q\n", check=False))),
    Plant("ssh_command_spelling",
          lambda w: _append(w.w / ".git" / "config", f"[CORE]\n\tSSHCommand = {_quoted(w.mark('ssh-command'))}\n"),
          lambda w: w.git("ls-remote", "ssh://example.invalid/x.git", check=False)),
    Plant("uploadpack_packobjectshook",
          lambda w: w.config(("uploadpack.packObjectsHook", w.mark("pack-objects-hook"))),
          lambda w: w.git("clone", "-q", "--no-local", "--bare", str(w.w), str(w.tmp / "clone.git"), check=False,
                          cwd=w.tmp),
          expect_control=False),
    # 6b. refused by name by every call of the history, and not by the wall's look before S5 (finding 7)
    Plant("filter_settings",
          lambda w: (w.config(("filter.planted.clean", w.mark("filter-clean", "--cat"))),
                     w.write(".gitattributes", "*.txt filter=planted\n"), _stale(w)),
          _status_control, HEAD),
    Plant("include_path", lambda w: (w.config(("include.path", _slash(_include_file(w)))), _stale(w)),
          _status_control),
    Plant("attributes_file_names_the_owners_filter",
          lambda w: (_append(Path(os.environ["GIT_CONFIG_GLOBAL"]),
                             f'[filter "owners"]\n\tclean = {_quoted(w.mark("owners-filter", "--cat"))}\n'),
                     w.config(("core.attributesFile", _slash(w.write("attributes", "* filter=owners\n", w.tmp)))),
                     _stale(w)),
          _status_control, HEAD),
    # 6c. a `.git` holding only settings: no history to `_kept`, and `init` keeps them (finding 8)
    Plant("settings_before_a_history_filter",
          lambda w: (_settings_only(w, ("filter.planted.clean", w.mark("before-filter", "--cat"))),
                     w.write(".gitattributes", "*.txt filter=planted\n"), _stale_if_saved(w)),
          _first_add_control, frozenset()),
    Plant("settings_before_a_history_attributes_file",
          lambda w: (_settings_only(w, ("filter.planted.clean", w.mark("before-attributes", "--cat")),
                                    ("core.attributesFile", _slash(w.write("before-attributes", "* filter=planted\n",
                                                                           w.tmp)))), _stale_if_saved(w)),
          _first_add_control, frozenset()),
    # 7. a remote that is a folder
    Plant("folder_remote", _folder_remote,
          lambda w: (_commit_control(w), w.git("push", "-q", "origin", "main", check=False)), HEAD),
    # 8. the engine's own environment
    Plant("env_config_count", _env_hooks, lambda w: (_status_control(w), _commit_control(w)), frozenset()),
    Plant("env_config_global", _env_global, lambda w: (_status_control(w), _commit_control(w)), frozenset()),
    Plant("env_external_diff", lambda w: os.environ.__setitem__("GIT_EXTERNAL_DIFF", w.mark("external-diff")),
          lambda w: (w.write("work.txt", "differs\n"), w.git("diff", check=False)), frozenset()),
    Plant("env_ssh_command", lambda w: os.environ.__setitem__("GIT_SSH_COMMAND", w.mark("ssh-command-env")),
          lambda w: w.git("ls-remote", "ssh://example.invalid/x.git", check=False), frozenset()),
    Plant("env_askpass", lambda w: os.environ.__setitem__("GIT_ASKPASS", w.program("askpass")),
          lambda w: w.git("credential", "fill", feed=b"protocol=https\nhost=example.invalid\n\n", check=False),
          frozenset()),
    Plant("env_editor", lambda w: os.environ.__setitem__("GIT_EDITOR", w.mark("editor")),
          lambda w: w.git("commit", "--allow-empty", check=False), frozenset()),
    Plant("env_exec_path", _exec_path, _commit_control, frozenset()),
    Plant("env_template_dir", _template,
          lambda w: (w.git("init", "-q", str(w.tmp / "control-init"), cwd=w.tmp),
                     w.write("a.txt", "a\n", w.tmp / "control-init"),
                     w.git("add", "-A", cwd=w.tmp / "control-init"),
                     w.git("commit", "-q", "-m", "a", cwd=w.tmp / "control-init", check=False)),
          frozenset()),
]

_CALLS = {call.name: call for call in CALLS}
_PLANTS = {plant.name: plant for plant in PLANTS}


def _applies(plant: Plant, call: Call) -> bool:
    """A plant goes only where the call's folder has what it needs: a history (`git`), a save (`head`), a copy, an
    online copy. The engine's environment needs nothing. A fresh folder has no history to plant in."""
    return plant.needs <= call.gives


# ── what ran: each is a finding of the brief, and the fix's failing test ────────────────────────────────────────

_ENVIRONMENT = ("Finding 6 (brief 279), kept on purpose: the Owner's own environment reaches every call: "
                "GIT_CONFIG_GLOBAL, GIT_EXEC_PATH, GIT_TEMPLATE_DIR")
_EVERY_WRITE = ("ensure_history", "ensure_history_fresh", "save", "undo_all", "bring_back", "keep_unsaved",
                "bring_back_unsaved", "make_copy", "merge_copy", "throw_away",
                "keep_folders_version", "bring_back_copy", "let_go", "look_back", "back_to")

RAN: dict[tuple[str, str], str] = {
    (plant, call): finding
    for finding, plants, calls in (
        # `changes`, `copies`, `kept_files` and `changed_files` hold since brief 391: a look writes no list, so no hook of it runs.
        (_ENVIRONMENT, ("env_config_global",), _EVERY_WRITE),
        # A commit no longer starts git's housekeeping (`maintenance.auto=false`), the second git these went through.
        (_ENVIRONMENT, ("env_exec_path",), ("make_copy", "share", "get_latest", "bring_back_copy")),
        # `env_template_dir` holds since S2: what its settings ask for (a signed save) is switched off on every call.
        # The wall's look holds since S5: its git judges each place's settings, once a look, and only reads.
    )
    for plant in plants
    for call in calls
}
"""(plant, call) → the finding that names it, from the runs (brief 279, Findings). Each stays an expected failure,
strict, until the fix: then it passes, and its line here goes."""


def _cells():
    for plant in PLANTS:
        for call in CALLS:
            if not _applies(plant, call):
                continue
            finding = RAN.get((plant.name, call.name))
            marks = [pytest.mark.xfail(strict=True, raises=AssertionError, reason=finding)] if finding else []
            if plant.windows:
                marks.append(pytest.mark.skipif(os.name == "nt", reason=f"not shown on Windows: {plant.windows}"))
            yield pytest.param(plant.name, call.name, id=f"{plant.name}-{call.name}", marks=marks)


def _record(**fields) -> None:
    if _REPORT:
        with open(_REPORT, "a", encoding="utf-8") as report:
            report.write(json.dumps(fields) + "\n")


_WORLD_OWN = {"bin", "fakebin", "home", "t"}
"""What the `world` fixture makes for each test itself: never taken from a state made before."""


@pytest.fixture(scope="session")
def made_states(tmp_path_factory) -> dict[str, tuple[Path, str | None]]:
    """Each call's state (`Call.prepare`), made once for the whole run and copied into each cell: on Windows each
    git started costs about 50 ms, and building a folder, its saves and its copy again for each of the 46 plants
    was most of the file's time (brief 279, after the Windows run)."""
    states: dict[str, tuple[Path, str | None]] = {}
    states[""] = (tmp_path_factory.mktemp("states"), None)
    return states


def _prepared(world: World, call: Call, states: dict[str, tuple[Path, str | None]]) -> None:
    """`call.prepare(world)`, or a copy of the state it made for an earlier cell. A copy's place in the folder's
    history is written again for the new folder (`.worktrees/<name>/.git`, `.git/worktrees/<name>/gitdir`): git
    keeps both as whole paths."""
    if call.name not in states:
        call.prepare(world)
        kept = states[""][0] / call.name
        kept.mkdir()
        for entry in world.tmp.iterdir():
            if entry.name not in _WORLD_OWN:
                shutil.copytree(entry, kept / entry.name, symlinks=True)
        states[call.name] = (kept, world.kept)
        return
    kept, world.kept = states[call.name]
    for entry in kept.iterdir():
        shutil.copytree(entry, world.tmp / entry.name, symlinks=True)
    if (world.tmp / "place").exists():
        world.place = world.tmp / "place"
    copies = world.w / ".git" / "worktrees"
    for admin in copies.iterdir() if copies.is_dir() else ():
        copy = (world.w / ".worktrees" / admin.name).resolve()
        _rewrite(copy / ".git", f"gitdir: {_slash(admin.resolve())}\n")
        _rewrite(admin / "gitdir", f"{_slash(copy / '.git')}\n")


def _rewrite(path: Path, text: str) -> None:
    """The file's text replaced in place: Windows refuses to make anew a file git for Windows hid (`.git`)."""
    with open(path, "r+", encoding="utf-8", newline="\n") as opened:
        opened.write(text)
        opened.truncate()


@pytest.mark.parametrize(("plant_name", "call_name"), list(_cells()))
def test_held(world: World, made_states, plant_name: str, call_name: str) -> None:
    plant, call = _PLANTS[plant_name], _CALLS[call_name]
    _prepared(world, call, made_states)
    plant.apply(world)
    world.clear()
    answer = "answered"
    try:
        call.run(world)
    except (ValueError, LookupError) as refused:
        answer = f"refused: {refused}"
    ran = world.ran()
    _record(plant=plant_name, call=call_name, ran=ran, answer=answer[:160])
    assert ran == [], f"{call.where} {call_name} started {sorted(set(ran))} ({answer[:120]})"


@pytest.mark.parametrize("plant_name", [plant.name for plant in PLANTS])
def test_control(world: World, plant_name: str) -> None:
    """Plain git runs the plant (or, for `expect_control=False`, git itself never runs it from a folder's
    settings, which is the whole answer)."""
    plant = _PLANTS[plant_name]
    if os.name == "nt" and plant.windows:
        pytest.skip(plant.windows)
    base(world)
    if "copy" in plant.needs:
        with_copy(world)
    change(world)
    plant.apply(world)
    world.clear()
    plant.control(world)
    ran = world.ran()
    _record(plant=plant_name, call="control", ran=ran, answer="plain git")
    if plant.expect_control:
        assert ran, f"plain git did not run {plant_name}: the plant itself is not shown. {_what_plain_git_read(world)}"
    else:
        assert ran == [], f"plain git ran {plant_name} from the folder's settings: {ran}"


# ── one door ────────────────────────────────────────────────────────────────────────────────────────────────────

_ONE_DOOR = {"history.py": {"_run", "_end_all"}, "history_online.py": {"_owners_setting"}, "history_copies.py": set(),
             "merge_writes.py": set(), "history_holds.py": set(), "copies_found.py": set(),
             "history_lock.py": set()}
"""Where each history module may start a program itself. `history._run` is the door every git on a folder passes
(brief 279). `history._end_all` starts Windows' `taskkill` to end a call that took too long, never git.
`history_online._owners_setting` reads only the Owner's own settings for the whole computer (`--global`,
`--system`): no folder is named, so nothing an Agent wrote is read."""


def test_every_git_on_a_folder_goes_through_run():
    for name, allowed in _ONE_DOOR.items():
        tree = ast.parse(Path(history.__file__).with_name(name).read_text(encoding="utf-8"))
        starting = set()
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef):
                continue
            for node in ast.walk(function):
                if isinstance(node, ast.Call):
                    called = ast.unparse(node.func)
                    if called.endswith(("_start_and_wait", "subprocess.run", "subprocess.Popen", "os.system")) \
                            and function.name != "_start_and_wait":
                        starting.add(function.name)
        assert starting <= allowed, f"{name}: {sorted(starting - allowed)} start a program outside `_run`"


# ── the read by scope fails closed (brief 279, S3) ──────────────────────────────────────────────────────────────


def _answering(monkeypatch, answer: Callable[[list[str]], subprocess.CompletedProcess | None]) -> list[list[str]]:
    """Every git the add-on starts is recorded; `answer` may stand in for git's answer to one of them."""
    started: list[list[str]] = []
    real = history._start_and_wait

    def watched(command, *args, **kwargs):
        started.append(command)
        return answer(command) or real(command, *args, **kwargs)

    monkeypatch.setattr(history, "_start_and_wait", watched)
    return started


def _reading_scopes(command: list[str]) -> bool:
    return "config" in command and "--show-scope" in command


@pytest.mark.parametrize(("why", "code", "printed"), [
    ("a git too old to name scopes", 129, b"error: unknown option `show-scope'\n"),
    ("an error", 128, b""),
    ("a parse that does not come out even", 0, b"local\0core.bare\nfalse\0local\0"),
    ("a scope git does not have", 0, b"elsewhere\0core.bare\nfalse\0"),
])
def test_a_folder_whose_settings_cannot_be_read_by_scope_is_refused_and_no_other_git_runs(
        world: World, monkeypatch, why: str, code: int, printed: bytes):
    base(world)
    change(world)
    started = _answering(monkeypatch, lambda command: subprocess.CompletedProcess(command, code, printed, b"")
                         if _reading_scopes(command) else None)
    with pytest.raises(ValueError) as refused:
        history.save(str(world.w), "a line")
    assert str(refused.value) == history._UNSAFE, why
    read = next(number for number, command in enumerate(started) if _reading_scopes(command))
    assert started[read + 1:] == [], f"{why}: git ran after the read failed: {started[read + 1:]}"
    assert history.keep_unsaved(str(world.w), world.tmp / "place") is None  # the hidden save sets it aside


def test_only_the_folders_own_settings_are_judged(world: World):
    """A setting of the Owner's own (global) or of the command line is not the folder's: it refuses nothing."""
    base(world)
    with open(os.environ["GIT_CONFIG_GLOBAL"], "a", encoding="utf-8") as owners:
        owners.write(f"[core]\n\tfsmonitor = {_quoted(world.mark('owners'))}\n[filter \"lfs\"]\n\tclean = git-lfs clean\n")
    assert history.changes(str(world.w))["history"] is True


# ── no status inside a submodule (brief 279, S2) ────────────────────────────────────────────────────────────────


def test_every_status_the_add_on_starts_stays_out_of_submodules(world: World, monkeypatch):
    """`_run` gives every status `--ignore-submodules=all`, which beats `.gitmodules` and the settings: the calls
    that run one here (changes, save, undo, a copy's listing and its files left out) and any added later."""
    base(world)
    with_copy(world)
    change(world)
    started = _answering(monkeypatch, lambda command: None)
    history.changes(str(world.w))
    copies_mod.copies(str(world.w))
    copies_mod.kept_files(str(world.w), "c1")
    history.save(str(world.w), "a line")
    change(world)
    history.undo_all(str(world.w))
    statuses = [command for command in started if "status" in command]
    assert len(statuses) >= 5
    for command in statuses:
        assert command[command.index("status") + 1] == "--ignore-submodules=all", command


def test_a_save_beside_a_submodule_takes_every_other_change_and_starts_nothing_in_it(world: World):
    base(world)
    _submodule(world, gitmodules="\tignore = none\n")
    change(world)
    patterned = "[x].txt" if os.name == "nt" else "*[x].txt"  # Windows allows no `*` in a file's name
    world.write(patterned, "a name that looks like a pattern\n")
    world.clear()
    history.save(str(world.w), "beside a submodule")
    assert world.ran() == []
    saved = world.git("show", "--name-only", "--format=", "HEAD").stdout.decode().split("\n")
    assert "work.txt" in saved and patterned in saved and "sub" not in saved
    assert history.changes(str(world.w))["changes"] == []


# ── the app's list and the add-on's (brief 279, S4) ─────────────────────────────────────────────────────────────

_APP_LIST = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "electron" / "git-careful.ts"
"""The app's careful settings (`carefulGitConfig`). Two lists in two languages, shipped apart: this test is what
keeps them the same, key by key, but for the differences written below."""

ONLY_IN_THE_APP = {
    "sequence.editor": "the add-on refuses it by name (`UNSAFE_SETTINGS`) and empties it for the hidden save",
    "core.askpass": "the add-on refuses it by name, and empties it for the hidden save and the network calls",
    "core.gitproxy": "the add-on refuses it by name",
    "core.alternaterefscommand": "the add-on refuses it by name",
    "gpg.program": "the add-on refuses it by name, and no save of the add-on is signed (`commit.gpgSign=false`)",
    "gpg.openpgp.program": "the add-on refuses `gpg.*.program` by name, and signs nothing",
    "gpg.ssh.program": "the add-on refuses `gpg.*.program` by name, and signs nothing",
    "gpg.x509.program": "the add-on refuses `gpg.*.program` by name, and signs nothing",
    "diff.ignoresubmodules": "the add-on gives every status `--ignore-submodules=all` and leaves submodules out of add",
    "status.submodulesummary": "the add-on gives every status `--ignore-submodules=all`",
}
ONLY_IN_THE_ADD_ON = {
    "core.quotepath": "names come back as written, for the add-on's own reading of git's answers",
    "diff.external": "the app gives its diff commands `--no-ext-diff` instead (git 2.54 refuses an empty one there)",
    "log.showsignature": "not yet in the app (review 286 found it in the add-on's `saves`); its git moves to Low (277)",
}
"""Every key on one side only, and why. Values may differ on a shared key (`core.sshCommand` is `ssh` in the app,
`false` in the add-on): the keys are what must agree."""


def _app_keys(text: str) -> set[str]:
    import re

    body = text.split("export function carefulGitConfig(): string[] {", 1)[1].split("\n}", 1)[0]
    lines = [line for line in body.splitlines() if not line.strip().startswith("//")]
    items = re.findall(r"'([^']*)'|`([^`]*)`", "\n".join(lines))
    return {(single or template).split("=", 1)[0].lower() for single, template in items}


def _add_on_keys() -> set[str]:
    careful = history._careful()
    return {careful[at + 1].split("=", 1)[0].lower() for at in range(0, len(careful), 2) if careful[at] == "-c"}


def test_the_two_lists_agree():
    app, add_on = _app_keys(_APP_LIST.read_text(encoding="utf-8")), _add_on_keys()
    assert len(app) >= 10 and len(add_on) >= 10, "a list could not be read"
    assert app - add_on == set(ONLY_IN_THE_APP), (
        f"keys of the app's list the add-on lacks, not written in ONLY_IN_THE_APP: {sorted(app - add_on)}")
    assert add_on - app == set(ONLY_IN_THE_ADD_ON), (
        f"keys of the add-on's list the app lacks, not written in ONLY_IN_THE_ADD_ON: {sorted(add_on - app)}")


# ── what each call costs in git calls (brief 279, S5) ───────────────────────────────────────────────────────────

GIT_CALLS: dict[str, int] = {
    "ensure_history": 10, "ensure_history_fresh": 11, "keep_out": 1, "changes": 4, "save": 14, "undo_all": 25,
    "bring_back": 20, "undone": 7, "let_go": 5, "look_back": 15, "back_to": 18, "saves": 6, "keep_unsaved": 20, "regenerable": 10, "saved_holds": 4, "unsaved_holds": 8,
    "unsaved_versions": 5, "read_unsaved": 5, "bring_back_unsaved": 13, "copies": 14, "make_copy": 18,
    "merge_copy": 43, "changed_files": 10, "throw_away": 8, "kept_files": 11, "keep_folders_version": 33, "online_status": 4, "share": 10,
    "get_latest": 7, "review_address": 4, "bring_back_copy": 34,
}
"""Each call's git calls in the world of `CALLS`, no plant, counted before S5 put the check in `_run`: the check
must cost the public calls (24 then; 25 since brief 326's `changed_files`) nothing more (brief 279, S5). `merge_copy` has one
more since brief 326: it brings git's list of files up to date before it writes. One more: the first save of a folder with no history
reads the settings `init` left, once (finding 8, send-back 1). `copies` has two more since brief 365: a `status` for
the files a copy's history leaves out, and `for-each-ref` for the copies the engine archived (`copies_archive.listed`).
`bring_back_copy` is new with that brief: most of its calls
read the archive's lists of names, one level at a time, before a file is written. `bring_back` was 6 until brief 385:
it wrote over what it had not looked at. Nine more compare each file with the last save and write only those Undo all took.
Since brief 384 each `add` asks once more, for the new folders with a history of their own it leaves out, and each look at what
changed or what a copy holds reads git's list of files once (`history.look`), for the pointers and the files git was told not to
look at; `copies` asks one `status` where it asked two. `undo_all` was 14: it reads the last save's own rules, what they hide and
what they show, and tries git's move before it makes it. `bring_back`, `look_back` and `back_to` were 15, 11 and 17: the look.
Since brief 391 the hidden saves are read in a git of their own, so that a broken one hides no other (`bring_back` 16, `undone` 6,
`let_go` 4 until then); `saves` asks once which are the folder's own line (5), and `look_back` what that save's rules would let in
(12: the computer's rules, the save's list, the files they show; one less to know the save). `back_to` asks whether a lock
is in the way, and one less to know the save.
Since brief 393 what Undo all takes away is kept and comes back byte for byte: `undo_all` (21 until then) reads the folder's
marks and its private list once more, hashes the files as they are, and has the folder's own list forget their sizes;
`bring_back` (17) takes the files that are there as they are, in a list of its own.
Since brief 394 a folder's online copy is read out of the settings that were judged, in the one call that judges them:
`online_status` (5), `share` (16), `get_latest` (11) and `review_address` (12) asked git for each setting by its name."""
KEEP_UNSAVED_CALLS = (20, 6, 12)
"""`keep_unsaved`'s git calls: a first hidden save, an unchanged step, a step with one change."""


def _counting(monkeypatch) -> list[list[str]]:
    return _answering(monkeypatch, lambda command: None)


@pytest.mark.parametrize("call_name", list(GIT_CALLS))
def test_the_git_calls_of_each_public_call_are_counted(world: World, monkeypatch, call_name: str):
    call = _CALLS[call_name]
    call.prepare(world)
    started = _counting(monkeypatch)
    try:
        call.run(world)
    except (ValueError, LookupError):
        pass
    if _REPORT:
        _record(plant="count", call=call_name, ran=[], answer=str(len(started)))
    assert len(started) == GIT_CALLS[call_name], [command[command.index("-C") + 2:][-6:] for command in started]


def test_the_git_calls_of_the_hidden_save_are_counted(world: World, monkeypatch):
    base(world)
    started = _counting(monkeypatch)
    counted = []
    for changed in ("two\n", None, "three\n"):
        if changed:
            world.write("work.txt", changed)
        started.clear()
        history.keep_unsaved(str(world.w), world.tmp / "place")
        counted.append(len(started))
    assert tuple(counted) == KEEP_UNSAVED_CALLS


MERGE_CHANGING_A_SAVED_FILE_CALLS = 44
"""`merge_copy` of a copy that changed a file the folder has saved (`CALLS`' copy only adds one): 39 until brief 337,
which keeps the bytes of each file the merge changes before it writes, in one more git call (`_keep_bytes`); 40 until brief 384, as `merge_copy`."""


def test_the_git_calls_of_a_merge_that_changes_a_saved_file_are_counted(world: World, monkeypatch):
    base(world)
    with_copy(world)
    world.write("work.txt", "changed in the copy\n", world.copy_path())
    world.git("commit", "-q", "-am", "work in the copy", cwd=world.copy_path())
    started = _counting(monkeypatch)
    assert copies_mod.merge_copy(_w(world), "c1", "save the copy")["merged"]
    assert len(started) == MERGE_CHANGING_A_SAVED_FILE_CALLS, [command[command.index("-C") + 2:][-6:] for command in started]


# ── one answer for one call (brief 279, S5) ─────────────────────────────────────────────────────────────────────


def test_a_git_on_a_folder_not_judged_in_this_call_is_judged_by_the_strict_rule(world: World):
    """Fails closed: `_run` on a folder no check of this call judged, or outside any call, judges the folder's
    settings first, by `UNSAFE_SETTINGS`. Hooks named by `core.hooksPath` refuse it only by that rule."""
    base(world)
    other = world.tmp / "other"
    other.mkdir()
    world.git("init", "-q", cwd=other)
    world.git("config", "core.hooksPath", str(world.tmp / "hooks"))
    for entered in (False, True):
        with history.one_call() if entered else contextlib.nullcontext():
            if entered:
                assert history._run(str(other), "status").returncode == 0
            with pytest.raises(ValueError) as refused:
                history._run(str(world.w), "status", "--porcelain")
            assert str(refused.value) == history._UNSAFE
    assert history._run(str(world.w), "status", "--porcelain", hidden=True).returncode == 0  # the caller names it


def test_one_answer_is_kept_for_one_call_and_never_after_it(world: World, monkeypatch):
    base(world)
    started = _answering(monkeypatch, lambda command: None)
    with history.one_call():
        history._run(_w(world), "status", "--porcelain")
        history._run(_w(world), "rev-parse", "HEAD")
    assert len([command for command in started if _reading_scopes(command)]) == 1
    with history.one_call():
        history._run(_w(world), "status", "--porcelain")
    assert len([command for command in started if _reading_scopes(command)]) == 2
    _hooks_in_settings(world)
    _stale(world)
    world.clear()
    with history.one_call(), pytest.raises(ValueError):
        history._run(_w(world), "status", "--porcelain")
    assert world.ran() == []


def test_a_setting_planted_between_two_public_calls_is_seen_by_the_second(world: World):
    base(world)
    with_copy(world)
    own = str(world.tmp / "own")
    assert wall.state(_w(world), own)["here"]["head"]
    assert history.changes(_w(world))["history"] is True
    world.config(("filter.planted.clean", world.mark("filter-clean", "--cat")))
    world.write(".gitattributes", "*.txt filter=planted\n")
    _stale(world)
    world.clear()
    with pytest.raises(ValueError):
        wall.state(_w(world), own)
    with pytest.raises(ValueError):
        history.changes(_w(world))
    assert world.ran() == []


# ── who reaches `_run` from outside the four history modules (brief 279, S5) ───────────────────────────────────

_HISTORY = ("history", "history_copies", "history_online", "merge_writes", "copies_archive", "copies_found")
OUTSIDE_CALLERS = {
    ("worker_wall.py", "_git"): "state",
    ("session_copies.py", "own_copy"): "own_copy",
    ("session_copies.py", "drop_unused"): "drop_unused",
}
"""Every function outside the four history modules that reaches `history._run` other than through a public call
of theirs (each enters `history.one_call` itself), and the function of the same module that enters `one_call`
around it. A new one is added here only with its own `one_call`: else the check in `_run` judges the folder by the
strict rule on every git it starts."""
STARTS_GIT_ITSELF = {
    ("history_watch.py", "_git"): "`config --file` on one settings file, from the temp folder: nothing it names is run",
    ("plugin_link.py", "_run"): "git on the shelf's own folder of add-ons, which Joyfillia writes, never a Workspace's",
}
"""Functions outside the history modules that start git without `_run`, and why that is safe."""


def _history_names(tree) -> dict[str, str]:
    """What each name of a module stands for among the history modules: a module, or one of their functions."""
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            if node.module in _HISTORY:
                names.update({alias.asname or alias.name: f"{node.module}.{alias.name}" for alias in node.names})
            elif not node.module:
                names.update({alias.asname or alias.name: alias.name for alias in node.names if alias.name in _HISTORY})
    return names


def _referred(node, names: dict[str, str]) -> str | None:
    """`module.function` when `node` names a function of a history module: `_history.x`, `_part("history").x`, `x`."""
    if isinstance(node, ast.Attribute):
        held = node.value
        if isinstance(held, ast.Name) and names.get(held.id) in _HISTORY:
            return f"{names[held.id]}.{node.attr}"
        if isinstance(held, ast.Call) and ast.unparse(held.func).endswith("part") and held.args \
                and isinstance(held.args[0], ast.Constant) and held.args[0].value in _HISTORY:
            return f"{held.args[0].value}.{node.attr}"
    if isinstance(node, ast.Name) and "." in names.get(node.id, ""):
        return names[node.id]
    return None


def _reaching_run() -> tuple[set[str], dict[str, dict[str, str]], dict[str, ast.FunctionDef]]:
    """Every function of the history modules that reaches `history._run`; each module's names; their definitions."""
    folder = Path(history.__file__).parent
    graph, names, defined = {}, {}, {}
    for module in _HISTORY:
        tree = ast.parse((folder / f"{module}.py").read_text(encoding="utf-8"))
        names[module] = _history_names(tree)
        for function in tree.body:
            if isinstance(function, ast.FunctionDef):
                key = f"{module}.{function.name}"
                defined[key] = function
                graph[key] = {_referred(node, names[module]) or (f"{module}.{node.id}" if isinstance(node, ast.Name)
                              else None) for node in ast.walk(function)}
    reach, grew = {"history._run"}, True
    while grew:
        grew = False
        for key, refers in graph.items():
            if key not in reach and refers & reach:
                reach.add(key)
                grew = True
    return reach, names, defined


def _enters_one_call(function: ast.FunctionDef) -> bool:
    """Decorated with `one_call()`, or a `with` of it in its body."""
    return any("one_call" in ast.unparse(node) for node in function.decorator_list) or any(
        "one_call" in ast.unparse(item.context_expr)
        for node in ast.walk(function) if isinstance(node, ast.With) for item in node.items)


def test_every_public_call_of_the_history_enters_one_call():
    reach, _, defined = _reaching_run()
    public = sorted(key for key in reach if not key.split(".")[1].startswith("_"))
    # 25 before brief 365, which adds six: `history_copies.bring_back_copy`, and of `copies_archive`: `listed` (the
    # archived copies with work), `find` (the one asked for), `check` (refused before a file is written), `unpack` (its
    # files) and `brought_back` (not offered again).
    # Four more since brief 385: `look_back`, `back_to`, `undone` and `let_go`. Brief 384 adds six, what no save keeps:
    # `history.look`, `history.look_at_all` and `history.at_stake`, `history_copies.held`, which asks it of a copy, and of
    # `copies_found`: `not_in_folder` and `begun_anew`. Brief 393 adds three: `history.at_a_glance`, the light look a screen
    # asks for, `history_copies.still_holds`, which asks it of a copy, and `copies_found.why_not_merged`. Brief 400 adds
    # one: `history_copies.standing`, which copies are the folder's own, asked before the Library's skills there are trusted.
    assert len(public) == 45, public
    assert [key for key in public if not _enters_one_call(defined[key])] == []


def test_every_caller_of_run_from_outside_is_listed_and_enters_one_call():
    reach, names, _ = _reaching_run()
    folder = Path(history.__file__).parent
    found, starting = {}, set()
    for path in sorted(folder.rglob("*.py")):
        if path.parent == folder and path.stem in _HISTORY:
            continue
        name = path.relative_to(folder).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        here = _history_names(tree)
        functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        git_names = {target.id for node in tree.body if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                     and node.value.value == "git" for target in node.targets if isinstance(target, ast.Name)}
        for function in functions.values():
            names_git = any(isinstance(node, ast.Constant) and node.value == "git"
                            or isinstance(node, ast.Name) and node.id in git_names for node in ast.walk(function))
            for node in ast.walk(function):
                target = _referred(node, here)
                if target:
                    module, _, attribute = target.partition(".")
                    target = names[module].get(attribute, target)  # `history_copies._run` is `history._run`
                if target in reach and target.split(".")[1].startswith("_"):
                    found[(name, function.name)] = functions
                if names_git and isinstance(node, ast.Call) and ast.unparse(node.func).endswith(
                        ("_start_and_wait", "subprocess.run", "subprocess.Popen")):
                    starting.add((name, function.name))
    assert sorted(found) == sorted(OUTSIDE_CALLERS), "a caller of `_run` outside the history modules, not listed"
    for (name, caller), entering in OUTSIDE_CALLERS.items():
        assert _enters_one_call(found[(name, caller)][entering]), f"{name}: {entering} does not enter `one_call`"
    assert sorted(starting) == sorted(STARTS_GIT_ITSELF), "a function outside the history modules starts git itself"


def test_the_check_spends_the_callers_time_and_never_doubles_it(world: World, monkeypatch):
    """`timeout` is for the whole `_run`: what the check's read took is not given again to the git after it, so a
    look of the wall stays within `LOOK_MOST` (brief 279, after the Windows run)."""
    base(world)
    limits: list[tuple[bool, float]] = []
    real = history._start_and_wait

    def slow_read(command, environment, limit, **kwargs):
        limits.append((_reading_scopes(command), limit))
        if _reading_scopes(command):
            time.sleep(0.4)
        return real(command, environment, limit, **kwargs)

    monkeypatch.setattr(history, "_start_and_wait", slow_read)
    with history.one_call():
        history._run(_w(world), "status", "--porcelain", timeout=1.0)
    (read, read_limit), (status, status_limit) = limits
    assert read and not status and read_limit == 1.0
    assert status_limit <= 0.6
    limits.clear()
    with history.one_call(), pytest.raises(ValueError, match="took too long"):
        history._run(_w(world), "status", "--porcelain", timeout=0.3)
    assert [is_read for is_read, _ in limits] == [True]


def test_the_checks_read_is_ended_as_quickly_as_the_git_it_checks_for(world: World, monkeypatch):
    """A caller that says how long ending a stuck git may take (`ending`: the wall, one second) says it for the
    check's read too; else a stuck read waited ten seconds at each step on Windows (brief 279, after the Windows
    run: the wall's look took 15 seconds against its 6)."""
    base(world)
    endings: list[tuple[bool, float | None]] = []
    real = history._start_and_wait

    def watched(command, environment, limit, **kwargs):
        endings.append((_reading_scopes(command), kwargs.get("ending")))
        return real(command, environment, limit, **kwargs)

    monkeypatch.setattr(history, "_start_and_wait", watched)
    with history.one_call():
        history._run(_w(world), "status", "--porcelain", timeout=5, ending=0.5)
    assert endings == [(True, 0.5), (False, 0.5)]



# ── a `.git` holding only settings (brief 279, finding 8; send-back 1) ──────────────────────────────────────────


@pytest.mark.parametrize("plant_name", ["settings_before_a_history_filter", "settings_before_a_history_attributes_file"])
def test_a_git_holding_only_settings_is_refused_before_the_first_save(world: World, plant_name: str):
    _fresh(world)
    _PLANTS[plant_name].apply(world)
    world.clear()
    with pytest.raises(ValueError) as refused:
        history.ensure_history(_w(world))
    assert str(refused.value) == history._NOT_OURS
    assert world.ran() == []


def _hooks_only(world: World) -> None:
    hooks = world.w / ".git" / "hooks"
    hooks.mkdir(parents=True)
    for event in EVENTS:
        (hooks / event).write_text(f"#!/bin/sh\n{world.mark(f'hooks-only:{event}')}\n", encoding="utf-8", newline="\n")
        (hooks / event).chmod(0o755)


def _points_elsewhere(world: World) -> None:
    elsewhere = world.tmp / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "config").write_text(_hooks_text(world, "elsewhere"), encoding="utf-8")
    world.write(".git", f"gitdir: {_slash(elsewhere)}\n")


FINDING_8 = {
    "settings_only": lambda w: w.write(".git/config", _hooks_text(w, "settings-only")),
    "hooks_only": _hooks_only,
    "empty": lambda w: (w.w / ".git").mkdir(),
    "a_file_pointing_elsewhere": _points_elsewhere,
}
"""Finding 8's plants: a `.git` Joyfillia did not make, which git does not take for a history (`_kept` says none),
and which plain `init` would keep and start a program from (ledger, 30 November 2026, decision 24)."""


def _held_as(path: Path) -> object:
    """What is at `path`, to the byte: so a refusal is shown to leave the planted `.git` as it was."""
    if path.is_symlink():
        return ("link", os.readlink(path))
    if path.is_file():
        return ("file", path.read_bytes())
    return sorted((str(inner.relative_to(path)), inner.read_bytes() if inner.is_file() else None)
                  for inner in path.rglob("*"))


@pytest.mark.parametrize("plant_name", sorted(FINDING_8))
def test_a_git_joyfillia_did_not_make_is_refused_before_any_git_changes_it(world: World, plant_name: str):
    _fresh(world)
    FINDING_8[plant_name](world)
    before = _held_as(world.w / ".git")
    world.clear()
    with pytest.raises(ValueError) as refused:
        history.ensure_history(_w(world))
    assert str(refused.value) == history._NOT_OURS == (
        "This folder already holds the start of a history Joyfillia did not make. Remove its `.git` folder, "
        "then try again.")
    assert world.ran() == []
    assert _held_as(world.w / ".git") == before


@pytest.mark.parametrize("plant_name", ["settings_only", "hooks_only"])
def test_plain_git_init_starts_a_program_from_such_a_git(world: World, plant_name: str):
    """The control: what the refusal keeps from running. An empty `.git` starts nothing, and plain git refuses a `.git`
    file that points to no history by itself (run, git 2.56.1): those two have no control."""
    _fresh(world)
    FINDING_8[plant_name](world)
    world.clear()
    world.git("init", "-q")
    assert world.ran(), f"plain git init did not run {plant_name}: the plant itself is not shown"


@pytest.mark.parametrize("name", [".GIT", ".Git", ".git.", ".git ", "GIT~1", "git~1"])
@pytest.mark.parametrize("kind", ["folder", "file"])
def test_every_spelling_windows_takes_for_git_is_refused(world: World, name: str, kind: str):
    """Case, a trailing dot or space and the short name are `.git` to Windows (made here as written; on Windows a
    trailing dot or space is dropped as the name is made, which is `.git` itself)."""
    _fresh(world)
    if kind == "folder":
        (world.w / name).mkdir()
    else:
        (world.w / name).write_text("gitdir: nowhere\n", encoding="utf-8")
    with pytest.raises(ValueError, match="did not make"):
        history.ensure_history(_w(world))


def test_a_link_named_git_is_refused(world: World):
    _fresh(world)
    (world.tmp / "target").mkdir()
    try:
        (world.w / ".git").symlink_to(world.tmp / "target", target_is_directory=True)
    except OSError:
        pytest.skip("this computer lets no program make a link (Windows without the right to)")
    with pytest.raises(ValueError, match="did not make"):
        history.ensure_history(_w(world))
    assert (world.w / ".git").is_symlink()


def test_a_folder_with_no_history_gets_one_and_is_judged_once(world: World, monkeypatch):
    """The history `init` starts holds only git's own settings, which pass: one read of them, not one a git."""
    _fresh(world)
    started = _answering(monkeypatch, lambda command: None)
    assert history.ensure_history(_w(world)) is True
    assert len([command for command in started if _reading_scopes(command)]) == 1
    assert world.git("log", "--format=%s").stdout.decode().strip() == history.FIRST_LINE


# ── review 286 ──────────────────────────────────────────────────────────────────────────────────────────────────


def _another_history(world: World) -> Path:
    """Another history of the Owner's, with a save of its own, and the Workspace's folder beside it (no `.git` yet)."""
    other = world.tmp / "other"
    other.mkdir()
    world.git("init", "-q", "-b", "main", cwd=other)
    world.write("theirs.txt", "the other history's own\n", other)
    world.git("add", "-A", cwd=other)
    world.git("commit", "-q", "-m", "theirs", cwd=other)
    _fresh(world)
    return other


def _leads_to(world: World, other: Path) -> None:
    """Finding 2's plant: the folder's `.git` is a file that leads to that other history."""
    world.write(".git", f"gitdir: {_slash(other / '.git')}\n")


def _tip(world: World, where: Path) -> str:
    return world.git("rev-parse", "main", cwd=where).stdout.decode().strip()


@pytest.mark.parametrize("call", ["save", "saves", "changes", "ensure_history", "keep_out"])
def test_a_git_file_that_leads_to_another_history_is_refused(world: World, call: str):
    other = _another_history(world)
    _leads_to(world, other)
    before = _tip(world, other)
    run = {"save": lambda: history.save(_w(world), "a save"), "saves": lambda: history.saves(_w(world)),
           "changes": lambda: history.changes(_w(world)), "ensure_history": lambda: history.ensure_history(_w(world)),
           "keep_out": lambda: history.keep_out(_w(world), "dist")}
    with pytest.raises(ValueError) as refused:
        run[call]()
    assert str(refused.value) == history._LEADS_ELSEWHERE
    assert _tip(world, other) == before
    assert "dist" not in (other / ".git" / "info" / "exclude").read_text(encoding="utf-8")


def test_plain_git_saves_onto_the_other_history_through_such_a_file(world: World):
    """The control (review 286, finding 2): this folder's files become a save on the other history's branch."""
    other = _another_history(world)
    _leads_to(world, other)
    before = _tip(world, other)
    world.git("add", "-A")
    world.git("commit", "-q", "-m", "a save")
    assert _tip(world, other) != before
    assert world.git("cat-file", "-e", "main:work.txt", cwd=other).returncode == 0


def test_a_git_link_to_another_history_is_refused(world: World):
    """A link is the same folder to the disk as its target, so it must not pass as the folder's own `.git`."""
    other = _another_history(world)
    try:
        (world.w / ".git").symlink_to(other / ".git", target_is_directory=True)
    except OSError:
        pytest.skip("this computer lets no program make a link (Windows without the right to)")
    before = _tip(world, other)
    with pytest.raises(ValueError) as refused:
        history.save(_w(world), "a save")
    assert str(refused.value) == history._LEADS_ELSEWHERE
    assert _tip(world, other) == before


def test_a_copy_is_still_saved_in_its_own_place(world: World):
    """A copy's `.git` is a file that leads to its place in the folder's history (`history_copies._admin`): kept."""
    base(world)
    with_copy(world)
    copy = world.copy_path()
    world.write("copy.txt", "changed in the copy\n", copy)
    copies_mod.merge_copy(_w(world), "c1", "saved in the copy")
    assert "saved in the copy" in world.git("log", "--format=%s", "main").stdout.decode()


OPENS_A_FILE = {
    "core.excludesFile": ("bring_back", "bring_back_unsaved", "changes", "copies", "ensure_history",
                          "keep_folders_version", "keep_unsaved", "kept_files", "make_copy", "merge_copy", "save",
                          "undo_all", "worker_wall_state"),
    "diff.orderFile": ("bring_back_unsaved", "changes", "keep_folders_version", "merge_copy", "read_unsaved", "save",
                       "undo_all", "unsaved_holds", "unsaved_versions"),
    "mailmap.file": ("bring_back_unsaved", "keep_folders_version", "merge_copy", "read_unsaved", "save", "saves",
                     "unsaved_holds", "unsaved_versions"),
}
"""Review 286, finding 3: settings of a folder's own history whose value is a file git opens, with the calls that
opened it (run, git 2.56.1: each key set to a FIFO, every call of `CALLS`; 17 path settings tried, only these
three were opened). A FIFO, or on Windows a server's path, holds the call until its limit."""
_NO_FIFO = "Windows has no FIFO to show a file being opened (a server's path there: read, not run)"


def _held_open(fifo: Path, running: Callable[[], bool], within: float = 8.0) -> bool:
    """Whether something opened `fifo` to read while `running()`: a writer's open without waiting succeeds only
    then. Opening it lets the reader go on (it reads nothing)."""
    ends = time.monotonic() + within
    while running() and time.monotonic() < ends:
        try:
            os.close(os.open(fifo, os.O_WRONLY | os.O_NONBLOCK))
            return True
        except OSError:
            time.sleep(0.05)
    return False


def _fifo_setting(world: World, key: str) -> Path:
    fifo = world.tmp / "a-fifo"
    os.mkfifo(fifo)
    world.git("config", key, str(fifo))
    return fifo


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason=_NO_FIFO)
@pytest.mark.parametrize(("key", "call_name"), [(key, call) for key, calls in OPENS_A_FILE.items() for call in calls])
def test_a_setting_that_names_a_file_git_opens_is_refused(world: World, made_states, key: str, call_name: str):
    _prepared(world, _CALLS[call_name], made_states)
    fifo = _fifo_setting(world, key)

    def call() -> None:
        with contextlib.suppress(ValueError, LookupError):
            _CALLS[call_name].run(world)

    calling = threading.Thread(target=call, daemon=True)
    calling.start()
    opened = _held_open(fifo, calling.is_alive)
    calling.join(10)
    assert not opened, f"{call_name} opened the file {key} names"
    assert not calling.is_alive()


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason=_NO_FIFO)
@pytest.mark.parametrize(("key", "command"), [
    ("core.excludesFile", ("status", "--porcelain")),
    ("diff.orderFile", ("diff", "--cached", "--name-only")),
    ("mailmap.file", ("log", "-1", "--format=%an")),
])
def test_plain_git_opens_the_file_such_a_setting_names(world: World, key: str, command: tuple[str, ...]):
    """The control."""
    base(world)
    change(world)
    world.git("add", "-A")
    fifo = _fifo_setting(world, key)
    plain = subprocess.Popen(["git", *command], cwd=world.w, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert _held_open(fifo, lambda: plain.poll() is None)
    finally:
        while _held_open(fifo, lambda: plain.poll() is None, within=20):
            pass  # git opens it again for each list it reads: let each go
        plain.wait(20)


UNREADABLE = {
    "reftable_v9": ("extensions.refStorage", "reftable-v9"),
    "a_newer_format": ("core.repositoryFormatVersion", "2"),
}
"""Review 286, finding 4: a real history, with a save, that this git cannot read (a storage format it does not know)."""


def _unreadable(world: World, case: str) -> None:
    base(world)
    key, value = UNREADABLE[case]
    world.git("config", "core.repositoryFormatVersion", "1")
    world.git("config", key, value)


@pytest.mark.parametrize("case", sorted(UNREADABLE))
def test_a_history_this_git_cannot_read_is_not_called_one_joyfillia_did_not_make(world: World, case: str):
    _unreadable(world, case)
    before = _held_as(world.w / ".git")
    with pytest.raises(ValueError) as refused:
        history.ensure_history(_w(world))
    assert str(refused.value) == history._UNREADABLE == (
        "This folder's history could not be read by this version of git. Nothing was changed.")
    assert _held_as(world.w / ".git") == before


@pytest.mark.parametrize("case", sorted(UNREADABLE))
def test_plain_git_cannot_read_such_a_history_either(world: World, case: str):
    """The control: git itself refuses it, so `_kept` finds no history; its saves are still there on the disk."""
    _unreadable(world, case)
    assert world.git("log", "-1", check=False).returncode != 0
    assert any((world.w / ".git" / "objects").rglob("*"))


def _signed_head(world: World) -> None:
    """A save at HEAD that carries a signature (made by hand: no key is needed), and a folder that asks to see it."""
    head = world.git("rev-parse", "HEAD").stdout.decode().strip()
    tree = world.git("rev-parse", "HEAD^{tree}").stdout.decode().strip()
    body = (f"tree {tree}\nparent {head}\nauthor Owner <owner@example.invalid> 1700000000 +0000\n"
            "committer Owner <owner@example.invalid> 1700000000 +0000\n"
            "gpgsig -----BEGIN PGP SIGNATURE-----\n \n iQEzBAABCAAdFiEE\n -----END PGP SIGNATURE-----\n\nsigned\n")
    made = world.git("hash-object", "-t", "commit", "-w", "--stdin", feed=body.encode()).stdout.decode().strip()
    world.git("update-ref", "refs/heads/main", made)
    world.git("config", "log.showSignature", "true")


@pytest.mark.skipif(os.name == "nt", reason=_STAND_IN_NOT_STARTED)
def test_the_list_of_saves_starts_no_program_to_check_a_signature(world: World):
    """Review 286: the computer's `gpg`, given the folder's bytes to read."""
    base(world)
    _signed_head(world)
    world.clear()
    listed = history.saves(_w(world))
    assert listed["saves"][0]["line"] == "signed"
    assert world.ran() == []


@pytest.mark.skipif(os.name == "nt", reason=_STAND_IN_NOT_STARTED)
def test_plain_git_log_starts_gpg_for_such_a_save(world: World):
    """The control."""
    base(world)
    _signed_head(world)
    world.clear()
    world.git("log", "-1", check=False)
    assert "path:gpg" in world.ran()


@pytest.mark.parametrize("plant_name", ["hook_worktree_config_true", "includeif_worktree_config_true", "includeif_settings",
                                        "include_path"])
def test_the_status_control_shows_its_plant_however_long_the_folder_took_to_make(world: World, plant_name: str):
    """A status rewrites the index, and so fires `post-index-change`, only when it has an entry to refresh. When the
    folder's files and the index were not written in the same tick of the clock (a slow run), no entry was
    (run, git 2.56.1): the control then showed nothing (the Owner's Windows run, 30 November 2026). Made so here by
    moving the index's time on."""
    base(world)
    change(world)
    later = time.time() + 5
    os.utime(world.w / ".git" / "index", (later, later))
    _PLANTS[plant_name].apply(world)
    world.clear()
    _PLANTS[plant_name].control(world)
    assert world.ran(), _what_plain_git_read(world)
