"""The wall as a hidden save (ledger, 24 November 2026): before an Agent's terminal step, git keeps
every file of the Workspace's folder that is not in its last save, or changed since, in a commit no
branch shows (`history.keep_unsaved`), with an index of Joyfillia's own in the data folder.

Every test runs on a temporary folder, with git's own settings for the whole computer pointed at a
temporary file, so the real ones are never read or changed.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest
from conftest import HELD, part, slow

history = part("history")
LIMIT = history.UNSAVED_SECONDS
"""The real limit, read at import, before any test holds it (`conftest.HELD`): pinned below, used by the slow tests."""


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


@slow
def test_a_hundred_thousand_new_files_do_not_keep_a_small_one_out(kept, place, monkeypatch):
    """Review 093, N1: a budget of files or of time is starved by a big folder. One command. On Windows the save
    goes on for minutes after the step (brief 129), so the test waits for it rather than leave it to the next. A speed,
    with the real limit; the rule is the everyday test below."""
    monkeypatch.setattr(history, "UNSAVED_SECONDS", LIMIT)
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
    wait_for_the_save(place, most=1800)


def test_a_big_new_folder_still_being_added_does_not_keep_a_small_one_out(kept, place, monkeypatch):
    """Review 093, N1, at a size that runs in seconds (brief 129): the big pass is held back on purpose until the
    step has stopped waiting, and the small file is held all the same. The step does not wait at all (a limit of
    none), and the test waits for the big pass to begin: nothing here depends on how fast this computer is
    (brief 129, send back 2)."""
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    for folder in range(30):
        here = kept / "junk" / f"d{folder:02}"
        here.mkdir(parents=True)
        for number in range(100):
            (here / f"f{number}.txt").write_text(str(folder * 100 + number), encoding="utf-8")
    monkeypatch.setattr(history, "_FIRST", 200)
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0)
    began, go_on = threading.Event(), threading.Event()
    real = history._run

    def slow_big_pass(folder, *args, feed=None, **more):
        if "update-index" in args and feed is not None and feed.count(b"\0") > history._FIRST:
            began.set()
            go_on.wait(HELD)
        return real(folder, *args, feed=feed, **more)

    monkeypatch.setattr(history, "_run", slow_big_pass)
    try:
        first = history.keep_unsaved(str(kept), place)
        assert not first.whole and first.going_on
        assert began.wait(HELD)
        assert hidden(kept, "mine.txt") == "The Owner's own words"
        assert hidden(kept, "junk/d29/f99.txt") is None  # the big pass is still held back
    finally:
        go_on.set()
    wait_for_the_save(place)
    assert hidden(kept, "junk/d29/f99.txt") == "2999"


@slow
def test_the_oldest_of_three_thousand_files_is_kept_when_the_others_were_all_touched(kept, place, monkeypatch):
    """Review 093, N2: the newest change first starves the oldest. A speed, with the real limit: 3 000 files whole
    within 5 s. The rule (the small folder first, the rest after) is the everyday test above."""
    monkeypatch.setattr(history, "UNSAVED_SECONDS", LIMIT)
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
    monkeypatch.setattr(history, "UNSAVED_SECONDS", HELD)
    assert history.keep_unsaved(str(kept), place).whole
    assert hidden(kept, "draft.txt") == "My first chapter"


def test_the_time_limit_is_five_seconds():
    assert LIMIT == 5


def test_a_folder_with_no_history_of_its_own_is_left_to_the_versions(tmp_path, place):
    folder = tmp_path / "plain"
    folder.mkdir()
    (folder / "a.txt").write_text("a", encoding="utf-8")
    assert history.keep_unsaved(str(folder), place) is None
    assert not (folder / ".git").exists()


def test_old_hidden_saves_are_thinned_to_the_last_fifty_and_one_a_day_for_two_weeks(kept, place, monkeypatch):
    """At a tenth of the size (brief 129, send back 2: 105 saves took 113 s): the newest 5 and one a day for 4 days,
    thinned past 10, from 10 days and 8 saves today, as 50, 14 and 100 from 30 days and 75 today. The real numbers
    are pinned below."""
    monkeypatch.setattr(history, "UNSAVED_KEPT", 5)
    monkeypatch.setattr(history, "UNSAVED_DAYS", 4)
    monkeypatch.setattr(history, "_THIN_AT", 10)
    start = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)
    for day in range(10):
        (kept / "draft.txt").write_text(f"day {day}", encoding="utf-8")
        history.keep_unsaved(str(kept), place, now=start + timedelta(days=day))
    today = start + timedelta(days=10)
    for number in range(8):
        (kept / "draft.txt").write_text(f"today {number}", encoding="utf-8")
        history.keep_unsaved(str(kept), place, now=today + timedelta(minutes=number))

    chain = git(kept, "log", "--first-parent", "--format=%ct %s", history.UNSAVED).splitlines()
    assert len(chain) <= history._THIN_AT
    times = [datetime.fromtimestamp(int(line.split()[0]), UTC) for line in chain]
    assert times[:history.UNSAVED_KEPT] == sorted(times[:history.UNSAVED_KEPT], reverse=True)
    older = {moment.date() for moment in times if moment < today}
    assert {(today - timedelta(days=back)).date() for back in range(1, history.UNSAVED_DAYS)} <= older
    assert start.date() not in older
    assert hidden(kept, "draft.txt") == "today 7"


def test_the_thinning_keeps_fifty_and_fourteen_days_past_a_hundred():
    assert (history.UNSAVED_KEPT, history.UNSAVED_DAYS, history._THIN_AT) == (50, 14, 100)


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


# ── brief 108: the hidden save holds (review 093, re-check 2) ─────────────────


def wait_for_the_save(place, most=900):
    """Until no hidden save of this place goes on in the background."""
    ending = time.monotonic() + most
    while history.keeping(place):
        assert time.monotonic() < ending, "the hidden save never finished"
        time.sleep(0.2)


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="a mode of 000 shuts nobody out on Windows or for root")
def test_108_a_file_nobody_may_read_does_not_stop_the_save_and_is_counted_and_named(kept, place):
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    shut = kept / "shut.txt"
    shut.write_text("nobody may read this", encoding="utf-8")
    shut.chmod(0)
    try:
        done = history.keep_unsaved(str(kept), place)
        again = history.keep_unsaved(str(kept), place)
    finally:
        shut.chmod(0o644)

    assert done.whole and again.whole
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert hidden(kept, "shut.txt") is None
    assert done.unread == 1 and done.unread_names == ("shut.txt",)


@pytest.mark.skipif(sys.platform != "win32", reason="a file another program holds open is a Windows lock")
def test_108_a_file_another_program_holds_open_does_not_stop_the_save(kept, place):
    import _winapi

    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    book = kept / "book.xlsx"
    book.write_bytes(b"a workbook")
    handle = _winapi.CreateFile(str(book), 0x80000000, 0, 0, 3, 0, 0)  # read, shared with nobody, open existing
    try:
        done = history.keep_unsaved(str(kept), place)
    finally:
        _winapi.CloseHandle(handle)

    assert done.whole
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert done.unread == 1 and done.unread_names == ("book.xlsx",)


def test_108_a_file_with_mixed_line_ends_under_safecrlf_is_held_and_stops_nothing(kept, place):
    git(kept, "config", "core.safecrlf", "true")
    git(kept, "config", "core.autocrlf", "true")
    (kept / "mixed.txt").write_bytes(b"one\r\ntwo\nthree\r\n")
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.unread == 0
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert hidden(kept, "mixed.txt").replace("\r\n", "\n") == "one\ntwo\nthree\n"


def test_108_an_empty_nested_repository_stops_nothing_and_its_files_are_held_by_its_own_save(kept, place):
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    (kept / "fresh").mkdir()
    git(kept / "fresh", "init", "-q")
    (kept / "fresh" / "idea.txt").write_text("A new project, no save yet", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.unread == 0
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert "fresh" in done.nested
    assert hidden(kept / "fresh", "idea.txt") == "A new project, no save yet"


@pytest.fixture
def nested(kept):
    """A sub-folder with a history of its own and one save."""
    proj = kept / "proj"
    proj.mkdir()
    (proj / "a.txt").write_text("saved in proj", encoding="utf-8")
    git(proj, "init", "-q")
    git(proj, "add", "a.txt")
    git(proj, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "first")
    return proj


def test_108_a_nested_repository_s_unsaved_work_is_held_by_its_own_hidden_save(kept, nested, place):
    (nested / "a.txt").write_text("changed, never saved", encoding="utf-8")
    (nested / "new.txt").write_text("new, never saved", encoding="utf-8")
    own_index = (nested / ".git" / "index").read_bytes()
    head = git(nested, "rev-parse", "HEAD")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.nested == ("proj",)
    assert hidden(nested, "a.txt") == "changed, never saved"
    assert hidden(nested, "new.txt") == "new, never saved"
    assert (nested / ".git" / "index").read_bytes() == own_index
    assert git(nested, "rev-parse", "HEAD") == head
    held = history.unsaved_holds(str(nested), [("new.txt", str(nested / "new.txt"))])
    assert held == {"new.txt"}
    assert [found for found in place.rglob("index") if found != place / "index"]  # an index of its own


def test_108_a_nested_repository_inside_a_nested_one_is_held_too(kept, nested, place):
    inner = nested / "lib"
    inner.mkdir()
    git(inner, "init", "-q")
    (inner / "deep.txt").write_text("two histories down", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and set(done.nested) == {"proj", "proj/lib"}
    assert hidden(inner, "deep.txt") == "two histories down"


def test_108_at_most_a_few_nested_repositories_are_held_and_the_rest_are_named(kept, place, monkeypatch):
    """The rule below with the most set to 3 (brief 129): the same order, count and names, in seconds."""
    assert history.UNSAVED_NESTED == 20  # the most itself, pinned here as the large test below runs only on demand
    monkeypatch.setattr(history, "UNSAVED_NESTED", 3)
    for number in range(5):
        sub = kept / f"p{number:02}"
        sub.mkdir()
        git(sub, "init", "-q")
        (sub / "x.txt").write_text(str(number), encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole
    assert done.nested == ("p00", "p01", "p02") and done.nested_left == ("p03", "p04")
    assert hidden(kept / "p02", "x.txt") == "2"
    assert subprocess.run(["git", "-C", str(kept / "p04"), "rev-parse", "-q", "--verify", history.UNSAVED],
                          capture_output=True, check=False).returncode != 0


@pytest.mark.skipif(
    os.environ.get("JOYFILLIA_SLOW_TESTS") != "1",
    reason="22 histories take about 240 calls to git: on Windows each takes 50 to 150 ms and the save 6 to 10 s "
           "(brief 129); the rule is proved with the most set small above, and the most itself is pinned there. "
           "Set JOYFILLIA_SLOW_TESTS=1.")
def test_108_at_most_twenty_nested_repositories_are_held_and_the_rest_are_named(kept, place, monkeypatch):
    for number in range(22):
        sub = kept / f"p{number:02}"
        sub.mkdir()
        git(sub, "init", "-q")
        (sub / "x.txt").write_text(str(number), encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole
    assert len(done.nested) == 20 and done.nested_left == ("p20", "p21")
    assert hidden(kept / "p19", "x.txt") == "19"
    assert subprocess.run(["git", "-C", str(kept / "p21"), "rev-parse", "-q", "--verify", history.UNSAVED],
                          capture_output=True, check=False).returncode != 0


def test_108_a_worktree_of_the_folders_own_history_inside_it_is_not_given_a_save_of_its_own(kept, place):
    (kept / "draft.txt").write_text("in the folder", encoding="utf-8")
    git(kept, "worktree", "add", "-q", str(kept / "copy"))
    (kept / "copy" / "other.txt").write_text("in the copy", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and "copy" not in done.nested
    assert hidden(kept, "draft.txt") == "in the folder"


def test_108_a_file_over_50_mb_is_left_out_named_and_the_small_one_beside_it_is_held_at_once(kept, place):
    """Review 093, re-check 2, block 3: one 300 MB unsaved file made every step ask."""
    chunk = os.urandom(1 << 20)
    with open(kept / "film.mov", "wb") as big:
        big.writelines(chunk for _ in range(300))
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")

    first = history.keep_unsaved(str(kept), place)

    assert first.whole
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert hidden(kept, "film.mov") is None
    assert first.too_big == 1 and first.too_big_names == ("film.mov",)
    (kept / "mine.txt").write_text("The Owner's words, later", encoding="utf-8")
    second = history.keep_unsaved(str(kept), place)
    assert second.whole and hidden(kept, "mine.txt") == "The Owner's words, later"
    assert history.UNSAVED_LARGEST == 50 * 1024 * 1024


def many_new_files_ask_once_then_a_later_step_finds_them_all_held(kept, place, folders, limit=None):
    for folder in range(folders):
        here = kept / "junk" / f"d{folder:04}"
        here.mkdir(parents=True)
        for number in range(100):
            (here / f"f{number}.txt").write_text(str(folder * 100 + number), encoding="utf-8")
    seconds = history.UNSAVED_SECONDS
    if limit is not None:
        history.UNSAVED_SECONDS = limit
    try:
        first = history.keep_unsaved(str(kept), place)
    finally:
        history.UNSAVED_SECONDS = seconds

    assert not first.whole and first.going_on
    wait_for_the_save(place)
    later = history.keep_unsaved(str(kept), place)
    assert later.whole and not later.going_on
    names = git(kept, "ls-tree", "-r", "--name-only", "-z", history.UNSAVED, "--", "junk").split("\0")
    assert len([name for name in names if name]) == folders * 100


def test_108_many_new_files_ask_once_then_a_later_step_finds_them_all_held(kept, place, monkeypatch):
    """Review 093, re-check 2, block 3, at a size that runs in seconds (brief 129): the limit is set to none, so
    the save goes on in the background, past the first pass of `_FIRST` files, and a later step, given the usual
    limit, finds it whole."""
    monkeypatch.setattr(history, "_FIRST", 200)
    many_new_files_ask_once_then_a_later_step_finds_them_all_held(kept, place, 30, limit=0)


@slow
def test_108_three_hundred_thousand_new_files_ask_once_then_a_later_step_finds_them_all_held(kept, place):
    """Review 093, re-check 2, block 3: the save went on being ended at the limit, so every step asked."""
    many_new_files_ask_once_then_a_later_step_finds_them_all_held(kept, place, 3000, limit=LIMIT)


def test_108_a_save_that_goes_on_after_the_limit_finishes_and_the_next_step_does_not_ask(kept, place, monkeypatch):
    (kept / "draft.txt").write_text("My first chapter", encoding="utf-8")
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0)

    first = history.keep_unsaved(str(kept), place)

    assert not first.whole and first.going_on
    wait_for_the_save(place)
    assert hidden(kept, "draft.txt") == "My first chapter"  # finished afterwards, nobody waiting
    monkeypatch.setattr(history, "UNSAVED_SECONDS", HELD)  # the next step waits for it
    assert history.keep_unsaved(str(kept), place).whole


def test_108_one_save_at_a_time_per_folder_and_a_lock_left_by_a_program_that_ended_is_taken_over(kept, place, monkeypatch):
    (kept / "draft.txt").write_text("My first chapter", encoding="utf-8")
    place.mkdir(parents=True)
    busy = place / "busy"
    busy.write_text("another step", encoding="utf-8")
    monkeypatch.setattr(history, "UNSAVED_SECONDS", 0.5)

    waited = history.keep_unsaved(str(kept), place)

    assert not waited.whole and waited.going_on
    assert hidden(kept, "draft.txt") is None and busy.read_text(encoding="utf-8") == "another step"
    old = time.time() - 120
    os.utime(busy, (old, old))
    monkeypatch.setattr(history, "UNSAVED_SECONDS", HELD)  # the lock is taken over at once
    assert history.keep_unsaved(str(kept), place).whole
    assert hidden(kept, "draft.txt") == "My first chapter"
    assert not busy.exists()


@pytest.mark.parametrize("damage", ["garbage", "cut"])
def test_108_a_damaged_private_index_repairs_itself_once(kept, place, damage):
    (kept / "draft.txt").write_text("one", encoding="utf-8")
    assert history.keep_unsaved(str(kept), place).whole
    index = place / "index"
    whole_index = index.read_bytes()
    index.write_bytes(b"not an index at all\n" * 10 if damage == "garbage" else whole_index[: len(whole_index) // 2])
    (kept / "draft.txt").write_text("two", encoding="utf-8")
    (kept / "more.txt").write_text("more", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole
    assert hidden(kept, "draft.txt") == "two" and hidden(kept, "more.txt") == "more"
    assert hidden(kept, "notes.md") == "Prices for June" and hidden(kept, "site/index.html") == "<h1>Cakes</h1>"
    assert (place / "index.damaged").is_file()
    assert history.keep_unsaved(str(kept), place).whole


@pytest.mark.parametrize("name", ["google-credentials.json", "google-credentials-shop.json", "client_secret.json",
                                  "client_secret_123.apps.googleusercontent.com.json", "release.jks", "app/debug.keystore"])
def test_108_more_names_that_hold_secrets_are_never_kept(kept, place, name):
    assert history.holds_secrets(name)
    (kept / name).parent.mkdir(parents=True, exist_ok=True)
    (kept / name).write_text("a secret", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.left_out == 1
    assert hidden(kept, name) is None


def test_108_the_readers_answer_a_file_in_a_nested_history_from_its_own_saves(kept, nested, place):
    (nested / "new.txt").write_text("new, never saved", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    files = [("proj/new.txt", str(nested / "new.txt")), ("proj/a.txt", str(nested / "a.txt"))]

    assert history.unsaved_holds(str(kept), files) == {"proj/new.txt", "proj/a.txt"}
    assert history.saved_holds(str(kept), files) == {"proj/a.txt"}
    (nested / "new.txt").unlink()
    assert history.bring_back_unsaved(str(kept), "proj/new.txt") == {"brought_back": "proj/new.txt"}
    assert (nested / "new.txt").read_text(encoding="utf-8") == "new, never saved"
    with pytest.raises(LookupError):
        history.bring_back_unsaved(str(kept), "proj/never.txt")


def test_108_a_nested_history_kept_outside_the_folder_gets_no_save_there_and_is_counted(kept, place, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    git(elsewhere, "init", "-q")
    proj = kept / "proj"
    proj.mkdir()
    (proj / ".git").write_text(f"gitdir: {elsewhere / '.git'}\n", encoding="utf-8")
    (proj / "a.txt").write_text("in the folder", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and "proj" not in done.nested and "proj/" in done.unread_names
    assert subprocess.run(["git", "-C", str(elsewhere), "rev-parse", "-q", "--verify", history.UNSAVED],
                          capture_output=True, check=False).returncode != 0


# ── brief 108, send back 1 (review 114): bringing back looks through the chain ──


def test_108b_a_file_removed_comes_back_with_its_bytes_two_saving_steps_later(kept, place):
    words = b"Notes for the June order\r\nline two\n\x00binary tail"
    (kept / "notes.txt").write_bytes(words)
    assert history.keep_unsaved(str(kept), place).whole  # the step before `rm notes.txt`
    (kept / "notes.txt").unlink()
    for number in range(2):
        (kept / "other.txt").write_text(f"change {number}", encoding="utf-8")
        assert history.keep_unsaved(str(kept), place).whole  # two more steps, each changing something
    assert hidden(kept, "notes.txt") is None  # the newest save no longer holds it

    assert history.bring_back_unsaved(str(kept), "notes.txt") == {"brought_back": "notes.txt"}
    assert (kept / "notes.txt").read_bytes() == words


def test_108b_the_versions_of_a_file_are_listed_newest_first_and_an_older_one_can_be_asked_for(kept, place):
    (kept / "draft.txt").write_text("first words", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "draft.txt").write_text("second, longer words", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "other.txt").write_text("unrelated", encoding="utf-8")
    history.keep_unsaved(str(kept), place)

    listed = history.unsaved_versions(str(kept), "draft.txt")

    assert [entry["size"] for entry in listed] == [len("second, longer words"), len("first words")]
    assert all(set(entry) == {"save", "at", "size"} for entry in listed)
    assert listed[0]["at"] >= listed[1]["at"]
    (kept / "draft.txt").unlink()
    history.bring_back_unsaved(str(kept), "draft.txt", version=listed[1]["save"])
    assert (kept / "draft.txt").read_text(encoding="utf-8") == "first words"
    (kept / "draft.txt").unlink()
    history.bring_back_unsaved(str(kept), "draft.txt")
    assert (kept / "draft.txt").read_text(encoding="utf-8") == "second, longer words"
    (kept / "draft.txt").unlink()
    for strange in ("HEAD", "main", "--source=x", "0" * 40, listed[0]["save"][:12]):
        with pytest.raises(LookupError):
            history.bring_back_unsaved(str(kept), "draft.txt", version=strange)
    assert history.unsaved_versions(str(kept), "never.txt") == []


def test_108b_unsaved_holds_finds_a_file_in_an_older_hidden_save(kept, place):
    (kept / "draft.txt").write_text("version one", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "draft.txt").write_text("version two", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "draft.txt").write_text("version one", encoding="utf-8")  # back as it was, no step since

    assert history.unsaved_holds(str(kept), [("draft.txt", str(kept / "draft.txt"))]) == {"draft.txt"}


def test_108b_a_file_removed_in_a_nested_history_comes_back_two_steps_later(kept, nested, place):
    (nested / "new.txt").write_text("new, never saved", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (nested / "new.txt").unlink()
    for number in range(2):
        (nested / "a.txt").write_text(f"change {number}", encoding="utf-8")
        history.keep_unsaved(str(kept), place)

    assert [entry["size"] for entry in history.unsaved_versions(str(kept), "proj/new.txt")] == [16]
    assert history.bring_back_unsaved(str(kept), "proj/new.txt") == {"brought_back": "proj/new.txt"}
    assert (nested / "new.txt").read_text(encoding="utf-8") == "new, never saved"


@pytest.mark.parametrize("pointed", ["../.git", "{git}", "../.git/modules/../objects", "../.git/worktrees/x"],
                         ids=["relative", "absolute", "inside", "worktrees"])
def test_108b_a_git_file_that_points_back_at_the_folders_own_history_is_not_a_nested_one(kept, place, pointed):
    """Review 114, should-fix 4: `gitdir: ../.git` made the next save run inside the sub-folder."""
    (kept / "mine.txt").write_text("The Owner's own words", encoding="utf-8")
    sub = kept / "x"
    sub.mkdir()
    (sub / "file.txt").write_text("in x", encoding="utf-8")
    (sub / ".git").write_text("gitdir: " + pointed.format(git=kept / ".git") + "\n", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)
    again = history.keep_unsaved(str(kept), place)

    assert done.whole and again.whole and "x" not in done.nested and "x" not in again.nested
    assert hidden(kept, "mine.txt") == "The Owner's own words"
    assert history.unsaved_holds(str(kept), [("mine.txt", str(kept / "mine.txt"))]) == {"mine.txt"}


def test_108b_a_submodule_is_a_nested_history_whose_setting_keeps_it_out_and_it_is_counted(kept, place, tmp_path):
    """Its history lives in the folder's own `.git/modules`, so it is a nested one, not the folder's again; its
    `core.worktree` is a setting `history.py` refuses (`UNSAFE_SETTINGS`), so it is counted, not kept (debt)."""
    source = tmp_path / "lib-source"
    source.mkdir()
    (source / "lib.txt").write_text("library", encoding="utf-8")
    git(source, "init", "-q")
    git(source, "add", "lib.txt")
    git(source, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "lib")
    git(kept, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "lib")
    (kept / "lib" / "new.txt").write_text("new in the submodule", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert history._nested_kind(str(kept.resolve()), "lib", lambda *args: history._run(str(kept.resolve()), *args)) == "own"
    assert done.whole and "lib" not in done.nested and "lib/" in done.unread_names


# ── brief 108, send back 1 (review 114, block 2): what the last save's rules ignore ──


@pytest.fixture
def project(tmp_path):
    """A folder whose saved rules ignore build output, with that output in it."""
    made = tmp_path / "Shop"
    made.mkdir()
    (made / ".gitignore").write_text("node_modules/\ndist/\n__pycache__/\n*.pyc\n*.log\n.env\n", encoding="utf-8")
    (made / "app.py").write_text("print('shop')", encoding="utf-8")
    history.ensure_history(str(made))
    for name in ("node_modules/left-pad/index.js", "dist/app.js", "__pycache__/app.cpython-312.pyc", "a/b.pyc",
                 "temp.log", ".env", "notes.md"):
        (made / name).parent.mkdir(parents=True, exist_ok=True)
        (made / name).write_text(f"made: {name}", encoding="utf-8")
    return made


def test_108b_regenerable_names_what_the_saved_rules_ignore_and_holds_no_secret(project):
    names = ["node_modules", "dist", "__pycache__", "a/b.pyc", "temp.log", ".env", "notes.md", "app.py", "a"]

    # `a` holds only `a/b.pyc`, which the rules ignore: the whole of it is made again (send back 2 asks a folder
    # with `--directory`).
    assert history.regenerable(str(project), names) == {"node_modules", "dist", "__pycache__", "a/b.pyc", "temp.log", "a"}


def test_108b_a_secret_inside_an_ignored_folder_keeps_it_from_being_regenerable(project):
    (project / "node_modules" / "left-pad" / ".env").write_text("KEY=x", encoding="utf-8")

    assert history.regenerable(str(project), ["node_modules", "dist"]) == {"dist"}


def test_108b_a_rule_not_yet_saved_makes_nothing_regenerable(project):
    with open(project / ".gitignore", "a", encoding="utf-8") as rules:
        rules.write("notes.md\n*.cache\n")
    (project / "x.cache").write_text("cached", encoding="utf-8")

    assert history.regenerable(str(project), ["notes.md", "x.cache", "temp.log"]) == {"temp.log"}


def test_108b_a_folder_with_no_history_answers_none(tmp_path):
    (tmp_path / "plain").mkdir()
    assert history.regenerable(str(tmp_path / "plain"), ["node_modules"]) is None


# ── brief 108, send back 2 (review 117) ──────────────────────────────────────


@pytest.mark.parametrize("revert", [["checkout", "--", "."], ["restore", "."], ["reset", "-q", "--hard"]],
                         ids=["checkout", "restore", "reset"])
def test_108c_an_edit_a_revert_undid_comes_back_and_what_was_there_is_kept_first(kept, place, revert):
    edited = b"Prices for July, edited by hand\r\n"
    (kept / "notes.md").write_bytes(edited)
    assert history.keep_unsaved(str(kept), place).whole  # the step that ran the revert
    git(kept, *revert)
    assert (kept / "notes.md").read_text(encoding="utf-8") == "Prices for June"

    assert history.read_unsaved(str(kept), "notes.md") == edited  # the screen reads it without writing
    assert (kept / "notes.md").read_text(encoding="utf-8") == "Prices for June"
    assert history.bring_back_unsaved(str(kept), "notes.md") == {"brought_back": "notes.md"}

    assert (kept / "notes.md").read_bytes() == edited
    held = [history.read_unsaved(str(kept), "notes.md", version=entry["save"])
            for entry in history.unsaved_versions(str(kept), "notes.md")]
    assert b"Prices for June" in held  # what was there before bringing back is kept, nothing is lost


def test_108c_bringing_back_what_is_already_there_changes_nothing(kept, place):
    (kept / "draft.txt").write_text("same", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    tip = git(kept, "rev-parse", history.UNSAVED)

    with pytest.raises(ValueError):
        history.bring_back_unsaved(str(kept), "draft.txt")
    assert git(kept, "rev-parse", history.UNSAVED) == tip


def test_108c_read_unsaved_refuses_what_no_hidden_save_holds(kept, place):
    (kept / "draft.txt").write_text("words", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    for strange, version in (("never.txt", None), ("draft.txt", "HEAD"), ("../x", None), ("draft.txt", "0" * 40)):
        with pytest.raises(LookupError):
            history.read_unsaved(str(kept), strange, version=version)


@pytest.mark.skipif(sys.platform == "win32", reason="a symbolic link; the junction is the Windows test below")
def test_108c_bringing_back_through_a_link_that_leads_outside_is_refused(kept, place, tmp_path):
    (kept / "sub").mkdir()
    (kept / "sub" / "notes.txt").write_text("kept in sub", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    for found in (kept / "sub").iterdir():
        found.unlink()
    (kept / "sub").rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (kept / "sub").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError):
        history.bring_back_unsaved(str(kept), "sub/notes.txt")
    assert (kept / "sub").is_symlink() and not (outside / "notes.txt").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="a junction is a Windows link")
def test_108c_bringing_back_through_a_junction_that_leads_outside_is_refused(kept, place, tmp_path):
    import _winapi

    (kept / "sub").mkdir()
    (kept / "sub" / "notes.txt").write_text("kept in sub", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "sub" / "notes.txt").unlink()
    (kept / "sub").rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    _winapi.CreateJunction(str(outside), str(kept / "sub"))

    with pytest.raises(ValueError):
        history.bring_back_unsaved(str(kept), "sub/notes.txt")
    assert not (outside / "notes.txt").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="git walks into a junction, a Windows link; a symbolic link it keeps as one")
@pytest.mark.parametrize("older", [False, True], ids=["this Python", "without os.path.isjunction, as on 3.11"])
def test_173_the_hidden_save_does_not_follow_a_junction_out_of_the_folder(kept, place, tmp_path, monkeypatch, older):
    import _winapi

    if older:  # send back 2: the same answer on every Python the project allows
        monkeypatch.delattr(os.path, "isjunction", raising=False)

    outside = tmp_path / "Owner files"
    outside.mkdir()
    (outside / "theirs.txt").write_text("the Owner's words", encoding="utf-8")
    (kept / "site" / "deep").mkdir()
    links = [kept / "elsewhere", kept / "site" / "deep" / "j"]
    for link in links:
        _winapi.CreateJunction(str(outside), str(link))
    _winapi.CreateJunction(str(kept / "site"), str(kept / "inlink"))  # leads inside: kept as before
    (kept / "draft.txt").write_text("words", encoding="utf-8")
    try:
        done = history.keep_unsaved(str(kept), place)
        held = hidden_names(kept)
        assert "draft.txt" in held and not any(name.startswith(("elsewhere/", "site/deep/j/")) for name in held)
        # Named as left out, in the same list as files git could not read; the save is whole all the same.
        assert done.whole and {"elsewhere/", "site/deep/j/"} <= set(done.unread_names)
        assert "inlink/" not in done.unread_names
        with pytest.raises((LookupError, ValueError)):
            history.bring_back_unsaved(str(kept), "elsewhere/theirs.txt")
        assert (outside / "theirs.txt").read_text(encoding="utf-8") == "the Owner's words"
    finally:
        for link in [*links, kept / "inlink"]:
            os.rmdir(link)


def test_173_sb1_nothing_beyond_a_symbolic_link_out_of_the_folder_is_given_to_git(kept, place, tmp_path):
    """The link form, which runs on every system (review 180, finding 8): a folder put back as a link to the
    Owner's files keeps what was saved, and the link is named as left out."""
    (kept / "sub").mkdir()
    (kept / "sub" / "notes.txt").write_text("kept in sub", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "sub" / "notes.txt").unlink()
    (kept / "sub").rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "notes.txt").write_text("the Owner's other words", encoding="utf-8")
    try:
        os.symlink(outside, kept / "sub", target_is_directory=True)
    except OSError:
        pytest.skip("this account may not make a symbolic link; the junction tests cover Windows")
    try:
        done = history.keep_unsaved(str(kept), place)
        assert hidden(kept, "sub/notes.txt") == "kept in sub"
        assert "sub/" in done.unread_names and "sub/notes.txt" not in done.unread_names
        assert (outside / "notes.txt").read_text(encoding="utf-8") == "the Owner's other words"
    finally:
        os.unlink(kept / "sub")


def test_173_a_folder_whose_kind_cannot_be_told_is_left_out_of_the_hidden_save(kept, monkeypatch):
    def fails(path):
        raise PermissionError(13, "denied")

    root = os.path.normcase(os.path.realpath(kept))
    assert history._through_link_out(str(kept), "site/index.html", root, {}) is None
    monkeypatch.setattr(history.os.path, "islink", fails)
    assert history._through_link_out(str(kept), "site/index.html", root, {}) == "site/"
    assert history._through_link_out(str(kept), "notes.md", root, {}) is None  # no folder above it to tell


@pytest.mark.skipif(sys.platform != "win32", reason="git walks into a junction, a Windows link")
def test_173_a_junction_put_in_place_of_a_saved_folder_keeps_what_was_saved_and_stores_nothing_beyond(kept, place, tmp_path):
    import _winapi

    (kept / "sub").mkdir()
    (kept / "sub" / "notes.txt").write_text("kept in sub", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "sub" / "notes.txt").unlink()
    (kept / "sub").rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "notes.txt").write_text("the Owner's other words", encoding="utf-8")
    (outside / "more.txt").write_text("more of the Owner's", encoding="utf-8")
    _winapi.CreateJunction(str(outside), str(kept / "sub"))
    try:
        done = history.keep_unsaved(str(kept), place)
        assert hidden(kept, "sub/notes.txt") == "kept in sub" and "sub/more.txt" not in hidden_names(kept)
        assert "sub/" in done.unread_names
        with pytest.raises(ValueError):
            history.bring_back_unsaved(str(kept), "sub/notes.txt")  # never written through the junction
        assert (outside / "notes.txt").read_text(encoding="utf-8") == "the Owner's other words"
    finally:
        os.rmdir(kept / "sub")


@pytest.mark.skipif(sys.platform == "win32", reason="the hook is a shell script")
@pytest.mark.parametrize("setting", ["hooks", "fsmonitor", "credential", "ssh"])
def test_108c_settings_a_hidden_save_switches_off_for_itself_keep_the_wall_and_run_nothing(kept, place, tmp_path, setting):
    marker = tmp_path / "ran.txt"
    script = tmp_path / "hook.sh"
    script.write_text(f"#!/bin/sh\necho ran >> '{marker}'\nexit 0\n", encoding="utf-8")
    script.chmod(0o755)
    if setting == "hooks":
        hooks = kept / ".husky"
        hooks.mkdir()
        for name in ("pre-commit", "post-commit", "reference-transaction", "post-checkout", "post-index-change"):
            (hooks / name).write_text(script.read_text(encoding="utf-8"), encoding="utf-8")
            (hooks / name).chmod(0o755)
        git(kept, "config", "core.hooksPath", ".husky")
    elif setting == "fsmonitor":
        git(kept, "config", "core.fsmonitor", str(script))
    elif setting == "credential":
        git(kept, "config", "credential.helper", f"!{script}")
    else:
        git(kept, "config", "core.sshCommand", str(script))
    (kept / "draft.txt").write_text("never saved", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)
    (kept / "draft.txt").unlink()
    history.bring_back_unsaved(str(kept), "draft.txt")

    assert done is not None and done.whole
    assert hidden(kept, "draft.txt") == "never saved"
    assert not marker.exists()
    with pytest.raises(ValueError):
        history.save(str(kept), "a save")  # the rule for Save is not loosened


@pytest.mark.parametrize("setting", [("filter.x.clean", "cat"), ("core.worktree", "/tmp"), ("include.path", "../x"),
                                     ("core.gitProxy", "proxy"), ("core.attributesFile", "a"),
                                     ("core.alternateRefsCommand", "x")],
                         ids=["filter", "worktree", "include", "proxy", "attributes", "alternate-refs"])
def test_108c_a_setting_that_could_still_run_a_program_steps_the_hidden_save_aside(kept, place, setting):
    git(kept, "config", *setting)

    assert history.keep_unsaved(str(kept), place) is None  # the versions keep the folder instead


@pytest.mark.parametrize("name", ["prod.env", "app.env", ".env~", ".env copy", ".env.bak", "secrets.json", "secrets.yml",
                                  "main.tfvars", "kubeconfig", "dev.kubeconfig", "key.pem.bak", "server.pem~",
                                  "private.key.old", "id_rsa.old", ".htpasswd", "cert.p12.bak", "cert.pfx~"])
def test_108c_the_secrets_list_takes_these_names_and_their_backups_too(kept, place, name):
    assert history.holds_secrets(name)
    (kept / name).write_text("a secret", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.left_out == 1 and hidden(kept, name) is None


def test_108c_ordinary_names_like_the_secret_ones_are_still_kept():
    for name in ("environment.md", "keyboard.ts", "monkey.py", "secretsanta.md", "notes.txt", "README.md"):
        assert not history.holds_secrets(name), name


def test_108c_one_file_deep_in_an_ignored_folder_is_made_again_like_the_folder(project):
    """Review 117, nit: asked alone, a file two folders deep made git's own listing fail."""
    assert history.regenerable(str(project), ["node_modules/left-pad/index.js"]) == {"node_modules/left-pad/index.js"}
    assert history.regenerable(str(project), ["dist/app.js"]) == {"dist/app.js"}


# ── brief 108, after re-check 117: the secrets list both ways; an unreadable file in the way ──

_HOLD_SECRETS = [
    ".env", ".env.local", ".env.production", ".env~", ".env copy", ".env-prod", ".env_dev", ".envrc", "app.env",
    "secrets", "secrets.json", "secrets.yaml", "secrets.yml", "secrets.toml", "secrets.env", "secrets.ini",
    "secrets.txt", "secrets.xml", "secrets.properties", "secrets.json.bak", ".dockercfg", ".docker/config.json",
    "home/.docker/config.json", ".kube/config", "token.txt", "secret.txt", "env.local", ".netrc", ".npmrc", ".pypirc",
    "kubeconfig", "id_rsa", "server.pem~",
]
_NOT_SECRETS = [
    ".environment.md", ".envy", ".envelope.txt", "secrets.py", "secrets.ts", "secrets.md", "secrets.go",
    "secrets_test.py", "my_secrets.rs", "config.json", "docker/config.json", "kube/config", ".kube/cache.json",
    "tokens.txt", "token.py", "environment.ts", "README.md",
]


@pytest.mark.parametrize("name", _HOLD_SECRETS)
def test_108d_these_names_hold_secrets(name):
    assert history.holds_secrets(name)


@pytest.mark.parametrize("name", _NOT_SECRETS)
def test_108d_source_and_text_files_like_them_do_not(name):
    assert not history.holds_secrets(name)


def test_108d_the_hidden_save_follows_the_list_both_ways(kept, place):
    for name in _HOLD_SECRETS + _NOT_SECRETS:
        (kept / name).parent.mkdir(parents=True, exist_ok=True)
        (kept / name).write_text(f"text of {name}", encoding="utf-8")

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.left_out == len(_HOLD_SECRETS)
    assert [name for name in _HOLD_SECRETS if hidden(kept, name) is not None] == []
    assert [name for name in _NOT_SECRETS if hidden(kept, name) != f"text of {name}"] == []


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="a mode of 000 shuts nobody out on Windows or for root")
def test_108d_a_file_in_the_way_nobody_may_read_is_refused_in_the_same_words(kept, place):
    (kept / "draft.txt").write_text("kept words", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    (kept / "draft.txt").write_text("other words", encoding="utf-8")
    (kept / "draft.txt").chmod(0)
    try:
        with pytest.raises(ValueError, match="cannot be kept first"):
            history.bring_back_unsaved(str(kept), "draft.txt")
    finally:
        (kept / "draft.txt").chmod(0o644)
    assert (kept / "draft.txt").read_text(encoding="utf-8") == "other words"


# ── brief 129: the hidden save on Windows ─────────────────────────────────────


@pytest.mark.parametrize("held", [b"one\ntwo\n", b"one\r\ntwo\nthree\r\n", b"one\r\ntwo\r\n"], ids=["lf", "mixed", "crlf"])
def test_129_under_autocrlf_as_git_for_windows_sets_it_a_file_comes_back_byte_for_byte(kept, place, held):
    """Git for Windows sets `core.autocrlf=true` for every folder; the hidden save holds and gives back bytes as they
    are, whatever that setting says."""
    git(kept, "config", "core.autocrlf", "true")
    (kept / "draft.txt").write_bytes(held)

    history.keep_unsaved(str(kept), place)
    wait_for_the_save(place)  # the bytes are the rule here, not the time; a busy computer may finish in the background
    (kept / "draft.txt").unlink()

    assert history.read_unsaved(str(kept), "draft.txt") == held
    history.bring_back_unsaved(str(kept), "draft.txt")
    assert (kept / "draft.txt").read_bytes() == held
    assert history.unsaved_holds(str(kept), [("draft.txt", str(kept / "draft.txt"))]) == {"draft.txt"}


def loose_objects(folder) -> int:
    objects = folder / ".git" / "objects"
    return sum(len(files) for here, _, files in os.walk(objects) if len(os.path.basename(here)) == 2)


@pytest.mark.skipif(sys.platform != "win32", reason="packing is for Windows' cost of each object file; elsewhere a "
                    "loose file costs little and a call that dies leaves no unfinished pack (review 144)")
def test_129_many_new_files_go_into_one_pack_and_a_few_stay_loose(kept, place, monkeypatch):
    """On Windows each object file git writes costs about 10 ms; past `_PACKED` names they go into one pack."""
    monkeypatch.setattr(history, "_PACKED", 20)
    (kept / "few").mkdir()
    for number in range(5):
        (kept / "few" / f"f{number}.txt").write_text(f"few {number}", encoding="utf-8")
    history.keep_unsaved(str(kept), place)
    loose, packs = loose_objects(kept), len(list((kept / ".git" / "objects" / "pack").glob("*.pack")))
    (kept / "many").mkdir()
    for number in range(50):
        (kept / "many" / f"f{number}.txt").write_text(f"many {number}", encoding="utf-8")

    assert history.keep_unsaved(str(kept), place).whole

    assert len(list((kept / ".git" / "objects" / "pack").glob("*.pack"))) == packs + 1
    assert loose_objects(kept) - loose < 50  # the trees and the commit only
    assert hidden(kept, "many/f49.txt") == "many 49" and hidden(kept, "few/f4.txt") == "few 4"


def test_129_nested_histories_with_no_save_cost_no_call_each_at_an_unchanged_step(kept, place, monkeypatch):
    """Git refuses a nested history with no save in an index, one at a time: each cost a call at every step."""
    for number in range(6):
        sub = kept / f"p{number}"
        sub.mkdir()
        git(sub, "init", "-q")
        (sub / "x.txt").write_text(str(number), encoding="utf-8")
    assert history.keep_unsaved(str(kept), place).whole
    calls: list[tuple[str, ...]] = []
    real = history._run
    monkeypatch.setattr(history, "_run", lambda folder, *args, **more: calls.append((folder, *args)) or real(folder, *args, **more))

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and len(done.nested) == 6
    assert [call for call in calls if "update-index" in call] == []
    assert hidden(kept / "p5", "x.txt") == "5"


def test_129_a_file_that_cannot_be_read_found_by_git_is_left_out_with_every_other_such_file(kept, place, monkeypatch):
    """The look at whether a file can be read is made only once git could not read one (brief 129), and then for all."""
    for name in ("a.txt", "b.txt", "c.txt", "mine.txt"):
        (kept / name).write_text(name, encoding="utf-8")
    shut = {"a.txt", "b.txt", "c.txt"}
    real = history._run

    def git_that_cannot_read(folder, *args, feed=None, **more):
        if "update-index" in args and feed:
            names = [name for name in feed.decode().split("\0") if name]
            stuck = [name for name in names if name in shut]
            if stuck:
                return subprocess.CompletedProcess(args, 128, b"", f"fatal: Unable to process path {stuck[0]}\n".encode())
        return real(folder, *args, feed=feed, **more)

    monkeypatch.setattr(history, "_run", git_that_cannot_read)
    monkeypatch.setattr(history, "_readable", lambda whole, name: name not in shut)

    done = history.keep_unsaved(str(kept), place)

    assert done.whole and done.unread == 3 and set(done.unread_names) == shut
    assert hidden(kept, "mine.txt") == "mine.txt"


def test_129_no_file_is_opened_by_this_program_when_git_reads_them_all(kept, place, monkeypatch):
    """On Windows the antivirus makes this program's first open of a new file cost about 6 ms; git's does not."""
    def opened(*_args):
        raise AssertionError("opened before git asked")

    monkeypatch.setattr(history, "_readable", opened)
    for number in range(30):
        (kept / f"page{number}.md").write_text(f"page {number}", encoding="utf-8")

    assert history.keep_unsaved(str(kept), place).whole
    assert hidden(kept, "page29.md") == "page 29"


# ── send back 1 of 129 (review 144) ──────────────────────────────────────────


def hidden_bytes(folder, path) -> bytes | None:
    done = subprocess.run(
        ["git", "-C", str(folder), "cat-file", "blob", f"{history.UNSAVED}:{path}"], capture_output=True, timeout=60,
        check=False)
    return done.stdout if done.returncode == 0 else None


def spy_filter(own_git_settings, tmp_path):
    """A filter of the computer's own settings that leaves a mark each time it runs; the folder only names it."""
    spied = tmp_path / "spied.txt"
    mark = spied.as_posix()
    own_git_settings.write_text(
        f"[filter \"spy\"]\n\tclean = echo ran >> '{mark}'; cat\n\tsmudge = echo ran >> '{mark}'; cat\n", encoding="utf-8")
    return spied


_HELD = {"lf.txt": b"one\ntwo\n", "crlf.txt": b"one\r\ntwo\r\n", "mixed.txt": b"one\r\ntwo\nthree\r\n",
         "id.txt": b"$Id: kept as written $\r\n"}


@pytest.mark.parametrize("rule", ["* text=auto eol=crlf", "* -text", "* ident", "* filter=spy"])
def test_129_no_attribute_of_the_folder_changes_what_the_hidden_save_holds_or_gives_back(
        kept, place, own_git_settings, tmp_path, rule):
    """Review 144, finding 2: a folder's `.gitattributes` changed line ends in and out while `unsaved_holds` said held;
    a filter it names must never run."""
    spied = spy_filter(own_git_settings, tmp_path)
    (kept / ".gitattributes").write_text(rule + "\n", encoding="utf-8")
    for name, held in _HELD.items():
        (kept / name).write_bytes(held)

    history.keep_unsaved(str(kept), place)
    wait_for_the_save(place)

    for name, held in _HELD.items():
        assert hidden_bytes(kept, name) == held, name
        assert history.read_unsaved(str(kept), name) == held, name
        (kept / name).unlink()
        history.bring_back_unsaved(str(kept), name)
        assert (kept / name).read_bytes() == held, name
        assert history.unsaved_holds(str(kept), [(name, str(kept / name))]) == {name}
    assert not spied.exists()


def test_129_attributes_in_the_folders_own_history_set_the_hidden_save_aside(kept, place, own_git_settings, tmp_path):
    """`.git/info/attributes` outranks every other source of attributes and git has no switch for it: a folder that
    has one is left to the versions, as one with a filter in its own settings is."""
    spied = spy_filter(own_git_settings, tmp_path)
    (kept / ".git" / "info" / "attributes").write_text("# the Owner's\n* filter=spy\n", encoding="utf-8")
    (kept / "draft.txt").write_text("unsaved words", encoding="utf-8")

    assert history.keep_unsaved(str(kept), place) is None
    assert not spied.exists()
    assert hidden(kept, "draft.txt") is None


def test_129_info_attributes_with_comments_only_keep_the_hidden_save(kept, place):
    (kept / ".git" / "info" / "attributes").write_text("# nothing set\n\n", encoding="utf-8")
    (kept / "draft.txt").write_text("unsaved words", encoding="utf-8")

    assert history.keep_unsaved(str(kept), place) is not None
    wait_for_the_save(place)
    assert hidden(kept, "draft.txt") == "unsaved words"


def test_129_a_git_that_does_not_know_the_attribute_source_refuses_and_holds_nothing(kept, place, monkeypatch):
    """Git before 2.42 stops at `--attr-source`: the save fails and asks; it never holds bytes changed."""
    monkeypatch.setattr(history, "_HIDDEN_SAVE_SETTINGS", tuple(
        setting.replace("--attr-source=", "--attr-source-unknown=") for setting in history._HIDDEN_SAVE_SETTINGS))
    (kept / ".gitattributes").write_text("* text=auto eol=crlf\n", encoding="utf-8")
    (kept / "lf.txt").write_bytes(b"one\ntwo\n")

    with pytest.raises(ValueError):
        history.keep_unsaved(str(kept), place)
    assert hidden(kept, "lf.txt") is None


@pytest.mark.parametrize("how", ["held open", "shut"])
def test_129_a_packed_call_that_dies_leaves_no_unfinished_pack_in_the_folders_history(kept, place, how):
    """Review 144, finding 3: one file git could not read among 150 left a `tmp_pack_*` as large as what changed in
    the Owner's `.git`, one more at each step. Another git's own unfinished pack is never touched."""
    if how == "held open" and sys.platform != "win32":
        pytest.skip("only Windows lets a program hold a file open so that nobody else may read it")
    if how == "shut" and (sys.platform == "win32" or os.geteuid() == 0):
        pytest.skip("a mode of 000 shuts nobody out on Windows or for root")
    packs = kept / ".git" / "objects" / "pack"
    packs.mkdir(parents=True, exist_ok=True)
    (packs / "tmp_pack_theirs").write_bytes(b"another git's pack, still being written")
    (kept / "many").mkdir()
    for number in range(150):
        (kept / "many" / f"f{number:03}.txt").write_text(f"file {number}", encoding="utf-8")
    shut = kept / "many" / "f007.txt"
    handle = None
    if how == "held open":
        import _winapi
        handle = _winapi.CreateFile(str(shut), 0x80000000, 0, 0, 3, 0, 0)  # read, shared with nobody, open existing
    else:
        shut.chmod(0)
    try:
        history.keep_unsaved(str(kept), place)
        wait_for_the_save(place)
        done = history.keep_unsaved(str(kept), place)
    finally:
        if handle is not None:
            _winapi.CloseHandle(handle)
        else:
            shut.chmod(0o644)

    assert sorted(path.name for path in packs.iterdir() if path.name.startswith("tmp")) == ["tmp_pack_theirs"]
    assert done.whole and done.unread == 1 and done.unread_names == ("many/f007.txt",)
    assert hidden(kept, "many/f149.txt") == "file 149" and hidden(kept, "many/f007.txt") is None
    assert git(kept, "fsck", "--connectivity-only", "--no-dangling").strip() == ""


def test_129_the_engine_ends_at_once_while_nested_saves_still_run(kept, place, tmp_path):
    """Review 144, finding 1: the nested saves' threads kept the engine from ending until they finished (44 s). A save
    cut off that way is never called whole: the next step makes it again."""
    inner = kept / "proj"
    inner.mkdir()
    git(inner, "init", "-q")
    (inner / "x.txt").write_text("nested words", encoding="utf-8")
    child = tmp_path / "child.py"
    child.write_text(
        "import os, sys, time\n"
        f"sys.path[:0] = {sys.path!r}\n"
        "from conftest import part\n"
        "import threading\n"
        "history = part('history')\n"
        "history.UNSAVED_SECONDS = 0\n"  # the step does not wait; the child waits for the nested save to begin
        "reached = threading.Event()\n"
        "real = history._run\n"
        f"inner = os.path.normcase({str(inner.resolve())!r})\n"
        "def slow(folder, *args, **more):\n"
        "    if os.path.normcase(folder) == inner:\n"
        "        print('NESTED', flush=True)\n"
        "        reached.set()\n"
        "        time.sleep(60)\n"
        "    return real(folder, *args, **more)\n"
        "history._run = slow\n"
        f"done = history.keep_unsaved({str(kept)!r}, {str(place)!r})\n"
        f"reached.wait({HELD})\n"
        "print('ANSWER', done.whole, flush=True)\n", encoding="utf-8")

    started = subprocess.Popen([sys.executable, str(child)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    lines: list[str] = []
    while not lines or not lines[-1].startswith("ANSWER"):
        line = started.stdout.readline()
        assert line, "the child ended without an answer"
        lines.append(line.strip())
    answered = time.monotonic()
    try:
        started.wait(timeout=40)
    except subprocess.TimeoutExpired:
        started.kill()
        started.wait()
    ended = time.monotonic()

    assert lines[0] == "NESTED" and lines[-1] == "ANSWER False"
    assert ended - answered < 20  # a thread that held the end would hold it for the 60 s of its sleep
    assert history.unsaved_holds(str(inner), [("x.txt", str(inner / "x.txt"))]) == set()
    long_ago = time.time() - 3600
    os.utime(place / "busy", (long_ago, long_ago))  # the child's lock, left as by an engine that ended
    history.keep_unsaved(str(kept), place)
    wait_for_the_save(place)
    later = history.keep_unsaved(str(kept), place)
    assert later.whole and "proj" in later.nested and hidden(inner, "x.txt") == "nested words"
