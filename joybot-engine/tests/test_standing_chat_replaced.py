"""Brief 275, part B (the orchestrator's ruling of 5 December 2026): "New Session" in an Agent's own chat started in the
home folder archives it (the engine's own retire), renames it if it can, then opens the Agent's chat anew. This pins
what the engine does with each step, on its store, through the write the app's PATCH /api/sessions/{id} makes
(`session.mutate` operation `sidebar`, hermes_cli/web_routers/sessions.py), with the row shaped as on the app: hidden,
titled "Bot Chat", in the home folder, with history. Nothing here is Joyfillia's code: if the engine changes any of it,
this fails first."""

from __future__ import annotations

import pytest

import hermes_state_runtime as rt
from hermes_state import SessionDB

BOT_CHAT = SessionDB.CANONICAL_BOT_CHAT_TITLE
EARLIER = "Earlier conversation with Frank"


def _write(db, epoch, sid, request, payload):
    revision = db.get_session(sid)["runtime_revision"] or 0
    return rt.mutate_runtime_session(db, epoch=epoch, principal_id="human", session_id=sid, request_id=request,
                                     expected_revision=revision, operation="sidebar", payload=payload)


@pytest.fixture
def store(tmp_path):
    db = SessionDB(db_path=tmp_path / "state.db")
    epoch = rt.begin_runtime_epoch(db, instance_id="owner")
    home = str(tmp_path / "home")
    db.create_session("frank-chat", source="desktop", cwd=home)
    assert db.set_session_title("frank-chat", BOT_CHAT)
    assert db.set_session_hidden("frank-chat", True)
    db.append_message("frank-chat", "user", "the old history")
    try:
        yield db, epoch, home, tmp_path
    finally:
        db.close()


def test_a_standing_chat_is_not_renamed_but_archived_then_renamed_and_kept_readable(store):
    db, epoch, home, tmp_path = store

    # Renamed as it is: refused, whatever the title (the 400 the app met).
    with pytest.raises(ValueError, match="canonical Bot Chat"):
        _write(db, epoch, "frank-chat", "r1", {"title": EARLIER})
    assert db.get_session_by_title(BOT_CHAT)["id"] == "frank-chat"

    # Archived: its name retired, un-hidden, archived; its folder and its history kept.
    _write(db, epoch, "frank-chat", "a1", {"archived": True, "pinned": False})
    row = db.get_session("frank-chat")
    assert (row["title"], row["hidden"], row["archived"], row["cwd"]) == (None, 0, 1, home)
    assert db.get_session_by_title(BOT_CHAT) is None
    assert [m["content"] for m in db.get_messages("frank-chat")] == ["the old history"]

    # Then renamed: allowed now.
    _write(db, epoch, "frank-chat", "r2", {"title": EARLIER})
    assert db.get_session("frank-chat")["title"] == EARLIER

    # The Agent's chat made anew, in its own folder, is the one its title finds.
    db.create_session("frank-new", source="desktop", cwd=str(tmp_path / "Agents" / "frank"))
    assert db.set_session_title("frank-new", BOT_CHAT)
    assert db.set_session_hidden("frank-new", True)
    assert db.get_session_by_title(BOT_CHAT)["id"] == "frank-new"


def test_a_title_another_holds_is_refused_in_the_words_the_window_retries_on(store):
    """afresh.ts takes the next number only on this answer (`is already in use by session`), never on another."""
    db, epoch, _home, _tmp = store
    _write(db, epoch, "frank-chat", "a1", {"archived": True, "pinned": False})
    db.create_session("other", source="desktop")
    assert db.set_session_title("other", EARLIER)

    with pytest.raises(ValueError, match="is already in use by session"):
        _write(db, epoch, "frank-chat", "r1", {"title": EARLIER})
    _write(db, epoch, "frank-chat", "r2", {"title": f"{EARLIER} #2"})
    assert db.get_session("frank-chat")["title"] == f"{EARLIER} #2"
