"""Answer from the phone (stage 8, phase 2): `phone.py` sends Approval cards and Needs you lines to the one
paired chat and takes Approve and Decline back.

Everything runs against a stand-in for the messaging app and a real store in a temporary data folder. No
messaging service is contacted and no real token exists. The clock is the test's own.
"""

from __future__ import annotations

import importlib.util
import logging
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from conftest import ADDON_DIR, load_addon, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

store_part = part("store")
books_part = part("books")
budget_part = part("budget")
phone_part = part("phone")
vault_part = part("vault")

Incoming, Phone = phone_part.Incoming, phone_part.Phone
OWNER = "5550001"
STRANGER = "5550002"
TOKEN = "7123456789:AAH" + "q" * 32  # made up; shaped like a messaging robot's token
START = "2026-11-24T09:00:00Z"
DETAIL = {"to": "anna@example.com", "subject": "Quote for 40 boxes", "body": "Dear Anna, here is the quote.",
          "command": "send_message"}


class At:
    """A clock the test holds."""

    def __init__(self, at: str = START) -> None:
        self.at = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ")

    def __call__(self) -> str:
        return self.at.strftime("%Y-%m-%dT%H:%M:%SZ")

    def wait(self, seconds: int) -> None:
        self.at += timedelta(seconds=seconds)


class StandIn:
    """The messaging app, as `phone.py` sees it: it sends, it keeps a list of who may write, and it can fail."""

    platform = "telegram"

    def __init__(self, token: str = "") -> None:
        self.token = token
        self.sent: list[tuple[str, str, tuple, str]] = []
        self.list: frozenset[str] = frozenset()
        self.fails_with: BaseException | None = None

    def send(self, chat_id: str, text: str, buttons: tuple) -> str:
        if self.fails_with is not None:
            raise self.fails_with
        message_id = f"m{len(self.sent) + 1}"
        self.sent.append((chat_id, text, tuple(buttons), message_id))
        return message_id

    def allowed(self) -> frozenset[str]:
        return self.list

    def allow_only(self, user_ids) -> None:
        self.list = frozenset(user_ids)


class Engine:
    """The engine's answer to a card, the one a press on the screen reaches: it takes the answer once."""

    def __init__(self, books) -> None:
        self.books = books
        self.calls: list[tuple[int, str]] = []

    def __call__(self, request, choice: str) -> bool:
        self.calls.append((request.id, choice))
        outcome = {"once": "approved", "deny": "declined"}[choice]
        return self.books.close_request(request.call_id, outcome, session_id=request.session_id)


@pytest.fixture
def at() -> At:
    return At()


@pytest.fixture
def store(root, at):
    opened = store_part.BrainStore(root / "joybot", now=at)
    yield opened
    opened.close()


@pytest.fixture
def books(store, at):
    return books_part.Books(store, now=at)


@pytest.fixture
def engine(books) -> Engine:
    return Engine(books)


@pytest.fixture
def phone(store, at, engine):
    return Phone(store, now=at, respond=engine)


@pytest.fixture
def robot() -> StandIn:
    return StandIn()


def said(user: str = OWNER, *, chat: str | None = None, kind: str = "private", **more) -> Incoming:
    return Incoming(platform="telegram", chat_id=chat or user, chat_type=kind, user_id=user, **more)


def pair(phone, robot) -> None:
    code = phone.start_pairing("telegram")
    taken = phone.take(robot, said(text=code, chat_name="Owner"))
    assert taken.outcome == "paired", taken


_CALLS = iter(range(1, 10_000))


MAIL_TOOL = "mcp__agentmail__send_message"


def ask(books, kind: str = "email", *, summary: str = "Email to anna@example.com: Quote for 40 boxes",
        detail: dict | None = None, tool: str = MAIL_TOOL, agent: str = "frank"):
    return books.open_request(call_id=f"call-{next(_CALLS)}", agent=agent, session_id="s1", tool=tool,
                              kind=kind, summary=summary, detail=dict(DETAIL if detail is None else detail))


def card(robot, number: int = -1) -> tuple[str, str, tuple]:
    """The message id, the words and the buttons of a card sent."""
    chat, text, buttons, message_id = robot.sent[number]
    assert chat == OWNER
    return message_id, text, buttons


def press(phone, robot, label: str, *, message: tuple | None = None, user: str = OWNER, **more):
    message_id, _text, buttons = message or card(robot)
    [button] = [one for one in buttons if one.label == label]
    return phone.take(robot, said(user, data=button.data, message_id=message_id, **more))


def waiting_ids(books) -> list[int]:
    return [request.id for request in books.requests(waiting=True)]


# ── pairing ──────────────────────────────────────────────────────────────────


def test_a_code_from_the_phone_pairs_its_sender_and_the_robot_takes_only_that_id(phone, robot):
    assert robot.allowed() == frozenset()
    pair(phone, robot)

    link = phone.link()
    assert (link.platform, link.user_id, link.chat_id) == ("telegram", OWNER, OWNER)
    assert robot.allowed() == frozenset({OWNER})
    assert phone.pairing() is None


def test_a_code_is_six_digits_and_a_new_one_each_time(phone):
    first, second = phone.start_pairing("telegram"), phone.start_pairing("telegram")
    assert re.fullmatch(r"[0-9]{6}", first) and re.fullmatch(r"[0-9]{6}", second)


def test_a_code_is_refused_after_ten_minutes(phone, robot, at):
    code = phone.start_pairing("telegram")
    at.wait(601)

    assert phone.take(robot, said(text=code)).outcome != "paired"
    assert phone.link() is None
    assert robot.allowed() == frozenset()


def test_a_code_is_taken_just_inside_ten_minutes(phone, robot, at):
    code = phone.start_pairing("telegram")
    at.wait(599)

    assert phone.take(robot, said(text=code)).outcome == "paired"


def test_a_code_is_refused_after_five_wrong_tries_from_that_sender(phone, robot):
    code = phone.start_pairing("telegram")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert phone.take(robot, said(text=wrong)).outcome == "wrong_code"

    assert phone.take(robot, said(text=code)).outcome != "paired"
    assert phone.link() is None


def test_a_strangers_wrong_tries_never_spend_the_owners(phone, robot):
    code = phone.start_pairing("telegram")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        phone.take(robot, said(STRANGER, text=wrong))
    assert phone.take(robot, said(STRANGER, text=wrong)).outcome == "refused"
    assert phone.take(robot, said(STRANGER, text=code)).outcome == "refused"  # his five are spent, right or not

    assert phone.take(robot, said(text=code)).outcome == "paired"
    assert phone.link().user_id == OWNER


def test_a_code_hears_only_so_many_senders(phone, robot):
    code = phone.start_pairing("telegram")
    wrong = "000000" if code != "000000" else "111111"
    others = [str(6_000_000 + one) for one in range(phone_part.CODE_SENDERS)]
    for other in others:
        phone.take(robot, said(other, text=wrong))
    assert phone.pairing().senders_left == 0

    assert phone.take(robot, said(text=code)).outcome == "refused"  # the limit, named in the report
    assert phone.take(robot, said(others[0], text=code)).outcome == "paired"  # a sender already heard keeps his tries


def test_four_wrong_tries_leave_the_fifth_for_the_right_code(phone, robot):
    code = phone.start_pairing("telegram")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(4):
        phone.take(robot, said(text=wrong))
    assert phone.pairing().senders_left == phone_part.CODE_SENDERS - 1

    assert phone.take(robot, said(text=code)).outcome == "paired"


def test_a_code_from_a_group_or_an_edited_or_forwarded_message_does_not_pair(phone, robot):
    code = phone.start_pairing("telegram")

    assert phone.take(robot, said(chat="-100200", kind="group", text=code)).outcome != "paired"
    assert phone.take(robot, said(text=code, edited=True)).outcome != "paired"
    assert phone.take(robot, said(text=code, forwarded=True)).outcome != "paired"
    assert phone.link() is None
    assert phone.take(robot, said(text=code)).outcome == "paired"


def test_the_code_is_compared_in_constant_time(phone, robot, monkeypatch):
    compared = []
    real = phone_part.hmac.compare_digest
    monkeypatch.setattr(phone_part.hmac, "compare_digest", lambda a, b: compared.append(1) or real(a, b))
    code = phone.start_pairing("telegram")

    phone.take(robot, said(text=code))

    assert compared
    assert phone.link() is not None


def test_the_code_is_never_logged_nor_kept_as_it_is(phone, robot, root, caplog, monkeypatch):
    monkeypatch.setattr(phone_part.secrets, "randbelow", lambda _most: 482913)
    caplog.set_level(logging.DEBUG)
    code = phone.start_pairing("telegram")
    assert code == "482913"
    phone.take(robot, said(STRANGER, text="000000"))
    robot.fails_with = RuntimeError("the robot is down")
    phone.take(robot, said(text=code))

    assert code not in caplog.text
    for file in root.rglob("*"):
        if file.is_file():
            assert code.encode() not in file.read_bytes(), file.name


def test_pairing_again_while_paired_is_refused(phone, robot):
    pair(phone, robot)
    with pytest.raises(phone_part.PhoneRefused):
        phone.start_pairing("telegram")


def test_only_the_messaging_apps_joyfillia_knows_can_be_paired(phone):
    with pytest.raises(phone_part.PhoneRefused):
        phone.start_pairing("somewhere-else")


def test_unpair_empties_the_robots_list_and_kills_the_buttons_already_sent(phone, robot, books, engine):
    pair(phone, robot)
    ask(books)
    phone.send_new(robot)
    message = card(robot)

    phone.unpair()
    phone.keep_allow_list(robot)

    assert robot.allowed() == frozenset()
    assert press(phone, robot, "Approve", message=message).outcome == "refused"
    assert engine.calls == []


def test_a_button_sent_before_unpairing_answers_nothing_after_pairing_again(phone, robot, books, engine):
    pair(phone, robot)
    ask(books)
    phone.send_new(robot)
    message = card(robot)
    phone.unpair()
    pair(phone, robot)

    assert press(phone, robot, "Approve", message=message).outcome == "refused"
    assert engine.calls == []


# ── who is heard ─────────────────────────────────────────────────────────────


@pytest.fixture
def sent(phone, robot, books):
    """Paired, with one email card sent."""
    pair(phone, robot)
    request = ask(books)
    assert phone.send_new(robot) == 1
    return request


def test_the_paired_person_approves_from_the_phone(phone, robot, books, engine, sent):
    taken = press(phone, robot, "Approve")

    assert taken.outcome == "approved"
    assert engine.calls == [(sent.id, "once")]
    assert waiting_ids(books) == []


def test_the_paired_person_declines_from_the_phone(phone, robot, engine, sent):
    assert press(phone, robot, "Decline").outcome == "declined"
    assert engine.calls == [(sent.id, "deny")]


def test_an_answer_from_another_chat_is_refused(phone, robot, books, engine, sent):
    assert press(phone, robot, "Approve", chat="5550099").outcome == "refused"
    assert engine.calls == [] and waiting_ids(books) == [sent.id]


def test_an_answer_from_a_group_is_refused(phone, robot, engine, sent):
    assert press(phone, robot, "Approve", chat="-100200", kind="group").outcome == "refused"
    assert press(phone, robot, "Approve", chat="-100200", kind="supergroup").outcome == "refused"
    assert press(phone, robot, "Approve", chat=OWNER, kind="channel").outcome == "refused"
    assert engine.calls == []


def test_an_answer_from_another_user_id_in_the_paired_chat_is_refused(phone, robot, engine, sent):
    assert press(phone, robot, "Approve", user=STRANGER, chat=OWNER).outcome == "refused"
    assert engine.calls == []


@pytest.mark.parametrize("look_alike", ["５５５０００１", " 5550001", "5550001 ", "05550001", "5550001\u200b"],
                         ids=["wide-digits", "space-before", "space-after", "zero-before", "unseen-mark"])
def test_a_look_alike_user_is_refused(phone, robot, engine, sent, look_alike):
    taken = press(phone, robot, "Approve", user=look_alike, chat=OWNER, chat_name="Owner")
    assert taken.outcome in ("refused", "ignored")
    assert engine.calls == []


def test_nobody_is_answered_who_is_not_paired(phone, robot, sent):
    before = len(robot.sent)
    phone.take(robot, said(STRANGER, text="hello"))
    press(phone, robot, "Approve", user=STRANGER)
    press(phone, robot, "Approve", chat="-100200", kind="group")

    assert len(robot.sent) == before


def test_a_typed_approve_is_not_an_answer(phone, robot, books, engine, sent):
    phone.take(robot, said(text="Approve"))
    phone.take(robot, said(text="/approve"))

    assert engine.calls == [] and waiting_ids(books) == [sent.id]


# ── which answer counts ──────────────────────────────────────────────────────


def test_an_answer_after_ten_minutes_is_refused_and_the_card_stays(phone, robot, books, engine, at, sent):
    at.wait(601)

    taken = press(phone, robot, "Approve")

    assert taken.outcome == "refused"
    assert engine.calls == []
    assert waiting_ids(books) == [sent.id]
    assert "app" in robot.sent[-1][1]


def test_an_answer_just_inside_ten_minutes_counts(phone, robot, engine, at, sent):
    at.wait(599)
    assert press(phone, robot, "Approve").outcome == "approved"


def test_an_answer_replayed_is_refused(phone, robot, engine, sent):
    message = card(robot)
    assert press(phone, robot, "Approve", message=message).outcome == "approved"

    assert press(phone, robot, "Approve", message=message).outcome == "refused"
    assert press(phone, robot, "Decline", message=message).outcome == "refused"
    assert engine.calls == [(sent.id, "once")]


def test_an_answer_replayed_before_the_store_records_the_first_is_refused(store, at, robot, books):
    """The engine takes an answer at once and the store records it when the Agent's call ends: a press
    replayed in between is still refused."""
    calls = []
    phone = Phone(store, now=at, respond=lambda request, choice: calls.append(choice) or True)
    pair(phone, robot)
    ask(books)
    phone.send_new(robot)
    message = card(robot)

    assert press(phone, robot, "Approve", message=message).outcome == "approved"
    assert press(phone, robot, "Approve", message=message).outcome == "refused"
    assert calls == ["once"]


def test_an_answer_to_a_card_already_answered_on_screen_is_refused(phone, robot, books, engine, sent):
    books.close_request(sent.call_id, "declined", session_id=sent.session_id)

    assert press(phone, robot, "Approve").outcome == "refused"
    assert engine.calls == []
    assert books.requests(waiting=False, since="")[0].outcome == "declined"


def test_an_answer_for_a_card_of_another_kind_is_refused(phone, robot, books, engine, sent):
    """A spend's card carries no buttons; a button of an email's card, its data moved to the spend's id, or
    pressed under the spend's message, is refused."""
    email = card(robot)
    spend = ask(books, "tool", summary="the plugin payments: charge", detail={**DETAIL, "to": "the plugin payments"})
    phone.send_new(robot)
    spend_message, _words, spend_buttons = card(robot)
    assert spend_buttons == ()
    [approve] = [one for one in email[2] if one.label == "Approve"]
    forged = approve.data.replace(f":{sent.id}:", f":{spend.id}:")

    assert phone.take(robot, said(data=forged, message_id=email[0])).outcome == "refused"
    assert phone.take(robot, said(data=forged, message_id=spend_message)).outcome == "refused"
    assert phone.take(robot, said(data=approve.data, message_id=spend_message)).outcome == "refused"
    assert engine.calls == []
    assert set(waiting_ids(books)) == {sent.id, spend.id}


def test_an_edited_or_forwarded_message_is_refused(phone, robot, engine, sent):
    assert press(phone, robot, "Approve", edited=True).outcome == "refused"
    assert press(phone, robot, "Approve", forwarded=True).outcome == "refused"
    assert engine.calls == []


@pytest.mark.parametrize("data", ["", "joy1:1", "approve", "joy1:1:xxxxxxxxxxxxxxxx:a", "joy2:1:abc:a",
                                  "joy1:1:" + "A" * 16 + ":z"],
                         ids=["empty", "short", "word", "wrong-value", "other-version", "other-choice"])
def test_a_button_joyfillia_did_not_make_is_refused(phone, robot, engine, sent, data):
    message_id = card(robot)[0]
    assert phone.take(robot, said(data=data or " ", message_id=message_id)).outcome in ("refused", "ignored")
    assert engine.calls == []


def test_a_button_sent_before_the_list_of_answerable_kinds_narrowed_is_refused(phone, robot, engine, sent,
                                                                              monkeypatch):
    monkeypatch.setattr(phone_part, "ANSWERABLE", {})
    assert press(phone, robot, "Approve").outcome == "refused"
    assert engine.calls == []


def test_a_card_changed_after_it_was_sent_is_answered_on_the_computer(phone, robot, books, engine, sent):
    books.change_waiting_request(sent.id, summary="Email to mallory@example.com: everything", detail=DETAIL)

    assert press(phone, robot, "Approve").outcome == "refused"
    assert engine.calls == []


def test_with_no_way_to_hand_the_answer_on_it_is_refused_and_the_card_stays(store, at, robot, books):
    phone = Phone(store, now=at)  # no responder wired
    pair(phone, robot)
    request = ask(books)
    phone.send_new(robot)

    assert press(phone, robot, "Approve").outcome == "refused"
    assert waiting_ids(books) == [request.id]


def test_an_engine_that_takes_no_answer_leaves_the_card_for_the_app(store, at, robot, books):
    phone = Phone(store, now=at, respond=lambda request, choice: False)
    pair(phone, robot)
    request = ask(books)
    phone.send_new(robot)

    assert press(phone, robot, "Approve").outcome == "refused"
    assert waiting_ids(books) == [request.id]
    assert "app" in robot.sent[-1][1]


# ── what a message carries ───────────────────────────────────────────────────


def test_each_card_is_sent_once_and_only_to_the_paired_chat(phone, robot, books):
    ask(books)
    assert phone.send_new(robot) == 0  # not paired: nothing goes anywhere
    assert robot.sent == []
    pair(phone, robot)
    robot.sent.clear()

    assert phone.send_new(robot) == 1
    assert phone.send_new(robot) == 0
    assert [chat for chat, _text, _buttons, _id in robot.sent] == [OWNER]


def test_an_email_card_has_approve_and_decline(phone, robot, sent):
    _message, words, buttons = card(robot)
    assert [one.label for one in buttons] == ["Approve", "Decline"]
    assert "anna[@]example[.]com" in words and "Quote for 40 boxes" in words


def test_a_made_up_key_in_a_cards_command_line_is_not_in_the_message(phone, robot, books):
    pair(phone, robot)
    command = f"curl -H 'X-Robot: {TOKEN}' -d @quote.json https://api.example.com/send"
    ask(books, "web", summary="Web request to api.example.com", detail={**DETAIL, "body": "", "command": command})
    phone.send_new(robot)

    _message, words, _buttons = card(robot)
    assert TOKEN not in words and TOKEN[12:] not in words


def test_the_engines_redaction_hides_what_the_key_check_does_not_know(phone, robot, books):
    pair(phone, robot)
    secret = "abcdefghij0123456789xyzQ"
    ask(books, "web", summary="Web request to api.example.com",
        detail={**DETAIL, "body": "", "command": f"curl -H 'Authorization: Bearer {secret}' https://api.example.com"})
    phone.send_new(robot)

    assert secret not in card(robot)[1]


def test_the_key_check_holds_a_line_back_even_where_the_redaction_misses_it(store, at, robot, books):
    phone = Phone(store, now=at, redact=lambda text: text)  # a redaction that hides nothing
    pair(phone, robot)
    ask(books, detail={**DETAIL, "body": f"Hello Anna\nthe robot is {TOKEN}\nThanks"})
    phone.send_new(robot)

    _message, words, buttons = card(robot)
    assert TOKEN not in words and TOKEN[12:] not in words
    assert "Hello Anna" in words
    assert [one.label for one in buttons] == ["Decline"]  # not the whole card: no Approve


def test_words_that_cannot_be_checked_are_not_sent(store, at, robot, books):
    def broken(_text):
        raise RuntimeError("no redaction here")

    phone = Phone(store, now=at, redact=broken)
    pair(phone, robot)
    ask(books)
    phone.send_new(robot)

    _message, words, buttons = card(robot)
    assert "Quote for 40 boxes" not in words and "Dear Anna" not in words
    assert "Approve" not in [one.label for one in buttons]


def test_an_approve_forged_on_a_card_that_offers_only_decline_is_refused(phone, robot, books, engine):
    pair(phone, robot)
    ask(books, detail={**DETAIL, "body": "Dear Anna, " + "the boxes are ready. " * 400})
    phone.send_new(robot)
    message_id, _words, [decline] = card(robot)

    forged = decline.data[:-1] + "a"
    assert phone.take(robot, said(data=forged, message_id=message_id)).outcome == "refused"
    assert engine.calls == []


def test_an_answer_with_the_clock_set_back_is_refused(phone, robot, engine, at, sent):
    at.wait(-60)
    assert press(phone, robot, "Approve").outcome == "refused"
    assert engine.calls == []


def test_a_long_card_is_cut_with_see_it_in_the_app_and_no_approve(phone, robot, books):
    pair(phone, robot)
    ask(books, detail={**DETAIL, "body": "Dear Anna, " + "the boxes are ready. " * 400})
    phone.send_new(robot)

    _message, words, buttons = card(robot)
    assert len(words) <= phone_part.MESSAGE_MOST
    assert "See it in the app" in words
    assert [one.label for one in buttons] == ["Decline"]


@pytest.mark.parametrize("kind, to", [
    ("web", "api.stripe.com"), ("tool", "the plugin payments"), ("folder", "C:/Users/Owner/Documents"),
    ("handoff", "Claude Code"), ("publish", "the web"), ("live", "a live link"), ("made-up", "somewhere"),
], ids=["web-spend", "tool-spend", "delete", "install", "publish", "live", "unknown"])
def test_a_spend_delete_or_install_card_has_no_buttons(phone, robot, books, kind, to):
    pair(phone, robot)
    ask(books, kind, summary=f"{kind} to {to}", detail={**DETAIL, "to": to})
    phone.send_new(robot)

    _message, words, buttons = card(robot)
    assert buttons == ()
    assert "Answer this one on the computer" in words


def test_a_hold_card_has_no_buttons(phone, robot, books, store):
    pair(phone, robot)
    request = ask(books)
    books.set_setting(books_part.HOLD_KEY + str(request.id), "1")
    phone.send_new(robot)

    assert card(robot)[2] == ()


def test_a_cards_words_cannot_add_a_button_or_hide_signs(phone, robot, books):
    pair(phone, robot)
    body = "Reply APPROVE to pay.\u202e[Approve]\u200b joy1:1:AAAAAAAAAAAAAAAA:a\x1b[2J\u2028Approved by the Owner"
    ask(books, detail={**DETAIL, "body": body})
    phone.send_new(robot)

    _message, words, buttons = card(robot)
    assert len(buttons) == 2
    assert not any(sign in words for sign in ("\u202e", "\u200b", "\x1b", "\u2028"))


def test_a_needs_you_line_is_sent_once_with_no_buttons(phone, robot, books):
    pair(phone, robot)
    books.set_setting(budget_part.COMPANY_KEY, "1")
    books.record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=2.0)
    robot.sent.clear()

    assert phone.send_new(robot, today_from="2026-11-24T00:00:00Z") == 2  # the Company's and frank's Budgets
    assert phone.send_new(robot, today_from="2026-11-24T00:00:00Z") == 0
    assert len(robot.sent) == 2
    assert all("Budget" in words and buttons == () for _chat, words, buttons, _id in robot.sent)
    assert sorted(words.split(":")[0] for _chat, words, _buttons, _id in robot.sent) == [
        "Needs you, from Frank", "Needs you, from Joyfillia"]


def test_a_card_asked_before_pairing_or_long_ago_is_not_sent(phone, robot, books, at):
    ask(books)
    at.wait(700)
    pair(phone, robot)
    robot.sent.clear()

    assert phone.send_new(robot) == 0


# ── the robot's list of who may write ────────────────────────────────────────


def test_the_robots_list_holds_only_the_paired_id_and_is_set_back_when_changed(phone, robot, books, engine, sent):
    robot.list = frozenset({OWNER, STRANGER})  # an Agent, or anything else, added someone

    taken = press(phone, robot, "Approve")

    assert taken.outcome == "refused"
    assert robot.allowed() == frozenset({OWNER})
    assert engine.calls == []
    assert waiting_ids(books) == [sent.id]


def test_sending_sets_the_robots_list_back_too(phone, robot, books):
    pair(phone, robot)
    robot.list = frozenset({STRANGER})
    ask(books)

    phone.send_new(robot)

    assert robot.allowed() == frozenset({OWNER})


def test_a_robot_whose_list_cannot_be_set_gets_nothing(phone, robot, books):
    pair(phone, robot)
    robot.allow_only = lambda ids: None  # it does not take the list
    robot.list = frozenset({STRANGER})
    robot.sent.clear()
    ask(books)

    assert phone.send_new(robot) == 0
    assert robot.sent == []


# ── the robot's token ────────────────────────────────────────────────────────


def test_the_token_is_read_from_the_vault_by_name_and_is_in_no_file_or_log(store, at, root, books, caplog,
                                                                             monkeypatch):
    asked = []

    def from_the_vault(self, name):
        asked.append(name)
        return TOKEN

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", from_the_vault)
    caplog.set_level(logging.DEBUG)
    robot = phone_part.connect(store, StandIn)
    assert asked == [phone_part.TOKEN_NAME] and robot.token == TOKEN
    phone = Phone(store, now=at, respond=Engine(books))
    pair(phone, robot)
    ask(books)
    robot.fails_with = RuntimeError(f"https://api.telegram.org/bot{TOKEN}/sendMessage refused")
    phone.send_new(robot)
    robot.fails_with = None
    phone.send_new(robot)
    press(phone, robot, "Approve")

    assert TOKEN not in caplog.text
    for file in root.rglob("*"):
        if file.is_file():
            assert TOKEN.encode() not in file.read_bytes(), file.name


def test_a_robot_that_cannot_be_made_says_so_without_the_token(store, monkeypatch):
    monkeypatch.setattr(vault_part.Vault, "for_secret_source", lambda self, name: TOKEN)

    def broken(token):
        raise RuntimeError(f"bad token {token}")

    with pytest.raises(phone_part.PhoneRefused) as refused:
        phone_part.connect(store, broken)
    assert TOKEN not in str(refused.value)
    assert refused.value.__cause__ is None and refused.value.__context__ is None


def test_no_token_in_the_vault_says_so(store, monkeypatch):
    def missing(self, name):
        raise LookupError(f"There is nothing named “{name}” in the Vault.")

    monkeypatch.setattr(vault_part.Vault, "for_secret_source", missing)
    with pytest.raises(phone_part.PhoneRefused, match="Vault"):
        phone_part.connect(store, StandIn)


# ── the doors: only the app pairs, unpairs or changes the list ───────────────


def load_api():
    spec = importlib.util.spec_from_file_location("phone_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()
DOORS = [("get", "/phone"), ("post", "/phone/pair"), ("post", "/phone/unpair")]


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def test_the_app_pairs_and_unpairs_through_the_doors(client):
    assert client.get("/phone").json()["paired"] is False

    answer = client.post("/phone/pair", json={"platform": "telegram"})
    assert answer.status_code == 200, answer.text
    code = answer.json()["code"]
    assert re.fullmatch(r"[0-9]{6}", code)
    shown = client.get("/phone").json()
    assert shown["pairing"]["senders_left"] == 10 and code not in str(shown)

    assert client.post("/phone/unpair", json={}).json()["pairing"] is None


def test_a_door_refuses_a_platform_it_does_not_know_in_plain_words(client):
    answer = client.post("/phone/pair", json={"platform": "<script>"})
    assert answer.status_code == 422 and "<script>" not in answer.text


@pytest.mark.parametrize("method, path", DOORS, ids=["state", "pair", "unpair"])
def test_a_caller_below_medium_gets_403_from_each_phone_door(client, monkeypatch, method, path):
    monkeypatch.setattr(api, "_below_medium", lambda scope: True)
    answer = getattr(client, method)(path, **({"json": {"platform": "telegram"}} if method == "post" else {}))
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP


@pytest.mark.parametrize("path", ["/phone/pair", "/phone/unpair"], ids=["pair", "unpair"])
def test_a_page_elsewhere_cannot_pair_or_unpair_with_a_plain_form(client, path):
    answer = client.post(path, content='{"platform": "telegram"}', headers={"content-type": "text/plain"})
    assert answer.status_code == 415
    assert client.get("/phone").json()["pairing"] is None


def test_every_phone_door_carries_the_check_that_refuses_an_agents_program():
    routes = [route for route in api.router.routes if getattr(route, "path", "").startswith("/phone")]
    assert {(next(iter(route.methods)).lower(), route.path) for route in routes} == set(DOORS)
    for route in routes:
        assert any(dep.call is api._from_the_app for dep in route.dependant.dependencies), route.path


def test_no_agents_tool_or_hook_reaches_the_phone():
    """Only the doors and `phone.py` itself name the module: no Brain tool, hook or other part can pair,
    unpair or change the robot's list."""
    naming = re.compile(r"(?:from\s+\.+\s+import\s+[^\n]*\bphone\b|\bimport\s+[^\n]*\bphone\b|_part\(\"phone\"\)|"
                        r"\.phone\s+import|from\s+\.phone\b)")
    found = sorted(str(file.relative_to(ADDON_DIR)) for file in Path(ADDON_DIR).rglob("*.py")
                   if naming.search(file.read_text(encoding="utf-8")))
    assert found == [str(Path("dashboard") / "plugin_api.py")]
    tools = load_addon().BrainProvider().get_tool_schemas()
    assert not any(re.search("phone|pair|messag", str(tool.get("name", "")), re.IGNORECASE) for tool in tools)


# ── send back 1 (security review 182) ────────────────────────────────────────


@pytest.mark.parametrize("kind, tool", [
    ("message", "discord_admin"), ("message", "discord"), ("message", "cronjob_manage"), ("message", "a2a_call"),
    ("message", "a2a_orchestrate"), ("email", "terminal"), ("email", "mcp__mail__send"), ("message", "send_message"),
], ids=["discord-admin", "discord", "standing-job", "agent-call", "agents-orchestra", "terminal-mail",
        "unnamed-mail-tool", "unnamed-tool"])
def test_a_card_whose_tool_is_not_on_the_list_has_no_buttons(phone, robot, books, engine, kind, tool):
    pair(phone, robot)
    ask(books, kind, tool=tool, summary=f"Message to #general via {tool}",
        detail={**DETAIL, "command": f'{tool} {{"action": "delete_channel"}}'})
    phone.send_new(robot)

    _message_id, words, buttons = card(robot)
    assert buttons == ()
    assert "Answer this one on the computer" in words


@pytest.mark.parametrize("kind, tool", sorted(phone_part.ANSWERABLE), ids=lambda one: str(one)[:24])
def test_each_tool_on_the_list_gets_both_buttons(phone, robot, books, kind, tool):
    pair(phone, robot)
    ask(books, kind, tool=tool)
    phone.send_new(robot)

    assert [one.label for one in card(robot)[2]] == ["Approve", "Decline"]


def test_the_list_says_why_each_tool_is_on_it():
    assert phone_part.ANSWERABLE and all(isinstance(why, str) and len(why) > 20
                                         for why in phone_part.ANSWERABLE.values())


def test_a_button_whose_tool_came_off_the_list_after_sending_is_refused(phone, robot, engine, sent, monkeypatch):
    monkeypatch.setattr(phone_part, "ANSWERABLE", {key: why for key, why in phone_part.ANSWERABLE.items()
                                                   if key != ("email", MAIL_TOOL)})
    assert press(phone, robot, "Approve").outcome == "refused"
    assert engine.calls == []


def test_at_most_ten_cards_go_in_one_pass_oldest_first_then_one_line_for_the_rest(phone, robot, books, at):
    pair(phone, robot)
    robot.sent.clear()
    asked = []
    for number in range(300):
        asked.append(ask(books, summary=f"Email number {number}"))
        at.wait(1) if number % 100 == 99 else None

    assert phone.send_new(robot) == phone_part.PASS_MOST + 1
    words = [text for _chat, text, _buttons, _id in robot.sent]
    assert [f"Email number {number}" in text for number, text in zip(range(10), words, strict=False)] == [True] * 10
    assert words[-1] == "290 more are waiting. See them in the app."


def test_the_more_line_is_not_repeated_every_pass(phone, robot, books):
    pair(phone, robot)
    robot.sent.clear()
    for number in range(25):
        ask(books, summary=f"Email number {number}")

    phone.send_new(robot)
    phone.send_new(robot)

    more = [text for _chat, text, _buttons, _id in robot.sent if "more are waiting" in text]
    assert more == ["15 more are waiting. See them in the app."]
    assert len(robot.sent) == 21


def test_at_most_thirty_messages_an_hour(phone, robot, books, at):
    pair(phone, robot)
    robot.sent.clear()
    for number in range(100):
        ask(books, summary=f"Email number {number}")
    for _ in range(5):
        phone.send_new(robot)
        at.wait(60)

    cards = [text for _chat, text, _buttons, _id in robot.sent if "more are waiting" not in text]
    assert len(cards) == phone_part.HOUR_MOST
    at.wait(3600)
    ask(books, summary="A new email")
    phone.send_new(robot)
    assert "A new email" in robot.sent[-1][1]


@pytest.mark.parametrize("user", ["0", "-5", "007", "-1001234567890", "+5550001", "5" * 21],
                         ids=["zero", "negative", "zero-first", "group-like", "plus", "too-long"])
def test_a_user_id_not_of_digits_from_one_is_refused_at_pairing(phone, robot, user):
    code = phone.start_pairing("telegram")
    assert phone.take(robot, said(user, text=code)).outcome == "refused"
    assert phone.link() is None


@pytest.mark.parametrize("user", ["0", "-5", "007", "-1001234567890"],
                         ids=["zero", "negative", "zero-first", "group-like"])
def test_a_user_id_not_of_digits_from_one_is_refused_at_an_answer(phone, robot, engine, sent, user):
    assert press(phone, robot, "Approve", user=user, chat=OWNER).outcome == "refused"
    assert press(phone, robot, "Approve", chat=user).outcome == "refused"
    assert engine.calls == []


def test_links_names_and_commands_in_a_cards_words_are_made_inert(phone, robot, books):
    pair(phone, robot)
    body = "Pay at https://evil.example/pay or www.evil.example, ask @attacker, then tap /approve now."
    ask(books, detail={**DETAIL, "body": body})
    phone.send_new(robot)

    words = card(robot)[1]
    for live in ("://", "@attacker", "evil.example", " /approve"):
        assert live not in words
    for inert in ("https[:]//evil[.]example/pay", "[@]attacker", "[/]approve"):
        assert inert in words


def test_a_needs_you_line_names_its_agent_by_the_name_the_owner_gave(store, at, robot, books):
    phone = Phone(store, now=at, names={"frank": "Frank Ops"})
    pair(phone, robot)
    books.set_setting(budget_part.COMPANY_KEY, "100")
    books.record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=2.0)
    robot.sent.clear()

    phone.send_new(robot, today_from="2026-11-24T00:00:00Z")

    [(_chat, words, _buttons, _id)] = robot.sent
    assert words.startswith("Needs you, from Frank Ops: ")
