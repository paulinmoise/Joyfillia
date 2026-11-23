"""The nightly tidy-up: what it merges and what it only proposes, the night's line, and the Owner's doors."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

store_part = part("store")
tidy = part("tidy")
Memory = store_part.Memory

BAKERY, LENDING, CAFE = 1, 2, 3


def memory(ident: int, text: str, *, workspace: int | None = BAKERY, by: str = "frank", at: str = "2026-11-01T09:00:00Z"):
    owner = by == store_part.OWNER
    return Memory(
        id=ident, text=text, layer="workspace" if workspace else "company", workspace_id=workspace,
        recorded_by=by, stated_by_owner=owner, source_kind="owner" if owner else "conversation", source_ref="",
        recorded_at=at, edited_at=None,
    )


# ── the rules, over a list of Memories ───────────────────────────────────────


def test_two_copies_differing_only_in_case_and_a_full_stop_become_one_and_the_owners_wins():
    agents = memory(1, "Orders before noon are ready the same day.", at="2026-10-01T09:00:00Z")
    owners = memory(2, "orders before noon are ready the same day", by="owner", at="2026-11-01T09:00:00Z")

    found = tidy.plan([agents, owners])

    assert [(merge.keep.id, [m.id for m in merge.drop]) for merge in found.merges] == [(2, [1])]


def test_without_the_owners_version_the_oldest_is_kept_and_copies_in_other_places_are_not_merged():
    newer = memory(1, "Flour comes on Mondays", at="2026-11-02T09:00:00Z")
    older = memory(2, "Flour comes on Mondays!", by="shema", at="2026-11-01T09:00:00Z")
    elsewhere = memory(3, "flour comes on mondays", workspace=LENDING)
    in_company = memory(4, "Flour comes on Mondays", workspace=None)

    found = tidy.plan([newer, older, elsewhere, in_company])

    assert [(merge.keep.id, [m.id for m in merge.drop]) for merge in found.merges] == [(2, [1])]


def test_orders_before_noon_and_orders_not_before_noon_are_proposed_never_merged():
    one = memory(1, "Orders before noon")
    other = memory(2, "Orders not before noon")
    unrelated = memory(3, "Moses prefers a phone call to email.")

    found = tidy.plan([one, other, unrelated])

    assert found.merges == ()
    assert [[m.id for m in pair] for pair in found.maybe_same] == [[1, 2]]


def test_the_designs_two_wordings_are_maybe_the_same_and_one_shared_word_is_not():
    one = memory(1, "Orders before noon are ready the same day.")
    other = memory(2, "Orders placed before 12 are ready that day.")
    calls = memory(3, "Call Moses")
    other_calls = memory(4, "Call Anna")
    in_lending = memory(5, "Orders before noon are ready the same day, always.", workspace=LENDING)

    found = tidy.plan([one, other, calls, other_calls, in_lending])

    assert [[m.id for m in pair] for pair in found.maybe_same] == [[1, 2]]


def test_a_memory_in_two_workspaces_is_proposed_for_company_memory_and_not_moved():
    bakery = memory(1, "Moses prefers a phone call to email.", at="2026-11-02T09:00:00Z")
    lending = memory(2, "moses prefers a phone call to email", workspace=LENDING, at="2026-11-01T09:00:00Z")
    only_here = memory(3, "Flour comes on Mondays")
    already_known = memory(4, "The Owner signs every contract", workspace=BAKERY)
    also_known = memory(5, "The Owner signs every contract", workspace=CAFE)
    in_company = memory(6, "The owner signs every contract.", workspace=None)

    found = tidy.plan([bakery, lending, only_here, already_known, also_known, in_company])

    assert found.merges == () and found.maybe_same == ()
    assert [[m.id for m in seen] for seen in found.seen_in_workspaces] == [[2, 1]]


# ── the run, against a real store ────────────────────────────────────────────

NIGHT = "2026-11-24"


class Clock:
    def __init__(self) -> None:
        self.minute = 0

    def __call__(self) -> str:
        self.minute += 1
        return f"2026-11-01T{self.minute // 60:02d}:{self.minute % 60:02d}:00Z"


@pytest.fixture
def store(root: Path):
    """Bakery (1), Lending (2) and Cafe (3), with no Memories."""
    brain = store_part.BrainStore(root / "joybot", now=Clock())
    for name in ("Bakery", "Lending", "Cafe"):
        brain.create_workspace(name)
    yield brain
    brain.close()


def agent_says(store, text: str, workspace: int | None = BAKERY, agent: str = "frank"):
    return store.record(
        text=text, layer="workspace" if workspace else "company", workspace_id=workspace, recorded_by=agent,
        stated_by_owner=False, source_kind="conversation",
    )


def owner_says(store, text: str, workspace: int | None = BAKERY):
    return store.record(
        text=text, layer="workspace" if workspace else "company", workspace_id=workspace,
        recorded_by=store_part.OWNER, stated_by_owner=True, source_kind="owner",
    )


def everything(store) -> list[tuple[int, str, str, int | None]]:
    return sorted((m.id, m.text, m.layer, m.workspace_id) for m in store.recent(store_part.EVERYTHING, limit=200))


def test_a_night_deletes_the_copy_for_real_keeps_the_owners_and_writes_its_line(store):
    older = agent_says(store, "Orders before noon are ready the same day.")
    owners = owner_says(store, "orders before noon are ready the same day")

    night = tidy.run(store, night=NIGHT)

    assert store.get(older.id) is None and store.get(owners.id) is not None
    assert [m.id for m in store.search("noon", store_part.EVERYTHING)] == [owners.id]
    assert (night.merged, night.line) == (1, "Merged 1 copy")
    assert tidy.last_night(store).line == "Merged 1 copy"


def test_a_run_on_an_empty_brain_writes_nothing_to_tidy(store):
    assert tidy.last_night(store) is None

    night = tidy.run(store, night=NIGHT)

    assert (night.night, night.merged, night.proposed, night.line) == (NIGHT, 0, 0, "Nothing to tidy")
    assert tidy.last_night(store) == night


def proposals(store) -> list[tuple[str, list[int]]]:
    return [(p.kind, [m.id for m in p.memories]) for p in tidy.waiting(store)]


def test_near_copies_and_a_memory_in_two_workspaces_are_kept_as_proposals_and_nothing_moves(store):
    one = agent_says(store, "Orders before noon")
    other = agent_says(store, "Orders not before noon")
    in_bakery = agent_says(store, "Moses prefers a phone call to email.")
    in_lending = agent_says(store, "Moses prefers a phone call to email", LENDING, agent="teta")
    before = everything(store)

    night = tidy.run(store, night=NIGHT)

    assert everything(store) == before
    assert proposals(store) == [("same", [one.id, other.id]), ("company", [in_bakery.id, in_lending.id])]
    assert (night.merged, night.proposed, night.line) == (0, 2, "2 things to look at")
    assert store.recent(store_part.Scope(company=True, workspace_ids=frozenset()), limit=10) == []


def test_a_second_run_the_same_night_changes_nothing(store, monkeypatch):
    monkeypatch.setattr(tidy, "utc_now", Clock())
    agent_says(store, "Flour comes on Mondays")
    agent_says(store, "flour comes on mondays.", agent="shema")
    agent_says(store, "Orders before noon")
    agent_says(store, "Orders not before noon")
    first = tidy.run(store, night=NIGHT)
    after_first = (everything(store), proposals(store))

    second = tidy.run(store, night=NIGHT)

    assert (everything(store), proposals(store)) == after_first
    assert tidy.last_night(store) == first == second
    assert first.line == "Merged 1 copy · 1 thing to look at"


def test_a_copy_the_owner_corrected_after_it_was_read_is_not_deleted(store):
    older = agent_says(store, "Flour comes on Mondays")
    newer = agent_says(store, "Flour comes on Mondays.", agent="shema")
    read = tidy.plan(store.every_memory()).merges[0]
    store.correct(newer.id, "Flour comes on Tuesdays")

    assert store.delete_copies(read.keep, read.drop) == 0
    assert store.get(older.id) is not None and store.get(newer.id).text == "Flour comes on Tuesdays"


def test_nothing_is_deleted_when_the_one_kept_changed_after_it_was_read(store):
    older = agent_says(store, "Flour comes on Mondays")
    newer = agent_says(store, "Flour comes on Mondays.", agent="shema")
    read = tidy.plan(store.every_memory()).merges[0]
    store.delete(older.id)

    assert store.delete_copies(read.keep, read.drop) == 0
    assert store.get(newer.id) is not None


def test_every_workspaces_notes_are_written_again_and_one_failing_stops_none_of_the_others(store):
    agent_says(store, "Flour comes on Mondays")
    agent_says(store, "Flour comes on Mondays.", agent="shema")
    written = []

    def write_notes(workspace):
        if workspace.id == LENDING:
            raise OSError("the folder is gone")
        written.append(workspace.id)

    night = tidy.run(store, night=NIGHT, write_notes=write_notes)

    assert written == [BAKERY, CAFE] and night.notes_failed == (LENDING,)
    assert night.merged == 1 and tidy.last_night(store).line == "Merged 1 copy"


# ── the Owner's answers ──────────────────────────────────────────────────────


def test_merge_keeps_the_owners_or_the_oldest_and_deletes_the_other(store):
    one = agent_says(store, "Orders before noon")
    owners = owner_says(store, "Orders not before noon")
    tidy.run(store, night=NIGHT)

    tidy.answer(store, tidy.waiting(store)[0].id, "merge")

    assert store.get(one.id) is None and store.get(owners.id) is not None
    assert tidy.waiting(store) == []


def test_keep_both_changes_nothing_and_is_not_asked_again(store):
    agent_says(store, "Orders before noon")
    agent_says(store, "Orders not before noon")
    tidy.run(store, night=NIGHT)
    before = everything(store)

    tidy.answer(store, tidy.waiting(store)[0].id, "keep-both")
    tidy.run(store, night="2026-11-25")

    assert everything(store) == before and tidy.waiting(store) == []


def test_only_move_to_company_memory_puts_it_there_and_the_other_copies_go(store):
    in_bakery = agent_says(store, "Moses prefers a phone call to email.")
    in_lending = agent_says(store, "Moses prefers a phone call to email", LENDING, agent="teta")
    tidy.run(store, night=NIGHT)
    company = store_part.Scope(company=True, workspace_ids=frozenset())
    asked = tidy.waiting(store)[0]
    assert store.recent(company, limit=10) == []

    tidy.answer(store, asked.id, "move")

    moved = store.get(in_bakery.id)
    assert (moved.layer, moved.workspace_id, moved.text) == ("company", None, "Moses prefers a phone call to email.")
    assert store.get(in_lending.id) is None
    assert [m.id for m in store.recent(company, limit=10)] == [in_bakery.id]


def test_leave_it_keeps_both_workspaces_copies_and_is_not_asked_again(store):
    agent_says(store, "Moses prefers a phone call to email.")
    agent_says(store, "Moses prefers a phone call to email", LENDING, agent="teta")
    tidy.run(store, night=NIGHT)
    before = everything(store)

    tidy.answer(store, tidy.waiting(store)[0].id, "leave")
    tidy.run(store, night="2026-11-25")

    assert everything(store) == before and tidy.waiting(store) == []


def test_a_wrong_or_second_answer_is_refused_and_does_nothing(store):
    agent_says(store, "Orders before noon")
    agent_says(store, "Orders not before noon")
    tidy.run(store, night=NIGHT)
    asked = tidy.waiting(store)[0]
    before = everything(store)

    with pytest.raises(ValueError):
        tidy.answer(store, asked.id, "move")
    assert everything(store) == before
    tidy.answer(store, asked.id, "keep-both")
    with pytest.raises(ValueError):
        tidy.answer(store, asked.id, "merge")
    with pytest.raises(LookupError):
        tidy.answer(store, 999, "merge")
    assert everything(store) == before


def test_a_question_whose_memory_was_deleted_since_is_not_shown_and_answering_it_does_nothing(store):
    one = agent_says(store, "Orders before noon")
    other = agent_says(store, "Orders not before noon")
    tidy.run(store, night=NIGHT)
    asked = tidy.waiting(store)[0]
    store.delete(one.id)

    assert tidy.waiting(store) == []
    with pytest.raises(LookupError):
        tidy.answer(store, asked.id, "merge")
    assert store.get(other.id) is not None


# ── the Owner's doors ────────────────────────────────────────────────────────


@pytest.fixture
def client(root: Path, monkeypatch):
    """The web API over a store with Bakery (1) and Lending (2)."""
    from test_mission_api import load_api, serve

    monkeypatch.setenv("HERMES_HOME", str(root))
    brain = store_part.BrainStore(root / "joybot")
    for name in ("Bakery", "Lending"):
        brain.create_workspace(name)
    brain.close()
    with serve(load_api("tidy_api_under_test")) as started:
        yield started


def opened(root: Path):
    return store_part.BrainStore(root / "joybot")


def test_before_the_first_night_there_is_no_line_and_nothing_to_answer(client):
    answer = client.get("/tidy")
    assert answer.status_code == 200 and answer.json() == {"night": None, "proposals": []}


def test_the_last_night_and_its_proposals_with_their_memories(client, root):
    brain = opened(root)
    one = agent_says(brain, "Orders before noon")
    other = agent_says(brain, "Orders not before noon")
    tidy.run(brain, night=NIGHT)
    brain.close()

    shown = client.get("/tidy").json()

    assert shown["night"]["line"] == "1 thing to look at" and shown["night"]["night"] == NIGHT
    [asked] = shown["proposals"]
    assert asked["kind"] == "same"
    assert [m["text"] for m in asked["memories"]] == [one.text, other.text]


def test_the_owner_answers_move_to_company_memory_through_the_door(client, root):
    brain = opened(root)
    in_bakery = agent_says(brain, "Moses prefers a phone call to email.")
    agent_says(brain, "Moses prefers a phone call to email", LENDING, agent="teta")
    tidy.run(brain, night=NIGHT)
    brain.close()
    asked = client.get("/tidy").json()["proposals"][0]

    answered = client.post(f"/tidy/proposals/{asked['id']}", json={"answer": "move"})

    assert answered.status_code == 200 and answered.json()["proposals"] == []
    brain = opened(root)
    assert (brain.get(in_bakery.id).layer, brain.get(in_bakery.id).workspace_id) == ("company", None)
    brain.close()


def test_a_wrong_missing_or_unknown_answer_is_refused_in_words(client, root):
    brain = opened(root)
    agent_says(brain, "Orders before noon")
    agent_says(brain, "Orders not before noon")
    tidy.run(brain, night=NIGHT)
    brain.close()
    asked = client.get("/tidy").json()["proposals"][0]

    assert client.post(f"/tidy/proposals/{asked['id']}", json={"answer": "move"}).status_code == 422
    assert client.post(f"/tidy/proposals/{asked['id']}", json={}).status_code == 422
    assert client.post(f"/tidy/proposals/{asked['id']}", json={"answer": ["merge"]}).status_code == 422
    assert client.post("/tidy/proposals/999", json={"answer": "merge"}).status_code == 404
    assert len(client.get("/tidy").json()["proposals"]) == 1


# ── a note that cannot be written (brief 096) ────────────────────────────────

notes = part("notes")


def _broken_notes(*_args, **_kwargs):
    raise OSError("the folder is gone")


def test_a_night_whose_note_cannot_be_written_still_merges_and_leaves_a_line_in_the_log(store, root, monkeypatch):
    older = agent_says(store, "Orders before noon are ready the same day.")
    owners = owner_says(store, "orders before noon are ready the same day")
    monkeypatch.setattr(notes, "refresh", _broken_notes)

    night = tidy.run(store, night=NIGHT)

    assert store.get(older.id) is None and store.get(owners.id) is not None
    assert night.merged == 1 and BAKERY in night.notes_failed
    problem = store_part.last_problem(root / "joybot")
    assert problem["operation"] == "notes" and problem["error"] == "OSError"


def test_a_merge_answer_whose_note_cannot_be_written_still_merges_and_leaves_a_line_in_the_log(store, root, monkeypatch):
    kept = agent_says(store, "Orders before noon")
    other = agent_says(store, "Orders not before noon")
    tidy.run(store, night=NIGHT)
    [asked] = tidy.waiting(store)
    monkeypatch.setattr(notes, "refresh", _broken_notes)

    tidy.answer(store, asked.id, "merge")

    assert store.get(other.id) is None and store.get(kept.id) is not None
    assert tidy.waiting(store) == []
    problem = store_part.last_problem(root / "joybot")
    assert problem["operation"] == "notes" and problem["error"] == "OSError"


def test_a_night_writes_through_the_notes_writer_unless_told_otherwise(store, monkeypatch):
    asked = []
    monkeypatch.setattr(notes, "refresh", lambda brain, workspace_id: asked.append(workspace_id))

    tidy.run(store, night=NIGHT)
    tidy.run(store, night="2026-11-25", write_notes=None)

    assert asked == [BAKERY, LENDING, CAFE]
