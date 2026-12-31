"""The books: what each model call cost, what Agents asked to send outside, and JoyBot's settings.

They live in the store all Agents share, so the app can add up a day and list what waits
across every Agent. Every Agent's copy of the add-on writes here.
"""

from __future__ import annotations

import contextvars
import json
import re
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .store import BrainStore, utc_now

SKILL_TOLD_KEY = "library_skill_changed:{workspace}:{skill}"  # the recorded hash the Owner was told about (`skill_use.py`)

# "unattended": asked from a schedule or another run nobody watches, so it was refused without asking.
# "in_task": asked from inside a Task of the task board, which never sends anything outside.
HOLD_KEY = "history_hold:"
"""Where the store keeps, by a request's own number, what Joyfillia put out of action in a folder's
hidden history for that card. A request with such a record is a hold: answered by the Owner on
Joyfillia's own list, never by the engine. The record outlives the answer, so it is always known."""
OUTCOMES = ("approved", "declined", "timed_out", "cancelled", "lost", "unattended", "in_task", "unasked", "approvals_off")
SPEND_KINDS = ("turn", "helper")
BILLING = ("priced", "on_plan", "unknown")

_TOKENS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
_REQUEST_COLUMNS = "id, call_id, agent, session_id, tool, kind, summary, detail, asked_at, outcome, decided_at"
_BAD_OUTCOME = (
    "A request ends approved, declined, timed out, cancelled, lost, unattended, refused inside a Task, unasked or "
    "refused with approvals off."
)


# ── a call on credits (stage 7, phase 12, brief 123) ─────────────────────────────
# The engine calls the model itself, to the credits provider's entry `online.py` writes, and prices the
# call from its token counts. The service answers each turn with a request id; the wrapper below reads it
# from the answer, asks the service what it charged for that id (`GET /v1/credits/charges`), and the call
# is booked at that charge, never at the engine's estimate. A charge not read yet leaves the call
# unpriced, never $0. Everything read from the network is checked in full before it is kept or used.

CREDIT_USD = 0.01
"""What one credit counts in the Budgets (design, choice 7)."""
CREDITS_CALL_KEY = "credits_call:"
"""Where the store keeps, by the engine's own id for a call on credits, the service's request id for it
and, once read, the credits charged: JSON `{"request_id", "at", "credits"}`."""
CREDITS_PRICES_KEY = "credits.prices"
"""Where the store keeps the credits per usual turn of each model on credits, as `online.py` last read them
(JSON `{model: credits}`): the estimate a call counts at until its charge is read (review 124)."""
REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")
"""A request id as the charges call takes it (the contract: `?request_id=` of this shape). Anything else
read from an answer is not kept."""
_REQUEST_ID_MAX = 64
_NOT_A_REQUEST_ID = ("stream-",)
"""The engine's own stand-in id for a streamed answer that named none: not the service's."""
_CALL_ID_MAX = 200
MOST_CREDITS = 1_000_000
"""A charge above this for one call ($10,000) cannot be read: it is not applied."""
SETTLE_AT_ONCE = 100
"""The most request ids asked at once: the contract's limit."""
_SETTLE_FOR = timedelta(days=1)
_KEEP_FOR = timedelta(days=2)


def readable_request_id(value: object) -> str | None:
    """`value` when it is a request id of the contract's shape; else None. The length is checked first."""
    if not isinstance(value, str) or len(value) > _REQUEST_ID_MAX or not REQUEST_ID.fullmatch(value):
        return None
    return None if value.startswith(_NOT_A_REQUEST_ID) else value


def _readable_charge(item: object) -> tuple[str, int] | None:
    """`(request_id, credits)` of one charge the service gave, when every part of it can be read."""
    if not isinstance(item, dict) or item.get("found") is not True:
        return None
    request_id, credits = readable_request_id(item.get("request_id")), item.get("credits")
    if request_id is None or type(credits) is not int or not 0 <= credits <= MOST_CREDITS:
        return None
    return request_id, credits


def _credits(value: object) -> int | None:
    """A whole number of credits within bounds, else None."""
    return value if type(value) is int and 0 <= value <= MOST_CREDITS else None


def _credits_record(raw: object) -> dict | None:
    try:
        found = json.loads(raw) if isinstance(raw, str) else None
    except ValueError:
        return None
    if (not isinstance(found, dict) or readable_request_id(found.get("request_id")) is None
            or not isinstance(found.get("at"), str)):
        return None
    for name in ("credits", "estimate"):
        if found.get(name) is not None and _credits(found.get(name)) is None:
            return None
    if not isinstance(found.get("repeated", False), bool):
        return None
    return found


def _stamp_minus(stamp: str, gap: timedelta) -> str:
    return (datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ") - gap).strftime("%Y-%m-%dT%H:%M:%SZ")


_SETTLING: list[threading.Thread] = []
_SETTLING_LOCK = threading.Lock()


def wait_for_settling(timeout: float = 30.0) -> None:
    """Wait for every read of charges started after a call to end. For tests."""
    with _SETTLING_LOCK:
        running = list(_SETTLING)
    for thread in running:
        thread.join(timeout)


def _settle_later(open_books, fetch, note) -> None:
    """Ask the service for the charges of every call not settled yet, on a thread of its own, so the turn
    is not held up by the service: until a charge comes, its call counts at its estimate."""

    def work() -> None:
        try:
            with open_books() as books:
                if books is None:
                    return
                asked = books.unsettled_credits()
                if asked:
                    books.settle_credits(fetch(books.store, asked))
        except Exception as error:
            if note is not None:
                note("read a call on credits", error)
        finally:
            with _SETTLING_LOCK:
                if threading.current_thread() in _SETTLING:
                    _SETTLING.remove(threading.current_thread())

    thread = threading.Thread(target=contextvars.copy_context().run, args=(work,), name="joyfillia-credits-charge",
                              daemon=True)
    with _SETTLING_LOCK:
        _SETTLING.append(thread)
    thread.start()


def refused_answer(sentence: str, model: object = "") -> object:
    """A model's answer in the chat-completions shape, carrying `sentence` for the Owner: what the wrapper
    gives back in place of a call it will not make. The engine skips a wrapper that raises before calling
    the model and makes the call anyway (`hermes_cli/middleware.py`), so a refusal is an answer, not an error."""
    from types import SimpleNamespace

    message = SimpleNamespace(role="assistant", content=sentence, tool_calls=None, refusal=None)
    return SimpleNamespace(id="joyfillia-refused", object="chat.completion", model=str(model or ""),
                           choices=[SimpleNamespace(index=0, message=message, finish_reason="stop")], usage=None)


def credits_middleware(open_books, note=None, *, is_credits=None, fetch=None, check=None, home=None):
    """The wrapper round the engine's call to a model (its `llm_execution` middleware).

    Before the call: `check(base_url, home, session_id)` (`online.check_model_call` by default) keeps the token's name
    out of this program's environment and says whether the call goes to an address the settings turned
    to carry the credits token; such a call is not made, and the Owner is given its sentence. A check that
    fails refuses too. Without `home` (tests), the settings are not read.

    After a call to the credits provider's address: it reads the request id from the answer, keeps it by
    the engine's id for the call with its estimate (the picker's credits per usual turn for the model),
    and asks the service for the charges on a thread of its own. A request id already kept is noted, and
    that call counts at its own estimate, never at the charge.

    `open_books()` gives the calling Agent's `Books` for one use (None when they will not open);
    `note(operation, error)` says what failed; `home()` is the calling Agent's folder. `is_credits` and
    `fetch(store, request_ids)` are `online.py`'s by default. The model is called at most once, and its
    answer, or its failure, goes back to the engine as it came: nothing here raises into the turn."""

    def credits_call(next_call=None, request=None, base_url: str = "", api_request_id: str = "", model: str = "",
                     session_id: str = "", **_context):
        sentence = _refusal(base_url, session_id)
        if sentence is not None:
            return refused_answer(sentence, model)
        response = next_call()
        try:
            _after_a_call(response, request, base_url, api_request_id)
        except Exception as error:
            if note is not None:
                note("read a call on credits", error)
        return response

    def _refusal(base_url, session_id) -> str | None:
        from . import online

        try:
            where = home() if home is not None else None
            return (check or online.check_model_call)(str(base_url or ""), where, str(session_id or ""))
        except Exception as error:
            if note is not None:
                note("check a model call", error)
            return online.CREDITS_UNCHECKED

    def _after_a_call(response, request, base_url, api_request_id) -> None:
        from . import online

        if not (is_credits or online.is_credits_address)(str(base_url or "")):
            return
        request_id = readable_request_id(getattr(response, "id", None))
        if request_id is None:
            raise LookupError("the answer of a call on credits has no request id that can be read")
        call_id = str(api_request_id or "")
        with open_books() as books:
            if books is None:
                return
            estimate = books.credits_usual_turn(request.get("model") if isinstance(request, dict) else None)
            if not books.note_credits_call(call_id=call_id, request_id=request_id, estimate=estimate):
                raise LookupError("a call on credits without an id of the engine's that can be kept")
            repeated = books.credits_call_repeated(call_id)
        if repeated and note is not None:
            note("a request id came back twice", LookupError("the request id of a call on credits was already kept"))
        _settle_later(open_books, fetch or online.fetch_credits_charges, note)

    return credits_call


@dataclass(frozen=True)
class Spent:
    company: float                      # dollars since `since`, priced calls only
    by_agent: dict[str, float]
    unpriced_calls: int                 # calls since `since` whose price is not known
    unpriced_models: tuple[str, ...]
    unpriced_by_agent: dict[str, int] = field(default_factory=dict)  # the same calls, by the Agent that made them
    on_plan_calls: int = 0              # calls since `since` made on a subscription plan: no amount, in no Budget
    on_plan_by_agent: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Request:
    id: int                             # the request's own number: a call id repeats across conversations
    call_id: str
    agent: str
    session_id: str
    tool: str
    kind: str                           # 'email' | 'message' | 'web' | 'tool'
    summary: str                        # one line: "Email to anna@example.com: Quote for 40 boxes"
    detail: dict                        # {'to', 'subject', 'body', 'command'}: what the Owner reads before answering
    asked_at: str
    outcome: str | None
    decided_at: str | None


# A request is a hold when the store keeps a hold record under its own number.
_NOT_A_HOLD = (
    f" AND CAST(id AS TEXT) NOT IN (SELECT substr(key, {len(HOLD_KEY) + 1}) FROM settings"
    f" WHERE key LIKE '{HOLD_KEY}%')"
)


def _checked_id(call_id: object) -> str:
    call_id = call_id.strip() if isinstance(call_id, str) else ""
    if not call_id:
        raise ValueError("It needs the id of the call it belongs to.")
    return call_id


def _count(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _request(row: tuple) -> Request:
    try:
        detail = json.loads(row[7])
    except ValueError:
        detail = {}
    return Request(
        id=row[0], call_id=row[1], agent=row[2], session_id=row[3], tool=row[4], kind=row[5], summary=row[6],
        detail=detail if isinstance(detail, dict) else {}, asked_at=row[8], outcome=row[9], decided_at=row[10],
    )


class Books:
    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now) -> None:
        self._store = store
        self._now = now

    @property
    def store(self) -> BrainStore:
        """The store these books are kept in, for the parts of the add-on that keep their own tables there."""
        return self._store

    # ── spending ─────────────────────────────────────────────────────────────

    def record_spend(
        self, *, call_id: str, agent: str, kind: str, model: str, provider: str,
        tokens: Mapping[str, int], cost_usd: float | None, billing: str | None = None, session_id: str = "",
        task: str = "", at: str | None = None,
    ) -> bool:
        """Count one model call. False when that call was already counted.

        `billing` says what kind of call it was: 'priced' (an amount is known), 'on_plan' (made on
        a subscription plan: it has no amount of its own) or 'unknown'. Left out, it follows the amount.
        `task` is the Task on the task board the call was made inside, when it was made inside one. `at` is when it
        was made, for a call written later than that (the guard keeps one while the store will not take it)."""
        call_id = _checked_id(call_id)
        if kind not in SPEND_KINDS:
            raise ValueError("A call is a turn's or a helper's.")
        if billing is None:
            billing = "unknown" if cost_usd is None else "priced"
        if billing not in BILLING:
            raise ValueError("A call is priced, on a plan, or of unknown price.")
        # Only a priced call carries an amount: "$0.00" for a plan call would read as "it was free".
        amount = float(cost_usd) if billing == "priced" and cost_usd is not None else None
        if billing == "priced" and amount is None:
            billing = "unknown"
        values = [
            call_id, agent, at or self._now(), kind, model or "", provider or "",
            *(_count(tokens.get(name)) for name in _TOKENS),
            amount, billing, session_id or "", task or "",
        ]

        def work(db) -> bool:
            # A call on credits whose charge was read already is booked at that charge (brief 123), in the
            # same step as the insert, so a charge read at the same moment is never lost.
            kept = db.execute("SELECT value FROM settings WHERE key = ?", (CREDITS_CALL_KEY + call_id,)).fetchone()
            record = _credits_record(kept[0]) if kept is not None else None
            if record is not None:
                if record.get("credits") is not None and not record.get("repeated"):
                    values[-4:-2] = [record["credits"] * CREDIT_USD, "priced"]
                elif values[-4] is None and record.get("estimate") is not None:
                    # Not read yet, or a repeated id: the engine's estimate when it has one, else the
                    # picker's credits per usual turn. Never $0 (review 124).
                    values[-4:-2] = [record["estimate"] * CREDIT_USD, "priced"]
            return db.execute(
                "INSERT OR IGNORE INTO spend (call_id, agent, at, kind, model, provider, input_tokens,"
                " output_tokens, cache_read_tokens, cache_write_tokens, cost_usd, billing, session_id, task)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                values,
            ).rowcount > 0

        return self._store.counted(work, tell_at_once=False)  # counted; the witness told at most each minute (review 194)

    def spent(self, *, since: str, sessions: Sequence[str] | None = None) -> Spent:
        """What was spent since `since` (UTC). A call with no known price is counted apart, never
        as $0, and so is a call made on a plan. With `sessions`, only the calls of those conversations."""
        where, values = "at >= ?", [since]
        if sessions is not None:
            if not sessions:
                return Spent(company=0.0, by_agent={}, unpriced_calls=0, unpriced_models=())
            where += f" AND session_id IN ({', '.join('?' * len(sessions))})"
            values += list(sessions)
        return self.spent_where(where, values)

    def spent_where(self, where: str, values: Sequence[object]) -> Spent:
        """What the calls that meet `where` (a condition on the `spend` table) cost, added up the
        same way: for the parts of the add-on that pick calls by something other than the day."""

        def grouped(column: str, what: str, condition: str) -> list[tuple]:
            return self._store.read(
                f"SELECT {column}, {what} FROM spend WHERE ({where}) AND {condition} GROUP BY {column} ORDER BY {column}",
                tuple(values),
            )

        priced = grouped("agent", "sum(cost_usd)", "cost_usd IS NOT NULL")
        unpriced = grouped("model", "count(*)", "cost_usd IS NULL AND billing != 'on_plan'")
        unpriced_by_agent = grouped("agent", "count(*)", "cost_usd IS NULL AND billing != 'on_plan'")
        on_plan = grouped("agent", "count(*)", "billing = 'on_plan'")
        by_agent = {agent: float(amount) for agent, amount in priced}
        return Spent(
            company=float(sum(by_agent.values())),
            by_agent=by_agent,
            unpriced_calls=sum(count for _, count in unpriced),
            unpriced_models=tuple(model for model, _ in unpriced),
            unpriced_by_agent=dict(unpriced_by_agent),
            on_plan_calls=sum(count for _, count in on_plan),
            on_plan_by_agent=dict(on_plan),
        )

    def spent_by_provider(self, *, since: str) -> dict[str, float]:
        """Dollars since `since` by the engine's name of the provider, priced calls only."""
        rows = self._store.read(
            "SELECT provider, sum(cost_usd) FROM spend WHERE at >= ? AND cost_usd IS NOT NULL GROUP BY provider", (since,)
        )
        return {str(provider): float(amount) for provider, amount in rows}

    def plan_runs(self, *, since: str, provider: str) -> int:
        """How many turns were run on that plan since `since`, by every Agent together."""
        rows = self._store.read(
            "SELECT count(*) FROM spend WHERE at >= ? AND billing = 'on_plan' AND kind = 'turn' AND provider = ?",
            (since, provider),
        )
        return int(rows[0][0]) if rows else 0

    def plan_run_times(self, *, session_id: str, provider: str, limit: int = 500) -> list[str]:
        """When each turn on that plan started in one conversation (UTC), oldest first."""
        rows = self._store.read(
            "SELECT at FROM spend WHERE session_id = ? AND billing = 'on_plan' AND kind = 'turn' AND provider = ?"
            " ORDER BY at DESC LIMIT ?",
            (session_id, provider, limit),
        )
        return sorted(str(row[0]) for row in rows)

    def has_spend(self) -> bool:
        """Whether any model call was ever counted: a Company that has been used."""
        return bool(self._store.read("SELECT 1 FROM spend LIMIT 1"))

    # ── calls on credits ─────────────────────────────────────────────────────

    def note_credits_call(self, *, call_id: str, request_id: object, estimate: object = None) -> bool:
        """Keep the service's request id for a call on credits, by the engine's id for the call, with the
        credits it counts at until its charge is read (`estimate`; one that cannot be read is not kept).
        A request id another call already holds is kept as repeated: it never takes that charge. False,
        and nothing kept, when either id cannot be read. Records past two days are let go."""
        call_id = call_id.strip() if isinstance(call_id, str) else ""
        request_id = readable_request_id(request_id)
        if not call_id or len(call_id) > _CALL_ID_MAX or request_id is None:
            return False
        now = self._now()
        oldest = _stamp_minus(now, _KEEP_FOR)

        def work(db) -> bool:
            repeated = False
            for key, value in db.execute("SELECT key, value FROM settings WHERE key LIKE ?", (CREDITS_CALL_KEY + "%",)).fetchall():
                found = _credits_record(value)
                if found is None or found["at"] < oldest:
                    db.execute("DELETE FROM settings WHERE key = ?", (key,))
                elif found["request_id"] == request_id and key != CREDITS_CALL_KEY + call_id:
                    repeated = True
            record = {"request_id": request_id, "at": now, "credits": None, "estimate": _credits(estimate),
                      "repeated": repeated}
            db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO NOTHING",
                       (CREDITS_CALL_KEY + call_id, json.dumps(record, separators=(",", ":"))))
            return True

        return self._store.write(work)

    def credits_call_repeated(self, call_id: str) -> bool:
        """Whether that call on credits showed a request id another call already held."""
        rows = self._store.read("SELECT value FROM settings WHERE key = ?", (CREDITS_CALL_KEY + str(call_id),))
        record = _credits_record(rows[0][0]) if rows else None
        return bool(record and record.get("repeated"))

    def keep_credits_prices(self, prices: object) -> None:
        """Keep the credits per usual turn of each model on credits (`{model: credits}`), as read from the
        service. Anything that cannot be read in full removes what was kept: no estimate is better than a
        wrong one, and a call then counts at the engine's estimate."""
        readable = (isinstance(prices, dict) and len(prices) <= SETTLE_AT_ONCE
                    and all(isinstance(name, str) and 0 < len(name) <= 100 and _credits(value) is not None
                            for name, value in prices.items()))
        self.set_setting(CREDITS_PRICES_KEY, json.dumps(prices, sort_keys=True) if readable else None)

    def credits_usual_turn(self, model: object) -> int | None:
        """The credits per usual turn of `model` as last kept; for a model not in the list, the dearest
        (it is a call to the credits provider all the same); None when nothing readable is kept."""
        try:
            kept = json.loads(self.setting(CREDITS_PRICES_KEY) or "null")
        except ValueError:
            return None
        if not isinstance(kept, dict) or not kept or any(_credits(value) is None for value in kept.values()):
            return None
        found = kept.get(model) if isinstance(model, str) else None
        return found if found is not None else max(kept.values())

    def _credits_records(self) -> list[tuple[str, dict]]:
        rows = self._store.read("SELECT key, value FROM settings WHERE key LIKE ?", (CREDITS_CALL_KEY + "%",))
        found = [(key[len(CREDITS_CALL_KEY):], _credits_record(value)) for key, value in rows]
        return [(call_id, record) for call_id, record in found if record is not None]

    def unsettled_credits(self) -> list[str]:
        """The request ids of calls on credits made in the last day whose charge is not read yet, newest
        first, `SETTLE_AT_ONCE` at most."""
        since = _stamp_minus(self._now(), _SETTLE_FOR)
        waiting = sorted(((record["at"], record["request_id"]) for _call, record in self._credits_records()
                          if record["credits"] is None and not record.get("repeated") and record["at"] >= since),
                         reverse=True)
        return list(dict.fromkeys(request_id for _at, request_id in waiting))[:SETTLE_AT_ONCE]

    def settle_credits(self, answer: object) -> int:
        """Book the charges of the service's answer to `GET /v1/credits/charges`: each call on credits
        still waiting for that request id is priced at its credits, `CREDIT_USD` each, replacing the
        engine's estimate. A charge not read in full, for an id not waiting, or already applied changes
        nothing. How many calls were priced."""
        charges = answer.get("charges") if isinstance(answer, dict) else None
        if not isinstance(charges, list):
            return 0
        readable = dict(found for found in map(_readable_charge, charges[:SETTLE_AT_ONCE]) if found is not None)
        if not readable:
            return 0

        def work(db) -> int:
            priced = 0
            records = []
            for key, value in db.execute("SELECT key, value FROM settings WHERE key LIKE ?", (CREDITS_CALL_KEY + "%",)).fetchall():
                record = _credits_record(value)
                if record is not None and record["request_id"] in readable:
                    records.append((record["at"], key, record))
            paid = {record["request_id"] for _at, _key, record in records if record["credits"] is not None}
            for _at, key, record in sorted(records, key=lambda found: (found[0], found[1])):
                # A request id pays once: the first call that showed it, and only while none was paid.
                if record["credits"] is not None or record.get("repeated") or record["request_id"] in paid:
                    continue
                paid.add(record["request_id"])
                credits = readable[record["request_id"]]
                db.execute("UPDATE settings SET value = ? WHERE key = ?",
                           (json.dumps({**record, "credits": credits}, separators=(",", ":")), key))
                db.execute("UPDATE spend SET cost_usd = ?, billing = 'priced' WHERE call_id = ?",
                           (credits * CREDIT_USD, key[len(CREDITS_CALL_KEY):]))
                priced += 1
            return priced

        return self._store.write(work)

    # ── settings ─────────────────────────────────────────────────────────────

    def setting(self, key: str) -> str | None:
        rows = self._store.read("SELECT value FROM settings WHERE key = ?", (key,))
        return rows[0][0] if rows else None

    def set_setting(self, key: str, value: str | None) -> None:
        """Keep `value` under `key`. None removes it, which is not the same as keeping ''."""
        if value is None:
            self._store.counted(lambda db: db.execute("DELETE FROM settings WHERE key = ?", (key,)))
        else:
            self._store.counted(
                lambda db: db.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                    (key, value),
                )
            )

    # ── Approval requests ────────────────────────────────────────────────────

    def open_request(
        self, *, call_id: str, agent: str, session_id: str, tool: str, kind: str, summary: str,
        detail: Mapping[str, str],
    ) -> Request:
        """Put a request on the list. Asked again while the same tool call of the same conversation
        still waits, it gives back that one. A call id seen in another conversation, or again after
        an answer, is a new request: ids are unique only inside a conversation, and not always there."""
        call_id = _checked_id(call_id)
        session_id = session_id or ""
        values = (call_id, agent, session_id, tool, kind, summary, json.dumps(dict(detail)), self._now())
        waiting = f"SELECT {_REQUEST_COLUMNS} FROM approvals WHERE session_id = ? AND call_id = ? AND outcome IS NULL"

        def work(db):
            found = db.execute(waiting + " ORDER BY id DESC LIMIT 1", (session_id, call_id)).fetchone()
            if found is not None:
                return found
            made = db.execute(
                "INSERT INTO approvals (call_id, agent, session_id, tool, kind, summary, detail, asked_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                values,
            ).lastrowid
            return db.execute(f"SELECT {_REQUEST_COLUMNS} FROM approvals WHERE id = ?", (made,)).fetchone()

        return _request(self._store.write(work))

    def close_request(self, call_id: str, outcome: str, *, session_id: str | None = None) -> bool:
        """Record what became of the newest waiting request of that tool call, in that conversation
        when one is named. False when there is none."""
        if outcome not in OUTCOMES:
            raise ValueError(_BAD_OUTCOME)
        at = self._now()
        where, values = "call_id = ? AND outcome IS NULL", [call_id]
        if session_id:
            where, values = where + " AND session_id = ?", [call_id, session_id]

        def work(db):
            found = db.execute(f"SELECT id FROM approvals WHERE {where} ORDER BY id DESC LIMIT 1", values).fetchone()
            if found is None:
                return False
            db.execute("UPDATE approvals SET outcome = ?, decided_at = ? WHERE id = ?", (outcome, at, found[0]))
            return True

        return self._store.write(work)

    def change_waiting_request(self, request_id: int, *, summary: str, detail: Mapping[str, str]) -> bool:
        """Say more on a request that still waits. False when it was answered or is not there."""
        values = (summary, json.dumps(dict(detail)), request_id)
        return bool(self._store.write(
            lambda db: db.execute("UPDATE approvals SET summary = ?, detail = ? WHERE id = ? AND outcome IS NULL", values).rowcount
        ))

    def holds(self) -> set[int]:
        """The numbers of every request that is a hold, waiting or answered."""
        rows = self._store.read(
            "SELECT substr(key, ?) FROM settings WHERE key LIKE ?", (len(HOLD_KEY) + 1, HOLD_KEY + "%")
        )
        return {int(row[0]) for row in rows if str(row[0]).isdigit()}

    def requests(self, *, waiting: bool, since: str | None = None, limit: int = 100) -> list[Request]:
        """What waits, oldest first; or what was decided (since `since`, when given), newest first."""
        if waiting:
            rows = self._store.read(
                f"SELECT {_REQUEST_COLUMNS} FROM approvals WHERE outcome IS NULL ORDER BY asked_at, id LIMIT ?",
                (limit,),
            )
        else:
            rows = self._store.read(
                f"SELECT {_REQUEST_COLUMNS} FROM approvals WHERE outcome IS NOT NULL AND decided_at >= ?"
                " ORDER BY decided_at DESC, id DESC LIMIT ?",
                (since or "", limit),
            )
        return [_request(row) for row in rows]

    # ── hand-offs ────────────────────────────────────────────────────────────

    def open_handoff(
        self, *, call_id: str, session_id: str, agent: str, program: str, most: int = 2, counts_for_s: int = 7200
    ) -> bool:
        """Count a hand-off as running, if fewer than `most` are. False when it may not start.

        One that was never seen to finish stops counting after `counts_for_s` seconds: the program
        that would have reported it may have died. The same tool call asked about twice is one."""
        call_id = _checked_id(call_id)
        now = self._now()
        since = (datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ") - timedelta(seconds=counts_for_s)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def work(db) -> bool:
            running = "ended_at IS NULL AND started_at > ?"
            if db.execute(
                f"SELECT 1 FROM handoffs WHERE {running} AND session_id = ? AND call_id = ?", (since, session_id, call_id)
            ).fetchone():
                return True
            if db.execute(f"SELECT count(*) FROM handoffs WHERE {running}", (since,)).fetchone()[0] >= most:
                return False
            db.execute(
                "INSERT INTO handoffs (call_id, session_id, agent, program, started_at) VALUES (?, ?, ?, ?, ?)",
                (call_id, session_id or "", agent, program, now),
            )
            return True

        return self._store.write(work)

    def handoffs_since(self, since: str) -> dict[str, int]:
        """How many hand-offs were started since `since`, by program."""
        rows = self._store.read("SELECT program, count(*) FROM handoffs WHERE started_at >= ? GROUP BY program", (since,))
        return {str(program): int(count) for program, count in rows}

    def close_handoff(self, call_id: str, *, session_id: str = "") -> bool:
        """That hand-off has finished. False when none was running under that tool call."""
        at = self._now()
        return self._store.write(
            lambda db: db.execute(
                "UPDATE handoffs SET ended_at = ? WHERE ended_at IS NULL AND session_id = ? AND call_id = ?",
                (at, session_id or "", call_id),
            ).rowcount > 0
        )

    def lose_waiting(self, *, agent: str | None = None, asked_before: str, outcome: str = "lost") -> int:
        """Close the waiting requests asked before `asked_before`: nobody can answer them any more.
        They end as `outcome`: lost with the engine that held them, or timed out.

        A hold (see `HOLD_KEY`) is not one of them: it waits on this list, not in the engine, and is
        answered from here."""
        if outcome not in OUTCOMES:
            raise ValueError(_BAD_OUTCOME)
        at = self._now()
        only = _NOT_A_HOLD + ("" if agent is None else " AND agent = ?")
        values = (outcome, at, asked_before) if agent is None else (outcome, at, asked_before, agent)
        return self._store.write(
            lambda db: db.execute(
                "UPDATE approvals SET outcome = ?, decided_at = ? WHERE outcome IS NULL AND asked_at < ?" + only,
                values,
            ).rowcount
        )
