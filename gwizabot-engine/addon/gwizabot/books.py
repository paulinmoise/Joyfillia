"""The books: what each model call cost, what Agents asked to send outside, and GwizaBot's settings.

They live in the store all Agents share, so the app can add up a day and list what waits
across every Agent. Every Agent's copy of the add-on writes here.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from .store import BrainStore, utc_now

# "unattended": asked from a schedule or another run nobody watches, so it was refused without asking.
OUTCOMES = ("approved", "declined", "timed_out", "cancelled", "lost", "unattended", "unasked", "approvals_off")
SPEND_KINDS = ("turn", "helper")

_TOKENS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
_REQUEST_COLUMNS = "id, call_id, agent, session_id, tool, kind, summary, detail, asked_at, outcome, decided_at"
_BAD_OUTCOME = (
    "A request ends approved, declined, timed out, cancelled, lost, unattended, unasked or refused with approvals off."
)


@dataclass(frozen=True)
class Spent:
    company: float                      # dollars since `since`, priced calls only
    by_agent: dict[str, float]
    unpriced_calls: int                 # calls since `since` whose price is not known
    unpriced_models: tuple[str, ...]
    unpriced_by_agent: dict[str, int] = field(default_factory=dict)  # the same calls, by the Agent that made them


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

    # ── spending ─────────────────────────────────────────────────────────────

    def record_spend(
        self, *, call_id: str, agent: str, kind: str, model: str, provider: str,
        tokens: Mapping[str, int], cost_usd: float | None,
    ) -> bool:
        """Count one model call. False when that call was already counted."""
        call_id = _checked_id(call_id)
        if kind not in SPEND_KINDS:
            raise ValueError("A call is a turn's or a helper's.")
        values = (
            call_id, agent, self._now(), kind, model or "", provider or "",
            *(_count(tokens.get(name)) for name in _TOKENS),
            None if cost_usd is None else float(cost_usd),
        )
        return self._store.write(
            lambda db: db.execute(
                "INSERT OR IGNORE INTO spend (call_id, agent, at, kind, model, provider, input_tokens,"
                " output_tokens, cache_read_tokens, cache_write_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                values,
            ).rowcount > 0
        )

    def spent(self, *, since: str) -> Spent:
        """What was spent since `since` (UTC). A call with no known price is counted apart, never as $0."""
        priced = self._store.read(
            "SELECT agent, sum(cost_usd) FROM spend WHERE at >= ? AND cost_usd IS NOT NULL GROUP BY agent ORDER BY agent",
            (since,),
        )
        unpriced = self._store.read(
            "SELECT model, count(*) FROM spend WHERE at >= ? AND cost_usd IS NULL GROUP BY model ORDER BY model",
            (since,),
        )
        unpriced_by_agent = self._store.read(
            "SELECT agent, count(*) FROM spend WHERE at >= ? AND cost_usd IS NULL GROUP BY agent ORDER BY agent",
            (since,),
        )
        by_agent = {agent: float(amount) for agent, amount in priced}
        return Spent(
            company=float(sum(by_agent.values())),
            by_agent=by_agent,
            unpriced_calls=sum(count for _, count in unpriced),
            unpriced_models=tuple(model for model, _ in unpriced),
            unpriced_by_agent=dict(unpriced_by_agent),
        )

    # ── settings ─────────────────────────────────────────────────────────────

    def setting(self, key: str) -> str | None:
        rows = self._store.read("SELECT value FROM settings WHERE key = ?", (key,))
        return rows[0][0] if rows else None

    def set_setting(self, key: str, value: str | None) -> None:
        """Keep `value` under `key`. None removes it, which is not the same as keeping ''."""
        if value is None:
            self._store.write(lambda db: db.execute("DELETE FROM settings WHERE key = ?", (key,)))
        else:
            self._store.write(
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

    def lose_waiting(self, *, agent: str | None = None, asked_before: str, outcome: str = "lost") -> int:
        """Close the waiting requests asked before `asked_before`: nobody can answer them any more.
        They end as `outcome`: lost with the engine that held them, or timed out."""
        if outcome not in OUTCOMES:
            raise ValueError(_BAD_OUTCOME)
        at = self._now()
        only = "" if agent is None else " AND agent = ?"
        values = (outcome, at, asked_before) if agent is None else (outcome, at, asked_before, agent)
        return self._store.write(
            lambda db: db.execute(
                "UPDATE approvals SET outcome = ?, decided_at = ? WHERE outcome IS NULL AND asked_at < ?" + only,
                values,
            ).rowcount
        )
