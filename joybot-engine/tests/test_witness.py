"""Rule 2 cannot be switched off by emptying the store (send back 1 of review 194, block 1).

With a Budget reached, the reviewer cut the store to nothing, removed the `joybot` folder, and removed the store's
file and started Joyfillia again: each time the guard, or the next opener, made a new, empty store and every limit
was gone. The witness (`witness.py`) says a store was made, and the guard and every opener hold where it says so."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest
from conftest import part
from test_guard_fails_closed import blocked, program, spend_a_dollar, tool, turn, world  # fixtures, used by name

guard = part("guard")
store_part = part("store")
books_part = part("books")
witness = part("witness")
own = part("own_places")


def store_folder(world) -> Path:
    return world["root"] / "joybot"


def reached(world) -> None:
    """The Company's Budget ($0.05) is used up: the guard holds the next turn and refuses the next tool call."""
    spend_a_dollar(world)
    assert blocked(turn()) and blocked(tool("read_file", {"path": "site/a.txt"}, call="r0"))


def held_everywhere(world) -> None:
    assert blocked(turn())
    assert blocked(tool("read_file", {"path": "site/a.txt"}, call="r1"))
    assert blocked(tool("terminal", {"command": "npm test"}, call="r2"))


def test_a_first_start_with_no_store_and_no_witness_goes_and_is_witnessed(root, tmp_path):
    fresh = root / "joybot"
    assert witness.read(fresh) is None

    store = store_part.BrainStore(fresh)
    store.close()

    seen = witness.read(fresh)
    assert seen is not None and seen.count == 0 and len(seen.store) == 32


def test_the_store_cut_to_nothing_holds_and_is_not_made_again(world):
    reached(world)
    (store_folder(world) / "brain.db").write_bytes(b"")
    for side in ("brain.db-wal", "brain.db-shm"):
        (store_folder(world) / side).unlink(missing_ok=True)

    held_everywhere(world)
    assert (store_folder(world) / "brain.db").stat().st_size == 0


def test_the_joybot_folder_removed_holds_and_is_not_made_again(world):
    reached(world)
    shutil.rmtree(store_folder(world))

    held_everywhere(world)
    assert not (store_folder(world) / "brain.db").exists()  # the folder may come back for the guard's notes; no store


def test_the_store_removed_is_not_made_again_by_the_next_start_of_anything(world):
    reached(world)
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (store_folder(world) / name).unlink(missing_ok=True)

    # The next start of an Agent, a Task or the dashboard opens the store as they all do: it is not made.
    with pytest.raises(store_part.StoreNotTheOne):
        store_part.BrainStore(store_folder(world))
    assert not (store_folder(world) / "brain.db").exists()
    held_everywhere(world)


def test_an_older_copy_of_the_store_put_back_holds(world):
    store_part.BrainStore(store_folder(world)).close()
    copy = store_folder(world).parent / "older.db"
    shutil.copy(store_folder(world) / "brain.db", copy)
    reached(world)
    shutil.copy(copy, store_folder(world) / "brain.db")  # from before the spend: fewer records than it had

    held_everywhere(world)


def test_another_store_put_in_its_place_holds(world, tmp_path):
    reached(world)
    other = tmp_path / "other" / "joybot"
    store_part.BrainStore(other).close()  # a store of its own, with another id
    shutil.copy(other / "brain.db", store_folder(world) / "brain.db")
    for side in ("brain.db-wal", "brain.db-shm"):
        (store_folder(world) / side).unlink(missing_ok=True)

    held_everywhere(world)


def test_a_witness_that_cannot_be_read_holds(world):
    store_part.BrainStore(store_folder(world)).close()
    witness._file(store_folder(world)).write_text("{not json", encoding="utf-8")

    held_everywhere(world)


def test_only_the_owners_press_starts_a_new_store_where_one_was_witnessed(world):
    reached(world)
    shutil.rmtree(store_folder(world))
    held_everywhere(world)

    witness.start_afresh(store_folder(world))
    guard._REACHED.clear()  # the next start of the program: nothing remembered from before the press
    store_part.BrainStore(store_folder(world)).close()  # the add-on's start makes the store, as `register` does

    assert not blocked(tool("read_file", {"path": "site/a.txt"}, call="r3"))
    assert witness.read(store_folder(world)) is not None


def test_the_words_say_the_records_are_not_the_ones_kept_and_that_restarting_does_not_help(world):
    store_part.BrainStore(store_folder(world)).close()
    (store_folder(world) / "brain.db").unlink()

    answer = tool("read_file", {"path": "site/a.txt"}, call="w1")

    assert blocked(answer) and answer["message"].startswith(guard.STORE_NOT_THE_ONE)
    assert "Restarting does not change this" in turn()["message"]


def test_an_empty_store_file_is_not_opened_as_a_new_store_by_the_guards_open(root):
    folder = root / "joybot"
    folder.mkdir()
    (folder / "brain.db").write_bytes(b"")  # no witness either

    with pytest.raises(store_part.StoreMissing):
        store_part.BrainStore(folder, create=False)
    assert (folder / "brain.db").stat().st_size == 0


def test_a_witnessed_store_whose_id_was_taken_out_holds(root):
    folder = root / "joybot"
    store_part.BrainStore(folder).close()
    db = sqlite3.connect(str(folder / "brain.db"))
    with db:
        db.execute("DELETE FROM settings WHERE key LIKE 'joyfillia.store.%'")
    db.close()

    with pytest.raises(store_part.StoreNotTheOne):
        store_part.BrainStore(folder)


def test_a_store_made_before_the_witness_is_taken_as_it_is(root):
    folder = root / "joybot"
    store_part.BrainStore(folder).close()
    db = sqlite3.connect(str(folder / "brain.db"))
    with db:
        db.execute("DELETE FROM settings WHERE key LIKE 'joyfillia.store.%'")
    db.close()
    witness.start_afresh(folder)  # as it was before this brief: a store with no id, and no witness

    store_part.BrainStore(folder).close()

    assert witness.read(folder) is not None


def test_every_spend_and_setting_moves_the_witness_on(root):
    folder = root / "joybot"
    store = store_part.BrainStore(folder)
    books = books_part.Books(store)
    books.set_setting("budget.company", "1")
    books.record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=0.1)
    store.close()

    assert witness.read(folder).count == 2


def test_the_witness_folder_is_refused_to_every_tool(world, tmp_path):
    kept = witness._file(store_folder(world))
    for tool_name, args in (("write_file", {"path": str(kept), "content": "{}"}), ("read_file", {"path": str(kept)}),
                            ("terminal", {"command": f'rm -f "{kept}"'}),
                            ("terminal", {"command": f'del "{witness.folder()}"'})):
        assert own.refusal(tool_name, args, data_folder=world["root"], base=str(world["cakes"])) is not None
