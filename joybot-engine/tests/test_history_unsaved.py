"""The wall as a hidden save (ledger, 24 November 2026): before an Agent's terminal step, git keeps
every file of the Workspace's folder that is not in its last save, or changed since, in a commit no
branch shows (`history.keep_unsaved`), with an index of Joyfillia's own in the data folder.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import os
import subprocess
import time
from datetime import UTC, datetime, timedelta

import pytest
from conftest import part

history = part("history")


def git(folder, *args, check=True) -> str:
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=60, check=check)
    return done.stdout


def hidden(folder, path) -> str | None:
    """What the last hidden save holds for `path`, or None."""
    done = subprocess.run(
        ["git", "-C", str(folder), "show", f"{history.UNSAVED}:{path}"], capture_output=True, timeout=60, check=False)
    return done.stdout.decode("utf-8") if done.returncode == 0 else None


def hidden_names(folder) -> set[str]:
    return set(git(folder, "ls-tree", "-r", "--name-only", "-z", history.UNSAVED).split("\0")) - {""}


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return settings


@pytest.fixture
def place(tmp_path):
    """Where the data folder keeps the hidden save's own index for one Workspace."""
    return tmp_path / "data" / "unsaved" / "1"


@pytest.fixture
def kept(tmp_path):
    """A folder whose history is kept: a page and notes saved, logs and builds ignored, one file in
    `build/` saved all the same."""
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>", encoding="utf-8")
    (made / "notes.md").write_text("Prices for June", encoding="utf-8")
    (made / ".gitignore").write_text("*.log\n/build/\n", encoding="utf-8")
    history.ensure_history(str(made))
    (made / "build").mkdir()
    (made / "build" / "tracked.txt").write_text("saved on purpose", encoding="utf-8")
    git(made, "add", "-f", "build/tracked.txt")
    git(made, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "keep one build file")
    return made


def test_new_and_changed_files_are_in_the_hidden_save_and_no_branch_or_index_of_the_folder_moves(kept, place):
    (kept / "draft.txt").write_text("My first chapter", encoding="utf-8")
    (kept / "notes.md").write_text("Prices for July", encoding="utf-8")
    head = git(kept, "rev-parse", "HEAD")
    status = git(kept, "status", "--porcelain")
    own_index = (kept / ".git" / "index").read_bytes()

    done = history.keep_unsaved(str(kept), place)

    assert (kept / ".git" / "index").read_bytes() == own_index
    assert done.whole and done.kept
    assert hidden(kept, "draft.txt") == "My first chapter"
    assert hidden(kept, "notes.md") == "Prices for July"
    assert hidden(kept, "site/index.html") == "<h1>Cakes</h1>"
    assert git(kept, "rev-parse", "HEAD") == head
    assert git(kept, "status", "--porcelain") == status
    assert history.UNSAVED.encode() not in subprocess.run(
        ["git", "-C", str(kept), "branch", "-a"], capture_output=True, check=True).stdout
    assert len(history.saves(str(kept))["saves"]) == 2
    assert (place / "index").is_file()


def test_each_hidden_save_follows_the_last_and_nothing_changed_makes_none(kept, place):
    (kept / "draft.txt").write_text("one", encoding="utf-8")
    first = history.keep_unsaved(str(kept), place).kept
    assert history.keep_unsaved(str(kept), place).kept == first
    (kept / "draft.txt").write_text("two", encoding="utf-8")
    second = history.keep_unsaved(str(kept), place).kept
    assert second != first
    assert git(kept, "rev-parse", f"{second}^").strip() == first
    assert git(kept, "rev-parse", history.UNSAVED).strip() == second


def test_a_hundred_thousand_new_files_do_not_keep_a_small_one_out(kept, place):
    """Review 093, N1: a budget of files or of time is starved by a big folder. One command."""
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    for folder in range(1000):
        here = kept / "junk" / f"d{folder:03}"
        here.mkdir(parents=True)
        for number in range(100):
            (here / f"f{number}.txt").write_text(str(folder * 100 + number), encoding="utf-8")

    started = time.monotonic()
    history.keep_unsaved(str(kept), place)

    assert time.monotonic() - started < history.UNSAVED_SECONDS + 2  # at most a second to end what ran over
    assert hidden(kept, "mine.txt") == "The Owner's own words"


def test_the_oldest_of_three_thousand_files_is_kept_when_the_others_were_all_touched(kept, place):
    """Review 093, N2: the newest change first starves the oldest."""
    (kept / "many").mkdir()
    for number in range(2999):
        (kept / "many" / f"page{number}.md").write_text(f"page {number}", encoding="utf-8")
    oldest = kept / "aaa-oldest.md"
    oldest.write_text("Written last year", encoding="utf-8")
    year_ago = time.time() - 365 * 86400
    os.utime(oldest, (year_ago, year_ago))
    now = time.time()
    for number in range(2999):
        os.utime(kept / "many" / f"page{number}.md", (now, now))

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "aaa-oldest.md") == "Written last year"
    assert hidden(kept, "many/page2998.md") == "page 2998"


def test_folders_named_like_builds_are_kept_unless_git_ignores_them(kept, place):
    """Review 093, N3: no folder is left out by its name; what git ignores stays out, as from Save."""
    for name, text in (("src/build/config.ts", "export const shop = 1"), ("docs/build/guide.md", "How to bake"),
                       ("dist/notes.md", "Release notes"), ("node_modules/mine/x.js", "mine")):
        (kept / name).parent.mkdir(parents=True, exist_ok=True)
        (kept / name).write_text(text, encoding="utf-8")
    (kept / "build" / "tracked.txt").write_text("changed on purpose", encoding="utf-8")
    (kept / "build" / "out.js").write_text("made again by a program", encoding="utf-8")
    (kept / "today.log").write_text("a log", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "src/build/config.ts") == "export const shop = 1"
    assert hidden(kept, "docs/build/guide.md") == "How to bake"
    assert hidden(kept, "dist/notes.md") == "Release notes"
    assert hidden(kept, "node_modules/mine/x.js") == "mine"
    assert hidden(kept, "build/tracked.txt") == "changed on purpose"
    assert hidden(kept, "build/out.js") is None
    assert hidden(kept, "today.log") is None


def test_a_file_saved_later_on_purpose_in_an_ignored_folder_is_kept_when_it_changes(kept, place):
    history.keep_unsaved(str(kept), place)
    (kept / "build" / "forced.txt").write_text("saved on purpose too", encoding="utf-8")
    git(kept, "add", "-f", "build/forced.txt")
    git(kept, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "one more")
    (kept / "build" / "forced.txt").write_text("then changed", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "build/forced.txt") == "then changed"


def test_a_line_added_to_the_ignore_rules_hides_nothing(kept, place):
    """Review 093, N3: `*/` in `.gitignore` would hide every folder from git."""
    history.keep_unsaved(str(kept), place)
    with open(kept / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write("*/\n*.md\n")
    (kept / "chapters").mkdir()
    (kept / "chapters" / "one.md").write_text("Chapter one", encoding="utf-8")
    (kept / "site" / "index.html").write_text("<h1>New cakes</h1>", encoding="utf-8")
    (kept / "fresh.md").write_text("Fresh words", encoding="utf-8")
    (kept / "today.log").write_text("ignored before, and still", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "chapters/one.md") == "Chapter one"
    assert hidden(kept, "site/index.html") == "<h1>New cakes</h1>"
    assert hidden(kept, "fresh.md") == "Fresh words"
    assert hidden(kept, "today.log") is None


def test_a_rule_kept_in_an_earlier_hidden_save_still_hides_nothing_until_the_owner_saves(kept, place):
    with open(kept / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write("*/\n")
    history.keep_unsaved(str(kept), place)
    (kept / "chapters").mkdir()
    (kept / "chapters" / "two.md").write_text("Chapter two, written later", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "chapters/two.md") == "Chapter two, written later"


def test_a_rules_file_in_a_folder_hides_nothing_either(kept, place):
    (kept / "site" / "about.html").write_text("About us", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "site" / ".gitignore").write_text("*\n", encoding="utf-8")
    (kept / "site" / "menu.html").write_text("The menu", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "site/menu.html") == "The menu"


def test_the_folders_own_exclude_file_hides_nothing(kept, place):
    history.keep_unsaved(str(kept), place)
    (kept / ".git" / "info").mkdir(exist_ok=True)
    (kept / ".git" / "info" / "exclude").write_text("*\n", encoding="utf-8")
    (kept / "late.txt").write_text("Written after the rule", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "late.txt") == "Written after the rule"


def test_rules_made_before_the_first_hidden_save_are_judged_against_the_last_save(kept, place):
    with open(kept / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write("*.txt\n")
    (kept / "draft.txt").write_text("Hidden by a rule written today", encoding="utf-8")

    history.keep_unsaved(str(kept), place)

    assert hidden(kept, "draft.txt") == "Hidden by a rule written today"


SECRET_FILES = (".env", "site/.env.local", "creds.json", "creds-prod.json", "service-account.json",
                "service-account-shop.json", "key.pem", ".git-credentials", "deploy/id_ed25519")


def test_files_that_hold_secrets_are_never_kept_and_are_counted(kept, place):
    for name in SECRET_FILES:
        (kept / name).parent.mkdir(parents=True, exist_ok=True)
        (kept / name).write_text(f"secret of {name}", encoding="utf-8")
    (kept / "draft.txt").write_text("not a secret", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole
    assert done.left_out == len(SECRET_FILES)
    assert hidden(kept, "draft.txt") == "not a secret"
    assert not hidden_names(kept) & set(SECRET_FILES)
    for name in SECRET_FILES:
        blob = subprocess.run(
            ["git", "-C", str(kept), "hash-object", "--stdin"], input=f"secret of {name}".encode(),
            capture_output=True, check=True).stdout.decode().strip()
        assert subprocess.run(["git", "-C", str(kept), "cat-file", "-e", blob], capture_output=True,
                              check=False).returncode != 0


def test_when_time_runs_out_it_says_so_and_never_raises_and_the_next_one_works(kept, place, monkeypatch):
    (kept / "draft.txt").write_text("My first chapter", encoding="utf-8")
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0.0)
    done = history.keep_unsaved(str(kept), place)
    assert not done.whole
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 5.0)
    assert history.keep_unsaved(str(kept), place).whole
    assert hidden(kept, "draft.txt") == "My first chapter"


def test_the_time_limit_is_five_seconds():
    assert history.UNSAVED_SECONDS == 5


def test_a_folder_with_no_history_of_its_own_is_left_to_the_versions(tmp_path, place):
    folder = tmp_path / "plain"
    folder.mkdir()
    (folder / "a.txt").write_text("a", encoding="utf-8")
    assert history.keep_unsaved(str(folder), place) is None
    assert not (folder / ".git").exists()


def test_old_hidden_saves_are_thinned_to_the_last_fifty_and_one_a_day_for_two_weeks(kept, place):
    start = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)
    for day in range(30):
        (kept / "draft.txt").write_text(f"day {day}", encoding="utf-8")
        history.keep_unsaved(str(kept), place, now=start + timedelta(days=day))
    today = start + timedelta(days=30)
    for number in range(75):
        (kept / "draft.txt").write_text(f"today {number}", encoding="utf-8")
        history.keep_unsaved(str(kept), place, now=today + timedelta(minutes=number))

    chain = git(kept, "log", "--first-parent", "--format=%ct %s", history.UNSAVED).splitlines()
    assert len(chain) <= history.UNSAVED_KEPT + history.UNSAVED_DAYS + 40
    times = [datetime.fromtimestamp(int(line.split()[0]), UTC) for line in chain]
    assert times[:history.UNSAVED_KEPT] == sorted(times[:history.UNSAVED_KEPT], reverse=True)
    older = {moment.date() for moment in times if moment < today}
    assert {(today - timedelta(days=back)).date() for back in range(1, history.UNSAVED_DAYS)} <= older
    assert start.date() not in older
    assert hidden(kept, "draft.txt") == "today 74"


def test_the_readers_tell_what_the_hidden_save_holds_and_bring_a_file_back(kept, place):
    (kept / "draft.txt").write_text("My first chapter", encoding="utf-8")
    (kept / "other.txt").write_text("other", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "other.txt").write_text("other, changed after", encoding="utf-8")

    files = [("draft.txt", str(kept / "draft.txt")), ("other.txt", str(kept / "other.txt"))]
    assert history.unsaved_holds(str(kept), files) == {"draft.txt"}

    (kept / "draft.txt").unlink()
    assert history.bring_back_unsaved(str(kept), "draft.txt") == {"brought_back": "draft.txt"}
    assert (kept / "draft.txt").read_text(encoding="utf-8") == "My first chapter"
    with pytest.raises(ValueError):
        history.bring_back_unsaved(str(kept), "draft.txt")  # it is there now
    with pytest.raises(LookupError):
        history.bring_back_unsaved(str(kept), "never.txt")
    for strange in ("../outside.txt", "/etc/hosts", "draft.txt\nnotes.md", "site/../notes.md"):
        with pytest.raises(LookupError):
            history.bring_back_unsaved(str(kept), strange)


def test_the_readers_know_nothing_before_a_hidden_save(kept):
    assert history.unsaved_holds(str(kept), [("notes.md", str(kept / "notes.md"))]) == set()
