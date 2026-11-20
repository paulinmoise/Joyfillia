"""The Roadmap: each Workspace's cards, what the Owner may do with them, and what an Agent may."""

from __future__ import annotations

import sqlite3

import pytest
from conftest import part

store_part = part("store")
roadmap = part("roadmap")
Roadmap = roadmap.Roadmap


@pytest.fixture
def store(root):
    opened = store_part.BrainStore(root / "joybot")
    bakery = opened.create_workspace("Bakery")
    lending = opened.create_workspace("Lending")
    opened.set_members(bakery.id, ["frank", "shema"])
    opened.set_readers(bakery.id, ["teta"])
    opened.set_members(lending.id, ["teta"])
    yield opened
    opened.close()


@pytest.fixture
def board(store):
    return Roadmap(store)


BAKERY, LENDING = 1, 2


# ── the Owner ────────────────────────────────────────────────────────────────


def test_a_new_card_starts_in_the_idea_bank_with_nobody_on_it(board):
    card = board.add(BAKERY, "Gift cards", created_by="owner")
    assert (card.title, card.column, card.priority, card.area, card.agent) == (
        "Gift cards", "idea", "considering", "", ""
    )
    assert card.workspace_id == BAKERY and card.created_by == "owner"
    assert board.cards(BAKERY) == [card]


def test_the_owner_sets_every_field(board):
    card = board.add(BAKERY, "Landing page", created_by="owner", column="backlog", priority="must", area="site")
    changed = board.change(card.id, column="progress", agent="frank", text="Build it", area="web", priority="nice")
    assert (changed.column, changed.agent, changed.text, changed.area, changed.priority) == (
        "progress", "frank", "Build it", "web", "nice"
    )
    assert board.change(card.id, agent="").agent == ""


def test_one_workspaces_cards_are_not_seen_from_another(board):
    board.add(BAKERY, "Gift cards", created_by="owner")
    board.add(LENDING, "Loan form", created_by="owner")
    assert [card.title for card in board.cards(BAKERY)] == ["Gift cards"]
    assert [card.title for card in board.cards(LENDING)] == ["Loan form"]


def test_a_card_cannot_be_moved_into_another_workspace(board):
    card = board.add(BAKERY, "Gift cards", created_by="owner")
    with pytest.raises(TypeError):
        board.change(card.id, workspace_id=LENDING)


@pytest.mark.parametrize(
    ("field", "value"),
    [("column", "doing"), ("priority", "urgent"), ("title", "  "), ("title", "x" * 201), ("area", "x" * 31),
     ("text", "x" * 4001)],
)
def test_what_is_not_a_card_is_refused(board, field, value):
    fields = {"title": "Gift cards", field: value}
    with pytest.raises(ValueError):
        board.add(BAKERY, fields.pop("title"), created_by="owner", **fields)
    card = board.add(BAKERY, "Gift cards", created_by="owner")
    with pytest.raises(ValueError):
        board.change(card.id, **{field: value})


def test_a_card_in_a_workspace_that_does_not_exist_is_refused(board):
    with pytest.raises(LookupError):
        board.add(99, "Gift cards", created_by="owner")


def test_the_table_refuses_a_column_it_does_not_know(store, board):
    card = board.add(BAKERY, "Gift cards", created_by="owner")
    with pytest.raises(sqlite3.IntegrityError):
        store.write(lambda db: db.execute("UPDATE roadmap_cards SET col = 'doing' WHERE id = ?", (card.id,)))


def test_handing_a_card_to_a_session_puts_it_in_progress_with_that_agent(board):
    card = board.add(BAKERY, "Landing page", created_by="owner")
    handed = board.handed(card.id, agent="frank", session_id="s-1")
    assert (handed.column, handed.agent, handed.session_id) == ("progress", "frank", "s-1")


def test_a_card_is_deleted(board):
    card = board.add(BAKERY, "Gift cards", created_by="owner")
    board.delete(card.id)
    assert board.cards(BAKERY) == []
    with pytest.raises(LookupError):
        board.delete(card.id)


def test_a_card_that_does_not_exist_is_a_lookup_error(board):
    with pytest.raises(LookupError):
        board.change(42, title="Nothing")


def test_in_progress_counts_per_workspace(board):
    board.add(BAKERY, "One", created_by="owner", column="progress")
    board.add(BAKERY, "Two", created_by="owner", column="testing")
    board.add(LENDING, "Three", created_by="owner", column="progress")
    assert board.in_progress() == {BAKERY: 1, LENDING: 1}


# ── an Agent ─────────────────────────────────────────────────────────────────


def test_an_agent_adds_a_card_in_its_workspace_and_is_on_it(board, store):
    card = board.agent_add("frank", store.workspaces(), title="Order form", workspace=None, area="site")
    assert (card.workspace_id, card.agent, card.created_by, card.column) == (BAKERY, "frank", "frank", "idea")


def test_an_agent_moves_a_card_it_is_on(board, store):
    card = board.add(BAKERY, "Landing page", created_by="owner", agent="frank")
    moved = board.agent_change("frank", store.workspaces(), card.id, column="testing")
    assert moved.column == "testing"


def test_an_agent_cannot_move_a_card_it_is_not_on(board, store):
    card = board.add(BAKERY, "Landing page", created_by="owner", agent="shema")
    free = board.add(BAKERY, "Price list", created_by="owner")
    for target in (card, free):
        with pytest.raises(PermissionError):
            board.agent_change("frank", store.workspaces(), target.id, column="done")
    assert board.cards(BAKERY)[0].column == "idea"


def test_an_agent_cannot_put_another_agent_on_its_card(board, store):
    card = board.add(BAKERY, "Landing page", created_by="owner", agent="frank")
    with pytest.raises(PermissionError):
        board.agent_change("frank", store.workspaces(), card.id, agent="shema")
    assert board.agent_change("frank", store.workspaces(), card.id, agent="").agent == ""


def test_an_agent_does_not_see_or_add_in_a_workspace_it_is_not_in(board, store):
    board.add(LENDING, "Loan form", created_by="owner", agent="frank")
    assert board.agent_cards("frank", store.workspaces()) == []
    with pytest.raises(PermissionError):
        board.agent_add("frank", store.workspaces(), title="Sneaky", workspace="Lending")
    lent = board.cards(LENDING)[0]
    with pytest.raises(PermissionError):
        board.agent_change("frank", store.workspaces(), lent.id, column="done")


def test_a_reader_sees_but_does_not_add(board, store):
    board.add(BAKERY, "Gift cards", created_by="owner")
    assert [card.title for card in board.agent_cards("teta", store.workspaces(), workspace="Bakery")] == ["Gift cards"]
    with pytest.raises(PermissionError):
        board.agent_add("teta", store.workspaces(), title="Mine", workspace="Bakery")


def test_the_chief_of_staff_moves_any_card(board, store):
    card = board.add(LENDING, "Loan form", created_by="owner", agent="teta")
    moved = board.agent_change("default", store.workspaces(), card.id, column="done")
    assert moved.column == "done" and moved.agent == "teta"
    assert {c.workspace_id for c in board.agent_cards("default", store.workspaces())} == {LENDING}


def test_an_agent_in_two_workspaces_must_say_which(board, store):
    store.set_members(LENDING, ["teta", "frank"])
    with pytest.raises(PermissionError):
        board.agent_add("frank", store.workspaces(), title="Which one?", workspace=None)
    card = board.agent_add("frank", store.workspaces(), title="This one", workspace="lending")
    assert card.workspace_id == LENDING


def test_a_store_from_before_the_roadmap_gains_its_table(root):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db")
    for step in store_part._SCHEMA[:11]:
        for statement in step:
            old.execute(statement)
    old.execute("PRAGMA user_version = 11")
    old.execute("INSERT INTO workspaces (name, created_at) VALUES ('Bakery', '2026-11-01T00:00:00Z')")
    old.commit()
    old.close()

    store = store_part.BrainStore(folder)
    try:
        assert Roadmap(store).add(1, "Gift cards").workspace_id == 1
    finally:
        store.close()
