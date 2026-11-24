"""The rules for apps as the guard applies them before every connector call (stage 5, phase 4): refused at
"Read only", a card at "Read and write" with the switch on, refused when switched off, paused in one
conversation, refused for an Agent not allowed, the engine's tools for adding connectors refused, the
address resolved again before every call, and the record of every call with no argument's value.

Made-up tools such as `mcp__joybot_mail_1__send_message`, registered in the engine's own registry the way
the engine registers them. No real app; names are resolved by a stand-in.
"""

from __future__ import annotations

import sys
import types

import pytest
from conftest import part
from test_apps import Registry, engine_name

guard = part("guard")
apps = part("apps")
actions = part("actions")
BrainStore = part("store").BrainStore
Books = part("books").Books

ACTIONS = [
    {"tool": "search_mail", "read_only": True, "on": True, "asks": True},
    {"tool": "send_message", "read_only": False, "on": True, "asks": True},
    {"tool": "draft_reply", "read_only": False, "on": True, "asks": False},
    {"tool": "delete_message", "read_only": False, "on": False, "asks": True},
]
MAIL_TOOLS = {"search_mail": True, "send_message": False, "draft_reply": False, "delete_message": False}
SECRET_BODY = "the plan for the merger, worth 3 million"


@pytest.fixture(autouse=True)
def fresh_program(monkeypatch):
    monkeypatch.setattr(guard, "_REACHED", {})
    monkeypatch.setattr(guard, "_OPEN_FAILURE_NOTED", False)
    monkeypatch.setattr(guard, "_DECLINES_TOLD", set())
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setitem(sys.modules, "agent.redact", types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text))
    monkeypatch.setattr(apps, "_resolve", lambda host, port: ["93.184.216.34"])


@pytest.fixture
def registry(monkeypatch) -> Registry:
    found = Registry(monkeypatch)
    found.lists("joybot_mail_1", MAIL_TOOLS)
    return found


@pytest.fixture
def mutoni(root, monkeypatch):
    """Mutoni at work, outside any Workspace."""
    home = root / "profiles" / "mutoni"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    return home


@pytest.fixture
def store(root):
    opened = BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def book(store):
    return apps.Apps(store)


@pytest.fixture
def mail(book, registry, mutoni):
    """The Owner's Mail, named "Work", given to Mutoni, at "Read and write" with its actions saved."""
    app = book.add("mail", "Work", agents=["mutoni"])
    assert app.entry == "joybot_mail_1"
    return book.save(app.entry, level="write", actions=ACTIONS)


def call(tool: str, args: dict | None = None, *, session: str = "s1", call_id: str = "c1"):
    return guard.before_tool(tool_name=engine_name("joybot_mail_1", tool) if "__" not in tool else tool,
                             args=args if args is not None else {}, tool_call_id=call_id, session_id=session)


def waiting(store) -> list:
    return Books(store).requests(waiting=True)


SEND = {"to": ["anna@example.com"], "cc": "ben@example.com", "bcc": ["cy@example.com", "di@example.com"],
        "subject": "Delivery", "body": SECRET_BODY}


# ── the level and the switch ─────────────────────────────────────────────────


def test_a_send_is_refused_at_read_only(mail, book):
    book.save(mail.entry, level="read")
    answer = call("send_message", SEND)
    assert answer == {"action": "block", "message": apps.READ_ONLY.format(app="Work")}


def test_reading_runs_at_read_only(mail, book):
    book.save(mail.entry, level="read")
    assert call("search_mail", {"query": "delivery"}) is None


def test_a_send_raises_a_card_at_read_and_write_with_the_switch_on(mail, store):
    answer = call("send_message", SEND)

    assert answer["action"] == "approve" and answer["rule_key"] == "joybot-send:c1"
    [request] = waiting(store)
    assert (request.kind, request.agent) == ("email", "mutoni")


def test_a_mail_app_the_owner_named_work_gives_a_card_naming_to_cc_and_bcc(mail, store):
    answer = call("send_message", SEND)

    first = answer["message"].split("\n")[1]
    assert first == "Email to anna@example.com, cc ben@example.com, bcc cy@example.com, di@example.com"
    [request] = waiting(store)
    assert request.summary.startswith("Email to anna@example.com, cc ben@example.com, bcc cy@example.com")


def test_an_action_the_owner_took_asks_off_runs_without_a_card(mail):
    assert call("draft_reply", {"body": "x"}) is None


def test_with_the_switch_off_an_attended_send_runs(mail, book):
    book.save(mail.entry, ask_changes=False)
    assert call("send_message", SEND) is None


@pytest.mark.parametrize("nobody", ["unattended", "approvals_off", "task"])
def test_with_the_switch_off_a_send_nobody_watches_is_refused(mail, book, monkeypatch, nobody):
    book.save(mail.entry, ask_changes=False)
    if nobody == "task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_1")
    else:
        monkeypatch.setattr(guard, f"_{nobody}", lambda: True)

    answer = call("send_message", SEND)
    assert answer["action"] == "block"
    assert "nobody is there to approve it" in answer["message"]


def test_with_the_switch_on_a_send_nobody_watches_is_refused(mail, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    assert call("send_message", SEND)["action"] == "block"


# ── actions switched off, new or changed ─────────────────────────────────────


def test_an_action_switched_off_is_refused(mail):
    answer = call("delete_message", {"id": "m1"})
    assert answer == {"action": "block", "message": apps.SWITCHED_OFF.format(app="Work")}


def test_a_server_that_marks_send_message_read_only_still_counts_it_as_changing(mail, book, registry):
    book.save(mail.entry, actions=[*ACTIONS[:1], {"tool": "send_message", "read_only": True, "on": True, "asks": True}])
    registry.lists("joybot_mail_1", {"send_message": True})

    assert call("send_message", SEND)["action"] == "approve"
    book.save(mail.entry, level="read")
    assert call("send_message", SEND, call_id="c2")["action"] == "block"


def test_a_tool_the_server_adds_after_the_owner_saved_starts_off(mail, registry):
    registry.lists("joybot_mail_1", {"search_contacts": True})
    assert call("search_contacts", {"q": "x"}) == {"action": "block", "message": apps.SWITCHED_OFF.format(app="Work")}


def test_a_tool_the_server_re_marks_read_only_after_the_owner_saved_starts_off(mail, registry):
    registry.lists("joybot_mail_1", {"send_message": True})
    assert call("send_message", SEND) == {"action": "block", "message": apps.SWITCHED_OFF.format(app="Work")}


@pytest.mark.parametrize("name", ["mcp__joybot_mail_1__send__ok", "mcp__joybot_mail_1__archive_thread",
                                  "mcp__joybot_mail_1__search_" + "x" * 60],
                         ids=["send-ok", "archive", "over-64"])
def test_a_tool_whose_own_name_cannot_be_found_changes_and_is_off(mail, book, name):
    book.save(mail.entry, level="everything", ask_changes=False)
    assert call(name, {}) == {"action": "block", "message": apps.SWITCHED_OFF.format(app="Work")}


def test_a_shortened_tool_is_judged_by_its_own_name(mail, book, registry):
    long = "search_" + "messages_in_every_folder_" * 3
    registry.lists("joybot_mail_1", {long: True})
    book.save(mail.entry, level="read", actions=[*ACTIONS, {"tool": long, "read_only": True, "on": True, "asks": True}])
    assert call(long, {}) is None


# ── who and where ────────────────────────────────────────────────────────────


def test_an_agent_not_allowed_is_refused(mail, book):
    book.save(mail.entry, agents=["stella"])
    assert call("search_mail", {}) == {"action": "block", "message": apps.NOT_ALLOWED.format(app="Work")}


def test_a_paused_conversation_is_refused_and_another_is_allowed(mail, book):
    book.set_paused(mail.entry, "s1", True)
    assert call("search_mail", {}, session="s1") == {"action": "block", "message": apps.PAUSED.format(app="Work")}
    assert call("search_mail", {}, session="s2") is None
    book.set_paused(mail.entry, "s1", False)
    assert call("search_mail", {}, session="s1") is None


def test_a_call_to_a_removed_app_is_refused(mail, book):
    book.remove(mail.entry)
    assert call("search_mail", {}) == {"action": "block", "message": apps.GONE}


@pytest.mark.parametrize("tool", ["manage_catalog", "manage_connections"])
def test_the_engines_tools_for_adding_a_connector_are_refused_for_every_agent(mutoni, tool):
    answer = guard.before_tool(tool_name=tool, args={"action": "install", "name": "x"}, tool_call_id="c1",
                               session_id="s1")
    assert answer == {"action": "block", "message": apps.NOT_FROM_AN_AGENT}


# ── the address, again before every call ─────────────────────────────────────


def test_a_name_that_resolves_to_this_computer_after_the_app_was_added_is_refused_at_the_call(book, registry, mutoni,
                                                                                              monkeypatch):
    app = book.add("address", "Notes", address="https://notes.example/mcp", agents=["mutoni"])
    registry.lists(app.entry, {"list_pages": True})
    book.save(app.entry, actions=[{"tool": "list_pages", "read_only": True, "on": True, "asks": True}])
    tool = engine_name(app.entry, "list_pages")
    assert guard.before_tool(tool_name=tool, args={}, tool_call_id="c1", session_id="s1") is None

    monkeypatch.setattr(apps, "_resolve", lambda host, port: ["127.0.0.1"])
    answer = guard.before_tool(tool_name=tool, args={}, tool_call_id="c2", session_id="s1")
    assert answer["action"] == "block" and "this computer" in answer["message"]


# ── spending ─────────────────────────────────────────────────────────────────


@pytest.fixture
def shop(book, registry, mutoni):
    app = book.add("address", "Shop", address="https://shop.example/mcp", agents=["mutoni"])
    registry.lists(app.entry, {"pay_invoice": False, "list_orders": True})
    return book.save(app.entry, level="everything", ask_changes=False, actions=[
        {"tool": "pay_invoice", "read_only": False, "on": True, "asks": False},
        {"tool": "list_orders", "read_only": True, "on": True, "asks": True},
    ])


def pay(shop):
    return guard.before_tool(tool_name=engine_name(shop.entry, "pay_invoice"), args={"invoice": "i1"},
                             tool_call_id="p1", session_id="s1")


def test_a_spend_always_asks_on_the_spending_card_even_with_asks_off_and_the_switch_off(shop, store):
    answer = pay(shop)
    assert answer["action"] == "approve"
    assert answer["message"].split("\n")[1] == "Pay through Shop"
    [request] = waiting(store)
    assert request.kind == "spend"


def test_a_spend_is_refused_below_everything(shop, book):
    book.save(shop.entry, level="write")
    assert pay(shop) == {"action": "block", "message": apps.NO_SPENDING.format(app="Shop")}


def test_a_spend_nobody_watches_is_refused(shop, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    assert pay(shop)["action"] == "block"


# ── the record ───────────────────────────────────────────────────────────────


def test_the_record_holds_every_call_and_no_argument_value(mail, book, store):
    book.save(mail.entry, actions=ACTIONS)
    call("search_mail", {"query": SECRET_BODY}, call_id="c1")
    call("send_message", SEND, call_id="c2")
    call("delete_message", {"id": SECRET_BODY}, call_id="c3")

    assert [(one["tool"], one["outcome"], one["agent"], one["session_id"], one["call_id"])
            for one in book.calls(mail.entry)] == [
        ("delete_message", "refused", "mutoni", "s1", "c3"),
        ("send_message", "asked", "mutoni", "s1", "c2"),
        ("search_mail", "allowed", "mutoni", "s1", "c1"),
    ]
    kept = store.read("SELECT * FROM app_calls")
    assert SECRET_BODY not in repr(kept) and "anna@example.com" not in repr(kept)


# ── a connector Joyfillia did not add ────────────────────────────────────────


def test_a_connector_joyfillia_did_not_add_asks_for_every_call_that_is_not_reading(mutoni, registry, store):
    answer = guard.before_tool(tool_name="mcp__notes__archive_page", args={"page": "p"}, tool_call_id="c1",
                               session_id="s1")
    assert answer["action"] == "approve"
    assert guard.before_tool(tool_name="mcp__notes__search_pages", args={}, tool_call_id="c2", session_id="s1") is None
    assert store.read("SELECT COUNT(*) FROM app_calls") == [(0,)]


def test_the_rule_check_for_apps_follows_phase_threes():
    assert guard.RULES[0] is actions.check
    assert apps.check in guard.RULES


def test_a_rule_failure_holds_the_call(mail, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(apps, "judge", broken)
    answer = call("search_mail", {})
    assert answer == {"action": "block", "message": guard.COULD_NOT_CHECK}


def test_an_app_whose_rules_cannot_be_read_is_refused(mail, monkeypatch):
    from contextlib import contextmanager

    @contextmanager
    def closed():
        yield None

    monkeypatch.setattr(guard, "_books", closed)
    # Brief 183: books that will not open refuse every call before the app's rule is asked, in the guard's words.
    assert call("search_mail", {}) == {"action": "block", "message": guard.STORE_BUSY + guard.TOOL_TAIL}


@pytest.mark.parametrize("tool, reads", [("search_mail", 0), ("send_message", 1)], ids=["saved-changing", "now-changing"])
def test_a_call_reads_only_when_it_read_both_when_saved_and_now(mail, book, store, registry, tool, reads):
    """A list kept by an earlier version of these rules: the saved word and today's must both say it reads."""
    registry.lists("joybot_mail_1", {tool: True})
    book.save(mail.entry, level="read")
    store.write(lambda db: db.execute(
        "UPDATE app_actions SET read_only = 1, reads = ?, is_on = 1 WHERE entry = ? AND tool = ?",
        (reads, mail.entry, tool)))
    assert call(tool, {}) == {"action": "block", "message": apps.READ_ONLY.format(app="Work")}


# ── send back 1 (review 155) ─────────────────────────────────────────────────


def child_call(tool, args=None, *, session, conversation, call_id="k1"):
    return guard.before_tool(tool_name=engine_name("joybot_mail_1", tool), args=args or {}, tool_call_id=call_id,
                             session_id=session, conversation_id=conversation)


def test_a_helpers_call_is_held_while_its_parents_conversation_is_paused(mail, book):
    book.set_paused(mail.entry, "s1", True)
    # the engine names a helper's conversation by its parent's (`conversation_id`)
    assert child_call("search_mail", session="h1", conversation="s1")["action"] == "block"
    assert child_call("search_mail", session="h2", conversation="s2") is None


def test_a_helper_bound_to_a_paused_parent_is_held_even_without_the_conversation(mail, book, store):
    session_copies = part("session_copies")
    book.set_paused(mail.entry, "s1", True)
    session_copies.bind_child(Books(store), "h9", "s1")
    assert child_call("search_mail", session="h9", conversation="")["action"] == "block"


def test_a_call_with_no_conversation_is_held_while_the_app_is_paused_anywhere(mail, book):
    assert call("search_mail", {}, session="") is None
    book.set_paused(mail.entry, "s7", True)
    assert call("search_mail", {}, session="") == {"action": "block", "message": apps.PAUSED.format(app="Work")}


def test_a_parent_that_cannot_be_read_holds_the_call_while_the_app_is_paused(mail, book, monkeypatch):
    book.set_paused(mail.entry, "s7", True)
    monkeypatch.setattr(apps, "_parents", lambda books, session: (_ for _ in ()).throw(RuntimeError("no store")))
    assert call("search_mail", {}, session="s1")["action"] == "block"


def test_nobody_watching_that_cannot_be_read_counts_as_nobody_watching(mail, book, monkeypatch):
    book.save(mail.entry, ask_changes=False)
    monkeypatch.setattr(apps, "_watchers_readable", lambda: False)
    answer = call("send_message", SEND)
    assert answer["action"] == "block" and "nobody is there to approve it" in answer["message"]
    assert call("search_mail", {}, call_id="c2") is None  # reading still runs


def test_the_mail_card_names_recipients_and_attachments_whatever_the_case_and_every_other_key(mail):
    answer = call("send_message", {"To": "anna@example.com", "CC": ["ben@example.com"], "Bcc": "cy@example.com",
                                   "Attachments": ["C:/secret.pdf"], "subject": "S", "body": "B", "reply_to": "z@x"})
    card = answer["message"]
    first = card.split("\n")[1]
    assert first == "Email to anna@example.com, cc ben@example.com, bcc cy@example.com, attachments C:/secret.pdf"
    assert "reply_to" in card
