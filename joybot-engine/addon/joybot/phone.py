"""Answer from the phone (stage 8, phase 2): Approval cards and Needs you lines sent to the one paired chat of
a messaging app, and Approve and Decline taken back.

This module owns the rule. The Approvals in the add-on's store stay the one truth: an answer from the phone
is handed to `respond`, the engine's own answer to a card, which a press on the Approvals screen reaches too
(`hermes.tsx`, `answerApproval`), and only after the store says the card still waits.

What holds, and where:

- **Who is heard.** Only the paired person's user id, in a private chat with the robot, on the paired
  messaging app. Ids are compared exactly, as plain ASCII; a name is never compared. A group, a channel,
  another chat, another id, a forwarded or edited message: never heard, and never answered.
- **What is an answer.** A press of a button `phone.py` made, under the very message it made it for, with
  the one-time value kept for that card. Typed words are never an answer. A press is taken once.
- **When.** Within `ANSWER_S` of the card being sent, by the add-on's clock. Later, it is refused and the
  card stays on the Approvals screen.
- **Which cards may be answered.** `ANSWERABLE` only, a closed list: no card kind names a spend, a delete
  or an install, and every kind outside the list can be one (the Owner decides, Needs the Owner 8). A
  message that does not carry the whole card (cut, a line held back, words not checked) has no Approve.
- **What leaves.** A card's words pass the engine's redaction and stage 7's key check (`secretscan`),
  lose every invisible or control sign, and are cut at `MESSAGE_MOST`. Words that cannot be checked are
  not sent. The robot's buttons are made here, never from a card's words.
- **The robot's list of who may write** holds the paired id only (nothing while unpaired). It is put back
  whenever it is found otherwise, and an answer that arrives while it was otherwise is refused.
- **Pairing.** A six-digit code from `secrets`, kept only as a keyed digest, compared in constant time,
  good for `CODE_S` and `CODE_TRIES` tries. It is never logged.
- **The robot's token** is read from the Vault by name (`TOKEN_NAME`) and handed to the adapter; it is
  never kept, logged, or put into an error.

Anything this module cannot read or check whole is refused, never let through. Nothing here raises into
the adapter's loop for a message from outside: `take` answers with a `Taken`.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from . import secretscan
from .books import Books, Request
from .inbox import NEEDS_YOU, Inbox
from .store import BrainStore, note_problem, utc_now
from .vault import Vault

PLATFORMS = ("telegram",)
"""The messaging apps that may be paired: the design's recommendation, option A."""
TOKEN_NAME = "Messaging robot"
"""The name the robot's token is kept under in the Vault."""
CODE_S = 600
CODE_TRIES = 5
ANSWER_S = 600
MESSAGE_MOST = 1000
"""The longest message a card becomes, in characters, notes included."""
ANSWERABLE = ("email", "message")
"""The kinds of card that carry buttons. Every other kind is answered on the computer."""
APPROVE, DECLINE = "Approve", "Decline"

ON_THE_COMPUTER = "Answer this one on the computer."
SEE_IN_APP = "See it in the app."
HELD_LINE = "[a line held back: it may hold a key]"
NOT_CHECKED = "[its words could not be checked for keys, so they are not sent]"

_TIME = "%Y-%m-%dT%H:%M:%SZ"
_ID = re.compile(r"-?[0-9]{1,20}", re.ASCII)
_CODE = re.compile(r"[0-9]{6}", re.ASCII)
_DATA = re.compile(r"joy1:([0-9]{1,12}):([A-Za-z0-9_-]{16}):([ad])", re.ASCII)
_CHOICES = {"a": ("once", APPROVE), "d": ("deny", DECLINE)}
_MOST_WAITING = 1000
_KEPT_S = 2 * 24 * 3600
"""How long a sent card's record is kept after it can no longer be answered."""
_PROBLEMS_AGENT = "phone"


class PhoneRefused(ValueError):
    """A refusal in words that may be shown as they are: never a code, a token or a card's words."""


@dataclass(frozen=True)
class Button:
    label: str
    data: str


@dataclass(frozen=True)
class Incoming:
    """One update from the messaging app, as its adapter reads it. A press has `data` and the id of the
    message it was under; a typed message has `text`."""

    platform: str
    chat_id: str
    chat_type: str
    user_id: str
    text: str = ""
    data: str = ""
    message_id: str = ""
    edited: bool = False
    forwarded: bool = False
    chat_name: str = ""


class Adapter(Protocol):
    """The messaging app's adapter, as this module needs it."""

    platform: str

    def send(self, chat_id: str, text: str, buttons: tuple[Button, ...]) -> str:
        """Send plain text (no markup) with these buttons; the message's id."""

    def allowed(self) -> frozenset[str]:
        """The user ids the robot takes messages from."""

    def allow_only(self, user_ids: frozenset[str]) -> None:
        """Take messages from these user ids only."""


Respond = Callable[[Request, str], bool]
"""The engine's answer to a card, with the engine's choice ('once' or 'deny'): True when it took it."""


@dataclass(frozen=True)
class Link:
    platform: str
    user_id: str
    chat_id: str
    chat_name: str
    paired_at: str


@dataclass(frozen=True)
class Pairing:
    platform: str
    expires_at: str
    tries_left: int


@dataclass(frozen=True)
class Message:
    text: str
    buttons: tuple[Button, ...]


@dataclass(frozen=True)
class Taken:
    """What became of one update: 'paired', 'wrong_code', 'approved', 'declined', 'refused' or 'ignored'
    (not the phone's: a message for an Agent, or nothing at all). `why` is for tests and the record."""

    outcome: str
    why: str = ""


def _at(stamp: str) -> datetime:
    return datetime.strptime(stamp, _TIME)


def _seconds(since: str, now: str) -> float:
    return (_at(now) - _at(since)).total_seconds()


def _plain(text: object) -> str:
    """Text with every control, format (bidirectional, zero-width), private or unassigned sign and every line or
    paragraph separator other than a plain line break taken out: what the phone shows is what was checked."""
    return "".join(sign for sign in str(text)
                   if sign == "\n" or unicodedata.category(sign)[0] != "C" and unicodedata.category(sign) not in ("Zl", "Zp"))


def _an_id(value: object) -> str | None:
    return value if isinstance(value, str) and _ID.fullmatch(value) else None


def _redactor() -> Callable[[str], str]:
    """The engine's own way of hiding secrets. If it cannot be had, nothing is shown."""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        def unavailable(_text: str) -> str:
            raise RuntimeError("the engine's redaction is not there")

        return unavailable
    return lambda text: redact_sensitive_text(text, force=True)


def _digest(request: Request) -> str:
    """What the card says, as one value: a card changed after it was sent is not answered from the phone."""
    said = json.dumps([request.kind, request.summary, request.detail], sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(said.encode("ascii")).hexdigest()


def _code_digest(salt: str, code: str) -> str:
    return hmac.new(bytes.fromhex(salt), code.encode("ascii"), hashlib.sha256).hexdigest()


class Phone:
    """The paired chat, over one store. `respond` is the engine's answer to a card; without it, no answer
    from the phone is taken. `redact` is the engine's redaction unless a test gives another."""

    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now, respond: Respond | None = None,
                 redact: Callable[[str], str] | None = None,
                 vault_match: secretscan.VaultMatch | None = None) -> None:
        self._store = store
        self._now = now
        self._respond = respond
        self._redact = redact or _redactor()
        self._vault_match = vault_match

    # ── the link and the code ────────────────────────────────────────────────

    def link(self) -> Link | None:
        rows = self._store.read("SELECT platform, user_id, chat_id, chat_name, paired_at FROM phone_link")
        return Link(*rows[0]) if rows else None

    def pairing(self) -> Pairing | None:
        """The code that waits to be sent from the phone, if one is still good."""
        rows = self._store.read("SELECT platform, made_at, tries FROM phone_code")
        if not rows:
            return None
        platform, made_at, tries = rows[0]
        if tries >= CODE_TRIES or not 0 <= _seconds(made_at, self._now()) <= CODE_S:
            return None
        return Pairing(platform=platform, expires_at=_plus(made_at, CODE_S), tries_left=CODE_TRIES - tries)

    def start_pairing(self, platform: object) -> str:
        """A new six-digit code for the phone to send, good for `CODE_S` and `CODE_TRIES` tries. It
        replaces any code before it. Refused while a phone is paired."""
        if platform not in PLATFORMS:
            raise PhoneRefused("Joyfillia cannot pair with that messaging app.")
        if self.link() is not None:
            raise PhoneRefused("A phone is paired already. Unpair it first.")
        code = f"{secrets.randbelow(1_000_000):06d}"
        salt = secrets.token_hex(16)
        now = self._now()

        def work(db) -> None:
            db.execute("DELETE FROM phone_code")
            db.execute("INSERT INTO phone_code (only, platform, salt, digest, made_at, tries) VALUES (1, ?, ?, ?, ?, 0)",
                       (platform, salt, _code_digest(salt, code), now))

        self._store.write(work)
        return code

    def unpair(self) -> None:
        """Forget the paired chat, any code, and every card sent: their buttons answer nothing any more. The
        robot's list is emptied at its next `keep_allow_list`."""

        def work(db) -> None:
            for table in ("phone_link", "phone_code", "phone_sent"):
                db.execute(f"DELETE FROM {table}")

        self._store.write(work)

    def state(self) -> dict:
        """For the Settings row: never a code, never a token."""
        link, pairing = self.link(), self.pairing()
        try:
            Vault(self._store).entry(TOKEN_NAME)
            token_kept = True
        except Exception:
            token_kept = False
        return {
            "platforms": list(PLATFORMS),
            "paired": link is not None,
            "platform": link.platform if link else None,
            "chat_name": link.chat_name if link else None,
            "paired_at": link.paired_at if link else None,
            "pairing": None if pairing is None else {"platform": pairing.platform, "expires_at": pairing.expires_at,
                                                     "tries_left": pairing.tries_left},
            "token_kept": token_kept,
            "token_name": TOKEN_NAME,
        }

    # ── the robot's list ─────────────────────────────────────────────────────

    def keep_allow_list(self, adapter: Adapter) -> bool:
        """The robot takes messages from the paired id only, or from nobody while unpaired. True when its
        list was already so; False when it had to be put back, or could not be."""
        link = self.link()
        wanted = frozenset({link.user_id}) if link is not None and link.platform == adapter.platform else frozenset()
        try:
            if frozenset(adapter.allowed()) == wanted:
                return True
            adapter.allow_only(wanted)
            if frozenset(adapter.allowed()) != wanted:
                self._problem("set the robot's list", PhoneRefused("the list was not taken"))
        except Exception as error:
            self._problem("set the robot's list", error)
        return False

    def _list_holds(self, adapter: Adapter) -> bool:
        try:
            link = self.link()
            return link is not None and frozenset(adapter.allowed()) == frozenset({link.user_id})
        except Exception:
            return False

    # ── sending ──────────────────────────────────────────────────────────────

    def message_for(self, request: Request, *, hold: bool = False) -> Message:
        """What the phone is sent for one card: its words checked and cut, and its buttons."""
        lines = [f"Approval asked by {_plain(request.agent)[:64]}", request.summary]
        detail = request.detail
        for label, key in (("To", "to"), ("Subject", "subject")):
            value = str(detail.get(key) or "").strip()
            if value:
                lines.append(f"{label}: {value}")
        body = str(detail.get("body") or "").strip() or str(detail.get("command") or "").strip()
        if body:
            lines.append(body)
        words, whole = self._checked("\n".join(lines))
        answerable = request.kind in ANSWERABLE and not hold
        notes = [] if whole else [SEE_IN_APP]
        if not answerable:
            notes.append(ON_THE_COMPUTER)
        words, cut = _cut(words, MESSAGE_MOST - sum(len(note) + 1 for note in notes) - (len(SEE_IN_APP) + 1))
        if cut and SEE_IN_APP not in notes:
            notes.insert(0, SEE_IN_APP)
        text = "\n".join([words, *notes])
        if not answerable:
            return Message(text, ())
        nonce = secrets.token_urlsafe(12)
        choices = "ad" if whole and not cut else "d"
        return Message(text, tuple(Button(_CHOICES[one][1], f"joy1:{request.id}:{nonce}:{one}") for one in choices))

    def _checked(self, text: str) -> tuple[str, bool]:
        """The words with secrets hidden and every line the key check finds held back. (words, whole):
        whole is False when anything was held back or nothing could be checked."""
        try:
            hidden = self._redact(_plain(text))
            if not isinstance(hidden, str):
                raise TypeError("the redaction gave no text")
            found = secretscan.check_text("card", hidden, self._vault_match)
        except Exception:
            return NOT_CHECKED, False
        lines = hidden.split("\n")
        flagged = {finding.line for finding in found}
        if 0 in flagged or any(line < 1 or line > len(lines) for line in flagged):
            return NOT_CHECKED, False
        kept = [HELD_LINE if number in flagged else line for number, line in enumerate(lines, start=1)]
        return "\n".join(kept), not flagged

    def send_new(self, adapter: Adapter, *, today_from: str | None = None) -> int:
        """Send each card that waits and has not been sent, and, given `today_from` (the Owner's local midnight,
        UTC), each new line of Needs you. Only to the paired chat, only cards asked after pairing and in the
        last `ANSWER_S`. How many messages went."""
        link = self.link()
        if link is None or link.platform != adapter.platform:
            return 0
        self.keep_allow_list(adapter)
        if not self._list_holds(adapter):
            return 0  # a robot that takes messages from others is not told anything
        now = self._now()
        self._forget_old(now)
        books = Books(self._store, now=self._now)
        holds = books.holds()
        sent_already = {row[0] for row in self._store.read("SELECT item FROM phone_sent")}
        count = 0
        for request in books.requests(waiting=True, limit=_MOST_WAITING):
            item = f"request:{request.id}"
            if item in sent_already or request.asked_at < link.paired_at or _seconds(request.asked_at, now) > ANSWER_S:
                continue
            message = self.message_for(request, hold=request.id in holds)
            count += self._send(adapter, link, item, message, request)
        if today_from is not None:
            for line_item, line in self._needs_you(today_from):
                if line_item not in sent_already:
                    words, _whole = self._checked("Needs you: " + line)
                    count += self._send(adapter, link, line_item, Message(_cut(words, MESSAGE_MOST)[0], ()), None)
        return count

    def _needs_you(self, today_from: str) -> Iterable[tuple[str, str]]:
        try:
            view = Inbox(self._store, now=self._now).look(today_from=today_from)
        except Exception as error:
            self._problem("read Needs you", error)
            return []
        return [(item.id, item.line) for item in getattr(view, NEEDS_YOU).items if item.kind != "request"]

    def _send(self, adapter: Adapter, link: Link, item: str, message: Message, request: Request | None) -> int:
        try:
            message_id = adapter.send(link.chat_id, message.text, message.buttons)
        except Exception as error:
            self._problem("send to the phone", error)
            return 0
        if not isinstance(message_id, str) or not message_id:
            return 0
        nonce = message.buttons[0].data.split(":")[2] if message.buttons else ""
        choices = "".join(button.data[-1] for button in message.buttons)
        values = (item, request.id if request else None, link.chat_id, message_id, nonce, choices,
                  _digest(request) if request else "", self._now())
        self._store.write(lambda db: db.execute(
            "INSERT OR REPLACE INTO phone_sent (item, request_id, chat_id, message_id, nonce, choices, words, sent_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", values))
        return 1

    def _forget_old(self, now: str) -> None:
        before = _plus(now, -(ANSWER_S + _KEPT_S))
        self._store.write(lambda db: db.execute("DELETE FROM phone_sent WHERE sent_at < ?", (before,)))

    # ── what comes back ──────────────────────────────────────────────────────

    def take(self, adapter: Adapter, incoming: Incoming) -> Taken:
        """One update from the messaging app. Never raises for what came from outside."""
        try:
            return self._take(adapter, incoming)
        except Exception as error:
            self._problem("take an answer from the phone", error)
            return Taken("refused", "failed")

    def _take(self, adapter: Adapter, incoming: Incoming) -> Taken:
        if not isinstance(incoming, Incoming):
            return Taken("refused", "unreadable")
        user, chat = _an_id(incoming.user_id), _an_id(incoming.chat_id)
        if user is None or chat is None or incoming.platform != adapter.platform:
            return Taken("refused", "unreadable")
        if incoming.edited or incoming.forwarded or incoming.chat_type != "private":
            return Taken("refused", "not a private message as sent")
        link = self.link()
        if link is None:
            return self._code(adapter, incoming, user, chat)
        if link.platform != incoming.platform or link.user_id != user or link.chat_id != chat:
            return Taken("refused", "not the paired person")
        if not self.keep_allow_list(adapter):
            self._reply(adapter, link, "Joyfillia found the robot's list of who may write changed and set it back. "
                                       "Answer this one in the app.")
            return Taken("refused", "the robot's list was changed")
        if not incoming.data:
            return Taken("ignored", "typed words are not an answer")
        return self._answer(adapter, link, incoming)

    def _code(self, adapter: Adapter, incoming: Incoming, user: str, chat: str) -> Taken:
        if incoming.data:
            return Taken("refused", "no phone is paired")
        text = incoming.text.strip() if isinstance(incoming.text, str) else ""
        if not _CODE.fullmatch(text):
            return Taken("ignored", "not a code")
        rows = self._store.read("SELECT platform, salt, digest, made_at FROM phone_code")
        if not rows:
            return Taken("refused", "no code")
        platform, salt, digest, made_at = rows[0]
        # The tries are counted and checked in the same write as the comparison's outcome, below.
        if platform != incoming.platform or not 0 <= _seconds(made_at, self._now()) <= CODE_S:
            return Taken("refused", "no code")
        if not hmac.compare_digest(_code_digest(salt, text), digest):
            spent = self._store.write(lambda db: db.execute(
                "UPDATE phone_code SET tries = tries + 1 WHERE digest = ? AND tries < ?", (digest, CODE_TRIES)).rowcount)
            if spent:
                self._reply_to(adapter, chat, "That code is not right.")
            return Taken("wrong_code")
        name = _plain(incoming.chat_name).strip()[:64]
        now = self._now()

        def work(db) -> bool:
            if not db.execute("DELETE FROM phone_code WHERE digest = ? AND tries < ?", (digest, CODE_TRIES)).rowcount:
                return False
            db.execute("DELETE FROM phone_link")
            db.execute("INSERT INTO phone_link (only, platform, user_id, chat_id, chat_name, paired_at)"
                       " VALUES (1, ?, ?, ?, ?, ?)", (incoming.platform, user, chat, name, now))
            return True

        if not self._store.write(work):
            return Taken("refused", "no code")
        self.keep_allow_list(adapter)
        self._reply_to(adapter, chat, "Paired with Joyfillia. Approvals and what needs you come here.")
        return Taken("paired")

    def _answer(self, adapter: Adapter, link: Link, incoming: Incoming) -> Taken:
        data = incoming.data if isinstance(incoming.data, str) else ""
        found = _DATA.fullmatch(data)
        if found is None:
            return Taken("refused", "not a button of Joyfillia's")
        request_id, nonce, one = int(found.group(1)), found.group(2), found.group(3)
        rows = self._store.read(
            "SELECT chat_id, message_id, nonce, choices, words, sent_at FROM phone_sent WHERE item = ?",
            (f"request:{request_id}",))
        if not rows:
            return Taken("refused", "no such card sent")
        chat_id, message_id, kept_nonce, choices, words, sent_at = rows[0]
        if chat_id != link.chat_id or message_id != incoming.message_id or not kept_nonce \
                or not hmac.compare_digest(kept_nonce, nonce) or one not in choices:
            return Taken("refused", "not that card's button")
        if not 0 <= _seconds(sent_at, self._now()) <= ANSWER_S:  # a clock set back is not understood either
            self._reply(adapter, link, "That answer came after 10 minutes, so it was not taken. The card is still "
                                       "waiting in the app.")
            return Taken("refused", "too late")
        books = Books(self._store, now=self._now)
        request = next((one for one in books.requests(waiting=True, limit=_MOST_WAITING) if one.id == request_id), None)
        if request is None:
            self._reply(adapter, link, "That card was already answered, or is no longer waiting.")
            return Taken("refused", "not waiting")
        if request.kind not in ANSWERABLE or request.id in books.holds() or _digest(request) != words:
            self._reply(adapter, link, ON_THE_COMPUTER + " " + SEE_IN_APP)
            return Taken("refused", "not answerable from the phone")
        # Taken once: the one write that marks it answered is what refuses a replay, two presses at once included.
        taken = self._store.write(lambda db: db.execute(
            "UPDATE phone_sent SET answered_at = ? WHERE item = ? AND answered_at IS NULL",
            (self._now(), f"request:{request_id}")).rowcount)
        if not taken:
            return Taken("refused", "already answered from the phone")
        choice, label = _CHOICES[one]
        handed = False
        if self._respond is not None:
            try:
                handed = self._respond(request, choice) is True
            except Exception as error:
                self._problem("hand an answer from the phone on", error)
        if not handed:
            self._reply(adapter, link, "Joyfillia could not hand that answer on. Answer it in the app.")
            return Taken("refused", "not handed on")
        self._reply(adapter, link, "Approved." if label == APPROVE else "Declined.")
        return Taken("approved" if label == APPROVE else "declined")

    # ── replies and the record ───────────────────────────────────────────────

    def _reply(self, adapter: Adapter, link: Link, text: str) -> None:
        self._reply_to(adapter, link.chat_id, text)

    def _reply_to(self, adapter: Adapter, chat_id: str, text: str) -> None:
        try:
            adapter.send(chat_id, text, ())
        except Exception as error:
            self._problem("reply on the phone", error)

    def _problem(self, operation: str, error: BaseException) -> None:
        """Only the kind of error is kept (`note_problem`): an adapter's message can hold its token."""
        note_problem(self._store.folder, agent=_PROBLEMS_AGENT, operation=operation, error=error)


def _plus(stamp: str, seconds: int) -> str:
    return (_at(stamp) + timedelta(seconds=seconds)).strftime(_TIME)


def _cut(text: str, most: int) -> tuple[str, bool]:
    most = max(most, 1)
    return (text, False) if len(text) <= most else (text[: most - 1] + "…", True)


def token(store: BrainStore) -> str:
    """The robot's token, from the Vault by name. Refused in words that hold nothing of it."""
    # The refusal is raised outside the handler, so no error it came from (which may quote the token) rides
    # along as its context.
    refusal = None
    try:
        return Vault(store).for_secret_source(TOKEN_NAME)
    except LookupError:
        refusal = f"Add the robot's token to the Vault as “{TOKEN_NAME}”."
    except Exception:
        refusal = "The robot's token could not be read from the Vault."
    raise PhoneRefused(refusal)


def connect(store: BrainStore, make_adapter: Callable[[str], Adapter]) -> Adapter:
    """The adapter, made with the token read from the Vault. The token goes to `make_adapter` and nowhere else."""
    secret = token(store)
    try:
        return make_adapter(secret)
    except Exception:
        pass
    raise PhoneRefused("The messaging app's robot could not be started with that token.")


__all__ = [
    "ANSWERABLE", "ANSWER_S", "CODE_S", "CODE_TRIES", "MESSAGE_MOST", "PLATFORMS", "TOKEN_NAME",
    "Adapter", "Button", "Incoming", "Link", "Message", "Pairing", "Phone", "PhoneRefused", "Respond", "Taken",
    "connect", "token",
]
