import sqlite3

import pytest
from conftest import part

store_part = part("store")
BrainStore, EVERYTHING = store_part.BrainStore, store_part.EVERYTHING


@pytest.fixture
def store(root):
    opened = BrainStore(root / "joybot")
    yield opened
    opened.close()


def remember(store, text, workspace_id, agent="frank"):
    return store.record(
        text=text, layer="workspace", workspace_id=workspace_id, recorded_by=agent,
        stated_by_owner=False, source_kind="conversation",
    )


def test_a_workspace_lists_its_members_and_counts_its_memories(store):
    bakery = store.create_workspace("Bakery")
    store.set_members(bakery.id, ["shema", "frank"])
    remember(store, "Ovens are serviced in March", bakery.id)
    remember(store, "Flour comes from Musanze", bakery.id)

    [listed] = store.workspaces()

    assert (listed.id, listed.name) == (bakery.id, "Bakery")
    assert listed.member_ids == ("frank", "shema") and listed.reader_ids == ()
    assert listed.memory_count == 2


def test_workspaces_come_oldest_first(store):
    store.create_workspace("Zebra Tours")
    store.create_workspace("Bakery")

    assert [w.name for w in store.workspaces()] == ["Zebra Tours", "Bakery"]


@pytest.mark.parametrize("taken", ["Bakery", "bakery", "  BAKERY "])
def test_two_workspaces_cannot_share_a_name(store, taken):
    store.create_workspace("Bakery")

    with pytest.raises(ValueError, match="already"):
        store.create_workspace(taken)
    other = store.create_workspace("Lending")
    with pytest.raises(ValueError, match="already"):
        store.rename_workspace(other.id, taken)


@pytest.mark.parametrize("bad", ["", "   ", "x" * 61])
def test_a_workspace_needs_a_name_of_sensible_length(store, bad):
    with pytest.raises(ValueError):
        store.create_workspace(bad)
    assert store.workspaces() == []


def test_renaming_keeps_members_and_memories(store):
    bakery = store.create_workspace("Bakery")
    store.set_members(bakery.id, ["frank"])
    remember(store, "Ovens are serviced in March", bakery.id)

    renamed = store.rename_workspace(bakery.id, "  Kigali Bakery ")

    assert (renamed.name, renamed.member_ids, renamed.memory_count) == ("Kigali Bakery", ("frank",), 1)
    assert store.rename_workspace(bakery.id, "kigali bakery").name == "kigali bakery"
    with pytest.raises(LookupError):
        store.rename_workspace(999, "Nowhere")


def test_setting_members_replaces_the_list(store):
    bakery = store.create_workspace("Bakery")
    store.set_members(bakery.id, ["frank", "shema"])

    changed = store.set_members(bakery.id, ["shema", "teta", "teta", " "])

    assert changed.member_ids == ("shema", "teta")
    with pytest.raises(LookupError):
        store.set_members(999, ["frank"])


def test_an_agent_can_be_a_member_of_two_workspaces(store):
    bakery, lending = store.create_workspace("Bakery"), store.create_workspace("Lending")
    store.set_members(bakery.id, ["frank"])
    store.set_members(lending.id, ["frank", "teta"])

    assert [w.name for w in store.workspaces() if "frank" in w.member_ids] == ["Bakery", "Lending"]


def test_a_member_is_not_also_kept_as_a_reader(store):
    bakery = store.create_workspace("Bakery")
    store.set_members(bakery.id, ["frank"])

    assert store.set_readers(bakery.id, ["frank", "teta"]).reader_ids == ("teta",)
    promoted = store.set_members(bakery.id, ["frank", "teta"])
    assert promoted.member_ids == ("frank", "teta") and promoted.reader_ids == ()


def test_a_memory_cannot_be_put_in_a_workspace_that_does_not_exist(store):
    with pytest.raises(ValueError, match="no such Workspace"):
        remember(store, "Orphan", 7)
    bakery = store.create_workspace("Bakery")
    kept = remember(store, "Ovens are serviced in March", bakery.id)
    with pytest.raises(ValueError, match="no such Workspace"):
        store.move(kept.id, layer="workspace", workspace_id=7)

    assert store.get(kept.id).workspace_id == bakery.id


def test_counts_separate_company_workspace_and_today(root):
    times = iter(["2026-11-15T20:00:00Z", "2026-11-15T20:00:01Z", "2026-11-16T14:59:59Z", "2026-11-16T15:00:00Z", "2026-11-16T16:30:00Z"])
    store = BrainStore(root / "joybot", now=lambda: next(times))
    bakery = store.create_workspace("Bakery")
    remember(store, "Recorded the day before", bakery.id)
    remember(store, "Recorded one second before midnight in Seoul", bakery.id)
    remember(store, "Recorded at midnight in Seoul", bakery.id)
    store.record(
        text="The Owner wants one-page reports", layer="company", workspace_id=None,
        recorded_by="owner", stated_by_owner=True, source_kind="owner",
    )

    assert store.counts(today_from="2026-11-16T15:00:00Z") == {"company": 1, "workspace": 3, "new_today": 2}
    store.close()


def test_an_agent_that_loaded_the_brain_is_remembered_as_seen(root):
    times = iter(["2026-11-16T09:00:00Z", "2026-11-16T09:05:00Z", "2026-11-16T09:10:00Z"])
    store = BrainStore(root / "joybot", now=lambda: next(times))

    store.note_seen("frank", 3)
    store.note_seen("default", 4)
    store.note_seen("frank", 4)

    assert store.seen() == {"default": "2026-11-16T09:05:00Z", "frank": "2026-11-16T09:10:00Z"}
    assert store.seen_versions() == {"default": 4, "frank": 4}
    store.close()


def test_a_store_made_before_workspaces_existed_gains_them(root):
    folder = root / "joybot"
    folder.mkdir()
    old = sqlite3.connect(folder / "brain.db", isolation_level=None)
    for statement in store_part._SCHEMA[0]:
        old.execute(statement)
    old.execute("PRAGMA user_version = 1")
    old.execute(
        "INSERT INTO memories (text, layer, workspace_id, recorded_by, stated_by_owner, source_kind, recorded_at)"
        " VALUES ('Kept across the upgrade', 'company', NULL, 'owner', 1, 'owner', '2026-11-16T09:00:00Z')"
    )
    old.close()

    store = BrainStore(folder)

    assert [m.text for m in store.search("upgrade", EVERYTHING)] == ["Kept across the upgrade"]
    assert store.create_workspace("Bakery").name == "Bakery"
    store.close()
