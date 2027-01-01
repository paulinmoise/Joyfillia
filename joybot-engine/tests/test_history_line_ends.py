"""Line ends (brief 393, K2): whatever `core.autocrlf` and `core.eol` say, and wherever they say it, every act that writes
files into a folder leaves the folder's own list in agreement with the disk, and what Undo all took away comes back byte
for byte.

Git for Windows sets `core.autocrlf=true` for the whole computer: a file saved with plain line ends is then written with
those of Windows, so its size on the disk is not the one it had. Every test runs on a temporary folder, with git's settings
for the person and for the computer pointed at temporary files, so the real ones are never read or changed.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
archive = part("copies_archive")
online = part("history_online")

ONLINE = "https://online.example/cakes.git"


def git(folder, *args) -> str:
    return subprocess.run(["git", "-c", "user.name=Frank", "-c", "user.email=frank@example.com", "-C", str(folder), *args],
                          capture_output=True, text=True, timeout=30, check=True).stdout


class Settings:
    """The three places a setting can stand: the computer's file, the person's, and the folder's own."""

    def __init__(self, tmp_path: Path, where: str, values: dict[str, str]) -> None:
        self.files = {"computer": tmp_path / "computer.gitconfig", "person": tmp_path / "person.gitconfig"}
        self.where, self.values = where, values
        for file in self.files.values():
            file.write_text("", encoding="utf-8")

    def stand(self, folder: Path) -> None:
        for name, value in self.values.items():
            place = ["--local"] if self.where == "folder" else ["--file", str(self.files[self.where])]
            git(folder, "config", *place, name, value)


@pytest.fixture(params=["computer", "person", "folder"])
def where(request) -> str:
    return request.param


@pytest.fixture(params=[{"core.autocrlf": "true"}, {"core.autocrlf": "input"}, {"core.eol": "crlf"}],
                ids=["autocrlf true", "autocrlf input", "eol crlf"])
def settings(request, where, tmp_path, monkeypatch) -> Settings:
    made = Settings(tmp_path, where, request.param)
    monkeypatch.delenv("GIT_CONFIG_NOSYSTEM", raising=False)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(made.files["computer"]))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(made.files["person"]))
    return made


FILES = {
    "plain.md": b"a\nb\n", "windows.md": b"a\r\nb\r\n", "mixed.md": b"a\r\nb\nc\n", "cake.png": b"\x89PNG\r\n\x1a\n\x00\x01\n",
    "site/kept.md": b"x\ny\n", "run.sh": b"#!/bin/sh\necho hi\n", "gone.md": b"g\r\nh\r\n", "ends only.md": b"q\nr\n",
}
WORK = {
    "plain.md": b"a\nb\nc\n", "windows.md": b"a\r\nb\r\nc\r\n", "mixed.md": b"a\r\nb\nc\nd\r\n", "cake.png": b"\x89PNG\r\n\x1a\n\x00\x02\n",
    "ends only.md": b"q\r\nr\r\n", "new plain.md": b"n\nm\n", "new windows.md": b"n\r\nm\r\n", "new mixed.md": b"n\r\nm\no\n",
    "new.png": b"\x89PNG\r\n\x1a\n\x00\x03\n", 'say "new"\n.md': b"odd\r\nname\n", '"quoted".md': b"odd\r\n",
}
if os.name == "nt":
    WORK = {name: held for name, held in WORK.items() if '"' not in name}


def write(folder: Path, files: dict[str, bytes]) -> None:
    for name, held in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(held)


def everything(folder: Path) -> dict[str, bytes]:
    found = {}
    for here, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if name not in (".git", ".worktrees")]
        for name in files:
            if name != ".git":
                found[(Path(here) / name).relative_to(folder).as_posix()] = (Path(here) / name).read_bytes()
    return found


def begun(tmp_path: Path, settings: Settings, *, when: str = "before") -> Path:
    """A folder with one save, made with the setting in its place, or before somebody set it."""
    folder = tmp_path / "Kigali Cakes"
    write(folder, FILES)
    git(folder, "init", "-q")
    if when == "before":
        settings.stand(folder)
    history.ensure_history(str(folder))
    if when == "after":
        settings.stand(folder)
    return folder


def changed(folder: Path) -> list[str]:
    return sorted(one["path"] for one in history._changes(str(folder)))  # a copy too, which `changes` does not take


def as_saved(held: bytes) -> bytes:
    return held.replace(b"\r\n", b"\n")


# ── Undo all, and "Bring them back" ──────────────────────────────────────────


@pytest.mark.parametrize("when", ["before", "after"])
def test_undo_all_ends_clean_and_what_it_took_comes_back_byte_for_byte(tmp_path, settings, when):
    folder = begun(tmp_path, settings, when=when)
    write(folder, WORK)
    (folder / "gone.md").unlink()
    before = everything(folder)

    kept = history.undo_all(str(folder))["kept"]

    assert changed(folder) == [] and git(folder, "status", "--porcelain") == ""
    now = everything(folder)
    assert set(now) == set(FILES) and all(as_saved(now[name]) == as_saved(FILES[name]) for name in FILES)
    assert now["cake.png"] == FILES["cake.png"]
    assert history.undo_all(str(folder)) == {"kept": None}  # nothing is left to undo
    copies.make_copy(str(folder), "pricing")

    history.bring_back(str(folder), kept)
    after = everything(folder)
    # Only its line ends had changed: no save knows that, so it was neither taken away nor written.
    assert {name: held for name, held in after.items() if before.get(name) != held} == {}
    assert set(after) == set(before)
    assert set(changed(folder)) >= {"plain.md", "windows.md", "new plain.md", "new windows.md", "gone.md"}

    again = history.undo_all(str(folder))["kept"]  # and once more, right after
    assert changed(folder) == []
    history.bring_back(str(folder), again)
    assert everything(folder) == before


def test_nothing_is_brought_back_while_the_historys_own_rules_would_change_its_bytes(tmp_path, settings):
    folder = begun(tmp_path, settings)
    write(folder, WORK)
    before = everything(folder)
    kept = history.undo_all(str(folder))["kept"]
    clean = everything(folder)
    rules = folder / ".git" / "info" / "attributes"
    rules.parent.mkdir(exist_ok=True)
    rules.write_bytes(b"* text eol=crlf\n")

    with pytest.raises(ValueError, match="brings nothing back until they are removed"):
        history.bring_back(str(folder), kept)
    assert everything(folder) == clean and [one["kept"] for one in history.undone(str(folder))["undone"]] == [kept]

    rules.write_bytes(b"# nothing\n")
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


def test_rules_far_down_a_long_file_are_rules_too(tmp_path, settings):
    folder = begun(tmp_path, settings)
    write(folder, WORK)
    kept = history.undo_all(str(folder))["kept"]
    rules = folder / ".git" / "info" / "attributes"
    rules.parent.mkdir(exist_ok=True)
    rules.write_bytes(b"# nothing to see\n" * 70_000 + b"* text eol=crlf\n")

    with pytest.raises(ValueError, match="brings nothing back until they are removed"):
        history.bring_back(str(folder), kept)


def test_what_was_kept_stays_kept_when_rules_came_while_it_was_written(tmp_path, settings, monkeypatch):
    folder = begun(tmp_path, settings)
    write(folder, WORK)
    kept = history.undo_all(str(folder))["kept"]
    rules, last_look = folder / ".git" / "info" / "attributes", history._back.refuse_in_the_way
    rules.parent.mkdir(exist_ok=True)

    looks = []
    # A file written in the same moment as git's list is read again by git, which then refuses by itself: also safe, but
    # not what is asked here.
    for name in everything(folder):
        os.utime(folder / name, (time.time() - 60,) * 2)

    def and_then_rules(*args):
        last_look(*args)
        looks.append(args)
        if len(looks) == 2:  # the last thing before the first byte
            rules.write_bytes(b"* text eol=crlf\n")

    monkeypatch.setattr(history._back, "refuse_in_the_way", and_then_rules)
    history.bring_back(str(folder), kept)

    assert len(looks) == 2
    assert [one["kept"] for one in history.undone(str(folder))["undone"]] == [kept]


def test_what_an_older_joyfillia_kept_comes_back_by_the_folders_settings_with_rules_or_without(tmp_path, settings, monkeypatch):
    folder = begun(tmp_path, settings)
    write(folder, {"new plain.md": b"n\nm\n"})
    monkeypatch.setattr(history, "_UNDONE_LINE", "Kept by Joyfillia before Undo all")
    kept = history.undo_all(str(folder))["kept"]
    rules = folder / ".git" / "info" / "attributes"
    rules.parent.mkdir(exist_ok=True)
    rules.write_bytes(b"*.png binary\n")

    history.bring_back(str(folder), kept)

    assert as_saved((folder / "new plain.md").read_bytes()) == b"n\nm\n"


def test_only_line_ends_changed_is_no_work_and_ends_clean(tmp_path, settings):
    folder = begun(tmp_path, settings)
    write(folder, {"ends only.md": WORK["ends only.md"]})
    history.undo_all(str(folder))
    assert changed(folder) == []
    assert as_saved((folder / "ends only.md").read_bytes()) == FILES["ends only.md"]
    assert len(history.undone(str(folder))["undone"]) <= 1


def test_a_setting_that_refuses_mixed_line_ends_does_not_stop_undo_all(tmp_path, where, monkeypatch):
    made = Settings(tmp_path, where, {"core.autocrlf": "true", "core.safecrlf": "true"})
    monkeypatch.delenv("GIT_CONFIG_NOSYSTEM", raising=False)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(made.files["computer"]))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(made.files["person"]))
    folder = begun(tmp_path, made, when="after")
    write(folder, WORK)
    before = everything(folder)
    kept = history.undo_all(str(folder))["kept"]
    assert changed(folder) == []
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


def test_a_file_whose_own_rule_names_its_line_ends_comes_back_byte_for_byte_too(tmp_path, settings):
    folder = begun(tmp_path, settings)
    write(folder, {".gitattributes": b"*.bat text eol=crlf\n*.sh text eol=lf\n*.md text=auto\n", "a.bat": b"one\n", "b.sh": b"one\n"})
    history.save(str(folder), "Rules for line ends")
    write(folder, {"a.bat": b"one\ntwo\r\n", "b.sh": b"one\r\ntwo\n", "c.bat": b"new\nmixed\r\n", "plain.md": b"a\r\nz\n"})
    before = everything(folder)
    kept = history.undo_all(str(folder))["kept"]
    assert changed(folder) == []
    history.bring_back(str(folder), kept)
    assert everything(folder) == before


def test_what_an_earlier_joyfillia_kept_still_comes_back_as_it_was_kept(tmp_path, settings):
    """Its hidden save holds what a save would hold, not the bytes of the disk: the folder's settings write it, as then."""
    folder = begun(tmp_path, settings)
    last = git(folder, "rev-parse", "HEAD").strip()
    write(folder, {"plain.md": b"a\nb\nearlier\n"})
    git(folder, "add", "-A")
    tree = git(folder, "write-tree").strip()
    kept = git(folder, "commit-tree", tree, "-p", last, "-m", "Kept by Joyfillia before Undo all").strip()
    git(folder, "update-ref", "refs/joyfillia/undone/20270101T000000000000Z", kept)
    git(folder, "reset", "-q", "--hard", last)
    history.bring_back(str(folder), kept)
    ends = b"\r\n" if settings.values.get("core.autocrlf") == "true" else b"\n"
    assert (folder / "plain.md").read_bytes() == b"a\nb\nearlier\n".replace(b"\n", ends)


@pytest.mark.skipif(os.name == "nt", reason="a file's right to run is Linux's")
def test_the_right_to_run_comes_back_with_the_bytes(tmp_path, settings):
    folder = begun(tmp_path, settings)
    write(folder, {"run.sh": b"#!/bin/sh\r\necho bye\n", "new.sh": b"#!/bin/sh\n"})
    for name in ("run.sh", "new.sh"):
        (folder / name).chmod(0o755)
    kept = history.undo_all(str(folder))["kept"]
    assert not os.access(folder / "run.sh", os.X_OK) and changed(folder) == []
    history.bring_back(str(folder), kept)
    assert all(os.access(folder / name, os.X_OK) for name in ("run.sh", "new.sh"))
    assert (folder / "run.sh").read_bytes() == b"#!/bin/sh\r\necho bye\n"


# ── the other places that write files ────────────────────────────────────────


def no_change_but(folder: Path, *names: str) -> None:
    assert changed(folder) == sorted(names)
    assert [line[3:].strip('"') for line in sorted(git(folder, "status", "--porcelain").splitlines(), key=lambda line: line[3:].strip('"'))
            ] == sorted(names)


@pytest.mark.parametrize("when", ["before", "after"])
def test_an_older_save_brought_back_shows_what_it_changed_and_undoes_clean(tmp_path, settings, when):
    folder = begun(tmp_path, settings, when=when)
    older = git(folder, "rev-parse", "HEAD").strip()
    write(folder, {"plain.md": WORK["plain.md"], "windows.md": WORK["windows.md"], "cake.png": WORK["cake.png"]})
    history.save(str(folder), "June")
    history.back_to(str(folder), older, history.look_back(str(folder), older)["seen"])
    no_change_but(folder, "cake.png", "plain.md", "windows.md")
    assert as_saved((folder / "plain.md").read_bytes()) == FILES["plain.md"]
    assert (folder / "cake.png").read_bytes() == FILES["cake.png"]
    history.undo_all(str(folder))
    no_change_but(folder)


@pytest.fixture
def worked(tmp_path, settings) -> tuple[Path, Path]:
    """A folder, and a copy of it in which a worker changed files of every kind."""
    folder = begun(tmp_path, settings)
    write(folder, {"plain.md": b"a\nb\n0\n"})
    history.undo_all(str(folder))
    copy = Path(copies.make_copy(str(folder), "pricing")["path"])
    write(copy, {name: held for name, held in WORK.items() if '"' not in name})
    return folder, copy


def test_a_merge_leaves_the_folder_clean(worked):
    folder, _ = worked
    assert copies.merge_copy(str(folder), "pricing", "The work")["removed"] is True
    no_change_but(folder)
    assert as_saved((folder / "plain.md").read_bytes()) == WORK["plain.md"]
    assert (folder / "cake.png").read_bytes() == WORK["cake.png"]


def test_keeping_the_folders_version_leaves_the_copy_clean(worked):
    folder, copy = worked
    write(folder, {"plain.md": b"mine\nmine\n", "windows.md": b"mine\r\n"})
    history.save(str(folder), "Mine")
    clash = copies.merge_copy(str(folder), "pricing", "The work")["clash"]
    assert sorted(one["path"] for one in clash) == ["plain.md", "windows.md"]
    copies.keep_folders_version(str(folder), "pricing", ["plain.md", "windows.md"])
    no_change_but(copy)
    assert as_saved((copy / "plain.md").read_bytes()) == b"mine\nmine\n"
    no_change_but(folder)


def test_get_the_latest_leaves_the_folder_clean(tmp_path, settings):
    folder = begun(tmp_path, settings)
    bare = tmp_path / "online.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, timeout=30)
    git(folder, "config", "--file", str(settings.files["person"]), f"url.{bare.as_posix()}.insteadOf", ONLINE)
    git(folder, "remote", "add", "origin", ONLINE)
    git(folder, "push", "-q", "-u", "origin", git(folder, "symbolic-ref", "--short", "HEAD").strip())
    other = tmp_path / "Other"
    subprocess.run(["git", "clone", "-q", ONLINE, str(other)], check=True, timeout=30)
    write(other, {"plain.md": WORK["plain.md"], "new windows.md": WORK["new windows.md"], "cake.png": WORK["cake.png"]})
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "From elsewhere")
    git(other, "push", "-q")
    assert online.get_latest(str(folder))["brought_in"] == 1
    no_change_but(folder)
    assert as_saved((folder / "plain.md").read_bytes()) == WORK["plain.md"]


def test_a_copy_the_engine_put_away_comes_back_with_its_bytes_and_its_own_changes_alone(worked, settings, tmp_path, monkeypatch):
    folder, copy = worked
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "engine-home"))
    from hermes_cli.worktree_ops import _prune_stale_worktrees

    place = folder / ".git" / "worktrees" / "pricing"
    (place / "locked").write_text(archive._OLD_LOCK + "\n", encoding="utf-8")
    before, then = everything(copy), time.time() - 360_000
    for one in [*copy.rglob("*"), *place.rglob("*"), copy]:
        os.utime(one, (then, then))
    _prune_stale_worktrees(str(folder))
    assert not copy.exists()

    [found] = copies.copies(str(folder))["archived"]
    copies.bring_back_copy(str(folder), found["id"])

    assert everything(copy) == before
    no_work = {"ends only.md"} if "core.autocrlf" in settings.values else set()  # else its line ends are a change
    no_change_but(copy, *(name for name in WORK if '"' not in name and name not in no_work))
    no_change_but(folder)
