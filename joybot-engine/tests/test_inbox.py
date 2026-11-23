"""The Inbox's record: which section anything belongs in, and the notes of For your info.

Against a real store in a temporary data folder, with a clock the test moves by hand.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

store_part = part("store")
books_part = part("books")
inbox_part = part("inbox")
mission_books = part("mission_books")
missions = part("missions")

DAY = "2026-11-16T00:00:00Z"


class Clock:
    """A clock the test moves by hand."""

    def __init__(self, at: str = "2026-11-16T09:00:00Z") -> None:
        self.at = at

    def __call__(self) -> str:
        return self.at

    def days_later(self, days: float) -> None:
        from datetime import datetime, timedelta

        moved = datetime.strptime(self.at, "%Y-%m-%dT%H:%M:%SZ") + timedelta(days=days)
        self.at = moved.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def store(root: Path):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def books(store, clock):
    return books_part.Books(store, now=clock)


@pytest.fixture
def inbox(store, clock):
    return inbox_part.Inbox(store, now=clock)


def lines(section) -> list[str]:
    return [item.line for item in section.items]


# ── which section ────────────────────────────────────────────────────────────


def test_something_that_waits_is_in_needs_you_a_note_in_for_your_info_and_what_was_answered_in_done():
    section = inbox_part.section

    assert section("request", answered=False) == "needs_you"
    assert section("request", answered=True) == "done"
    assert section("note", answered=False) == "for_your_info"
    assert section("note", answered=True) == "done"


def test_a_kind_nobody_knows_is_refused_rather_than_put_somewhere():
    with pytest.raises(ValueError):
        inbox_part.section("whatever", answered=False)


# ── notes ────────────────────────────────────────────────────────────────────


def test_a_note_is_in_for_your_info_until_it_is_read_and_then_in_done(inbox):
    note = inbox.add_note("loop_result", "The Monday sales summary is ready", link="/sessions/abc", agent="ganza")

    seen = inbox.look(today_from=DAY)
    assert lines(seen.for_your_info) == ["The Monday sales summary is ready"]
    assert (seen.for_your_info.count, seen.done.count, seen.needs_you.count) == (1, 0, 0)
    [item] = seen.for_your_info.items
    assert (item.kind, item.note, item.link, item.agent, item.read) == ("note", "loop_result", "/sessions/abc", "ganza", False)

    inbox.mark_read(note.id)

    seen = inbox.look(today_from=DAY)
    assert (seen.for_your_info.count, seen.done.count) == (0, 1)
    assert lines(seen.done) == ["The Monday sales summary is ready"]
    assert seen.done.items[0].read is True


def test_reading_a_note_again_neither_fails_nor_makes_it_last_longer(inbox, clock):
    note = inbox.add_note("key", "Your Anthropic key does not answer")
    inbox.mark_read(note.id)
    first = inbox.look(today_from=DAY).done.items[0].at
    clock.days_later(10)

    inbox.mark_read(note.id)

    assert inbox.look(today_from=DAY).done.items[0].at == first


def test_reading_a_note_that_is_not_there_is_a_lookup_error(inbox):
    with pytest.raises(LookupError):
        inbox.mark_read(404)


def test_newest_notes_come_first(inbox, clock):
    inbox.add_note("app", "Mail signed out")
    clock.days_later(1)
    inbox.add_note("key", "Your key does not answer")

    assert lines(inbox.look(today_from=DAY).for_your_info) == ["Your key does not answer", "Mail signed out"]


@pytest.mark.parametrize(
    ("kind", "line", "link"),
    [
        ("nothing_like_it", "A line", ""),
        ("key", "", ""),
        ("key", "   \n  ", ""),
        ("key", "A line", "https://example.com/pay"),
        ("key", "A line", "//example.com/pay"),
        ("key", "A line", "javascript:alert(1)"),
        ("key", "A line", "settings"),
        ("key", "A line", "/a b"),
        ("key", "A line", "/a\\b"),
        ("key", "A line", "/a\nb"),
        ("key", "A line", "/" + "a" * 300),
    ],
)
def test_a_note_with_a_wrong_kind_an_empty_line_or_a_link_outside_the_app_is_refused(inbox, kind, line, link):
    with pytest.raises(ValueError):
        inbox.add_note(kind, line, link=link)

    assert inbox.look(today_from=DAY).for_your_info.count == 0


def test_a_line_is_one_line_and_not_longer_than_a_card_can_hold(inbox):
    inbox.add_note("loop_result", "First\n\nsecond\tthird  " + "x" * 1000)

    [item] = inbox.look(today_from=DAY).for_your_info.items

    assert "\n" not in item.line and "\t" not in item.line and "  " not in item.line
    assert len(item.line) <= inbox_part.MAX_LINE


def test_text_that_looks_like_sql_or_html_is_kept_as_text_and_changes_nothing(inbox, store):
    mean = "x'); DROP TABLE inbox_notes; -- <script>alert(1)</script>"
    inbox.add_note("refused", mean)

    assert lines(inbox.look(today_from=DAY).for_your_info) == [mean]
    assert store.read("SELECT count(*) FROM inbox_notes") == [(1,)]


def test_an_agents_name_that_is_not_a_name_is_refused(inbox):
    with pytest.raises(ValueError):
        inbox.add_note("refused", "A line", agent="frank; drop")


def test_the_table_cannot_be_filled_without_end_old_read_notes_go_first(store, clock, monkeypatch):
    monkeypatch.setattr(inbox_part, "MOST_NOTES", 5)
    inbox = inbox_part.Inbox(store, now=clock)
    first = inbox.add_note("app", "note 0")
    inbox.mark_read(first.id)
    for number in range(1, 8):
        clock.days_later(0.01)
        inbox.add_note("app", f"note {number}")

    kept = store.read("SELECT line FROM inbox_notes ORDER BY id")

    assert len(kept) == 5
    assert ("note 0",) not in kept          # the read one went first
    assert kept[-1] == ("note 7",)          # the newest is never the one dropped


def test_a_store_is_opened_twice_with_the_notes_table_in_it(root):
    for _ in range(2):
        opened = store_part.BrainStore(root / "joybot")
        assert opened.read("SELECT count(*) FROM inbox_notes") == [(0,)]
        opened.close()


# ── Done keeps 30 days ───────────────────────────────────────────────────────


def test_a_read_note_stays_in_done_for_30_days_and_is_then_forgotten(inbox, store, clock):
    note = inbox.add_note("app", "Mail signed out")
    inbox.mark_read(note.id)

    clock.days_later(29.9)
    assert lines(inbox.look(today_from=DAY).done) == ["Mail signed out"]

    clock.days_later(0.2)
    inbox.forget()
    assert inbox.look(today_from=DAY).done.count == 0
    assert store.read("SELECT count(*) FROM inbox_notes") == [(0,)]


def test_an_unread_note_is_never_forgotten_for_its_age(inbox, clock):
    inbox.add_note("app", "Mail signed out")
    clock.days_later(90)
    inbox.forget()

    assert lines(inbox.look(today_from=DAY).for_your_info) == ["Mail signed out"]


def test_how_long_done_keeps_is_30_days():
    assert inbox_part.DONE_KEPT_DAYS == 30


# ── requests: Needs you, then Done ───────────────────────────────────────────

DETAIL = {"to": "anna@example.com", "subject": "Quote", "body": "Dear Anna", "command": "agentmail send"}


def ask(books, call_id: str, agent: str = "frank", summary: str = "Email to anna@example.com: Quote"):
    return books.open_request(
        call_id=call_id, agent=agent, session_id="s1", tool="terminal", kind="email", summary=summary, detail=DETAIL
    )


def test_a_waiting_request_is_in_needs_you_and_moves_to_done_when_answered(inbox, books):
    request = ask(books, "c1")

    seen = inbox.look(today_from=DAY)
    assert lines(seen.needs_you) == ["Email to anna@example.com: Quote"]
    [item] = seen.needs_you.items
    assert (item.kind, item.ref, item.agent, item.id) == ("request", str(request.id), "frank", f"request:{request.id}")
    assert seen.done.count == 0

    books.close_request("c1", "approved")

    seen = inbox.look(today_from=DAY)
    assert seen.needs_you.count == 0
    [item] = seen.done.items
    assert (item.kind, item.outcome, item.line) == ("request", "approved", "Email to anna@example.com: Quote")


def test_a_declined_request_is_in_done_as_declined(inbox, books):
    ask(books, "c1")
    books.close_request("c1", "declined")

    assert [item.outcome for item in inbox.look(today_from=DAY).done.items] == ["declined"]


def test_done_forgets_an_answered_request_after_30_days(inbox, books, clock):
    ask(books, "c1")
    books.close_request("c1", "approved")

    clock.days_later(29.9)
    assert inbox.look(today_from=DAY).done.count == 1

    clock.days_later(0.2)
    assert inbox.look(today_from=DAY).done.count == 0


def test_the_oldest_waiting_request_is_not_hidden_by_newer_ones_and_the_newest_comes_first(inbox, books, clock):
    ask(books, "c1", summary="First")
    clock.days_later(0.5)
    ask(books, "c2", summary="Second")

    assert lines(inbox.look(today_from=DAY).needs_you) == ["Second", "First"]


# ── Budgets used up ──────────────────────────────────────────────────────────

T = {"input_tokens": 1200, "output_tokens": 80, "cache_read_tokens": 0, "cache_write_tokens": 0}


def spend(books, call_id: str, agent: str, cost: float):
    books.record_spend(call_id=call_id, agent=agent, kind="turn", model="m", provider="p", tokens=T, cost_usd=cost)


def limits(books, *, company: str = "", agent: str = "") -> None:
    """The Budgets for the test, in dollars; '' is no limit. The unset ones would be the engine's defaults."""
    books.set_setting(part("budget").COMPANY_KEY, company)
    books.set_setting(part("budget").AGENT_KEY, agent)


def test_a_company_budget_that_is_used_up_is_in_needs_you_and_one_that_is_not_is_not(inbox, books):
    limits(books, company="5.00")
    spend(books, "a", "frank", 4.0)
    assert inbox.look(today_from=DAY).needs_you.count == 0

    spend(books, "b", "frank", 1.0)

    [item] = inbox.look(today_from=DAY).needs_you.items
    assert (item.kind, item.ref) == ("budget", "company")
    assert "$5.00" in item.line


def test_an_agents_budget_is_in_needs_you_for_that_agent_only(inbox, books):
    limits(books, agent="1.00")
    spend(books, "a", "frank", 1.5)
    spend(books, "b", "shema", 0.2)

    [item] = inbox.look(today_from=DAY).needs_you.items

    assert (item.kind, item.ref, item.agent) == ("budget", "frank", "frank")


def test_spending_of_an_earlier_day_does_not_count_against_todays_budget(inbox, books, clock):
    limits(books, company="1.00")
    spend(books, "a", "frank", 2.0)
    clock.days_later(1)

    assert inbox.look(today_from="2026-11-17T00:00:00Z").needs_you.count == 0


def test_an_agents_name_is_used_in_its_line_when_the_names_are_known(store, books, clock):
    limits(books, agent="1.00")
    spend(books, "a", "frank", 1.5)
    inbox = inbox_part.Inbox(store, now=clock, names={"frank": "Frank"})

    assert lines(inbox.look(today_from=DAY).needs_you) == ["Frank's Budget for today, $1.00, is used up."]


# ── Agents waiting ───────────────────────────────────────────────────────────


def test_an_agent_waiting_for_the_owner_is_in_needs_you(inbox):
    seen = inbox.look(today_from=DAY, waiting_agents=["frank"])

    [item] = seen.needs_you.items
    assert (item.kind, item.ref, item.agent) == ("agent_waiting", "frank", "frank")


def test_an_agent_with_a_waiting_request_is_not_listed_a_second_time(inbox, books):
    ask(books, "c1", agent="frank")

    seen = inbox.look(today_from=DAY, waiting_agents=["frank", "shema"])

    assert sorted(item.kind for item in seen.needs_you.items) == ["agent_waiting", "request"]
    assert [item.ref for item in seen.needs_you.items if item.kind == "agent_waiting"] == ["shema"]


def test_an_agent_named_twice_is_listed_once(inbox):
    assert inbox.look(today_from=DAY, waiting_agents=["frank", "frank"]).needs_you.count == 1


# ── what Missions ask ────────────────────────────────────────────────────────


@pytest.fixture
def mission_store(store):
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    return mission_books.MissionBooks(store), workspace


def asks(inbox) -> list[tuple[str, str]]:
    return [(item.kind, item.ref) for item in inbox.look(today_from=DAY).needs_you.items]


def test_a_mission_the_owner_must_decide_or_that_failed_is_in_needs_you(inbox, mission_store):
    kept, workspace = mission_store
    ready = kept.open("Compare two suppliers", workspace.id, "teta")
    kept.set_state(ready.id, "for_owner")
    broken = kept.open("Price the boxes", workspace.id, "teta")
    kept.set_state(broken.id, "failed")
    kept.open("A Mission still being planned", workspace.id, "teta")
    working = kept.open("A Mission that works", workspace.id, "teta")
    kept.set_state(working.id, "working")

    assert sorted(asks(inbox)) == sorted([("mission", str(ready.id)), ("mission", str(broken.id))])


def test_a_mission_nobody_could_plan_asks_for_the_owner(inbox, mission_store):
    kept, workspace = mission_store
    stuck = kept.open("Plan me", workspace.id, "teta")
    for _ in range(mission_books.REFUSALS_MOST - 1):
        kept.note_refusal(stuck.id, "no")
    assert asks(inbox) == []

    kept.note_refusal(stuck.id, "no")

    assert asks(inbox) == [("mission", str(stuck.id))]


def test_a_mission_whose_plan_never_came_asks_once_the_time_a_plan_takes_has_passed(inbox, mission_store, clock):
    kept, workspace = mission_store
    waiting = kept.open("Plan me", workspace.id, "teta")
    # `open` stamps with the real clock: move this Mission's start to the test's day.
    inbox._store.write(lambda db: db.execute("UPDATE missions SET started_at = ? WHERE id = ?", (clock.at, waiting.id)))

    clock.days_later(4 / 24 / 60)
    assert asks(inbox) == []

    clock.days_later(2 / 24 / 60)
    assert asks(inbox) == [("mission", str(waiting.id))]


def test_a_team_whose_own_budget_is_used_up_asks_but_not_when_it_has_finished(inbox, mission_store, store, books):
    limits(books)
    kept, workspace = mission_store
    team = kept.open_team("Launch week", workspace.id, "teta", "boss-session", budget=1.0)
    kept.keep_team(team.id, [("t1", "The pricing page", "frank", "mission-1-1")])
    store.write(lambda db: db.execute(
        "INSERT INTO spend (call_id, agent, at, kind, model, provider, input_tokens, output_tokens, cache_read_tokens,"
        " cache_write_tokens, cost_usd, billing, session_id, task) VALUES ('x', 'frank', '2026-11-16T08:00:00Z', 'turn',"
        " 'm', 'p', 0, 0, 0, 0, 2.5, 'priced', '', 't1')"
    ))

    assert asks(inbox) == [("mission_budget", str(team.id))]

    kept.set_state(team.id, "stopped")
    assert asks(inbox) == []


def test_a_team_whose_budget_cannot_be_read_is_shown_as_asking_never_as_fine(inbox, mission_store, store):
    kept, workspace = mission_store
    team = kept.open_team("Launch week", workspace.id, "teta", "boss-session", budget=1.0)
    kept.keep_team(team.id, [("t1", "The pricing page", "frank", "mission-1-1")])
    store.write(lambda db: db.execute("UPDATE settings SET value = 'garbled' WHERE key = ?", (mission_books.budget_key(team.id),)))

    assert asks(inbox) == [("mission_budget", str(team.id))]


class Board:
    """Says a team's first worker failed for good and its second still runs."""

    def states(self, ids):
        def state(board_id):
            failed = board_id == "t1"
            return missions.TaskState(
                status="failed" if failed else "running", agent="frank" if failed else "shema", started_at=None,
                ended_at=None, result="", summary="", metadata={}, files=(),
                failed_reason="crashed" if failed else None,
            )

        return {board_id: state(board_id) for board_id in ids}


def test_a_worker_that_stopped_for_good_is_one_line_and_the_mission_is_not_also_said_to_be_stuck(store, clock, mission_store):
    kept, workspace = mission_store
    team = kept.open_team("Launch week", workspace.id, "teta", "boss-session")
    kept.keep_team(team.id, [("t1", "The pricing page", "frank", "mission-1-1"), ("t2", "The questions page", "shema", "mission-1-2")])
    kept.set_state(team.id, "failed")
    inbox = inbox_part.Inbox(store, board=Board(), now=clock)

    [item] = inbox.look(today_from=DAY).needs_you.items

    assert (item.kind, item.ref, item.agent) == ("worker_stopped", f"{team.id}:1", "frank")


def test_a_mission_that_ended_is_in_done_for_30_days(inbox, mission_store, clock):
    kept, workspace = mission_store
    done = kept.open("Compare two suppliers", workspace.id, "teta")
    inbox._store.write(lambda db: db.execute("UPDATE missions SET state = 'accepted', ended_at = ? WHERE id = ?", (clock.at, done.id)))

    [item] = inbox.look(today_from=DAY).done.items
    assert (item.kind, item.outcome, item.ref) == ("mission", "accepted", str(done.id))

    clock.days_later(31)
    assert inbox.look(today_from=DAY).done.count == 0


# ── the whole answer ─────────────────────────────────────────────────────────


def test_the_three_sections_come_with_their_counts_and_only_unread_notes_count_as_for_your_info(inbox, books):
    ask(books, "c1")
    ask(books, "c2")
    inbox.add_note("loop_result", "One")
    read = inbox.add_note("loop_result", "Two")
    inbox.mark_read(read.id)

    seen = inbox.look(today_from=DAY)

    assert (seen.needs_you.count, seen.for_your_info.count, seen.done.count) == (2, 1, 1)
    assert [len(section.items) for section in (seen.needs_you, seen.for_your_info, seen.done)] == [2, 1, 1]


def test_a_source_that_cannot_be_read_is_said_so_and_never_shown_as_nothing(store, clock, monkeypatch):
    inbox = inbox_part.Inbox(store, now=clock)
    monkeypatch.setattr(inbox_part.MissionBooks, "list", lambda *a, **k: (_ for _ in ()).throw(LookupError("gone")))

    seen = inbox.look(today_from=DAY)

    assert seen.unreadable == ("missions",)
    assert seen.needs_you.count == 0
