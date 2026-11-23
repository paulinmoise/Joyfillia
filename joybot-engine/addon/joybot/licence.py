"""Free's limits: the one place that says whether there may be one more Workspace, Session, worker or Agent.

The numbers are those of docs/product/free-and-pro.md and nowhere else; a test reads that table. Held on
the computer, and not defended against a person who changes the app (stage 7 design, choice 5): this is a
fair line for people who play fair, not a lock.

What this file does not do: show anything (the plugin's `licence/` does), or count what the add-on cannot
see (Sessions and a team's workers are counted by the screen that starts them and handed in). When Pro has
ended nothing is taken away: only one more than the limit is refused, so what exists keeps working.

**What a Pro token means (phase 3c, brief 097).** This computer has Pro exactly when the store keeps a Pro
token (`TOKEN_KEY`) that `signing.py` passes with the Pro key, and whose body this module reads in full and
finds for this computer's id (`online.computer_id`). Nothing else makes Pro: not a setting, not an answer of
the service that is not signed. The body is exactly `computer_id`, `plan` (`monthly`, `yearly`,
`lifetime`), `pro_until`, `renew_after`, `code_ref`, `issued_at` (the contract, "Signed answers"); a body
with anything more, less or of another type is not Pro. The token's end date is 30 days after it was
signed, so Pro holds 30 days without a connection, for the lifetime price too until the Owner decides
(Needs the Owner 11). It is renewed once `renew_after` (7 days) has passed; a token that ended without a
connection is kept, so Pro comes back by itself at the next renewal, with nothing lost meanwhile.

- Reading (`is_pro`, `pro_state`) uses `signing.verify` and the same computer check `accept` makes, and
  at most once an hour asks `signing.commit` to remember the time on the token that passed: so a clock
  held back more than a day (`signing.CLOCK_SLACK`) is not Pro, by `signing.py`'s one clock rule. Activation and renewal use `signing.check(..., accept=)`, and `accept` saves the token before
  `check` remembers its serial: a renewed token that could not be saved is refused, nothing is
  remembered, and the old token keeps working (`signing.py`'s note on a renewed token lost).
- When the service answers a renewal with "not Pro any more" and one of the contract's reasons (moved,
  removed, replaced, refunded, ended), the reason is kept (`LOST_KEY`) and the computer reads why
  (`LOST_SOON`, then `LOST`). That answer is not signed, so it ends nothing early: the token holds to its
  own end date (send-back 1, review 105). Only the token's end, or a newer signed token, changes Pro. Any other answer takes nothing away. The service's own
  words never reach a screen: every sentence is this module's or `online.py`'s.
- A failed renewal is tried again after an hour (`RETRY_AFTER`), so a screen asking often never makes
  the add-on call the service often.

**For the phases that follow (9, Your account):** `Licence(books).pro_state()` is what a screen shows (Pro
or not, the plan, until when, the sentence why not); `activate(code=None, *, account_token=None, move=False)`
takes a code or, once signed in, the account's token; `remove(computer_id=None, *, account_token=None)`
removes this computer with its own token, or any computer of the account with the account's token.
Network calls are made only by `online.py`; signatures are checked only by `signing.py`.

Stated plainly (design, the Pro threat row): a person who changes the app's code can skip any check on
their own computer. That is accepted; nothing more is spent on it.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import online, signing

PRO_KEY = "licence.pro"
"""Phase 3a's setting for Pro. Since 3c it means nothing: only a signed Pro token makes Pro."""
TOKEN_KEY = "licence.pro_token"
"""The Pro token as the service signed it: the one thing that makes this computer Pro."""
LOST_KEY = "licence.pro_lost"
"""Why the service ended Pro on this computer, one of `LOST`'s reasons, until Pro comes back."""
TRIED_KEY = "licence.renew_tried_at"
"""When a renewal last failed, so it is not tried again within `RETRY_AFTER`."""
RETRY_AFTER = timedelta(hours=1)
NOTED_KEY = "licence.time_noted_at"
"""When reading Pro last asked `signing.py` to remember the time, so it asks at most once in `NOTE_EVERY`."""
NOTE_EVERY = timedelta(hours=1)

WORKSPACES, SESSIONS, WORKERS, AGENTS = "workspaces", "sessions", "workers", "agents"
KINDS = (WORKSPACES, SESSIONS, WORKERS, AGENTS)

MOST_COUNT = 100_000
"""The largest count a screen may hand in; anything above is a mistake, not a number of Sessions."""


@dataclass(frozen=True)
class Limits:
    """How many of each there may be. None is no limit."""

    workspaces: int | None
    sessions: int | None
    """Open Sessions in one Workspace. Closed ones, kept to read, are not counted."""
    workers: int | None
    """Workers in one team: a Boss with this many."""
    agents: int | None
    """JoyBot Agents, the Chief of Staff included."""


FREE = Limits(workspaces=3, sessions=5, workers=3, agents=4)
PRO = Limits(workspaces=None, sessions=None, workers=None, agents=100)

_SENTENCES = {
    (WORKSPACES, "free"): "On Free, you can have 3 Workspaces. Get Pro for more.",
    (SESSIONS, "free"): "On Free, a Workspace has 5 open Sessions. Close one, or get Pro.",
    (WORKERS, "free"): "On Free, a team is a Boss with 3 workers. Start fewer, or get Pro.",
    (AGENTS, "free"): "On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.",
    (AGENTS, "pro"): "Pro has up to 100 Agents.",
}
"""What a person reads when the answer is no, by what was asked and who is asking. Written out, not built
from the numbers, so each is read and corrected as a sentence; a test holds them to `FREE` and `PRO`."""


_TITLES = {
    (WORKSPACES, "free"): "You've reached Free's limit of 3 Workspaces",
    (SESSIONS, "free"): "You've reached Free's limit of 5 open Sessions in a Workspace",
    (WORKERS, "free"): "You've reached Free's limit of a Boss with 3 workers",
    (AGENTS, "free"): "You've reached Free's limit of 4 Agents",
    (AGENTS, "pro"): "You've reached Pro's limit of 100 Agents",
}
"""Get Pro's title when it opens because a limit was met, by the same keys as `_SENTENCES`."""


def title_for(sentence: object) -> str | None:
    """Get Pro's title for one of this module's sentences of a limit met; None for anything else (the
    dialog then says only "Joyfillia Pro")."""
    found = next((key for key, said in _SENTENCES.items() if said == sentence), None)
    return _TITLES[found] if found else None


@dataclass(frozen=True)
class Answer:
    may: bool
    used: int | None
    """How many there are now (for a team, how many workers are asked for). None: not asked about."""
    limit: int | None
    sentence: str | None
    """Why not, in words for the screen; None when it may."""


PLANS = ("monthly", "yearly", "lifetime")
_BODY = frozenset({"computer_id", "plan", "pro_until", "renew_after", "code_ref", "issued_at"})
_CODE = re.compile(r"JF(?:-[A-Z2-7]{4}){4}")
_CODE_REF = re.compile(r"[A-Za-z0-9_-]{1,64}")
_NAME = re.compile(r"[A-Za-z0-9_. -]{1,40}")

NOT_A_CODE = "That is not a Pro code. A Pro code looks like JF-ABCD-EFGH-2345-6789."
NOT_THIS_COMPUTER = "This computer's Pro token was made for another computer, so this computer is on Free."
NOT_READABLE = "This computer's Pro token says something Joyfillia cannot read, so this computer is on Free."
OFFLINE_TOO_LONG = ("This computer has not reached Joyfillia's online service for 30 days, so it is on Free until"
                    " it connects again. Nothing you made is locked or deleted.")
NOT_KEPT = "Joyfillia could not keep the Pro token on this computer, so nothing changed. Try again."
NO_PRO_HERE = "This computer has no Pro to remove."
LOST = {
    "moved": "Pro was moved to another computer, so this computer is on Free. Nothing you made is locked or deleted.",
    "removed": "This computer was removed from Pro, so it is on Free. Nothing you made is locked or deleted.",
    "replaced": ("The Pro code was replaced by a new one, sent to the buyer, so this computer is on Free. Enter the"
                 " new code to have Pro again."),
    "refunded": "This Pro was refunded, so this computer is on Free. Nothing you made is locked or deleted.",
    "ended": "This Pro has ended, so this computer is on Free. Nothing you made is locked or deleted.",
}
"""Why the computer that lost Pro is on Free, by the contract's reasons for "not Pro any more"."""
LOST_SOON = {
    "moved": "Pro is now on another computer.",
    "removed": "Pro was taken off this computer.",
    "replaced": "The Pro code was replaced with a new one, sent to the buyer.",
    "refunded": "The payment for this Pro was refunded.",
    "ended": "What was paid for this Pro has run out.",
}
"""The same, while the token still holds: the service's answer is not signed, so it ends nothing before
the token's own end (send-back 1 of brief 097). `_soon` adds until when."""

_PRO_LOCK = threading.Lock()
"""Held through every activation, renewal and removal, so two at once never save one token over another."""


@dataclass(frozen=True)
class Pro:
    """What this computer's Pro token says."""

    active: bool
    plan: str | None = None
    until: int | None = None
    """The end of what was paid, in seconds; None for the lifetime price or when not Pro."""
    renew_after: int | None = None
    offline_until: int | None = None
    """When the token ends, in seconds: how long Pro holds without a connection."""
    sentence: str | None = None
    """Why this computer is not Pro, when there is something to explain; None otherwise."""
    kept: bool = False
    """Whether a token is kept (it may have ended without a connection, and comes back at renewal)."""


class Licence:
    """Free or Pro, read from the Pro token in the store, and what each allows. `home`, `now` and
    `client` are for tests: the data folder whose `.env` is read, the clock, and the one client."""

    def __init__(self, books: object, *, home: Path | None = None, now: Callable[[], datetime] | None = None,
                 client: object | None = None) -> None:
        self._books = books
        self._setting: Callable[[str], str | None] = books.setting  # type: ignore[attr-defined]
        self._home = home
        self._now = now or (lambda: datetime.now(UTC))
        self._client = client
        self._read: Pro | None = None

    def is_pro(self) -> bool:
        return self.pro().active

    # ── what the token means ─────────────────────────────────────────────────

    def pro(self) -> Pro:
        """This computer's Pro, read once for this `Licence` (one per request). Writes nothing."""
        if self._read is None:
            self._read = self._read_pro()
        return self._read

    def _read_pro(self) -> Pro:
        token, lost = self._setting(TOKEN_KEY), self._setting(LOST_KEY)
        lost = lost if lost in LOST else None
        if not token:
            return Pro(active=False, sentence=LOST[lost] if lost else None)
        try:
            found = signing.verify(self._store(), signing.PRO, token, home=self._home, now=self._now)
        except signing.Refused as refused:
            ended = LOST[lost] if lost else OFFLINE_TOO_LONG
            return Pro(active=False, sentence=ended if refused.reason == "ended" else str(refused), kept=True)
        except Exception:  # anything unforeseen while checking: not trusted
            return Pro(active=False, sentence=NOT_READABLE, kept=True)
        body = _body(found)
        if body is None:
            return Pro(active=False, sentence=NOT_READABLE, kept=True)
        if body["computer_id"] != self._computer_id():
            return Pro(active=False, sentence=NOT_THIS_COMPUTER, kept=True)
        self._note_time(found)
        return Pro(active=True, plan=body["plan"], until=body["pro_until"], renew_after=body["renew_after"],
                   offline_until=int(found.ends.timestamp()), sentence=_soon(lost, found.ends) if lost else None,
                   kept=True)

    def _note_time(self, found: signing.Signed) -> None:
        """Asks `signing.py` to remember now as a time this computer has seen (its `commit`, on the token that
        just passed every check, ours included), at most once in `NOTE_EVERY`. Its clock rule then refuses a
        clock set back more than a day before it: one rule, in `signing.py`. A time remembered is always before
        the token's end, so a clock once set ahead and put right refuses for at most the token's life."""
        now = self._now()
        try:
            noted = datetime.fromisoformat(self._setting(NOTED_KEY) or "")
            if timedelta(0) <= now - noted < NOTE_EVERY:
                return
        except (TypeError, ValueError):
            pass
        try:
            signing.commit(self._store(), found, now=lambda: now)
            self._store().write(lambda db: _set(db, NOTED_KEY, now.astimezone(UTC).isoformat()))
        except Exception:
            pass  # not remembered this time; the next read asks again

    def pro_state(self) -> dict:
        """What a screen shows about Pro. Never the token, the computer's id or the code."""
        pro = self.pro()
        return {"pro": pro.active, "plan": pro.plan, "until": pro.until, "offline_until": pro.offline_until,
                "sentence": pro.sentence}

    # ── getting it, keeping it, giving it up ─────────────────────────────────

    def activate(self, code: object = None, *, account_token: str | None = None, move: bool = False) -> dict:
        """Pro for this computer, from a Pro code (or, once signed in, the account's token). `move` asks to
        move Pro here from the computer seen least lately, when it is on two already. Answers
        `{"ok": True, "pro": pro_state}` or `{"ok": False, "code", "sentence"}` with the contract's extras
        for the screen (`computers`, for two computers). Never raises for something the service or the
        token did; nothing is kept unless the token passed every check."""
        if account_token is None:
            code = code.strip().upper() if isinstance(code, str) else None
            if code is None or not _CODE.fullmatch(code):
                return _no("not_a_code", NOT_A_CODE)
        else:
            code = None
        if not isinstance(move, bool):
            return _no("not_a_code", NOT_A_CODE)
        with _PRO_LOCK:
            try:
                answer = self._online().pro_activate(self._computer_id(), _computer_name(), token=account_token,
                                                     code=code, move=move or None)
            except online.Problem as problem:
                return _refused(problem)
            refusal = self._take(answer.get("pro_token") if isinstance(answer, dict) else None)
            if refusal is not None:
                return refusal
        self._read = None
        return {"ok": True, "pro": self.pro_state()}

    def renew(self, *, force: bool = False) -> dict:
        """Renews this computer's Pro token once `renew_after` has passed, or when it ended without a
        connection. Asks the service at most once an hour after a failure, unless `force`. Answers
        `pro_state`. A service that does not answer takes nothing away: the token holds until its end."""
        with _PRO_LOCK:
            self._read = None
            token = self._setting(TOKEN_KEY)
            if token and self._due(force):
                self._renew(token)
            self._read = None
        return self.pro_state()

    def _due(self, force: bool) -> bool:
        pro, now = self.pro(), self._now()
        if pro.active and pro.renew_after is not None and now.timestamp() < pro.renew_after:
            return False
        if force:
            return True
        tried = self._setting(TRIED_KEY)
        try:
            return tried is None or now - datetime.fromisoformat(tried) >= RETRY_AFTER or now < datetime.fromisoformat(tried)
        except (TypeError, ValueError):
            return True

    def _renew(self, token: str) -> None:
        try:
            answer = self._online().pro_renew(token, self._computer_id())
        except online.Problem:
            self._tried()
            return
        if not isinstance(answer, dict):
            self._tried()
            return
        if answer.get("pro") is True:
            if self._take(answer.get("pro_token")) is not None:
                self._tried()
            return
        reason = answer.get("reason")
        if answer.get("pro") is False and isinstance(reason, str) and reason in LOST:
            # Not signed, so it ends nothing early: the reason is kept, the token holds to its own end.
            self._store().write(lambda db: _set(db, LOST_KEY, reason))
            return
        self._tried()  # an answer that is not the contract's takes nothing away

    def remove(self, computer_id: str | None = None, *, account_token: str | None = None) -> dict:
        """Takes Pro off a computer: this one by default, with its own token; another of the account's
        with the account's token (phase 9). Answers `{"ok": True, "pro": pro_state}` or a refusal."""
        with _PRO_LOCK:
            mine = self._computer_id()
            target = mine if computer_id is None else computer_id
            token = self._setting(TOKEN_KEY)
            if account_token is None and not token:
                return _no("not_pro", NO_PRO_HERE)
            try:
                self._online().pro_release(target, token=account_token, pro_token=None if account_token else token)
            except online.Problem as problem:
                return _refused(problem)
            if target == mine:
                self._store().write(lambda db: _end_pro(db, None))
            self._read = None
        return {"ok": True, "pro": self.pro_state()}

    def _take(self, token: object) -> dict | None:
        """Checks a token the service just signed for this computer and keeps it: saved inside `accept`,
        before `check` remembers its serial. None when kept, else the refusal for the screen."""
        if not isinstance(token, str):
            return _no("unreadable", online.UNREADABLE)
        mine, before = self._computer_id(), self._setting(TOKEN_KEY)
        why = {"accept": NOT_THIS_COMPUTER, "saved": False}

        def accept(found: signing.Signed) -> bool:
            body = _body(found)
            if body is None:
                why["accept"] = NOT_READABLE
                return False
            if body["computer_id"] != mine:
                return False
            why["accept"] = NOT_KEPT  # from here on, only the save can fail
            self._store().write(lambda db: _keep_token(db, token))
            why["saved"] = True
            return True

        try:
            signing.check(self._store(), signing.PRO, token, home=self._home, now=self._now, accept=accept)
        except Exception as refused:  # any exception from check means "not trusted"
            if why["saved"]:  # kept, then refused while remembering: the old token goes back
                self._store().write(lambda db: _set(db, TOKEN_KEY, before))
            if isinstance(refused, signing.Refused) and refused.reason != "accept":
                return _no("refused", str(refused))
            return _no("refused", why["accept"] if isinstance(refused, signing.Refused) else NOT_KEPT)
        return None

    def _tried(self) -> None:
        try:
            self._store().write(lambda db: _set(db, TRIED_KEY, self._now().astimezone(UTC).isoformat()))
        except Exception:
            pass  # a note for pacing only

    # ── helpers ──────────────────────────────────────────────────────────────

    def _store(self):
        return self._books.store  # type: ignore[attr-defined]

    def _computer_id(self) -> str:
        return online.computer_id(self._store())

    def _online(self):
        return self._client if self._client is not None else online.Client(home=self._home)

    def limits(self) -> Limits:
        return PRO if self.is_pro() else FREE

    def may(self, kind: str, used: int, *, adding: int = 1) -> Answer:
        """Whether `adding` more may be made when `used` exist. Over the limit already (Pro ended) is a
        no for more, never a reason to take anything away."""
        if kind not in KINDS:
            raise ValueError(f"There is no limit on {kind!r}.")
        if not _is_count(used) or not _is_count(adding) or adding < 1:
            raise ValueError("A count is a whole number, and at least one is asked for.")
        pro = self.is_pro()
        limit = getattr(PRO if pro else FREE, kind)
        if limit is None or used + adding <= limit:
            return Answer(may=True, used=used, limit=limit, sentence=None)
        return Answer(may=False, used=used, limit=limit, sentence=_SENTENCES[(kind, "pro" if pro else "free")])

    def report(
        self, *, workspaces: int, agents: int, open_sessions: int | None = None, workers: int | None = None
    ) -> dict:
        """What the screens read: every limit with its count and its answer. Workspaces and Agents are counted
        here; the open Sessions of a Workspace and the workers a team is about to start are handed in by the
        screen that knows them. What was not asked about has no count and no "no"."""
        answers = {
            WORKSPACES: self.may(WORKSPACES, workspaces),
            AGENTS: self.may(AGENTS, agents),
            SESSIONS: self._not_asked(SESSIONS) if open_sessions is None else self.may(SESSIONS, open_sessions),
            # What is counted is the workers asked for: a team of them may start, or it may not.
            WORKERS: self._not_asked(WORKERS) if workers is None else replace(self.may(WORKERS, 0, adding=workers), used=workers),
        }
        return {"pro": self.is_pro(), **{kind: asdict(answer) for kind, answer in answers.items()}}

    def _not_asked(self, kind: str) -> Answer:
        return Answer(may=True, used=None, limit=getattr(self.limits(), kind), sentence=None)  # type: ignore[arg-type]


def _is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MOST_COUNT


# ── Pro, below the class ─────────────────────────────────────────────────────


def _body(found: signing.Signed) -> dict | None:
    """The Pro token's body when it is exactly the contract's, else None: what cannot be fully read is
    not Pro."""
    body = found.body
    if set(body) != _BODY:
        return None
    whole = (lambda value: type(value) is int and value >= 0)
    if not (isinstance(body["computer_id"], str) and body["plan"] in PLANS and whole(body["issued_at"])
            and whole(body["renew_after"]) and (body["pro_until"] is None or whole(body["pro_until"]))
            and isinstance(body["code_ref"], str) and _CODE_REF.fullmatch(body["code_ref"])):
        return None
    return body


def _computer_name() -> str:
    """The name this computer gives the service, for the list of computers with Pro: its own name when it
    is plain (40 letters, digits and `-_. ` at most), else "A computer". Nothing more about it is sent."""
    import platform

    name = platform.node().strip()
    return name if _NAME.fullmatch(name) else "A computer"


def _set(db, key: str, value: str | None) -> None:
    if value is None:
        db.execute("DELETE FROM settings WHERE key = ?", (key,))
    else:
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                   (key, value))


def _keep_token(db, token: str) -> None:
    _set(db, TOKEN_KEY, token)
    _set(db, LOST_KEY, None)
    _set(db, TRIED_KEY, None)


def _end_pro(db, reason: str | None) -> None:
    _set(db, TOKEN_KEY, None)
    _set(db, LOST_KEY, reason)
    _set(db, TRIED_KEY, None)


def _soon(reason: str, ends: datetime) -> str:
    day = ends.astimezone(UTC)
    return (f"{LOST_SOON[reason]} This computer keeps Pro until {day.day} {day:%B %Y}, then it is on Free."
            " Nothing you made is locked or deleted.")


def _no(code: str, sentence: str) -> dict:
    return {"ok": False, "code": code, "sentence": sentence}


def _refused(problem: online.Problem) -> dict:
    """A call `online.py` refused, in the add-on's own words, with the contract's extras for the screen."""
    answer = _no(problem.code, str(problem))
    if problem.code == "two_computers" and isinstance(problem.extra.get("computers"), list):
        answer["computers"] = problem.extra["computers"]
    if problem.code == "move_too_soon" and type(problem.extra.get("next_move_at")) is int:
        day = datetime.fromtimestamp(problem.extra["next_move_at"], UTC)
        answer["sentence"] = f"Pro was moved less than 7 days ago, so it can move again on {day.day} {day:%B %Y}."
    return answer
