"""A copy of a Workspace's folder for one worker, and merging it back.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import shutil
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
writes = part("merge_writes")
archive = part("copies_archive")
size = part("copies_size")


def git(folder, *args, check: bool = True, input_text: str | None = None) -> str:
    """git, run by the test itself, to look at what the module did."""
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=30, check=check,
                          input=input_text)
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
def kept(tmp_path):
    """A folder whose history is kept, with its first save."""
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>\n", encoding="utf-8")
    (made / "prices.md").write_text("Sponge 10\nCarrot 12\nLemon 14\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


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


def branches(folder) -> list[str]:
    return git(folder, "for-each-ref", "--format=%(refname)", "refs/heads/").split()


def names(folder) -> list[str]:
    return [one["name"] for one in copies.copies(str(folder))["copies"]]


def work_in(copy: str, path: str, text: str, line: str) -> None:
    """A worker's change in its copy, saved there, as the add-on saves in a copy: with the copy's place in the
    folder's history (`<folder>/.worktrees/<name>`; review 286)."""
    whole = Path(copy) / path
    whole.parent.mkdir(parents=True, exist_ok=True)
    whole.write_text(text, encoding="utf-8", newline="")
    history.save(copy, line, admin=copies._admin(str(Path(copy).parents[1]), copy))


# ── making a copy ─────────────────────────────────────────────────────────────


def test_a_copy_is_made_inside_the_folder_on_its_own_branch(kept):
    made = copies.make_copy(str(kept), "pricing")

    where = kept / ".worktrees" / "pricing"
    assert Path(made["path"]) == where.resolve() and where.is_dir()
    assert (where / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"
    assert "refs/heads/joyfillia/pricing" in branches(kept)
    assert names(kept) == ["pricing"]
    listed = copies.copies(str(kept))["copies"][0]
    assert listed["unmerged"] == 0 and listed["unsaved"] is False
    # The copy is not a change of the folder, and a save of the folder does not take it in.
    assert history.changes(str(kept))["changes"] == []
    assert "/.worktrees/" in (kept / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
    assert not (kept / ".gitignore").exists()
    # Locked, so a plain removal by anyone refuses it.
    assert "locked" in git(kept, "worktree", "list", "--porcelain")
    assert subprocess.run(["git", "-C", str(kept), "worktree", "remove", str(where)], capture_output=True, check=False).returncode != 0


def test_a_copy_is_refused_without_a_history_or_a_save(tmp_path):
    bare = tmp_path / "Plain"
    bare.mkdir()
    (bare / "a.txt").write_text("a", encoding="utf-8")
    with pytest.raises(ValueError, match="no history"):
        copies.make_copy(str(bare), "one")

    git(bare, "init", "-q")
    with pytest.raises(ValueError, match="no save"):
        copies.make_copy(str(bare), "one")
    assert not (bare / ".worktrees").exists()


def test_a_copy_is_refused_while_the_folder_has_unsaved_changes_unless_asked_to_save(kept):
    (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unsaved changes"):
        copies.make_copy(str(kept), "one")
    assert not (kept / ".worktrees").exists()
    assert not any("joyfillia" in one for one in branches(kept))

    made = copies.make_copy(str(kept), "one", line="New sponge price")
    assert (Path(made["path"]) / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert history.saves(str(kept))["saves"][0]["line"] == "New sponge price"


@pytest.mark.parametrize("name", ["-rf", "--output=x", "--help", "", "Big", "a/b", "..", "a" * 41, 7, None])
def test_a_name_that_could_be_read_as_an_option_or_a_path_is_refused(kept, name):
    with pytest.raises(ValueError, match="name"):
        copies.make_copy(str(kept), name)
    assert not (kept / ".worktrees").exists()
    assert not any("joyfillia" in one for one in branches(kept))
    assert git(kept, "worktree", "list", "--porcelain").count("worktree ") == 1


def test_two_copies_cannot_share_a_name(kept):
    copies.make_copy(str(kept), "one")
    with pytest.raises(ValueError, match="already"):
        copies.make_copy(str(kept), "one")
    assert names(kept) == ["one"]


# ── merging back ──────────────────────────────────────────────────────────────


def test_two_copies_that_change_different_files_both_merge_cleanly_and_are_removed(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    two = copies.make_copy(str(kept), "site")["path"]
    work_in(one, "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    work_in(two, "site/index.html", "<h1>Kigali Cakes</h1>\n", "Better title")

    first = copies.merge_copy(str(kept), "pricing")
    assert first["merged"] is True and first["removed"] is True
    second = copies.merge_copy(str(kept), "site")
    assert second["merged"] is True and second["removed"] is True

    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\nCarrot 12\nLemon 14\n"
    assert (kept / "site" / "index.html").read_text(encoding="utf-8") == "<h1>Kigali Cakes</h1>\n"
    assert git(kept, "status", "--porcelain") == ""
    lines = [save["line"] for save in history.saves(str(kept))["saves"]]
    assert lines[:2] == ["Merged the copy site", "Merged the copy pricing"]


def test_the_check_for_an_open_file_does_not_stop_the_merge(kept, monkeypatch):
    """Brief 326: moving a file aside and back to learn whether it is open changes its times on Linux (not its
    bytes). git then held the folder's list of files out of date and refused the write, about one merge in ten:
    whenever the move crossed a second. Here the times are moved by a whole second every time."""
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    checked = writes._in_use

    def checked_across_a_second(folder, changing):
        found = checked(folder, changing)
        for change in changing:
            here = Path(folder) / change["path"]
            if here.is_file():
                was = here.stat().st_mtime_ns
                os.utime(here, ns=(was - 2_000_000_000, was - 2_000_000_000))
        return found

    # A private patch: only here can the moment between the merge's check and its write be reached.
    monkeypatch.setattr(writes, "_in_use", checked_across_a_second)

    merged = copies.merge_copy(str(kept), "pricing")

    assert merged["merged"] is True and merged["removed"] is True
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\nCarrot 12\nLemon 14\n"
    assert git(kept, "status", "--porcelain") == ""


def test_a_merged_copy_is_gone_with_its_branch(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    copies.merge_copy(str(kept), "pricing")

    assert not Path(one).exists()
    assert not any("joyfillia" in branch for branch in branches(kept))
    assert names(kept) == []
    assert git(kept, "worktree", "list", "--porcelain").count("worktree ") == 1
    with pytest.raises(LookupError):
        copies.merge_copy(str(kept), "pricing")


def test_a_copy_with_nothing_new_is_removed_without_a_save(kept):
    copies.make_copy(str(kept), "idle")
    before = git(kept, "rev-parse", "HEAD")
    done = copies.merge_copy(str(kept), "idle")
    assert done["merged"] is True and done["removed"] is True
    assert git(kept, "rev-parse", "HEAD") == before and names(kept) == []


def test_file_names_that_look_like_options_merge_as_files(kept):
    one = copies.make_copy(str(kept), "odd")["path"]
    (Path(one) / "-rf").write_text("not an option\n", encoding="utf-8")
    (Path(one) / "--help").write_text("nor this\n", encoding="utf-8")
    history.save(one, "Odd names", admin=copies._admin(str(kept), one))

    assert copies.merge_copy(str(kept), "odd")["merged"] is True
    assert (kept / "-rf").read_text(encoding="utf-8") == "not an option\n"
    assert (kept / "--help").read_text(encoding="utf-8") == "nor this\n"
    assert (kept / "prices.md").exists() and git(kept, "status", "--porcelain") == ""


def test_a_merge_is_refused_while_the_folder_has_unsaved_changes(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    (kept / "notes.md").write_text("mine", encoding="utf-8")

    with pytest.raises(ValueError, match="unsaved changes"):
        copies.merge_copy(str(kept), "pricing")
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"
    assert names(kept) == ["pricing"]


def test_a_copy_with_unsaved_work_is_not_merged_or_removed_unless_asked_to_save_it(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    (Path(one) / "prices.md").write_text("Sponge 11\n", encoding="utf-8")

    with pytest.raises(ValueError, match="unsaved changes"):
        copies.merge_copy(str(kept), "pricing")
    assert (Path(one) / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert copies.copies(str(kept))["copies"][0]["unsaved"] is True

    assert copies.merge_copy(str(kept), "pricing", line="Sponge up")["merged"] is True
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"


# ── a clash ───────────────────────────────────────────────────────────────────


def as_it_is(folder) -> dict:
    """Everything a merge could change in the folder: every file's bytes, `git status`, the list of
    staged files, the last save, and any sign of a merge under way."""
    dot = Path(folder) / ".git"
    return {
        "files": everything(folder),
        "status": git(folder, "status", "--porcelain", "--untracked-files=all"),
        "index": (dot / "index").read_bytes(),
        "head": git(folder, "rev-parse", "HEAD"),
        "branch": git(folder, "symbolic-ref", "HEAD"),
        "merging": sorted(name for name in os.listdir(dot) if name.startswith(("MERGE", "AUTO_MERGE", "ORIG_HEAD"))),
    }


def two_copies_on_the_same_line(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    two = copies.make_copy(str(kept), "discount")["path"]
    work_in(one, "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    work_in(two, "prices.md", "Sponge 9\nCarrot 12\nLemon 14\n", "Sponge down")
    return one, two


def test_two_copies_on_the_same_lines_stop_at_the_second_and_leave_the_folder_exactly_as_before(kept):
    _, two = two_copies_on_the_same_line(kept)
    assert copies.merge_copy(str(kept), "pricing")["merged"] is True
    before = as_it_is(kept)

    stopped = copies.merge_copy(str(kept), "discount")

    assert stopped["merged"] is False and stopped["removed"] is False
    assert as_it_is(kept) == before
    assert before["status"] == "" and before["merging"] == []
    assert stopped["clash"] == [{
        "path": "prices.md",
        "folder": {"is": "text", "text": "Sponge 11\nCarrot 12\nLemon 14\n"},
        "copy": {"is": "text", "text": "Sponge 9\nCarrot 12\nLemon 14\n"},
    }]
    # The copy and its work are kept.
    assert names(kept) == ["discount"]
    assert copies.copies(str(kept))["copies"][0]["unmerged"] == 1
    assert (Path(two) / "prices.md").read_text(encoding="utf-8") == "Sponge 9\nCarrot 12\nLemon 14\n"


def test_a_clash_is_not_settled_by_the_folders_own_merge_rules(kept):
    # A rule that would quietly keep both sides, and git's memory of past clashes, both turned on.
    (kept / ".gitattributes").write_text("* merge=union\n", encoding="utf-8")
    history.save(str(kept), "Merge rules")
    git(kept, "config", "rerere.enabled", "true")
    git(kept, "config", "rerere.autoUpdate", "true")
    two_copies_on_the_same_line(kept)
    copies.merge_copy(str(kept), "pricing")
    before = as_it_is(kept)

    stopped = copies.merge_copy(str(kept), "discount")

    assert stopped["merged"] is False and [one["path"] for one in stopped["clash"]] == ["prices.md"]
    assert as_it_is(kept) == before


def test_a_clash_where_one_side_removed_the_file_says_so(kept):
    one = copies.make_copy(str(kept), "gone")["path"]
    two = copies.make_copy(str(kept), "kept")["path"]
    (Path(one) / "prices.md").unlink()
    history.save(one, "No prices", admin=copies._admin(str(kept), one))
    work_in(two, "prices.md", "Sponge 9\n", "Sponge down")
    copies.merge_copy(str(kept), "gone")

    stopped = copies.merge_copy(str(kept), "kept")
    assert stopped["clash"] == [{"path": "prices.md", "folder": {"is": "removed", "text": None},
                                 "copy": {"is": "text", "text": "Sponge 9\n"}}]
    assert not (kept / "prices.md").exists()


def test_a_merge_never_overwrites_a_file_the_folder_does_not_keep(kept):
    (kept / ".gitignore").write_text(".env\n", encoding="utf-8")
    history.save(str(kept), "Ignore keys")
    (kept / ".env").write_text("the Owner's own\n", encoding="utf-8")
    one = copies.make_copy(str(kept), "keys")["path"]
    (Path(one) / ".gitignore").write_text("", encoding="utf-8")
    work_in(one, ".env", "a worker's\n", "Keys file")
    before = as_it_is(kept)

    with pytest.raises(ValueError, match="in the way"):
        copies.merge_copy(str(kept), "keys")

    assert as_it_is(kept) == before
    assert (kept / ".env").read_text(encoding="utf-8") == "the Owner's own\n"
    assert names(kept) == ["keys"]


def test_a_merge_never_replaces_a_kept_out_file_that_stands_where_a_folder_must_go(kept):
    (kept / ".gitignore").write_text("build\n", encoding="utf-8")
    history.save(str(kept), "Ignore build")
    (kept / "build").write_text("the Owner's notes\n", encoding="utf-8")
    one = copies.make_copy(str(kept), "build")["path"]
    (Path(one) / ".gitignore").write_text("", encoding="utf-8")
    work_in(one, "build/out.txt", "made\n", "Build output")
    before = as_it_is(kept)

    with pytest.raises(ValueError, match="in the way"):
        copies.merge_copy(str(kept), "build")
    assert as_it_is(kept) == before


# ── keeping work safe ─────────────────────────────────────────────────────────


def test_an_unmerged_copy_is_still_listed_after_the_module_is_loaded_again(kept):
    import importlib

    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    (Path(one) / "draft.md").write_text("not saved yet", encoding="utf-8")

    again = importlib.reload(copies)
    listed = again.copies(str(kept))["copies"]
    assert [(c["name"], c["unmerged"], c["unsaved"]) for c in listed] == [("pricing", 1, True)]


@pytest.mark.parametrize("yes", [None, False, "yes", 1, "true"])
def test_throwing_a_copy_away_is_refused_without_an_explicit_yes(kept, yes):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    with pytest.raises(ValueError, match="yes"):
        copies.throw_away(str(kept), "pricing", yes)
    assert Path(one).is_dir() and names(kept) == ["pricing"]
    assert "refs/heads/joyfillia/pricing" in branches(kept)


def test_throwing_a_copy_away_with_the_yes_removes_it_and_its_branch_even_with_unsaved_work(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    (Path(one) / "draft.md").write_text("not saved yet", encoding="utf-8")
    before = everything(kept)

    assert copies.throw_away(str(kept), "pricing", True) == {"thrown_away": "pricing"}

    assert not Path(one).exists() and names(kept) == []
    assert not any("joyfillia" in branch for branch in branches(kept))
    assert everything(kept) == {path: held for path, held in before.items() if not path.startswith(".worktrees/")}
    with pytest.raises(LookupError):
        copies.throw_away(str(kept), "pricing", True)


# ── the threat note ───────────────────────────────────────────────────────────


def plant_hooks(folder, marker) -> None:
    """Hooks in the folder's history that would write `marker` if git ran them."""
    hooks = Path(folder) / ".git" / "hooks"
    hooks.mkdir(exist_ok=True)
    for name in ("post-checkout", "post-merge", "reference-transaction", "pre-commit", "post-commit", "post-rewrite", "pre-auto-gc"):
        hook = hooks / name
        hook.write_text(f"#!/bin/sh\necho {name} >> '{Path(marker).as_posix()}'\n", encoding="utf-8", newline="\n")
        hook.chmod(0o755)


def test_no_hook_of_the_shared_history_runs_when_copies_are_made_merged_or_thrown_away(kept, tmp_path):
    marker = tmp_path / "ran.txt"
    plant_hooks(kept, marker)

    one = copies.make_copy(str(kept), "pricing")["path"]
    two = copies.make_copy(str(kept), "site")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    work_in(two, "site/index.html", "<h1>New</h1>\n", "Title")
    copies.merge_copy(str(kept), "pricing")
    copies.merge_copy(str(kept), "site")
    copies.make_copy(str(kept), "spare")
    copies.throw_away(str(kept), "spare", True)
    assert not marker.exists()

    # The hooks are real: git run plainly does run them.
    git(kept, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "plain")
    assert marker.exists()


def test_a_copy_whose_own_settings_could_start_a_program_is_refused(kept, tmp_path):
    marker = tmp_path / "ran.txt"
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    git(kept, "config", "extensions.worktreeConfig", "true")
    git(kept, "config", "--worktree", "user.name", "Owner")  # the folder's own, harmless
    git(one, "config", "--worktree", "core.fsmonitor", f"echo x >> '{marker.as_posix()}'")

    for call in (lambda: copies.copies(str(kept)), lambda: copies.merge_copy(str(kept), "pricing"),
                 lambda: copies.throw_away(str(kept), "pricing", True)):
        with pytest.raises(ValueError, match="could start a program"):
            call()
    assert not marker.exists()
    assert Path(one).is_dir() and (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"


def test_a_filter_in_the_shared_settings_is_refused_before_a_copy_is_made_or_merged(kept, tmp_path):
    marker = tmp_path / "ran.txt"
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, ".gitattributes", "* filter=evil\n", "Attributes")
    git(kept, "config", "filter.evil.clean", f"echo x >> '{marker.as_posix()}'; cat")

    with pytest.raises(ValueError, match="could start a program"):
        copies.make_copy(str(kept), "other")
    with pytest.raises(ValueError, match="could start a program"):
        copies.merge_copy(str(kept), "pricing")
    assert not marker.exists() and not (kept / ".worktrees" / "other").exists()


def test_a_copy_whose_history_was_pointed_elsewhere_is_not_used(kept, tmp_path):
    other = tmp_path / "Other"
    other.mkdir()
    git(other, "init", "-q")
    one = copies.make_copy(str(kept), "pricing")["path"]
    with open(Path(one) / ".git", "r+", encoding="utf-8") as pointer:  # hidden on Windows: written in place
        pointer.write(f"gitdir: {(other / '.git').as_posix()}\n")
        pointer.truncate()

    listed = copies.copies(str(kept))["copies"]
    assert [(c["name"], c["usable"]) for c in listed] == [("pricing", False)]
    with pytest.raises(ValueError, match="no longer belongs"):
        copies.merge_copy(str(kept), "pricing")
    with pytest.raises(ValueError, match="no longer belongs"):
        copies.throw_away(str(kept), "pricing", True)
    assert git(other, "for-each-ref") == ""


def link_folder(link: Path, target: Path) -> bool:
    """A link from `link` to the folder `target`: a junction on Windows, else a symbolic link."""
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


def test_a_copy_is_never_made_outside_the_workspaces_folder(kept, tmp_path):
    outside = tmp_path / "Outside"
    outside.mkdir()
    if not link_folder(kept / ".worktrees", outside):
        pytest.skip("this computer allows no link to a folder")

    with pytest.raises(ValueError, match="outside"):
        copies.make_copy(str(kept), "pricing")
    assert list(outside.iterdir()) == []
    assert not any("joyfillia" in branch for branch in branches(kept))


def test_a_workspace_folder_that_is_itself_a_copy_makes_no_copies(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    with pytest.raises(ValueError, match="itself a copy"):
        copies.make_copy(one, "inner")
    assert not (Path(one) / ".worktrees").exists()


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being removed")
def test_a_merged_copy_that_cannot_be_removed_yet_is_kept_locked_and_said_so(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    with open(Path(one) / "prices.md", "rb"):
        done = copies.merge_copy(str(kept), "pricing")
    assert done["merged"] is True and done["removed"] is False and "could not be removed" in done["note"]
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert [(c["name"], c["unmerged"]) for c in copies.copies(str(kept))["copies"]] == [("pricing", 0)]
    assert "locked" in git(kept, "worktree", "list", "--porcelain")
    # Merging it again removes it.
    assert copies.merge_copy(str(kept), "pricing")["removed"] is True and names(kept) == []


# ── the doors ─────────────────────────────────────────────────────────────────


def load_api():
    """The web API file, imported by itself the way the engine imports it."""
    import importlib.util
    import sys

    from conftest import ADDON_DIR

    spec = importlib.util.spec_from_file_location("copies_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(load_api().router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def test_the_copy_doors_make_list_merge_and_throw_away(client, kept):
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}

    one = client.post("/folders/history/copies/make", json={**ask, "name": "pricing"}).json()["copy"]
    client.post("/folders/history/copies/make", json={**ask, "name": "spare"})
    work_in(one["path"], "prices.md", "Sponge 11\n", "Sponge up")
    listed = client.post("/folders/history/copies/list", json=ask).json()["copies"]
    assert [(c["name"], c["unmerged"]) for c in listed] == [("pricing", 1), ("spare", 0)]

    merged = client.post("/folders/history/copies/merge", json={**ask, "name": "pricing"}).json()
    assert merged["merged"] is True and merged["clash"] == []
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"

    refused = client.post("/folders/history/copies/throw-away", json={**ask, "name": "spare", "yes": "yes"})
    assert refused.status_code == 422 and "yes" in refused.json()["detail"]
    thrown = client.post("/folders/history/copies/throw-away", json={**ask, "name": "spare", "yes": True})
    assert thrown.json() == {"thrown_away": "spare"}
    assert client.post("/folders/history/copies/list", json=ask).json() == {"copies": []}


def test_the_copy_doors_refuse_what_is_not_a_workspaces_folder_or_not_a_good_name(client, kept):
    for door in ["make", "list", "merge", "throw-away"]:
        assert client.post(f"/folders/history/copies/{door}", json={"workspace_id": 999}).status_code == 404
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    for wrong in ["--output=x", "-rf", "../up", 5]:
        answer = client.post("/folders/history/copies/make", json={"workspace_id": made["id"], "name": wrong})
        assert answer.status_code == 422 and "name" in answer.json()["detail"]
    assert client.post("/folders/history/copies/merge", json={"workspace_id": made["id"], "name": "none"}).status_code == 404
    assert not (kept / ".worktrees").exists()


@pytest.fixture
def half_removed(monkeypatch):
    """The next removal of a copy's folder stops half-way: its `.git` file and the prices are gone, the rest is not."""
    whole = copies.system.remove_tree

    def stops(folder):
        monkeypatch.setattr(copies.system, "remove_tree", whole)
        os.unlink(Path(folder, ".git"))
        os.unlink(Path(folder, "prices.md"))
        stops.meanwhile()
        raise PermissionError("held open")

    stops.meanwhile = lambda: None
    monkeypatch.setattr(copies.system, "remove_tree", stops)
    return stops


def test_a_merged_copy_whose_removal_stops_half_way_is_whole_and_the_folder_keeps_what_was_typed_meanwhile(kept, half_removed):
    """Review 399: without the copy's `.git` file, git found the Workspace's history from there and reset the Workspace."""
    made = Path(copies.make_copy(str(kept), "pricing")["path"])
    work_in(str(made), "site/menu.html", "<p>Menu</p>\n", "The menu")
    half_removed.meanwhile = lambda: (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")

    done = copies.merge_copy(str(kept), "pricing")

    assert done["merged"] and not done["removed"] and "using its files" in done["note"]
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (made / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"
    assert copies._admin(str(kept), str(made)) is not None and names(kept) == ["pricing"]
    history.save(str(kept), "New prices")
    assert copies.merge_copy(str(kept), "pricing")["removed"] and not made.exists()


def test_a_copy_half_thrown_away_misses_no_file_and_can_be_thrown_away_again(kept, half_removed):
    """A file left missing would be a deletion, which a merge of the copy takes into the Workspace (review 399)."""
    made = Path(copies.make_copy(str(kept), "pricing")["path"])
    (made / "site" / "index.html").write_text("<h1>Not saved</h1>\n", encoding="utf-8")
    (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    with pytest.raises(ValueError, match="using its files"):
        copies.throw_away(str(kept), "pricing", True)
    assert (made / "prices.md").read_text(encoding="utf-8") == "Sponge 10\nCarrot 12\nLemon 14\n"
    assert (made / "site" / "index.html").read_text(encoding="utf-8") == "<h1>Not saved</h1>\n"
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    copies.throw_away(str(kept), "pricing", True)
    assert not made.exists() and names(kept) == []


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being removed")
def test_a_copy_in_use_is_not_thrown_away_and_stays_whole(kept):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    with open(Path(one) / "prices.md", "rb"):
        with pytest.raises(ValueError, match="using its files"):
            copies.throw_away(str(kept), "pricing", True)
    assert [(c["name"], c["unmerged"], c["usable"]) for c in copies.copies(str(kept))["copies"]] == [("pricing", 1, True)]
    assert "locked" in git(kept, "worktree", "list", "--porcelain")
    assert copies.throw_away(str(kept), "pricing", True) == {"thrown_away": "pricing"}


# ── send back 1: review 013's trials ──────────────────────────────────────────


def as_it_is_after_a_put_back(folder) -> dict:
    """What a put-back must restore: the files, what is staged, the last save, and `git status`. The
    raw bytes of git's own list of staged files may differ after it is written again."""
    state = as_it_is(folder)
    del state["index"]
    state["staged"] = git(folder, "ls-files", "-s")
    return state


def three_files_changed(kept):
    for name in ("a.txt", "b.txt", "c.txt"):
        (kept / name).write_text(f"{name} before\n", encoding="utf-8", newline="")
    history.save(str(kept), "Three files")
    one = copies.make_copy(str(kept), "three")["path"]
    for name in ("a.txt", "b.txt", "c.txt"):
        (Path(one) / name).write_text(f"{name} after\n", encoding="utf-8", newline="")
    history.save(one, "Three changed", admin=copies._admin(str(kept), one))
    return one


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being changed")
def test_finding_1_a_file_open_in_another_program_stops_the_merge_before_anything_is_written(kept):
    three_files_changed(kept)
    before = as_it_is(kept)
    with open(kept / "b.txt", "rb"):
        with pytest.raises(ValueError, match=r"open in another program: b\.txt"):
            copies.merge_copy(str(kept), "three")
    assert as_it_is(kept) == before
    assert names(kept) == ["three"]


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being changed")
def test_finding_1_a_merge_that_fails_after_writing_puts_the_folder_back(kept, monkeypatch):
    three_files_changed(kept)
    before = as_it_is_after_a_put_back(kept)
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)  # as if the file were opened after the check
    with open(kept / "b.txt", "rb"):
        with pytest.raises(ValueError, match="put back"):
            copies.merge_copy(str(kept), "three")
    assert as_it_is_after_a_put_back(kept) == before
    assert git(kept, "status", "--porcelain") == "" and names(kept) == ["three"]


def test_a_line_typed_while_the_merge_runs_is_never_put_back_over(kept, monkeypatch):
    """Brief 326: a line typed in the folder after the merge's look for unsaved changes and before its write. git
    refuses to write over it and writes nothing; the put-back once wrote the last save over it, and it was lost."""
    three_files_changed(kept)
    checked = writes._in_use

    def checked_then_typed(folder, changing):
        found = checked(folder, changing)
        (kept / "b.txt").write_text("b.txt before\nThe person's own line\n", encoding="utf-8", newline="")
        return found

    # A private patch: only here can the moment between the merge's check and its write be reached.
    monkeypatch.setattr(writes, "_in_use", checked_then_typed)
    saved = git(kept, "rev-parse", "HEAD")

    with pytest.raises(ValueError, match=r"b\.txt") as refused:
        copies.merge_copy(str(kept), "three")

    assert "Undo all" not in str(refused.value)
    assert (kept / "b.txt").read_text(encoding="utf-8") == "b.txt before\nThe person's own line\n"
    assert (kept / "a.txt").read_text(encoding="utf-8") == "a.txt before\n"
    assert (kept / "c.txt").read_text(encoding="utf-8") == "c.txt before\n"
    assert git(kept, "status", "--porcelain") == " M b.txt\n"
    assert git(kept, "rev-parse", "HEAD") == saved and names(kept) == ["three"]


# ── brief 337: a refused merge is put back whole, whatever git's line ends ─────


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being changed")
def test_review_336_a_merge_refused_at_the_second_file_under_autocrlf_leaves_no_file_merged(kept, monkeypatch):
    """Review 336's probe: `core.autocrlf=true` (git for Windows' own default), three files changed in a copy, the
    second held open while git writes. git writes the first and the third with CRLF; the put-back took them for the
    person's, left them merged and said they were "as you left them"."""
    git(kept, "config", "core.autocrlf", "true")
    three_files_changed(kept)
    before = everything(kept)
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)  # as if the file were opened after the check
    with open(kept / "b.txt", "rb"):
        with pytest.raises(ValueError) as refused:
            copies.merge_copy(str(kept), "three")
    assert "as you left" not in str(refused.value)
    assert everything(kept) == before
    assert git(kept, "status", "--porcelain") == "" and names(kept) == ["three"]


_LINE_ENDS = {
    # path: (before, after), each written as bytes, so the folder holds exactly these line ends
    "a/lf.txt": (b"one\ntwo\n", b"one\nTWO\n"),
    "b/held.txt": (b"one\r\ntwo\r\n", b"one\r\nTWO\r\n"),
    "c/crlf.txt": (b"one\r\ntwo\r\n", b"ONE\r\ntwo\r\n"),
    "c/mixed.txt": (b"one\r\ntwo\nthree\r\n", b"one\r\nTWO\nthree\r\n"),
    "c/no-end.txt": (b"one\ntwo", b"one\nTWO"),
    "d/eol.txt": (b"one\ntwo\n", b"one\nTWO\n"),
    "d/eol-crlf.txt": (b"one\r\ntwo\r\n", b"ONE\r\ntwo\r\n"),
    "gone.txt": (b"the merge removes me\r\n", None),
    "new/made.txt": (None, b"the merge makes me\n"),
}


def many_line_ends_changed(kept, setting: str) -> None:
    """Files with every kind of line end, saved under the folder's own `core.autocrlf` (set here, at the folder's
    level, so every machine meets the same), then changed in a copy: one removed, one made."""
    git(kept, "config", "core.autocrlf", setting)
    (kept / ".gitattributes").write_bytes(b"d/*.txt text eol=crlf\n")
    for path, (was, _) in _LINE_ENDS.items():
        if was is not None:
            (kept / path).parent.mkdir(parents=True, exist_ok=True)
            (kept / path).write_bytes(was)
    history.save(str(kept), "Line ends")
    one = Path(copies.make_copy(str(kept), "three")["path"])
    for path, (_, after) in _LINE_ENDS.items():
        if after is None:
            (one / path).unlink()
        else:
            (one / path).parent.mkdir(parents=True, exist_ok=True)
            (one / path).write_bytes(after)
    history.save(str(one), "Changed", admin=copies._admin(str(kept), str(one)))


@contextmanager
def held_from_git(path: Path):
    """A file git cannot replace: open, on Windows; in a folder that cannot be written, elsewhere."""
    if os.name == "nt":
        with open(path, "rb"):
            yield
        return
    os.chmod(path.parent, 0o555)
    try:
        yield
    finally:
        os.chmod(path.parent, 0o755)


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
@pytest.mark.parametrize("setting", ["true", "input", "false"])
def test_a_merge_refused_part_way_leaves_every_file_byte_for_byte_whatever_the_line_ends(kept, monkeypatch, setting):
    """Brief 337: git writes `a/lf.txt` (with its own line ends), cannot replace `b/held.txt`, and goes on. Every file
    comes back with the very bytes it had: LF, CRLF, mixed, no final new line, `eol` from `.gitattributes`; the file
    the merge made is gone and the one it removed is back. Nothing is called the person's."""
    many_line_ends_changed(kept, setting)
    before = everything(kept)
    assert git(kept, "status", "--porcelain") == ""
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)  # as if the file were opened after the check
    with held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match="put back as it was") as refused:
            copies.merge_copy(str(kept), "three")
    assert "as you left" not in str(refused.value)
    assert everything(kept) == before
    assert git(kept, "status", "--porcelain") == "" and names(kept) == ["three"]


def _type_a_line(path: Path) -> None:
    with open(path, "ab") as typed:
        typed.write(b"The person's own line\r\n")


def test_under_autocrlf_a_line_typed_before_the_write_is_kept_and_named_as_the_persons(kept, monkeypatch):
    """Brief 337: the line is typed after the check and before git writes, so git writes nothing. The typed file is
    named, and only it; the others keep their very bytes."""
    many_line_ends_changed(kept, "true")
    before = everything(kept)
    checked = writes._in_use

    def checked_then_typed(folder, changing):
        found = checked(folder, changing)
        _type_a_line(kept / "c" / "crlf.txt")
        return found

    monkeypatch.setattr(writes, "_in_use", checked_then_typed)  # private: the moment between check and write
    with pytest.raises(ValueError, match=r"as you left it: c/crlf\.txt\. Save or undo") as refused:
        copies.merge_copy(str(kept), "three")
    assert "Undo all" not in str(refused.value)
    before["c/crlf.txt"] += b"The person's own line\r\n"
    assert everything(kept) == before
    assert git(kept, "status", "--porcelain") == " M c/crlf.txt\n" and names(kept) == ["three"]


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
def test_under_autocrlf_a_line_typed_into_a_file_git_already_wrote_is_kept_and_the_rest_put_back(kept, monkeypatch):
    """Brief 337: git writes `a/lf.txt`, stops at the held file, and the person types into `a/lf.txt` before the
    put-back looks. That file is theirs now: left, and named as holding the merge's changes beside theirs (send-back 1,
    note 6 of review 338: never "Nothing was merged" for it); every other file is put back byte for byte."""
    many_line_ends_changed(kept, "true")
    before = everything(kept)
    looked = writes._as_they_are

    def typed_then_looked(folder, merged, changing):
        _type_a_line(kept / "a" / "lf.txt")
        return looked(folder, merged, changing)

    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    monkeypatch.setattr(writes, "_as_they_are", typed_then_looked)  # private: the moment between write and put-back
    with held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match=r"hold its changes beside yours: a/lf\.txt\. ") as refused:
            copies.merge_copy(str(kept), "three")
    assert "Nothing was merged" not in str(refused.value) and "as you left" not in str(refused.value)
    after = everything(kept)
    assert after.pop("a/lf.txt") == b"one\r\nTWO\r\nThe person's own line\r\n"  # the merge's lines, then theirs
    del before["a/lf.txt"]
    assert after == before
    assert git(kept, "status", "--porcelain") == " M a/lf.txt\n" and names(kept) == ["three"]


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
def test_a_file_the_put_back_cannot_write_is_named_and_nothing_is_called_unmerged(kept, monkeypatch):
    """Brief 337, the orchestrator's point 4: the file that stopped the merge is still held while the put-back runs,
    and a file git wrote is held too. The words name what could not be put back, by name, never "Nothing was merged",
    and call nothing the person's; every other file is put back."""
    many_line_ends_changed(kept, "true")
    before = everything(kept)
    looked = writes._as_they_are
    holding = ExitStack()

    def held_then_looked(folder, merged, changing):
        holding.enter_context(held_from_git(kept / "a" / "lf.txt"))
        return looked(folder, merged, changing)

    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    monkeypatch.setattr(writes, "_as_they_are", held_then_looked)  # private: the moment between write and put-back
    with holding, held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match=r"could not be put back as they were: a/lf\.txt\. Nothing else") as refused:
            copies.merge_copy(str(kept), "three")
    assert "Nothing was merged" not in str(refused.value) and "as you left" not in str(refused.value)
    after = everything(kept)
    assert after.pop("a/lf.txt") == b"one\r\nTWO\r\n"  # the merge's version, as git wrote it
    del before["a/lf.txt"]
    assert after == before


def test_a_file_left_aside_by_a_check_that_was_cut_short_stops_the_merge_in_words(kept):
    """Review 336, finding 2: a program stopped between `_in_use`'s two moves leaves `b.txt` at
    `b.txt.joyfillia-check`. The merge says which file, that nothing was merged, and what to do; it moves nothing."""
    three_files_changed(kept)
    os.rename(kept / "b.txt", kept / "b.txt.joyfillia-check")
    before = everything(kept)
    with pytest.raises(ValueError) as refused:
        copies.merge_copy(str(kept), "three")
    assert str(refused.value) == (
        "b.txt.joyfillia-check is a copy of b.txt left by a check that was cut short, so nothing was merged: "
        "rename it back to b.txt, or delete it, then merge again."
    )
    assert everything(kept) == before and names(kept) == ["three"]


def test_a_file_left_aside_beside_its_real_name_is_not_to_be_renamed_back(kept):
    """Send-back 1, note 6 of review 338: when `b.txt` is there too, renaming the copy back would replace it. The
    words say to compare the two and delete the copy."""
    three_files_changed(kept)
    (kept / "b.txt.joyfillia-check").write_bytes(b"b.txt before\n")
    before = everything(kept)
    with pytest.raises(ValueError) as refused:
        copies.merge_copy(str(kept), "three")
    assert str(refused.value) == (
        "b.txt.joyfillia-check is a copy of b.txt left by a check that was cut short, so nothing was merged. b.txt is "
        "there too: compare the two, keep what you need in b.txt, and delete b.txt.joyfillia-check, then merge again."
    )
    assert everything(kept) == before and names(kept) == ["three"]


@contextmanager
def locked_with_no_sharing(path: Path):
    """A file another program has open with no sharing at all: nobody else can read, write or remove it."""
    import ctypes
    from ctypes import wintypes

    create = ctypes.windll.kernel32.CreateFileW
    create.restype = wintypes.HANDLE
    handle = create(str(path), 0x80000000, 0, None, 3, 0x80, None)  # GENERIC_READ, no sharing, OPEN_EXISTING
    assert handle != wintypes.HANDLE(-1).value, ctypes.GetLastError()
    try:
        yield
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


@pytest.mark.skipif(os.name != "nt", reason="only Windows lets a program keep others from reading a file")
def test_a_file_the_put_back_cannot_read_is_named_as_not_put_back_and_never_as_the_persons(kept, monkeypatch):
    """Send-back 1, finding 2 of review 338: git writes `a/lf.txt`, a program then holds it with no sharing, so the
    put-back cannot read it. It is neither the merge's nor the person's: it is named as not put back. It changes the
    answer for no other file: every other one is put back byte for byte."""
    many_line_ends_changed(kept, "true")
    before = everything(kept)
    looked = writes._as_they_are
    holding = ExitStack()

    def locked_then_looked(folder, merged, changing):
        holding.enter_context(locked_with_no_sharing(kept / "a" / "lf.txt"))
        return looked(folder, merged, changing)

    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    monkeypatch.setattr(writes, "_as_they_are", locked_then_looked)  # private: the moment between write and put-back
    with holding, held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match=r"could not be put back as they were: a/lf\.txt\. Nothing else") as refused:
            copies.merge_copy(str(kept), "three")
    assert "Nothing was merged" not in str(refused.value) and "as you left" not in str(refused.value)
    after = everything(kept)
    assert after.pop("a/lf.txt") == b"one\r\nTWO\r\n"  # the merge's version, as git wrote it
    del before["a/lf.txt"]
    assert after == before


def link_changed(kept, symlinks: str) -> None:
    """A link `l` saved in the folder's history (to `a.txt`), changed in a copy (to `c.txt`), beside three files.
    `core.symlinks` is the folder's own: with `false`, git keeps a link as a plain file holding where it leads."""
    git(kept, "config", "core.symlinks", symlinks)
    git(kept, "config", "core.autocrlf", "true")
    for name in ("a.txt", "b/held.txt", "c.txt"):
        (kept / name).parent.mkdir(parents=True, exist_ok=True)
        (kept / name).write_bytes(f"{name} before\n".encode())
    target = git(kept, "hash-object", "-w", "--stdin", input_text="a.txt").strip()
    if symlinks == "true":
        os.symlink("a.txt", kept / "l")
    else:
        (kept / "l").write_bytes(b"a.txt")
    git(kept, "add", "a.txt", "b/held.txt", "c.txt")
    git(kept, "update-index", "--add", "--cacheinfo", f"120000,{target},l")
    git(kept, "-c", "user.name=A", "-c", "user.email=a@b", "commit", "-q", "-m", "A link")
    one = Path(copies.make_copy(str(kept), "three")["path"])
    for name in ("a.txt", "b/held.txt", "c.txt"):
        (one / name).write_bytes(f"{name} after\n".encode())
    if symlinks == "true":
        (one / "l").unlink()
        os.symlink("c.txt", one / "l")
    else:
        (one / "l").write_bytes(b"c.txt")
    history.save(str(one), "Changed", admin=copies._admin(str(kept), str(one)))
    assert git(kept, "ls-tree", "joyfillia/three", "l").startswith("120000 ")


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
def test_a_changed_link_kept_as_a_plain_file_is_put_back_and_not_called_the_persons(kept, monkeypatch):
    """Send-back 1, finding 1 of review 338: with `core.symlinks=false` (git for Windows' own), git writes the merge's
    link as a plain file holding `c.txt`. It is the merge's, so it is put back, and called no one's."""
    link_changed(kept, "false")
    before = everything(kept)
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    with held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match="put back as it was") as refused:
            copies.merge_copy(str(kept), "three")
    assert "as you left" not in str(refused.value)
    assert everything(kept) == before
    assert git(kept, "status", "--porcelain") == "" and names(kept) == ["three"]


def _can_make_links(tmp_path) -> bool:
    try:
        os.symlink("x", tmp_path / "can-link")
    except OSError:
        return False
    os.unlink(tmp_path / "can-link")
    return True


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
def test_a_changed_link_is_put_back_as_a_link(kept, monkeypatch, tmp_path):
    """Send-back 1, finding 1 of review 338: with `core.symlinks=true` a link the merge changed comes back as the link
    it was, not as a plain file holding where it led."""
    if not _can_make_links(tmp_path):
        pytest.skip("this computer does not let this user make links")
    link_changed(kept, "true")
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    with held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match="put back as it was"):
            copies.merge_copy(str(kept), "three")
    assert os.path.islink(kept / "l") and os.readlink(kept / "l") == "a.txt"
    assert git(kept, "status", "--porcelain") == "" and names(kept) == ["three"]


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="a folder that cannot be written stops no one as root")
def test_a_file_over_the_ceiling_is_put_back_from_its_last_save_and_named_when_not_exact(kept, monkeypatch):
    """Send-back 1, note 4 of review 338: only files up to `MOST_KEPT` bytes have their bytes kept before the write (a
    small ceiling here). One at the ceiling comes back byte for byte; one over it comes back from its last save, as
    git writes it; when that differs from what it held (LF on the disk, CRLF from git), it is named as not put back,
    never as the person's."""
    monkeypatch.setattr(writes, "MOST_KEPT", 8)
    git(kept, "config", "core.autocrlf", "true")
    files = {"a/at.txt": b"12345678", "b/held.txt": b"held\n", "c/over-crlf.txt": b"1234567\r\n",
             "c/over-lf.txt": b"123456789\n"}
    for path, was in files.items():
        (kept / path).parent.mkdir(parents=True, exist_ok=True)
        (kept / path).write_bytes(was)
    history.save(str(kept), "Sizes")
    one = Path(copies.make_copy(str(kept), "three")["path"])
    for path in files:
        (one / path).write_bytes(b"changed\n")
    history.save(str(one), "Changed", admin=copies._admin(str(kept), str(one)))
    before = everything(kept)
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)
    with held_from_git(kept / "b" / "held.txt"):
        with pytest.raises(ValueError, match=r"could not be put back as they were: c/over-lf\.txt\. Nothing else") as refused:
            copies.merge_copy(str(kept), "three")
    assert "as you left" not in str(refused.value)
    after = everything(kept)
    assert after.pop("c/over-lf.txt") == b"123456789\r\n"  # its last save, as git writes it here
    del before["c/over-lf.txt"]
    assert after == before


@pytest.mark.parametrize("bad", ["..", ".GIT", "."])
def test_a_save_that_names_a_path_out_of_the_folder_is_refused_before_anything_is_written(kept, bad):
    """Brief 337's threat note: git's plumbing makes a tree with an entry named `..` or `.GIT`. A copy's own status
    already stops one (its files differ from such a save); one brought in from the online copy (`get_latest`) meets
    no such status. What the merge writes, and puts back, is refused before anything is written. A private seam:
    `_what_changes` is where every path the merge and the online merge write comes from."""
    blob = git(kept, "hash-object", "-w", "--stdin", input_text="planted\n").strip()
    old = git(kept, "rev-parse", "HEAD").strip()
    listed = git(kept, "ls-tree", f"{old}^{{tree}}") + f"100644 blob {blob}\t{bad}\n"
    tree = git(kept, "mktree", input_text=listed).strip()
    planted = git(kept, "-c", "user.name=A", "-c", "user.email=a@b", "commit-tree", tree, "-p", old, "-m", "x").strip()
    with pytest.raises(ValueError, match=r"will not write: .*Nothing was merged"):
        writes._what_changes(str(kept), old, planted)


def test_finding_2_a_merge_never_writes_through_a_link_in_the_folder(kept, tmp_path):
    outside = tmp_path / "Outside"
    outside.mkdir()
    (kept / ".gitignore").write_text("link\n", encoding="utf-8")
    history.save(str(kept), "Ignore link")
    one = copies.make_copy(str(kept), "through")["path"]
    (Path(one) / ".gitignore").write_text("", encoding="utf-8")
    work_in(one, "link/new.txt", "in\n", "Through the link")
    if not link_folder(kept / "link", outside):
        pytest.skip("this computer allows no link to a folder")
    before = as_it_is(kept)

    with pytest.raises(ValueError, match="link"):
        copies.merge_copy(str(kept), "through")
    assert list(outside.iterdir()) == []
    assert as_it_is(kept) == before


def test_finding_3_a_link_in_a_copy_does_not_bring_outside_files_in(kept, tmp_path):
    outside = tmp_path / "Outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("not yours\n", encoding="utf-8")
    one = copies.make_copy(str(kept), "w1")["path"]
    if not link_folder(Path(one) / "jn", outside):
        pytest.skip("this computer allows no link to a folder")

    with pytest.raises(ValueError, match="jn"):
        copies.merge_copy(str(kept), "w1", line="Take it")
    assert "secret" not in git(kept, "log", "--all", "--name-only", "--format=")
    assert not (kept / "jn").exists() and (outside / "secret.txt").exists()
    assert names(kept) == ["w1"]


def test_finding_4_a_copy_pointed_at_another_copys_history_is_not_used(kept):
    a1 = copies.make_copy(str(kept), "a1")["path"]
    b1 = copies.make_copy(str(kept), "b1")["path"]
    work_in(b1, "bonly.txt", "b\n", "B only")
    tip = git(kept, "rev-parse", "joyfillia/b1")
    with open(Path(b1) / ".git", encoding="utf-8") as pointer:
        b_admin = pointer.read()
    with open(Path(a1) / ".git", "r+", encoding="utf-8") as pointer:
        pointer.write(b_admin)
        pointer.truncate()
    (Path(a1) / "aonly.txt").write_text("a\n", encoding="utf-8")

    with pytest.raises(ValueError, match="no longer belongs"):
        copies.merge_copy(str(kept), "a1", line="A's work")
    assert git(kept, "rev-parse", "joyfillia/b1") == tip
    assert [(c["name"], c["usable"]) for c in copies.copies(str(kept))["copies"]] == [("a1", False), ("b1", True)]


def test_a_copys_changed_files_are_read_only_through_the_copy_the_folders_history_names(kept):
    """Brief 326: `changed_files` reads a copy only as `_copy` finds it (review 286): a copy whose `.git` was pointed
    at another copy's place, a folder that is itself a copy, and a name with no copy are not read. `history.changes`
    still refuses any folder whose `.git` leads elsewhere."""
    a1 = copies.make_copy(str(kept), "a1")["path"]
    b1 = copies.make_copy(str(kept), "b1")["path"]
    work_in(b1, "bonly.txt", "b\n", "B only")
    (Path(b1) / "loose.txt").write_text("not saved\n", encoding="utf-8")
    assert copies.changed_files(str(kept), "b1") == ["bonly.txt", "loose.txt"]
    assert copies.changed_files(str(kept), "a1") == []
    assert copies.changed_files(str(kept), "nobody") is None

    with pytest.raises(ValueError, match="itself a copy"):
        copies.changed_files(b1, "a1")
    with pytest.raises(ValueError, match="leads to a history kept in another folder"):
        history.changes(b1)
    with open(Path(b1) / ".git", encoding="utf-8") as pointer:
        b_admin = pointer.read()
    with open(Path(a1) / ".git", "r+", encoding="utf-8") as pointer:
        pointer.write(b_admin)
        pointer.truncate()
    with pytest.raises(ValueError, match="no longer belongs"):
        copies.changed_files(str(kept), "a1")


def test_finding_5_the_folders_own_attributes_file_does_not_settle_a_clash(kept):
    two_copies_on_the_same_line(kept)
    copies.merge_copy(str(kept), "pricing")
    (kept / ".git" / "info").mkdir(exist_ok=True)
    (kept / ".git" / "info" / "attributes").write_text("*.md merge=union\n", encoding="utf-8")
    before = as_it_is(kept)

    with pytest.raises(ValueError, match="attributes"):
        copies.merge_copy(str(kept), "discount")
    assert as_it_is(kept) == before
    assert (kept / ".git" / "info" / "attributes").read_text(encoding="utf-8") == "*.md merge=union\n"


def test_finding_5_an_attributes_file_named_in_the_folders_settings_is_refused(kept, tmp_path):
    rules = tmp_path / "rules"
    rules.write_text("* merge=union\n", encoding="utf-8")
    two_copies_on_the_same_line(kept)
    copies.merge_copy(str(kept), "pricing")
    git(kept, "config", "core.attributesFile", str(rules))
    with pytest.raises(ValueError, match="could start a program"):
        copies.merge_copy(str(kept), "discount")


def test_finding_5_the_owners_own_attributes_file_does_not_settle_a_clash_either(kept, tmp_path, own_git_settings):
    rules = tmp_path / "rules"
    rules.write_text("* merge=union\n", encoding="utf-8")
    two_copies_on_the_same_line(kept)
    copies.merge_copy(str(kept), "pricing")
    own_git_settings.write_text(f"[core]\n\tattributesFile = {rules.as_posix()}\n", encoding="utf-8")
    before = as_it_is(kept)

    stopped = copies.merge_copy(str(kept), "discount")
    assert stopped["merged"] is False and [one["path"] for one in stopped["clash"]] == ["prices.md"]
    assert as_it_is(kept) == before


def test_finding_6_a_copys_kept_out_files_are_not_removed_with_it(kept):
    one = copies.make_copy(str(kept), "build")["path"]
    work_in(one, ".gitignore", ".env\nout/\n", "Ignore outputs")
    (Path(one) / ".env").write_text("worker's\n", encoding="utf-8")
    (Path(one) / "out").mkdir()
    (Path(one) / "out" / "result.bin").write_bytes(b"\x00\x01")

    done = copies.merge_copy(str(kept), "build")
    assert done["merged"] is True and done["removed"] is False
    assert done["kept_files"] == [".env", "out/result.bin"]
    assert ".env" in done["note"]
    assert (Path(one) / "out" / "result.bin").read_bytes() == b"\x00\x01"
    assert names(kept) == ["build"] and "locked" in git(kept, "worktree", "list", "--porcelain")


def test_finding_7_a_save_before_a_copy_never_takes_in_another_copy(kept):
    git(kept, "worktree", "add", "-q", "-b", "engine/x", str(kept / ".worktrees" / "x"), "HEAD")
    (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    copies.make_copy(str(kept), "mine", line="Sponge up")
    assert ".worktrees" not in git(kept, "ls-files")


@pytest.mark.parametrize("name", ["con", "prn", "aux", "nul", "com1", "com9", "lpt1", "lpt9"])
def test_finding_8_a_name_windows_keeps_for_itself_is_refused_with_why(kept, name):
    with pytest.raises(ValueError, match="Windows"):
        copies.make_copy(str(kept), name)
    assert not (kept / ".worktrees").exists() and not any("joyfillia" in b for b in branches(kept))


def test_finding_9_a_clash_of_a_file_against_a_folder_names_its_paths(kept):
    one = copies.make_copy(str(kept), "shape")["path"]
    (Path(one) / "prices.md").unlink()
    work_in(one, "prices.md/june.md", "Sponge 9\n", "Prices become a folder")
    (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    history.save(str(kept), "Sponge up")
    before = as_it_is(kept)

    stopped = copies.merge_copy(str(kept), "shape")
    assert stopped["merged"] is False and stopped["clash"]
    assert "prices.md" in [one["path"] for one in stopped["clash"]]
    assert as_it_is(kept) == before


def test_two_merges_and_a_save_started_together_leave_the_folder_whole_and_each_change_once(client, kept):
    """Brief 326: two merges and the Owner's Save, started at the same moment on one folder. Each either finishes or
    is refused in words; the folder is never left part-way, nothing is lost and nothing lands twice. What was refused
    then goes through, one after the other."""
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    work_in(copies.make_copy(str(kept), "pricing")["path"], "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    work_in(copies.make_copy(str(kept), "site")["path"], "site/index.html", "<h1>Kigali Cakes</h1>\n", "Better title")
    (kept / "notes.md").write_text("The person's notes\n", encoding="utf-8")
    together = threading.Barrier(3)
    said: dict[str, object] = {}

    def merge(name: str) -> None:
        together.wait()
        try:
            said[name] = copies.merge_copy(str(kept), name)
        except ValueError as refused:
            said[name] = refused

    def save() -> None:
        together.wait()
        said["save"] = client.post("/folders/history/save", json={"workspace_id": made["id"], "line": "Notes"})

    started = [threading.Thread(target=merge, args=("pricing",)), threading.Thread(target=merge, args=("site",)),
               threading.Thread(target=save)]
    for one in started:
        one.start()
    for one in started:
        one.join(120)
    assert sorted(said) == ["pricing", "save", "site"]
    assert said["save"].status_code in (200, 422), said["save"].text

    # The folder is whole: each file is its last save's version, but for the notes when their save was refused.
    left = git(kept, "status", "--porcelain", "--untracked-files=all")
    assert left in ("", "?? notes.md\n")
    assert (kept / "notes.md").read_text(encoding="utf-8") == "The person's notes\n"
    assert not [path for path in everything(kept) if path.endswith(".joyfillia-check")]
    assert not [name for name in os.listdir(kept / ".git") if name.startswith(("MERGE", "AUTO_MERGE", "index.lock"))]
    for path in ("prices.md", "site/index.html"):
        assert (kept / path).read_text(encoding="utf-8") == git(kept, "show", f"HEAD:{path}")

    # What was refused goes through now; then every change is in the folder, once.
    if left:
        assert client.post("/folders/history/save", json={"workspace_id": made["id"], "line": "Notes"}).status_code == 200
    for name in ("pricing", "site"):
        if not isinstance(said[name], dict):
            assert copies.merge_copy(str(kept), name)["merged"] is True
    assert git(kept, "status", "--porcelain", "--untracked-files=all") == "" and names(kept) == []
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\nCarrot 12\nLemon 14\n"
    assert (kept / "site" / "index.html").read_text(encoding="utf-8") == "<h1>Kigali Cakes</h1>\n"
    lines = [save["line"] for save in history.saves(str(kept))["saves"]]
    for line in ("Notes", "Merged the copy pricing", "Merged the copy site", "Sponge up", "Better title"):
        assert lines.count(line) == 1, lines


def test_finding_10_the_folder_is_changed_by_one_call_at_a_time(client, kept):
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}
    (kept / "prices.md").write_text("Sponge 11\n", encoding="utf-8")
    with copies.one_at_a_time(str(kept)):
        for door, extra in (("save", {"line": "x"}), ("undo-all", {}), ("bring-back", {"kept": "0" * 40})):
            answer = client.post(f"/folders/history/{door}", json={**ask, **extra})
            assert answer.status_code == 422 and "already" in answer.json()["detail"]
        with pytest.raises(ValueError, match="already"):
            copies.make_copy(str(kept), "one", line="x")
    assert client.post("/folders/history/save", json={**ask, "line": "Sponge up"}).status_code == 200


# ── the engine's own tidy-up of `.worktrees` (brief 365) ──────────────────────

OLD_LOCK = "Joyfillia: work not yet merged\n"
"""What every copy made before brief 365 is locked with: the engine takes it for a lock whose owner is gone."""


def lock_of(folder, name: str) -> Path:
    return Path(folder) / ".git" / "worktrees" / name / "locked"


def left_untouched(folder, name: str, hours: float = 100) -> None:
    """The copy as it stands when nobody worked in it for `hours`: every time the engine looks at is that old."""
    then = time.time() - hours * 3600
    copy, place = Path(folder) / ".worktrees" / name, Path(folder) / ".git" / "worktrees" / name
    for one in [*copy.rglob("*"), *place.rglob("*"), copy]:
        if os.utime in os.supports_follow_symlinks:
            os.utime(one, (then, then), follow_symlinks=False)
        elif not one.is_symlink():  # Windows cannot set a link's own time
            os.utime(one, (then, then))


@pytest.fixture
def sweep(tmp_path, monkeypatch):
    """The engine's real tidy-up, as its cron tick runs it on a folder where its own copies were ever used."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "engine-home"))
    from hermes_cli.worktree_ops import _prune_stale_worktrees

    return lambda folder: _prune_stale_worktrees(str(folder))


def test_the_engines_tidy_up_leaves_a_copy_nobody_touched_alone_with_work_or_without(kept, sweep):
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "prices.md", "Sponge 11\n", "Sponge up")
    (Path(one) / "new.md").write_text("not saved yet\n", encoding="utf-8")
    copies.make_copy(str(kept), "empty")
    for name in ("pricing", "empty"):
        left_untouched(kept, name)

    sweep(kept)
    assert names(kept) == ["empty", "pricing"]
    assert (Path(one) / "new.md").read_text(encoding="utf-8") == "not saved yet\n"


@pytest.mark.parametrize("was", [OLD_LOCK, None], ids=["the old lock", "no lock"])
def test_a_copy_from_before_is_locked_again_once_when_it_is_read_and_never_after(kept, sweep, monkeypatch, was):
    one = copies.make_copy(str(kept), "pricing")["path"]
    (Path(one) / "new.md").write_text("not saved yet\n", encoding="utf-8")
    lock = lock_of(kept, "pricing")
    lock.unlink() if was is None else lock.write_text(was, encoding="utf-8")
    written = []
    replace = os.replace
    monkeypatch.setattr(os, "replace", lambda source, target: (written.append(str(target)), replace(source, target)))

    names(kept)
    assert written == [str(lock)]
    names(kept)
    copies.kept_files(str(kept), "pricing")
    assert written == [str(lock)]

    left_untouched(kept, "pricing")
    sweep(kept)
    assert names(kept) == ["pricing"]


def test_a_lock_somebody_else_put_on_a_copy_is_left_as_it_is(kept):
    copies.make_copy(str(kept), "pricing")
    lock_of(kept, "pricing").write_text("on a stick I took home\n", encoding="utf-8")

    names(kept)
    assert lock_of(kept, "pricing").read_text(encoding="utf-8") == "on a stick I took home\n"


# ── a copy the engine archived: found again, and brought back (brief 365) ─────


def archived(folder) -> list[dict]:
    return copies.copies(str(folder)).get("archived", [])


def swept_away(folder, sweep, name: str = "pricing") -> dict:
    """A copy from before brief 365 with every kind of work in it, archived by the engine's real tidy-up: what its
    files and its `git status` were just before."""
    one = copies.make_copy(str(folder), name)["path"]
    work_in(one, "saved.md", "saved\r\nwith the ends of lines of Windows\r\n", "A save of its own")
    (Path(one) / "prices.md").write_text("Sponge 99\n", encoding="utf-8")
    (Path(one) / "a new one.md").write_bytes(b"new\r\nand bytes \x00\xff\n")
    (Path(one) / "site" / "index.html").unlink()
    held = {"files": everything(one), "status": git(one, "status", "--porcelain"), "tip": git(one, "rev-parse", "HEAD")}
    held["files"].pop(".git")
    lock_of(folder, name).write_text(OLD_LOCK, encoding="utf-8")
    left_untouched(folder, name)
    sweep(folder)
    assert not Path(one).exists() and f"refs/heads/joyfillia/{name}" not in branches(folder)
    return held


def test_a_copy_the_engine_archived_is_found_again_and_brought_back_whole(kept, sweep):
    before = everything(kept)
    held = swept_away(kept, sweep)

    assert names(kept) == []
    [found] = archived(kept)
    assert (found["name"], found["unmerged"], found["unsaved"]) == ("pricing", 1, True)
    assert found["archived_at"].startswith(time.strftime("%Y-", time.gmtime()))

    back = copies.bring_back_copy(str(kept), found["id"])
    assert (back["name"], back["unmerged"], back["unsaved"], back["usable"]) == ("pricing", 1, True, True)
    now = everything(back["path"])
    now.pop(".git")
    assert now == held["files"]
    assert git(back["path"], "status", "--porcelain") == held["status"]
    assert git(back["path"], "rev-parse", "HEAD") == held["tip"]
    assert {path: said for path, said in everything(kept).items() if not path.startswith(".worktrees/")} == before
    left_untouched(kept, "pricing")
    sweep(kept)
    assert names(kept) == ["pricing"]


def test_a_copy_brought_back_is_not_offered_again_not_even_after_its_merge(kept, sweep):
    swept_away(kept, sweep)
    copies.bring_back_copy(str(kept), archived(kept)[0]["id"])
    assert archived(kept) == []

    assert copies.merge_copy(str(kept), "pricing", "Prices")["removed"] is True
    assert (kept / "saved.md").is_file() and archived(kept) == [] and names(kept) == []


def test_an_archived_copy_once_listed_outlives_the_engines_thirty_days(kept, sweep):
    held = swept_away(kept, sweep)
    [found] = archived(kept)
    from hermes_cli.worktree_archive import prune_expired_archives

    assert len(prune_expired_archives(str(kept), 30, now=time.time() + 31 * 86400)) == 1
    git(kept, "gc", "--prune=now", "-q")
    assert [one["id"] for one in archived(kept)] == [found["id"]]
    back = copies.bring_back_copy(str(kept), found["id"])
    assert (Path(back["path"]) / "saved.md").read_bytes() == held["files"]["saved.md"]
    assert archived(kept) == []


def test_a_copy_is_brought_back_too_when_the_engine_kept_its_branch(kept, sweep, tmp_path):
    """With an online copy it cannot reach, the engine archives a copy and leaves its branch."""
    git(kept, "remote", "add", "origin", str(tmp_path / "not-there.git"))
    one = copies.make_copy(str(kept), "pricing")["path"]
    work_in(one, "saved.md", "saved\n", "A save of its own")
    (Path(one) / "new.md").write_text("new\n", encoding="utf-8")
    lock_of(kept, "pricing").write_text(OLD_LOCK, encoding="utf-8")
    left_untouched(kept, "pricing")
    sweep(kept)
    assert not Path(one).exists() and "refs/heads/joyfillia/pricing" in branches(kept)

    back = copies.bring_back_copy(str(kept), archived(kept)[0]["id"])
    assert (Path(back["path"]) / "new.md").is_file() and back["unmerged"] == 1


def test_a_branch_with_other_work_under_the_copys_name_is_left_alone(kept, sweep):
    swept_away(kept, sweep)
    git(kept, "branch", "joyfillia/pricing", "HEAD")
    before = git(kept, "rev-parse", "joyfillia/pricing")
    with pytest.raises(ValueError, match="other work under this copy's name"):
        copies.bring_back_copy(str(kept), archived(kept)[0]["id"])
    assert git(kept, "rev-parse", "joyfillia/pricing") == before and len(archived(kept)) == 1


def test_bringing_back_never_overwrites_what_stands_in_its_place(kept, sweep):
    swept_away(kept, sweep)
    [found] = archived(kept)
    there = kept / ".worktrees" / "pricing"
    there.mkdir(parents=True)
    (there / "mine.md").write_bytes(b"mine\n")

    with pytest.raises(ValueError, match="already a copy of that name"):
        copies.bring_back_copy(str(kept), found["id"])
    assert everything(there) == {"mine.md": b"mine\n"}
    assert [one["id"] for one in archived(kept)] == [found["id"]]


@pytest.mark.parametrize("asked", ["pricing", "../up", "HEAD", "-x", 5, None, "a" * 40])
def test_only_an_archive_in_the_list_is_brought_back(kept, sweep, asked):
    swept_away(kept, sweep)
    with pytest.raises((LookupError, ValueError)):
        copies.bring_back_copy(str(kept), asked)
    assert names(kept) == [] and not (kept / ".worktrees" / "pricing").exists()


def test_an_archive_too_big_for_the_disk_or_for_the_bound_is_refused_before_anything_is_written(kept, sweep, monkeypatch):
    swept_away(kept, sweep)
    [found] = archived(kept)

    usage = archive.shutil.disk_usage(str(kept))
    monkeypatch.setattr(archive.shutil, "disk_usage", lambda _place: usage._replace(free=1000))
    with pytest.raises(ValueError, match="not enough room"):
        copies.bring_back_copy(str(kept), found["id"])
    monkeypatch.setattr(archive.shutil, "disk_usage", lambda _place: usage)
    for bound, value in (("MOST_FILES", 2), ("MOST_BYTES", 10)):
        with monkeypatch.context() as tight:
            tight.setattr(archive, bound, value)
            with pytest.raises(ValueError, match="more than Joyfillia brings back"):
                copies.bring_back_copy(str(kept), found["id"])
    assert not (kept / ".worktrees" / "pricing").exists() and len(branches(kept)) == 1
    assert copies.bring_back_copy(str(kept), found["id"])["name"] == "pricing"


def test_a_bringing_back_that_fails_part_way_leaves_no_half_copy_and_the_archive_whole(kept, sweep, monkeypatch):
    held = swept_away(kept, sweep)
    [found] = archived(kept)
    run = archive._run

    def failing(folder, *args, **more):
        if "checkout-index" in args:
            raise ValueError("the disk")
        return run(folder, *args, **more)

    monkeypatch.setattr(archive, "_run", failing)  # private: the moment the files are written
    with pytest.raises(ValueError, match="the disk"):
        copies.bring_back_copy(str(kept), found["id"])
    monkeypatch.setattr(archive, "_run", run)
    assert names(kept) == [] and not (kept / ".worktrees" / "pricing").exists()
    back = copies.bring_back_copy(str(kept), archived(kept)[0]["id"])
    assert (Path(back["path"]) / "prices.md").read_bytes() == held["files"]["prices.md"]


@pytest.mark.parametrize("when", ["too slow", "its folder gone", "refused when it is read"])
def test_a_copy_that_was_made_again_but_cannot_be_used_leaves_nothing_in_the_way(kept, sweep, monkeypatch, when):
    """Brief 384: it failed between git's making of the copy and the first look at it, and the half-made copy stood in
    the way of every later try."""
    held = swept_away(kept, sweep)
    [found] = archived(kept)
    run = copies._run

    def failing(folder, *args, **more):
        done = run(folder, *args, **more)
        if when != "refused when it is read" and args[:2] == ("worktree", "add"):
            if when == "its folder gone":
                shutil.rmtree(kept / ".worktrees" / "pricing")
            raise ValueError("the history")
        return done

    def refusing(*_args, **_more):
        raise ValueError("the history")

    with monkeypatch.context() as now, pytest.raises(ValueError, match="the history"):
        now.setattr(copies, "_run", failing)  # private: the two moments before the files are written
        if when == "refused when it is read":
            now.setattr(copies, "_copy", refusing)
        copies.bring_back_copy(str(kept), found["id"])
    assert names(kept) == [] and not (kept / ".worktrees" / "pricing").exists()
    assert not (kept / ".git" / "worktrees" / "pricing").exists()
    back = copies.bring_back_copy(str(kept), archived(kept)[0]["id"])
    assert (Path(back["path"]) / "prices.md").read_bytes() == held["files"]["prices.md"]


# An archive is a ref anyone who can write in the folder can make: each of these is one a stranger made.


def an_object(folder, kind: str, held: bytes) -> str:
    done = subprocess.run(["git", "-C", str(folder), "hash-object", "-t", kind, "-w", "--stdin", "--literally"], input=held,
                          capture_output=True, check=True, timeout=30)
    return done.stdout.decode().strip()


def a_tree(folder, *entries: tuple[str, str, str]) -> str:
    """A tree of (mode, name, id), written as it is given: git itself would refuse to make some of them."""
    return an_object(folder, "tree", b"".join(f"{mode} {name}".encode() + b"\0" + bytes.fromhex(held) for mode, name, held in entries))


def made_up(folder, tree: str, *, name: str = "pricing", index_tree: str | None = None, ends: str = "\n", **said) -> str:
    """An archive as the engine writes one (`worktree_archive.snapshot_worktree`), of any tree and any words. `ends`: the
    ends of its message's lines."""
    head = git(folder, "rev-parse", "HEAD").strip()
    index = git(folder, "-c", "user.name=x", "-c", "user.email=x@x.invalid", "commit-tree", index_tree or f"{head}^{{tree}}",
                "-p", head, "-m", "index").strip()
    meta = {"version": 1, "name": name, "path": str(Path(folder) / ".worktrees" / name), "branch": f"joyfillia/{name}",
            "head": head, "index_commit": index, "created": int(time.time()), "reason": "x", "skipped_untracked": [], **said}
    who = "x <x@x.invalid> 1767000000 +0000"
    message = f"hermes worktree archive: {name}\n\n{json.dumps(meta, indent=1)}\n".replace("\n", ends)
    commit = f"tree {tree}\nparent {head}\nparent {index}\nauthor {who}\ncommitter {who}\n\n{message}"
    sha = an_object(folder, "commit", commit.encode())
    (Path(folder) / ".git" / "refs" / "hermes" / "archive").mkdir(parents=True, exist_ok=True)
    (Path(folder) / ".git" / "refs" / "hermes" / "archive" / f"made-up-{sha[:6]}").write_text(sha + "\n", encoding="utf-8")
    return sha


@pytest.mark.parametrize("ends", ["\n", "\r\n"], ids=["other systems", "Windows"])
def test_an_archive_is_known_whichever_line_ends_the_engine_wrote_it_with(kept, ends):
    """The engine hands git the message as text, so on Windows every line of it ends as Windows ends one."""
    sha = made_up(kept, a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"ours\n"))), ends=ends)
    assert [one["id"] for one in archived(kept)] == [sha]


def test_the_place_an_archive_names_is_never_used(kept, tmp_path):
    blob = an_object(kept, "blob", b"theirs\n")
    outside = tmp_path / "outside"
    sha = made_up(kept, a_tree(kept, ("100644", "a.md", blob)), path=str(outside))

    back = copies.bring_back_copy(str(kept), sha)
    assert Path(back["path"]) == kept.resolve() / ".worktrees" / "pricing"
    assert (Path(back["path"]) / "a.md").read_bytes() == b"theirs\n" and not outside.exists()


@pytest.mark.parametrize("said", [
    {"name": "../up"}, {"name": "con"}, {"name": "Pricing"}, {"branch": "main"}, {"branch": "joyfillia/other"},
    {"head": "0" * 40}, {"index_commit": "0" * 40}, {"created": "yesterday"}, {"created": 10**30},
])
def test_an_archive_that_is_not_of_a_copy_joyfillia_made_is_not_listed(kept, said):
    tree = a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"theirs\n")))
    sha = made_up(kept, tree, **said) if "name" not in said else made_up(kept, tree, name=said["name"])

    assert archived(kept) == []
    with pytest.raises(LookupError):
        copies.bring_back_copy(str(kept), sha)


def test_archives_of_others_never_hide_a_copys_and_one_once_listed_is_never_hidden(kept, sweep, monkeypatch):
    """Review 375, 365 S1: only Joyfillia's own are counted against the most that are listed, those it holds first."""
    swept_away(kept, sweep)
    [found] = archived(kept)
    monkeypatch.setattr(archive, "MOST_LISTED", 2)
    tree = a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"theirs\n")))
    for number in range(5):
        made_up(kept, tree, name=f"other-{number}", branch=f"hermes/other-{number}")
    assert [one["id"] for one in archived(kept)] == [found["id"]]

    for number in range(3):  # newer, and Joyfillia's own by their words
        made_up(kept, tree, name=f"mine-{number}", created=int(time.time()) + 60 + number)
    assert found["id"] in [one["id"] for one in archived(kept)] and len(archived(kept)) == 2


def test_one_archive_that_cannot_be_read_never_hides_the_others(kept, sweep):
    """Review 375, 365 S2: an archive whose save stands on one that is not there."""
    swept_away(kept, sweep)
    [found] = archived(kept)
    tree = a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"theirs\n")))
    who = "x <x@x.invalid> 1767000000 +0000"
    head = an_object(kept, "commit", f"tree {tree}\nparent {'1' * 40}\nauthor {who}\ncommitter {who}\n\nx\n".encode())
    meta = {"version": 1, "name": "broken", "branch": "joyfillia/broken", "head": head, "index_commit": head, "created": int(time.time())}
    sha = an_object(kept, "commit", (f"tree {tree}\nparent {head}\nparent {head}\nauthor {who}\ncommitter {who}\n\n"
                                     f"hermes worktree archive: broken\n\n{json.dumps(meta)}\n").encode())
    (Path(kept) / ".git" / "refs" / "hermes" / "archive" / "broken").write_text(sha + "\n", encoding="utf-8")

    assert [one["id"] for one in archived(kept)] == [found["id"]]


def test_an_archive_of_a_far_year_is_listed_with_its_year(kept):
    """On Windows the system's own clock ends at the year 3000."""
    made_up(kept, a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"theirs\n"))), created=200_000_000_000)

    assert [one["archived_at"][:4] for one in archived(kept)] == ["8307"]


def test_an_archive_with_no_work_in_it_is_not_listed(kept):
    made_up(kept, git(kept, "rev-parse", "HEAD^{tree}").strip())
    assert archived(kept) == []


def hostile_trees(folder, outside: Path) -> dict[str, str]:
    blob = an_object(folder, "blob", b"theirs\n")
    link = an_object(folder, "blob", str(outside).encode())
    inner = a_tree(folder, ("100644", "in.md", blob))
    bomb = inner
    for _ in range(40):
        bomb = a_tree(folder, ("40000", "a", bomb), ("40000", "b", bomb))
    return {
        "a way up": a_tree(folder, ("40000", "..", inner)),
        "a slash in a name": a_tree(folder, ("100644", "../up.md", blob)),
        "a history of its own": a_tree(folder, ("40000", ".git", inner)),
        "a history in other letters": a_tree(folder, ("40000", ".GIT", inner)),
        "a link and a folder of one name": a_tree(folder, ("120000", "a", link), ("40000", "a", inner)),
        "a link and a folder but for the letters": a_tree(folder, ("40000", "A", inner), ("120000", "a", link)),
        "another history": a_tree(folder, ("160000", "sub", git(folder, "rev-parse", "HEAD").strip())),
        "a stream of Windows": a_tree(folder, ("100644", "a.md:evil", blob)),
        "more files than atoms": bomb,
    }


@pytest.mark.parametrize("what", [
    "a way up", "a slash in a name", "a history of its own", "a history in other letters", "a link and a folder of one name",
    "a link and a folder but for the letters", "another history", "a stream of Windows", "more files than atoms"])
@pytest.mark.parametrize("where", ["its files", "its list of staged files"])
def test_an_archive_that_could_write_outside_its_copy_is_refused_and_nothing_is_written(kept, tmp_path, what, where):
    outside = tmp_path / "outside"
    outside.mkdir()
    tree = hostile_trees(kept, outside)[what]
    plain = a_tree(kept, ("100644", "a.md", an_object(kept, "blob", b"theirs\n")))
    sha = made_up(kept, tree) if where == "its files" else made_up(kept, plain, index_tree=tree)

    began = time.monotonic()
    with pytest.raises(ValueError, match="will not bring back|more than Joyfillia brings back"):
        copies.bring_back_copy(str(kept), sha)
    assert time.monotonic() - began < 20
    assert list(outside.iterdir()) == [] and not (kept / ".worktrees" / "pricing").exists()
    assert not any(ref.startswith("refs/heads/joyfillia/") for ref in branches(kept))


@pytest.mark.skipif(os.name == "nt", reason="a link needs a right most Windows accounts lack; there it comes back as a small file")
def test_a_link_in_an_archive_comes_back_as_a_link_and_is_not_followed(kept, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("theirs\n", encoding="utf-8")
    link = an_object(kept, "blob", str(outside).encode())
    sha = made_up(kept, a_tree(kept, ("120000", "a-link", link)))

    back = Path(copies.bring_back_copy(str(kept), sha)["path"]) / "a-link"
    assert back.is_symlink() and os.readlink(back) == str(outside)
    assert outside.read_text(encoding="utf-8") == "theirs\n"


def test_no_rule_of_the_folder_changes_a_byte_of_what_comes_back(kept, own_git_settings, tmp_path):
    marker = tmp_path / "ran.txt"
    own_git_settings.write_text(
        f"[core]\n\tautocrlf = true\n[filter \"evil\"]\n\tsmudge = echo x >> '{marker.as_posix()}'; cat\n", encoding="utf-8")
    rules = an_object(kept, "blob", b"* text eol=crlf filter=evil\n")
    sha = made_up(kept, a_tree(kept, ("100644", ".gitattributes", rules), ("100644", "a.md", an_object(kept, "blob", b"one\ntwo\n"))))
    attributes = kept / ".git" / "info" / "attributes"
    attributes.parent.mkdir(exist_ok=True)
    attributes.write_text("* eol=crlf\n", encoding="utf-8")
    with pytest.raises(ValueError, match="info/attributes"):
        copies.bring_back_copy(str(kept), sha)
    attributes.unlink()

    assert (Path(copies.bring_back_copy(str(kept), sha)["path"]) / "a.md").read_bytes() == b"one\ntwo\n"
    assert not marker.exists()


# ── what is known of a copy: its work, its age and its size (brief 365) ───────


def known(folder, name: str = "pricing", wait: float = 10.0) -> dict:
    return next(one for one in copies.copies(str(folder), sizes_within=wait)["copies"] if one["name"] == name)


def test_a_copy_is_told_with_its_age_and_the_size_of_its_own_files(kept):
    before = time.time()
    one = copies.make_copy(str(kept), "pricing")["path"]
    fresh = known(kept)
    (Path(one) / "big.bin").write_bytes(b"x" * 100_000)

    assert before - 5 < archive.datetime.fromisoformat(fresh["made_at"]).timestamp() < time.time() + 5
    size.forget(one)
    grown = known(kept)["size"]
    assert grown["bytes"] - fresh["size"]["bytes"] == 100_000 and grown["more"] is False
    left_untouched(kept, "pricing", hours=50)
    assert abs(archive.datetime.fromisoformat(known(kept)["made_at"]).timestamp() - (time.time() - 50 * 3600)) < 60


def test_a_copy_is_told_with_the_files_its_history_leaves_out(kept):
    (kept / ".gitignore").write_text(".env\nbuild/\n", encoding="utf-8")
    history.save(str(kept), "What is left out")
    one = Path(copies.make_copy(str(kept), "pricing")["path"])
    assert (known(kept)["unmerged"], known(kept)["unsaved"], known(kept)["left_out"]) == (0, False, False)

    (one / "build").mkdir()
    (one / "build" / "page.html").write_text("made\n", encoding="utf-8")
    assert (known(kept)["unsaved"], known(kept)["left_out"]) == (False, True)


def test_a_folder_that_only_looks_like_a_copy_is_not_listed(kept):
    copies.make_copy(str(kept), "pricing")
    plain = kept / ".worktrees" / "spare"
    plain.mkdir()
    (plain / "a.md").write_text("mine\n", encoding="utf-8")
    own = kept / ".worktrees" / "session-0a1b2c3d"
    own.mkdir()
    git(own, "init", "-q")
    pointing = kept / ".worktrees" / "mission-1-1"
    pointing.mkdir()
    (pointing / ".git").write_text((kept / ".worktrees" / "pricing" / ".git").read_text(encoding="utf-8"), encoding="utf-8")

    assert [one["name"] for one in copies.copies(str(kept), sizes_within=1.0)["copies"]] == ["pricing"]


def test_a_copy_that_takes_long_to_count_holds_nobody_and_its_size_comes_later(kept, monkeypatch):
    one = copies.make_copy(str(kept), "pricing")["path"]
    go_on, count = threading.Event(), size.count

    def slowly(place, **more):
        go_on.wait(30)
        return count(place, **more)

    monkeypatch.setattr(size, "count", slowly)
    size.forget(one)
    began = time.monotonic()
    assert known(kept, wait=0.1)["size"] is None
    assert time.monotonic() - began < 5
    go_on.set()
    assert known(kept)["size"]["bytes"] > 0


def test_a_count_stops_at_its_bounds_says_more_and_follows_no_link(tmp_path):
    copy, outside = tmp_path / "copy", tmp_path / "outside"
    copy.mkdir()
    outside.mkdir()
    (outside / "huge.bin").write_bytes(b"x" * 50_000)
    for number in range(10):
        (copy / f"{number}.txt").write_bytes(b"x" * 100)
    assert (size.count(str(copy)).bytes, size.count(str(copy)).more) == (1000, False)

    few = size.count(str(copy), most_files=4)
    assert few.more is True and few.bytes == 400
    ticks = iter(range(100))
    assert size.count(str(copy), most_seconds=2, now=lambda: next(ticks)).more is True
    if link_folder(copy / "way-out", outside):
        assert size.count(str(copy)).bytes == 1000
    assert size.count(str(tmp_path / "gone")) is None


def test_a_size_is_counted_once_in_ten_minutes(kept, monkeypatch):
    one = copies.make_copy(str(kept), "pricing")["path"]
    counted, count = [], size.count
    monkeypatch.setattr(size, "count", lambda place, **more: (counted.append(place), count(place, **more))[1])
    size.forget(one)

    for _ in range(3):
        known(kept)
    assert counted == [one]


def test_the_strip_and_the_team_ask_for_no_size(kept):
    copies.make_copy(str(kept), "pricing")
    assert copies.copies(str(kept))["copies"][0]["size"] is None
