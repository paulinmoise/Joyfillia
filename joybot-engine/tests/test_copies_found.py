"""Which folders are Joyfillia's copies (`copies_found`), and what becomes of one whose worker switched to another
branch, or to none: it stays listed, its merge brings in what it holds now, and a save it left behind keeps it (brief 384, S1).

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a temporary file, so
the real ones are never read or changed.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from conftest import part

history = part("history")
copies = part("history_copies")
archive = part("copies_archive")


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
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    write(made / "prices.md", "Sponge 10\n")
    write(made / "index.html", "<h1>Cakes</h1>\n")
    history.ensure_history(str(made))
    return made


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8", newline="")
    return path


def a_copy(folder: Path, name: str = "pricing") -> Path:
    return Path(copies.make_copy(str(folder), name)["path"])


def commit(copy: Path, file: str, text: str) -> None:
    write(copy / file, text)
    git(copy, "add", "-A")
    git(copy, "commit", "-q", "-m", f"{file} changed")


def merge(folder: Path) -> dict:
    return copies.merge_copy(str(folder), "pricing", "The work of a worker")


def listed(folder: Path) -> dict:
    [one] = copies.copies(str(folder))["copies"]
    return one


def branches(folder: Path) -> set[str]:
    return set(git(folder, "for-each-ref", "--format=%(refname:short)", "refs/heads").split())


LEAVE = {
    "switch -c": [["switch", "-q", "-c", "idea"]],
    "checkout -b": [["checkout", "-q", "-b", "idea"]],
    "no branch": [["switch", "-q", "--detach"]],
    "its branch deleted": [["switch", "-q", "-c", "idea"], ["branch", "-q", "-D", "joyfillia/pricing"]],
    "no branch and its own deleted": [["switch", "-q", "--detach"], ["branch", "-q", "-D", "joyfillia/pricing"]],
    "a name like ours": [["switch", "-q", "-c", "joyfillia/other"]],
}


@pytest.fixture(params=LEAVE)
def left(request, kept) -> Path:
    """A copy whose worker left the branch it began on, then saved one file and changed another."""
    copy = a_copy(kept)
    for command in LEAVE[request.param]:
        git(copy, *command)
    commit(copy, "prices.md", "Sponge 11\n")
    write(copy / "new.md", "new\n")
    return copy


def test_it_stays_listed_with_its_work_and_says_that_it_left(kept, left):
    one = listed(kept)
    assert (one["name"], one["path"], one["usable"]) == ("pricing", str(left), True)
    assert (one["unmerged"], one["unsaved"], one["left_its_branch"]) == (1, True, True)
    assert copies.changed_files(str(kept), "pricing") == ["new.md", "prices.md"]


def test_a_merge_brings_in_what_it_holds_now_and_leaves_the_agents_branch(kept, left):
    others = branches(kept) - {"joyfillia/pricing"}

    assert merge(kept) == {"merged": True, "removed": True, "clash": []}

    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (kept / "new.md").read_text(encoding="utf-8") == "new\n"
    assert copies.copies(str(kept)) == {"copies": []} and not left.exists()
    assert branches(kept) == others


def test_throwing_it_away_needs_the_yes_and_leaves_the_agents_branch(kept, left):
    others = branches(kept) - {"joyfillia/pricing"}
    with pytest.raises(ValueError, match="needs the Owner's yes"):
        copies.throw_away(str(kept), "pricing", "yes")
    assert left.exists()
    assert copies.throw_away(str(kept), "pricing", True) == {"thrown_away": "pricing"}
    assert not left.exists() and branches(kept) == others


def test_a_clash_on_it_is_settled_as_on_any_copy(kept, left):
    write(kept / "prices.md", "Sponge 12\n")
    history.save(str(kept), "Dearer")
    assert [one["path"] for one in merge(kept)["clash"]] == ["prices.md"]
    assert copies.keep_folders_version(str(kept), "pricing", ["prices.md"]) == {"kept": ["prices.md"]}
    assert merge(kept)["removed"] is True
    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 12\n"
    assert (kept / "new.md").exists()


def test_a_copy_on_its_own_branch_says_nothing_of_leaving(kept):
    a_copy(kept)
    assert "left_its_branch" not in listed(kept)


# ── saves left behind ─────────────────────────────────────────────────────────


@pytest.fixture
def behind(kept) -> Path:
    """A copy with one save on the branch it began on, and another on a branch its worker went on with from the start."""
    copy = a_copy(kept)
    commit(copy, "index.html", "<h1>An idea</h1>\n")
    git(copy, "switch", "-q", "-c", "idea", "HEAD~1")
    commit(copy, "prices.md", "Sponge 11\n")
    return copy


def test_saves_it_left_behind_are_never_merged_and_keep_the_copy(kept, behind):
    assert listed(kept)["unmerged"] == 2

    done = merge(kept)

    assert (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"
    assert (kept / "index.html").read_text(encoding="utf-8") == "<h1>Cakes</h1>\n"
    assert (done["merged"], done["removed"], done["why"]) == (True, False, "1 of its saves is not in the folder")
    assert done["note"] == (
        "Merged. The copy is kept, because 1 of its saves is not in the folder. Ask its Agent to take that work in again, "
        "then merge again; or throw the copy away.")
    assert behind.exists() and "joyfillia/pricing" in branches(kept)
    assert merge(kept)["note"].startswith("There was nothing new to merge. The copy is kept, because 1 of its saves")
    assert copies.held(str(kept), "pricing").saves == 1


def test_once_the_work_left_behind_is_taken_in_the_copy_goes(kept, behind):
    merge(kept)
    git(behind, "merge", "-q", "--no-edit", "joyfillia/pricing")
    assert merge(kept) == {"merged": True, "removed": True, "clash": []}
    assert (kept / "index.html").read_text(encoding="utf-8") == "<h1>An idea</h1>\n"


@pytest.mark.parametrize("command", [None, ["switch", "-q", "--detach"]], ids=["on its branch", "on none"])
def test_a_save_made_in_the_copy_while_it_is_merged_keeps_it(kept, monkeypatch, command):
    copy = a_copy(kept)
    if command:
        git(copy, *command)
    commit(copy, "prices.md", "Sponge 11\n")
    write_it = copies._writes._write

    def and_the_worker_saves(*args):
        write_it(*args)
        commit(copy, "late.md", "late\n")

    with monkeypatch.context() as now:
        now.setattr(copies._writes, "_write", and_the_worker_saves)
        assert merge(kept)["why"] == "1 of its saves is not in the folder"
    assert merge(kept)["removed"] is True and (kept / "late.md").exists()


# ── no start in common ────────────────────────────────────────────────────────


@pytest.mark.parametrize("saved", [True, False], ids=["with a save", "with none"])
@pytest.mark.parametrize("command", ["switch", "checkout"])
def test_a_history_begun_anew_in_a_copy_is_refused_with_where_its_files_are(kept, command, saved):
    copy = a_copy(kept)
    git(copy, command, "-q", "--orphan", "fresh")
    write(copy / "new.md", "new\n")
    if saved:
        git(copy, "add", "-A")
        git(copy, "commit", "-q", "-m", "anew")
    before = history.saves(str(kept))

    one = listed(kept)
    assert (one["usable"], one["left_its_branch"], one["unmerged"], one["unsaved"]) == (True, True, int(saved), not saved)
    assert "new.md" in copies.changed_files(str(kept), "pricing")
    with pytest.raises(ValueError) as refused:
        merge(kept)
    assert str(refused.value) == (
        "This copy began a history of its own, with no save in common with the folder, so it cannot be merged. Its files "
        f"are in {copy}. Copy what you need into the folder, then throw the copy away.")
    assert history.saves(str(kept)) == before and (copy / "new.md").exists()
    assert copies.throw_away(str(kept), "pricing", True) == {"thrown_away": "pricing"}


# ── what is not ours ──────────────────────────────────────────────────────────


def test_only_a_copy_joyfillia_made_is_one(kept):
    place = kept / ".worktrees"
    a_copy(kept)
    git(kept, "worktree", "add", "-q", "-b", "hermes/task-1", str(place / "task-1"))  # the engine's own
    git(kept, "worktree", "add", "-q", "--lock", "--reason", "mine", "-b", "mine", str(place / "mine"))
    git(kept, "worktree", "add", "-q", "--detach", str(place / "loose"))
    git(kept, "worktree", "add", "-q", "--lock", "--reason", archive.LOCK, "--detach", str(kept.parent / "elsewhere"))
    assert listed(kept)["name"] == "pricing"


def test_a_copy_with_the_lock_of_an_earlier_joyfillia_is_still_one(kept):
    copy = a_copy(kept)
    git(copy, "switch", "-q", "--detach")
    git(copy, "branch", "-q", "-D", "joyfillia/pricing")
    (kept / ".git" / "worktrees" / "pricing" / "locked").write_text(archive._OLD_LOCK + "\n", encoding="utf-8")
    assert listed(kept)["left_its_branch"] is True
