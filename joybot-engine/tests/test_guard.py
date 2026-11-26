"""The Approval and Budget hooks the Brain add-on registers with Hermes."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import types
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from conftest import part

guard = part("guard")

HOOK_NAMES = {"post_api_request", "post_auxiliary_call", "pre_llm_call", "pre_tool_call", "post_approval_response",
              "post_tool_call", "kanban_task_claimed", "kanban_task_completed", "kanban_task_blocked",
              "post_llm_call",  # the tenth: a Loop's run that had nothing new (stage 5, 12b; the orchestrator's yes)
              "transform_llm_output"}  # the eleventh: a refused file kept out of an answer (brief 212)


class FakeCtx:
    """Collects what an add-on registers, the way Hermes's collector does."""

    def __init__(self) -> None:
        self.hooks: list[tuple[str, object]] = []

    def register_hook(self, name, callback, **_options) -> None:
        self.hooks.append((name, callback))

    def named(self, name: str):
        """The judge: for `pre_tool_call` the second, after `guard.hand_back` (brief 232)."""
        found = [callback for hook, callback in self.hooks if hook == name]
        assert len(found) == (2 if name == "pre_tool_call" else 1)
        return found[-1]


@pytest.fixture
def fake_ctx() -> FakeCtx:
    return FakeCtx()


@pytest.fixture
def agent_home(root: Path, monkeypatch) -> Path:
    """frank's own data folder inside `root`, as the folder Hermes reports for the calling Agent."""
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    return home


def problems(root: Path) -> list[dict]:
    file = root / "joybot" / "problems.jsonl"
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []


def test_the_add_on_registers_its_eleven_hooks(fake_ctx):
    guard.register_hooks(fake_ctx)

    assert {name for name, _ in fake_ctx.hooks} == HOOK_NAMES
    # Brief 232: `pre_tool_call` twice, the arguments handed back to the engine first, then the judge.
    assert len(fake_ctx.hooks) == len(HOOK_NAMES) + 1
    assert [callback for name, callback in fake_ctx.hooks if name == "pre_tool_call"][:1] == [guard.hand_back]


def test_a_hook_that_fails_is_noted_and_holds_the_turn(fake_ctx, root, agent_home, monkeypatch):
    def broken(**_kwargs):
        raise RuntimeError("the Owner's words must not be quoted here")

    monkeypatch.setitem(guard.CALLBACKS, "pre_llm_call", broken)
    guard.register_hooks(fake_ctx)

    # Brief 183 (ruling of 24 November 2026): a hook that fails holds, it never lets the turn go.
    assert fake_ctx.named("pre_llm_call")(session_id="s1", user_message="hello") == {
        "action": "block", "message": guard.STORE_UNREAD}

    [problem] = problems(root)
    assert (problem["agent"], problem["operation"], problem["error"]) == ("frank", "pre_llm_call", "RuntimeError")
    assert "Owner's words" not in json.dumps(problem)


def test_registering_twice_does_not_make_a_hook_run_twice(fake_ctx):
    guard.register_hooks(fake_ctx)
    guard.register_hooks(fake_ctx)

    assert sorted(name for name, _ in fake_ctx.hooks) == sorted([*HOOK_NAMES, "pre_tool_call"])  # brief 232


def test_the_add_on_registers_the_hooks_when_hermes_loads_it(fake_ctx):
    from conftest import load_addon

    fake_ctx.register_memory_provider = lambda provider: setattr(fake_ctx, "provider", provider)
    load_addon().register(fake_ctx)

    assert fake_ctx.provider.name == "joybot"
    assert {name for name, _ in fake_ctx.hooks} == HOOK_NAMES


# ── counting every model call, and stopping at a Budget ──────────────────────

store_part = part("store")
books_part = part("books")
budget = part("budget")
REAL_PRICE = guard.price  # every test below runs with a fixed price table instead

SEOUL = ZoneInfo("Asia/Seoul")
PRICES = {"glm": 0.03, "dear": 0.60, "free": 0.0}
USAGE = {"input_tokens": 1200, "output_tokens": 80, "cache_read_tokens": 5, "cache_write_tokens": 0, "reasoning_tokens": 7}
SECRET_WORDS = "Dear Anna, the secret price is 40"


class Day:
    """The PC's clock, set by the test."""

    def __init__(self) -> None:
        self.now = datetime(2026, 11, 16, 9, 0, tzinfo=SEOUL)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def day(monkeypatch) -> Day:
    clock = Day()
    monkeypatch.setattr(guard, "_now", clock)
    return clock


@pytest.fixture(autouse=True)
def fresh_program(monkeypatch):
    """Each test is a program that has just started: nothing remembered, nothing noted."""
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "price", lambda model, provider, base_url, usage: PRICES.get(model))


def as_agent(root: Path, monkeypatch, agent: str) -> None:
    home = root if agent == "default" else root / "profiles" / agent
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(guard, "_home", lambda: home)


def call(call_id: str, model: str = "glm", **more) -> None:
    guard.on_api_request(
        api_request_id=call_id, session_id="s1", turn_id="turn1", api_call_count=1, model=model,
        provider="openrouter", base_url="https://openrouter.ai/api/v1", usage=dict(USAGE), **more,
    )


def the_books(root: Path):
    store = store_part.BrainStore(root / "joybot")
    return store, books_part.Books(store)


def today(root: Path):
    store, books = the_books(root)
    try:
        return books.spent(since="2026-11-15T15:00:00Z")
    finally:
        store.close()


def set_budgets(root: Path, *, company: float | None = 2.0, agent: float | None = 1.0) -> None:
    store, books = the_books(root)
    books.set_setting(budget.COMPANY_KEY, budget.store_value(company))
    books.set_setting(budget.AGENT_KEY, budget.store_value(agent))
    store.close()


def test_every_model_call_is_recorded_for_the_agent_that_made_it(root, agent_home, day, monkeypatch):
    call("r1")
    as_agent(root, monkeypatch, "default")
    call("r2")

    assert today(root).by_agent == {"default": 0.03, "frank": 0.03}

    store, _ = the_books(root)
    assert store.read(
        "SELECT agent, kind, model, provider, input_tokens, output_tokens, cache_read_tokens FROM spend WHERE call_id = ?",
        ("r1",),
    ) == [("frank", "turn", "glm", "openrouter", 1200, 80, 5)]
    store.close()


def test_a_call_reported_twice_is_recorded_once(root, agent_home, day):
    call("r1")
    call("r1")

    assert today(root).company == 0.03


def test_a_helper_call_is_recorded_as_a_helper_call(root, agent_home, day):
    guard.on_auxiliary_call(api_request_id="h1", aux_task="title", model="glm", provider="openrouter",
                            base_url="", usage=dict(USAGE), session_id="s1")
    guard.on_auxiliary_call(api_request_id="h2", aux_task="title", model="glm", provider="openrouter",
                            base_url="", usage=None, session_id="s1")

    store, books = the_books(root)
    assert store.read("SELECT call_id, kind, agent FROM spend") == [("h1", "helper", "frank")]
    assert books.spent(since="2026-11-15T15:00:00Z").company == 0.03
    store.close()


def test_helper_calls_without_an_id_are_each_counted(root, agent_home, day):
    for started in (1000.25, 1001.5):
        guard.on_auxiliary_call(api_request_id="", aux_task="title", model="glm", provider="openrouter", base_url="",
                                usage=dict(USAGE), session_id="s1", api_call_count=1, started_at=started)

    assert today(root).company == 0.06


def test_a_call_whose_price_is_not_known_is_recorded_without_an_amount(root, agent_home, day):
    call("r1", model="x/unknown")

    spent = today(root)
    assert (spent.company, spent.unpriced_calls, spent.unpriced_models) == (0.0, 1, ("x/unknown",))


def test_a_call_without_hermes_id_is_recorded_under_its_turn_and_count(root, agent_home, day):
    for turn, count in (("turn1", 1), ("turn1", 2), ("turn2", 1), ("turn2", 1)):
        guard.on_api_request(api_request_id="", session_id="s1", turn_id=turn, api_call_count=count, model="glm",
                             provider="openrouter", base_url="", usage=dict(USAGE))

    assert round(today(root).company, 2) == 0.09


def test_a_call_that_cannot_be_told_apart_is_not_recorded_and_the_problem_is_noted(root, agent_home, day):
    guard.on_api_request(api_request_id="", session_id="", model="glm", provider="openrouter", base_url="", usage=dict(USAGE))

    assert today(root).company == 0.0
    assert [(p["agent"], p["operation"]) for p in problems(root)] == [("frank", "count a model call")]


def test_a_turn_is_refused_once_the_company_budget_is_reached(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    assert guard.before_turn(session_id="s1", user_message="hello") is None

    call("r2")

    assert guard.before_turn(session_id="s1", user_message="hello") == {
        "action": "block",
        "message": "I have stopped. Today's Company Budget of $0.05 is used up ($0.06 spent). "
                   "You can raise it in Settings, under Budgets, or I carry on tomorrow.",
    }


def test_an_agent_that_reached_its_own_budget_is_refused_while_another_carries_on(root, agent_home, day, monkeypatch):
    set_budgets(root, company=2.0, agent=0.05)
    call("r1")
    call("r2")

    refusal = guard.before_turn(session_id="s1", user_message="hello")
    assert refusal["action"] == "block"
    assert "My Budget for today, $0.05, is used up ($0.06 spent)" in refusal["message"]

    as_agent(root, monkeypatch, "shema")
    assert guard.before_turn(session_id="s2", user_message="hello") is None


def test_tools_are_refused_inside_a_turn_once_a_budget_is_reached(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    store, books = the_books(root)
    assert guard.budget_block("frank", books, day.now) is None

    call("r1")
    call("r2")

    assert guard.budget_block("frank", books, day.now) == {
        "action": "block",
        "message": "I have stopped. Today's Company Budget of $0.05 is used up ($0.06 spent). You can raise it in Settings,"
                   " under Budgets, or I carry on tomorrow. Do not call any more tools. Tell the Owner this now.",
    }
    assert guard.before_tool(tool_name="read_file", args={"path": "x"}, tool_call_id="t1", session_id="s1")["action"] == "block"
    store.close()


def test_two_agents_crossing_the_company_budget_together_both_stop_at_their_next_step(root, agent_home, day, monkeypatch):
    set_budgets(root, company=0.05, agent=None)
    # Both were under the Budget when their calls went out; both calls come back.
    call("frank-1")
    as_agent(root, monkeypatch, "shema")
    call("shema-1")

    assert guard.before_turn(session_id="s2", user_message="next") is not None
    as_agent(root, monkeypatch, "frank")
    assert guard.before_turn(session_id="s1", user_message="next") is not None
    # The overshoot is what was in flight: one call each.
    assert today(root).company == 0.06


def test_yesterdays_spending_does_not_stop_anyone_today(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    day.now = datetime(2026, 11, 16, 23, 58, tzinfo=SEOUL)
    call("r1")
    call("r2")
    assert guard.before_turn(session_id="s1", user_message="hello") is not None

    day.now = datetime(2026, 11, 17, 0, 1, tzinfo=SEOUL)

    assert "action" not in (guard.before_turn(session_id="s1", user_message="hello") or {})


def test_raising_the_budget_lets_the_agent_carry_on_at_once(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")
    assert guard.before_turn(session_id="s1", user_message="hello") is not None

    set_budgets(root, company=1.0, agent=None)

    assert "action" not in (guard.before_turn(session_id="s1", user_message="hello") or {})


def test_no_limit_means_no_refusal_however_much_was_spent(root, agent_home, day):
    set_budgets(root, company=None, agent=None)
    for n in range(5):
        call(f"r{n}", model="dear")

    assert guard.before_turn(session_id="s1", user_message="hello") is None


def test_budgets_never_set_stop_an_agent_at_one_dollar(root, agent_home, day):
    call("r1", model="dear")
    assert guard.before_turn(session_id="s1", user_message="hello") is None

    call("r2", model="dear")

    assert "My Budget for today, $1.00, is used up ($1.20 spent)" in guard.before_turn(session_id="s1")["message"]


def break_the_store(monkeypatch) -> None:
    def refuse(*_args, **_kwargs):
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(guard, "BrainStore", refuse)


def test_a_reached_budget_stays_reached_when_the_books_stop_opening(root, agent_home, day, monkeypatch):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")
    assert guard.before_turn(session_id="s1", user_message="hello") is not None

    break_the_store(monkeypatch)

    assert guard.before_turn(session_id="s1", user_message="hello")["action"] == "block"
    assert guard.before_tool(tool_name="read_file", args={}, tool_call_id="t1", session_id="s1")["action"] == "block"

    day.now = datetime(2026, 11, 17, 0, 1, tzinfo=SEOUL)
    # Brief 183: a new day does not open books that still cannot be read.
    assert guard.before_turn(session_id="s1", user_message="hello") == {"action": "block", "message": guard.STORE_UNREAD}


def test_books_that_never_opened_hold_the_turn_and_the_problem_is_noted_once(root, agent_home, day, monkeypatch):
    break_the_store(monkeypatch)

    # Brief 183: books that cannot be read hold, they never let the turn go.
    assert guard.before_turn(session_id="s1", user_message="hello") == {"action": "block", "message": guard.STORE_UNREAD}
    assert guard.before_turn(session_id="s1", user_message="hello") == {"action": "block", "message": guard.STORE_UNREAD}
    call("r1")

    assert [(p["operation"], p["error"]) for p in problems(root)] == [("open the books", "OperationalError")]


def test_price_gives_none_when_hermes_price_function_is_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "agent.usage_pricing", None)

    assert REAL_PRICE("z-ai/glm-5.3-flash", "openrouter", "https://openrouter.ai/api/v1", dict(USAGE)) is None


def test_price_gives_none_without_usage():
    assert REAL_PRICE("z-ai/glm-5.3-flash", "openrouter", "", None) is None
    assert REAL_PRICE("z-ai/glm-5.3-flash", "openrouter", "", "not usage") is None


def test_price_asks_hermes_with_the_tokens_it_was_given(monkeypatch):
    asked = {}

    class Usage:
        def __init__(self, **tokens):
            asked["tokens"] = tokens

    def estimate(model, usage, *, provider, base_url):
        asked.update(model=model, provider=provider, base_url=base_url)
        return types.SimpleNamespace(amount_usd=Decimal("0.0005532604"), status="estimated")

    fake = types.SimpleNamespace(CanonicalUsage=Usage, estimate_usage_cost=estimate)
    monkeypatch.setitem(sys.modules, "agent.usage_pricing", fake)

    assert REAL_PRICE("z-ai/glm-5.3-flash", "openrouter", "https://openrouter.ai/api/v1", dict(USAGE)) == 0.0005532604
    assert asked["tokens"] == {"input_tokens": 1200, "output_tokens": 80, "cache_read_tokens": 5,
                               "cache_write_tokens": 0, "reasoning_tokens": 7}
    assert (asked["model"], asked["provider"]) == ("z-ai/glm-5.3-flash", "openrouter")


def test_a_price_hermes_does_not_know_is_none_not_zero(monkeypatch):
    fake = types.SimpleNamespace(
        CanonicalUsage=lambda **tokens: tokens,
        estimate_usage_cost=lambda model, usage, **_: types.SimpleNamespace(amount_usd=None, status="unknown"),
    )
    monkeypatch.setitem(sys.modules, "agent.usage_pricing", fake)

    assert REAL_PRICE("made-up/model", "openrouter", "", dict(USAGE)) is None


def test_nothing_about_the_message_is_written_to_the_problems_file(root, agent_home, day, fake_ctx, monkeypatch):
    def broken(self, **_kwargs):
        raise RuntimeError(SECRET_WORDS)

    monkeypatch.setattr(books_part.Books, "record_spend", broken)
    monkeypatch.setattr(books_part.Books, "spent", broken)
    guard.register_hooks(fake_ctx)

    fake_ctx.named("post_api_request")(api_request_id="r1", session_id="s1", model="glm", provider="p", base_url="",
                                       usage=dict(USAGE), assistant_message=SECRET_WORDS)
    fake_ctx.named("pre_llm_call")(session_id="s1", user_message=SECRET_WORDS)

    written = (root / "joybot" / "problems.jsonl").read_text(encoding="utf-8")
    assert "Anna" not in written and "secret" not in written
    assert len(problems(root)) == 2


# ── asking the Owner before a send, and keeping the record ───────────────────

outside = part("outside")

AGENTMAIL_SEND = (
    'agentmail inboxes:messages send --inbox-id a@agentmail.to --to anna@example.com'
    ' --subject "Quote for 40 boxes" --text "Dear Anna, ..."'
)
SECRET_POST = 'curl -X POST https://api.example.com/pay -H "Authorization: Bearer sk-live-123" -d "key=sk-live-123"'


@pytest.fixture(autouse=True)
def redactor(monkeypatch):
    """Hermes's redactor, stood in for by one that hides a known key."""
    fake = types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text.replace("sk-live-123", "[hidden]"))
    monkeypatch.setitem(sys.modules, "agent.redact", fake)


def send_mail(call_id: str | None = "t1", command: str = AGENTMAIL_SEND, session: str = "s1"):
    return guard.before_tool(tool_name="terminal", args={"command": command}, tool_call_id=call_id, session_id=session)


def waiting(root: Path):
    store, books = the_books(root)
    try:
        return books.requests(waiting=True)
    finally:
        store.close()


def decided(root: Path):
    store, books = the_books(root)
    try:
        return books.requests(waiting=False)
    finally:
        store.close()


def test_a_send_waits_for_the_owner_and_is_put_on_the_list(root, agent_home, day):
    answer = send_mail()

    assert answer["action"] == "approve"
    assert answer["message"].startswith("JoyBot: sending outside\n")
    assert "anna@example.com" in answer["message"] and "Quote for 40 boxes" in answer["message"]
    assert answer["rule_key"] == "joybot-send:t1"
    [request] = waiting(root)
    assert (request.agent, request.kind, request.detail["to"]) == ("frank", "email", "anna@example.com")
    assert (request.call_id, request.session_id, request.tool) == ("t1", "s1", "terminal")
    assert request.summary == "Email to anna@example.com: Quote for 40 boxes"
    assert request.detail["body"] == "Dear Anna, ..."
    assert request.asked_at == "2026-11-16T00:00:00Z"


def test_a_harmless_tool_call_is_left_alone(root, agent_home, day):
    assert guard.before_tool(tool_name="terminal", args={"command": "ls -la"}, tool_call_id="t1", session_id="s1") is None
    assert guard.before_tool(tool_name="read_file", args={"path": "notes.txt"}, tool_call_id="t2", session_id="s1") is None
    assert guard.before_tool(tool_name="brain_search", args={"query": "oven"}, tool_call_id="t3", session_id="s1") is None

    assert waiting(root) == []


def test_a_reached_budget_refuses_the_tool_before_any_question_is_asked(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")

    answer = send_mail()

    assert answer["action"] == "block" and "Company Budget" in answer["message"]
    assert waiting(root) == []


def test_the_same_tool_call_seen_twice_makes_one_request(root, agent_home, day):
    first = send_mail("t1")
    second = send_mail("t1")

    assert first == second
    assert len(waiting(root)) == 1


def test_two_sends_are_two_requests_with_their_own_answers(root, agent_home, day):
    first, second = send_mail("t1"), send_mail("t2")

    assert first["rule_key"] != second["rule_key"]
    assert [request.call_id for request in waiting(root)] == ["t1", "t2"]


def test_the_owner_is_still_asked_when_the_request_cannot_be_recorded(root, agent_home, day, monkeypatch):
    def broken(self, **_kwargs):
        raise RuntimeError(SECRET_WORDS)

    monkeypatch.setattr(books_part.Books, "open_request", broken)

    answer = send_mail()

    assert answer["action"] == "approve" and answer["rule_key"] == "joybot-send:t1"
    assert [(p["operation"], p["error"]) for p in problems(root)] == [("record a request", "RuntimeError")]


def test_a_send_is_refused_when_the_books_will_not_open(root, agent_home, day, monkeypatch):
    break_the_store(monkeypatch)

    # Brief 183: nothing is asked on books that cannot be read; the call is refused, with what to do.
    assert send_mail() == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}


def test_a_send_is_refused_when_the_budget_cannot_be_checked(fake_ctx, root, agent_home, day, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("the clock is broken")

    monkeypatch.setattr(guard, "budget_block", broken)
    guard.register_hooks(fake_ctx)

    # Brief 183: a Budget that cannot be checked holds the call; the engine calls the guard through its hook.
    answer = fake_ctx.named("pre_tool_call")(tool_name="terminal", args={"command": AGENTMAIL_SEND},
                                             tool_call_id="t1", session_id="s1")
    assert answer == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}
    assert waiting(root) == []


def test_a_send_without_a_tool_call_id_is_asked_about_but_not_recorded(root, agent_home, day):
    first, second = send_mail(None), send_mail("")

    assert first["action"] == second["action"] == "approve"
    assert first["rule_key"].startswith("joybot-send:") and len(first["rule_key"]) > len("joybot-send:")
    assert first["rule_key"] != second["rule_key"]
    assert waiting(root) == []


def test_a_secret_in_the_command_reaches_neither_the_card_nor_the_record(root, agent_home, day):
    answer = send_mail(command=SECRET_POST)

    [request] = waiting(root)
    assert "sk-live-123" not in answer["message"]
    assert "sk-live-123" not in json.dumps(request.detail) + request.summary
    assert "[hidden]" in request.detail["command"]
    store, _ = the_books(root)
    stored = b"".join(path.read_bytes() for path in (root / "joybot").glob("brain.db*"))
    store.close()
    assert b"sk-live-123" not in stored


@pytest.mark.parametrize("choice,outcome", [
    ("once", "approved"), ("session", "approved"), ("always", "approved"), ("deny", "declined"),
    ("timeout", "timed_out"), ("cancelled", "cancelled"), ("notify_failed", "cancelled"), (None, "cancelled"),
])
def test_the_owners_answer_closes_the_request(root, agent_home, day, choice, outcome):
    send_mail("t1")
    day.now = datetime(2026, 11, 16, 9, 30, tzinfo=SEOUL)

    guard.after_answer(tool_call_id="t1", choice=choice, session_id="s1")

    assert waiting(root) == []
    [request] = decided(root)
    assert (request.outcome, request.decided_at) == (outcome, "2026-11-16T00:30:00Z")


def test_an_answer_to_something_else_is_ignored(root, agent_home, day):
    send_mail("t1")

    guard.after_answer(tool_call_id="hermes-own-dangerous-command", choice="once", session_id="s1")
    guard.after_answer(choice="once", session_id="s1")

    assert [request.call_id for request in waiting(root)] == ["t1"]
    assert problems(root) == []


def test_requests_left_waiting_by_an_engine_that_stopped_are_marked_lost(root, agent_home, day, monkeypatch):
    send_mail("old-frank")
    as_agent(root, monkeypatch, "shema")
    send_mail("old-shema")
    as_agent(root, monkeypatch, "frank")
    # The engine stops and starts again a minute later; frank asks for something new.
    day.now = datetime(2026, 11, 16, 9, 1, tzinfo=SEOUL)
    started_at = "2026-11-16T00:01:00Z"
    send_mail("new-frank")

    store, books = the_books(root)
    assert guard.lose_stale_requests(books, "frank", started_at) == 1
    store.close()

    assert [request.call_id for request in waiting(root)] == ["old-shema", "new-frank"]
    [lost] = decided(root)
    assert (lost.call_id, lost.outcome) == ("old-frank", "lost")


def test_loading_the_add_on_marks_that_agents_stale_requests_lost(root, agent_home, day, monkeypatch):
    send_mail("old-frank")
    monkeypatch.setattr(guard, "STARTED_AT", "2026-11-16T00:01:00Z")
    from conftest import load_addon

    provider = load_addon().BrainProvider()
    provider.initialize("s2", hermes_home=str(agent_home), agent_identity="frank")
    provider.shutdown()

    assert waiting(root) == []
    assert [request.outcome for request in decided(root)] == ["lost"]


def test_a_tasks_program_leaves_the_engines_waiting_requests_alone(root, agent_home, day, monkeypatch):
    # Seen on the real app, 17 November: Frank's email waited for the Owner in the engine. A Mission
    # gave Frank a Task; Hermes ran it in a program of its own, which started later than the request
    # was asked, and loading the add-on there took the request off the Owner's list as "lost" while
    # the engine still held it.
    send_mail("waits-in-the-engine")
    monkeypatch.setattr(guard, "STARTED_AT", "2026-11-16T00:01:00Z")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    from conftest import load_addon

    provider = load_addon().BrainProvider()
    provider.initialize("task-session", hermes_home=str(agent_home), agent_identity="frank")
    provider.shutdown()

    assert [request.call_id for request in waiting(root)] == ["waits-in-the-engine"]
    assert decided(root) == []


def test_the_program_start_is_taken_once_however_often_the_add_on_is_loaded():
    import importlib

    before = guard.STARTED_AT
    again = importlib.reload(guard)

    assert again.STARTED_AT == before
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", before)


def test_secrets_cannot_be_shown_when_the_redactor_is_missing(root, agent_home, day, monkeypatch):
    monkeypatch.setitem(sys.modules, "agent.redact", None)

    answer = send_mail()

    assert answer["action"] == "approve"
    assert answer["message"] == "JoyBot: sending outside\n[could not be checked for secrets]\nRequest 1"
    [request] = waiting(root)
    assert request.detail["body"] == request.detail["command"] == "[could not be checked for secrets]"
    assert "Dear Anna" not in json.dumps(request.detail) + request.summary


def test_a_call_that_cannot_be_judged_waits_for_the_owner(root, agent_home, day, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("a rule failed")

    monkeypatch.setattr(outside, "_terminal", broken)

    answer = send_mail()

    assert answer["action"] == "approve"
    assert "could not be read" in answer["message"]


# ── carrying on after a pause ────────────────────────────────────────────────
# Seen on 16 November: an Agent that had been told "the Budget is reached" went on refusing after the
# Budget was raised, because its own conversation still said so.

CARRY_ON = {"context": "Note from JoyBot: the Budget that stopped you earlier is no longer used up. "
                       "You may work and use tools again."}


def test_an_agent_that_was_stopped_is_told_once_that_it_may_carry_on(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")
    assert guard.before_turn(session_id="s1", user_message="hello")["action"] == "block"

    set_budgets(root, company=1.0, agent=None)

    assert guard.before_turn(session_id="s1", user_message="hello") == CARRY_ON
    assert guard.before_turn(session_id="s1", user_message="hello") is None


def test_an_agent_stopped_yesterday_is_told_it_may_carry_on_today(root, agent_home, day):
    set_budgets(root, company=0.05, agent=None)
    day.now = datetime(2026, 11, 16, 23, 58, tzinfo=SEOUL)
    call("r1")
    call("r2")
    assert guard.before_tool(tool_name="read_file", args={}, tool_call_id="t1", session_id="s1")["action"] == "block"

    day.now = datetime(2026, 11, 17, 0, 1, tzinfo=SEOUL)

    assert guard.before_turn(session_id="s1", user_message="hello") == CARRY_ON


def test_an_agent_that_was_never_stopped_is_told_nothing(root, agent_home, day):
    call("r1")

    assert guard.before_turn(session_id="s1", user_message="hello") is None


# ── asking again after a Decline ─────────────────────────────────────────────
# Seen on 16 November: Hermes tells a declined Agent "do NOT retry it", and the Agent then refused the
# Owner's own second request for the same send.

ASK_AGAIN = {"context": "Note from JoyBot: the Owner declined your last request to send something outside. "
                        "That answer was for that one send. If the Owner now asks you to send it, call the tool "
                        "again: the Owner will be asked again and can approve."}


def test_after_a_decline_the_agent_is_told_once_that_it_may_ask_again(root, agent_home, day):
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")

    assert guard.before_turn(session_id="s1", user_message="please send it after all") == ASK_AGAIN
    assert guard.before_turn(session_id="s1", user_message="and again") is None


def test_a_decline_in_another_conversation_or_by_another_agent_says_nothing_here(root, agent_home, day, monkeypatch):
    send_mail("t1", session="s1")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")

    assert guard.before_turn(session_id="s2", user_message="hello") is None
    as_agent(root, monkeypatch, "shema")
    assert guard.before_turn(session_id="s1", user_message="hello") is None


def test_after_nobody_answered_in_time_the_agent_is_told_once_that_it_may_ask_again(root, agent_home, day):
    # Seen on 16 November: Hermes's words for a request that ran out also say "do NOT retry it".
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice="timeout", session_id="s1")

    note = guard.before_turn(session_id="s1", user_message="I am back, please send it")

    assert note == {"context": "Note from JoyBot: your last request to send something outside ran out before the Owner "
                               "answered. If the Owner now asks you to send it, call the tool again: the Owner will be "
                               "asked again and can approve."}
    assert guard.before_turn(session_id="s1", user_message="and again") is None


@pytest.mark.parametrize("choice", ["once", "cancelled"])
def test_only_a_decline_or_a_wait_that_ran_out_brings_a_note(root, agent_home, day, choice):
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice=choice, session_id="s1")

    assert guard.before_turn(session_id="s1", user_message="hello") is None


def test_a_decline_followed_by_a_newer_request_brings_no_note(root, agent_home, day):
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")
    day.now = datetime(2026, 11, 16, 9, 5, tzinfo=SEOUL)
    send_mail("t2")

    assert guard.before_turn(session_id="s1", user_message="hello") is None


def test_both_notes_are_given_together(root, agent_home, day):
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")
    assert guard.before_turn(session_id="s1", user_message="hello")["action"] == "block"
    set_budgets(root, company=1.0, agent=None)

    note = guard.before_turn(session_id="s1", user_message="hello")["context"]

    assert CARRY_ON["context"] in note and ASK_AGAIN["context"] in note


def test_the_note_is_skipped_when_the_books_cannot_be_read(root, agent_home, day, monkeypatch):
    send_mail("t1")
    guard.after_answer(tool_call_id="t1", choice="deny", session_id="s1")

    def broken(self, **_kwargs):
        raise RuntimeError(SECRET_WORDS)

    monkeypatch.setattr(books_part.Books, "requests", broken)

    assert guard.before_turn(session_id="s1", user_message="hello") is None


# ── a send from a run nobody is watching ─────────────────────────────────────
# Seen on 16 November: a scheduled job's send was refused by Hermes, but the request stayed on the
# waiting list, and Hermes's refusal told the Agent to switch `approvals.cron_mode` to approve.

NOBODY_THERE = (
    "JoyBot: nothing is sent outside the Company from a schedule or any other run nobody is watching, because "
    "nobody is there to approve it. Do not try another way. Finish the work, keep the result here, and say what "
    "you wanted to send so the Owner can decide."
)


def hermes_says_unattended(monkeypatch, contexts):
    # Brief 183: what Hermes cannot say about its approvals now refuses a send, so the fake says they are on.
    fake = types.SimpleNamespace(_unattended_contexts=lambda: contexts, _yolo_active=lambda: False,
                                 approval_context=types.SimpleNamespace(_get_approval_mode=lambda: "manual"))
    monkeypatch.setitem(sys.modules, "tools.approval", fake)


def test_a_send_from_a_schedule_is_refused_without_asking_and_shown_as_such(root, agent_home, day, monkeypatch):
    hermes_says_unattended(monkeypatch, [object()])

    answer = send_mail("t1")

    assert answer == {"action": "block", "message": NOBODY_THERE}
    assert waiting(root) == []
    [request] = decided(root)
    assert (request.call_id, request.outcome, request.detail["to"]) == ("t1", "unattended", "anna@example.com")


def test_a_harmless_call_from_a_schedule_is_left_alone(root, agent_home, day, monkeypatch):
    hermes_says_unattended(monkeypatch, [object()])

    assert guard.before_tool(tool_name="terminal", args={"command": "ls"}, tool_call_id="t1", session_id="s1") is None


def test_a_send_with_the_owner_there_still_asks(root, agent_home, day, monkeypatch):
    hermes_says_unattended(monkeypatch, [])

    assert send_mail("t1")["action"] == "approve"
    assert len(waiting(root)) == 1


def test_when_hermes_cannot_say_whether_anyone_is_there_a_send_is_refused(root, agent_home, day, monkeypatch):
    monkeypatch.setitem(sys.modules, "tools.approval", None)

    # Brief 183: not known to be watched, so nothing is sent unasked.
    assert send_mail("t1") == {"action": "block", "message": NOBODY_THERE}
    assert waiting(root) == []


def test_a_send_from_a_schedule_is_refused_even_when_it_cannot_be_recorded(root, agent_home, day, monkeypatch):
    hermes_says_unattended(monkeypatch, [object()])
    break_the_store(monkeypatch)

    # Brief 183: still refused; the books that cannot be read are what it is told.
    assert send_mail("t1") == {"action": "block", "message": guard.STORE_UNREAD + guard.TOOL_TAIL}


# ── an Agent that thinks on the Owner's plan ─────────────────────────────────

plan_part = part("plan")


@pytest.fixture
def on_plan(monkeypatch):
    monkeypatch.setattr(guard, "_thinks_on_plan", lambda: True)
    monkeypatch.setattr(plan_part, "shut_in", lambda folder: True)


def set_runs(root: Path, limit) -> None:
    store, books = the_books(root)
    try:
        books.set_setting(plan_part.RUNS_KEY, "" if limit is None else str(limit))
    finally:
        store.close()


def turn(turn_id: str, session: str = "s1"):
    return guard.before_turn(session_id=session, turn_id=turn_id, model="gpt-5.5", user_message="hello")


def test_each_turn_on_the_plan_is_counted_as_one_run_with_no_amount(root, agent_home, day, on_plan):
    assert turn("t1") is None and turn("t2") is None
    assert turn("t2") is None                                   # asked about twice, counted once

    spent = today(root)
    assert (spent.company, spent.on_plan_calls, spent.on_plan_by_agent, spent.unpriced_calls) == (0.0, 2, {"frank": 2}, 0)


def test_the_third_run_does_not_start_when_the_limit_is_two_and_says_why(root, agent_home, day, on_plan):
    set_runs(root, 2)
    assert turn("t1") is None and turn("t2") is None

    assert turn("t3") == {
        "action": "block",
        "message": "I have stopped. Today's limit of 2 runs on your plan is used up. "
                   "You can raise it in Settings, under Budgets, or I carry on tomorrow.",
    }
    assert today(root).on_plan_calls == 2


def test_the_limit_is_the_whole_companys_and_starts_again_the_next_day(root, agent_home, day, on_plan, monkeypatch):
    set_runs(root, 1)
    assert turn("t1") is None
    as_agent(root, monkeypatch, "shema")
    assert turn("t2", "s2")["action"] == "block"

    day.now = day.now + timedelta(days=1)
    assert turn("t3", "s2") is None


def test_no_limit_stops_nothing(root, agent_home, day, on_plan):
    set_runs(root, None)

    assert all(turn(f"t{n}") is None for n in range(1, 8))


def test_a_used_up_budget_does_not_stop_an_agent_on_the_plan(root, agent_home, day, on_plan):
    set_budgets(root, company=0.05, agent=None)
    call("r1")
    call("r2")

    assert turn("t1") is None


def test_an_agent_on_a_key_is_not_counted_as_a_run(root, agent_home, day):
    assert turn("t1") is None

    assert today(root).on_plan_calls == 0


def test_books_that_cannot_be_read_hold_a_run_on_the_plan(fake_ctx, root, agent_home, day, on_plan, monkeypatch):
    def broken(self, **kwargs):
        raise OSError("the disk is full")

    monkeypatch.setattr(books_part.Books, "plan_runs", broken)
    guard.register_hooks(fake_ctx)

    # Brief 183: a run on the plan that cannot be counted is held; the engine calls the guard through its hook.
    answer = fake_ctx.named("pre_llm_call")(session_id="s1", turn_id="t1", model="gpt-5.5", user_message="hello")
    assert answer == {"action": "block", "message": guard.STORE_UNREAD}
    assert [p["operation"] for p in problems(root)][-2:] == ["count a run on the plan", "pre_llm_call"]


def test_whether_an_agent_thinks_on_the_plan_is_read_from_its_own_settings(root, agent_home):
    import hermes_yaml as yaml

    (agent_home / "config.yaml").write_text(
        yaml.safe_dump({"model": {"provider": "openai", "default": "gpt-5.5", "openai_runtime": "codex_app_server"}}),
        encoding="utf-8",
    )
    assert guard._thinks_on_plan() is True

    (agent_home / "config.yaml").write_text(yaml.safe_dump({"model": {"provider": "openrouter", "default": "glm"}}), encoding="utf-8")
    assert guard._thinks_on_plan() is False


def test_no_turn_starts_on_the_plan_while_its_program_is_not_shut_in(root, agent_home, day, on_plan, monkeypatch):
    seen = []
    monkeypatch.setattr(plan_part, "shut_in", lambda folder: seen.append(folder) or False)

    refused = turn("t1")

    assert refused == {"action": "block", "message": plan_part.NOT_SHUT_IN}
    assert seen == [root / "joybot"]
    assert today(root).on_plan_calls == 0


def test_settings_that_cannot_be_judged_stop_the_turn_too(root, agent_home, day, on_plan, monkeypatch):
    def broken(folder):
        raise OSError

    monkeypatch.setattr(plan_part, "shut_in", broken)

    assert turn("t1")["message"] == plan_part.NOT_SHUT_IN
