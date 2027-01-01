"""Which folders are Joyfillia's copies (`copies_found`), and what becomes of one whose worker switched to another
branch, or to none: it stays listed, its merge brings in what it holds now, and a save it left behind keeps it (brief 384, S1).

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a temporary file, so
the real ones are never read or changed.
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


# ── a merge brings in only what was made in the copy (brief 393, S2) ──────────


def dated(seconds: float) -> dict[str, str]:
    return {name: f"@{int(time.time() + seconds)} +0000" for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}


@pytest.fixture
def draft(kept, monkeypatch) -> Path:
    """The person's own unfinished branch, two saves made an hour ago; the folder is back on its own."""
    main = git(kept, "symbolic-ref", "--short", "HEAD").strip()
    git(kept, "switch", "-q", "-c", "draft")
    with monkeypatch.context() as then:
        for name, value in dated(-3600).items():
            then.setenv(name, value)
        commit(kept, "half.md", "half done\n")
        commit(kept, "more.md", "more\n")
    git(kept, "switch", "-q", main)
    return kept


def refused(folder: Path, line: str = "The work of a worker") -> str:
    before = (history.saves(str(folder)), branches(folder), git(folder, "status", "--porcelain"))
    with pytest.raises(ValueError) as said:
        copies.merge_copy(str(folder), "pricing", line)
    assert (history.saves(str(folder)), branches(folder), git(folder, "status", "--porcelain")) == before
    return str(said.value)


def not_its_own(count: str) -> str:
    return (f"This copy left the line of saves it began on, and {count} not made in it, so it is not merged. Ask its Agent to put "
            "its work back where the copy began, then merge again; or throw the copy away.")


def test_a_copy_that_went_over_to_the_persons_own_branch_is_not_merged_and_says_how_many_saves(draft):
    copy = a_copy(draft)
    git(copy, "switch", "-q", "draft")
    commit(copy, "prices.md", "Sponge 11\n")
    write(copy / "new.md", "new\n")
    tip = git(copy, "rev-parse", "HEAD")

    assert refused(draft) == not_its_own("2 of the saves it would bring in were")

    assert git(copy, "rev-parse", "HEAD") == tip and (copy / "new.md").exists()  # nor is a save made on the person's branch
    assert not (draft / "half.md").exists()
    assert listed(draft)["not_merged"] == not_its_own("2 of the saves it would bring in were")
    # What it says to do works: the worker's own save goes where the copy began.
    git(copy, "stash", "-q", "-u")
    git(copy, "switch", "-q", "joyfillia/pricing")
    git(copy, "cherry-pick", "draft")
    git(copy, "stash", "pop", "-q")
    assert "not_merged" not in listed(draft)
    assert merge(draft) == {"merged": True, "removed": True, "clash": []}
    assert (draft / "prices.md").exists() and (draft / "new.md").exists() and not (draft / "half.md").exists()


def test_one_save_of_another_line_taken_into_its_own_new_branch_stops_the_merge(draft):
    copy = a_copy(draft)
    git(copy, "switch", "-q", "-c", "feature")
    git(copy, "merge", "-q", "--no-ff", "--no-edit", "draft~1")
    assert refused(draft) == not_its_own("1 of the saves it would bring in was")


@pytest.mark.parametrize("how", ["emptied", "never written"])
def test_a_copy_with_no_record_of_where_it_began_does_not_take_the_next_line_for_it(draft, how):
    if how == "never written":
        git(draft, "config", "core.logAllRefUpdates", "false")
    copy = a_copy(draft)
    record = draft / ".git" / "worktrees" / "pricing" / "logs" / "HEAD"
    if how == "never written":
        git(draft, "config", "--unset", "core.logAllRefUpdates")
        assert not record.exists() or not record.read_bytes()
    record.parent.mkdir(exist_ok=True)
    record.write_bytes(b"")
    git(copy, "switch", "-q", "draft")
    assert record.read_bytes()  # git began the record again, at the person's own branch
    assert refused(draft) == not_its_own("2 of the saves it would bring in were")
    assert not (draft / "half.md").exists()


@pytest.mark.parametrize("newer", [False, True], ids=["older than the copy", "newer than the copy"])
def test_a_copy_that_stands_on_the_online_copys_saves_is_not_merged(kept, monkeypatch, tmp_path, newer):
    bare, other = tmp_path / "online.git", tmp_path / "Other"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, timeout=30)
    git(kept, "remote", "add", "origin", str(bare))
    git(kept, "push", "-q", "-u", "origin", "HEAD")
    subprocess.run(["git", "clone", "-q", str(bare), str(other)], check=True, timeout=30)
    with monkeypatch.context() as then:
        for name, value in dated(3600 if newer else -3600).items():
            then.setenv(name, value)
        commit(other, "theirs.md", "theirs\n")
    git(other, "push", "-q")
    copy = a_copy(kept)
    git(copy, "fetch", "-q", "origin")
    git(copy, "switch", "-q", "--detach", git(kept, "rev-parse", "--abbrev-ref", "@{upstream}").strip())
    commit(copy, "prices.md", "Sponge 11\n")
    assert refused(kept) == not_its_own("1 of the saves it would bring in was")
    assert not (kept / "theirs.md").exists()


def test_work_of_the_second_the_copy_was_made_in_is_its_own(kept, monkeypatch):
    copy = a_copy(kept)
    made = (kept / ".git" / "worktrees" / "pricing" / "commondir").stat().st_mtime
    os.utime(kept / ".git" / "worktrees" / "pricing" / "commondir", (int(made) + 0.9, int(made) + 0.9))
    git(copy, "switch", "-q", "-c", "feature")
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, f"@{int(made)} +0000")
    commit(copy, "prices.md", "Sponge 11\n")
    assert merge(kept)["removed"] is True


def test_the_saves_a_copy_came_back_with_are_its_own_when_its_worker_goes_on_elsewhere(kept, monkeypatch):
    """A copy made again from the engine's archive is younger than its own saves: they are where it began this time."""
    copy = a_copy(kept)
    with monkeypatch.context() as then:
        for name, value in dated(-3600).items():
            then.setenv(name, value)
        commit(copy, "prices.md", "Sponge 11\n")
    git(kept, "worktree", "unlock", str(copy))
    git(kept, "worktree", "remove", "--force", str(copy))
    git(kept, "worktree", "add", "-q", "--lock", "--reason", archive.LOCK, str(copy), "joyfillia/pricing")
    git(copy, "switch", "-q", "-c", "feature")
    commit(copy, "new.md", "new\n")
    assert merge(kept)["removed"] is True and (kept / "prices.md").read_text(encoding="utf-8") == "Sponge 11\n"


def test_a_copy_whose_age_cannot_be_told_is_not_merged(kept):
    copy = a_copy(kept)
    git(copy, "switch", "-q", "-c", "feature")
    commit(copy, "prices.md", "Sponge 11\n")
    with pytest.MonkeyPatch.context() as now:
        now.setattr(part("copies_size"), "made", lambda admin: None)
        assert "cannot tell" in refused(kept)
        assert "cannot tell" in listed(kept)["not_merged"]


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
    with pytest.raises(ValueError) as said:
        merge(kept)
    assert one["not_merged"] == str(said.value) == (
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
