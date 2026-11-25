"""Rule 2 cannot be switched off by emptying the store (send back 1 of review 194, block 1).

With a Budget reached, the reviewer cut the store to nothing, removed the `joybot` folder, and removed the store's
file and started Joyfillia again: each time the guard, or the next opener, made a new, empty store and every limit
was gone. The witness (`witness.py`) says a store was made, and the guard and every opener hold where it says so."""

from __future__ import annotations

import os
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


# Send back 2 of review 194: this test was "a witness that cannot be read holds". The brief reverses it: a witness a
# power cut left empty or cut short, beside a whole store that carries its id, is mended from the store, and said.
@pytest.mark.parametrize("damage", [b"", b"{not json", b'{"store": "x"}', b"[]"])
def test_a_damaged_witness_beside_a_whole_store_is_mended_and_does_not_hold(world, damage):
    store = store_part.BrainStore(store_folder(world))
    books_part.Books(store).set_setting("x.y", "1")
    store.close()
    witness._file(store_folder(world)).write_bytes(damage)

    assert not blocked(tool("read_file", {"path": "site/a.txt"}, call="m1"))
    seen = witness.read(store_folder(world))
    assert seen.mended and seen.count >= 1


def test_a_mended_witness_still_says_so_after_the_next_write(root):
    folder = root / "joybot"
    store_part.BrainStore(folder).close()
    witness._file(folder).write_bytes(b"")
    store = store_part.BrainStore(folder)
    books_part.Books(store).set_setting("x.y", "1")
    store.close()

    assert witness.read(folder).mended and witness.read(folder).count == 1


def test_a_damaged_witness_beside_a_spent_budget_keeps_the_budget(world):
    reached(world)
    witness._file(store_folder(world)).write_bytes(b"")

    answer = tool("read_file", {"path": "site/a.txt"}, call="m2")
    assert blocked(answer) and not answer["message"].startswith(guard.STORE_NOT_THE_ONE)  # the Budget's words
    assert witness.read(store_folder(world)).mended


def test_a_damaged_witness_with_no_store_holds(world):
    store_part.BrainStore(store_folder(world)).close()
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (store_folder(world) / name).unlink(missing_ok=True)
    witness._file(store_folder(world)).write_bytes(b"")

    held_everywhere(world)
    with pytest.raises(store_part.StoreNotTheOne, match="cannot be read"):
        store_part.BrainStore(store_folder(world))
    assert not (store_folder(world) / "brain.db").exists()  # nothing made in its place


def test_a_damaged_witness_beside_a_store_with_no_id_holds(root):
    folder = root / "joybot"
    store_part.BrainStore(folder).close()
    db = sqlite3.connect(str(folder / "brain.db"))
    with db:
        db.execute("DELETE FROM settings WHERE key LIKE 'joyfillia.store.%'")
    db.close()
    witness._file(folder).write_bytes(b"{")

    with pytest.raises(store_part.StoreNotTheOne):
        store_part.BrainStore(folder)


def test_the_witness_is_flushed_to_the_disk_before_it_replaces_the_old_one(root, monkeypatch):
    folder = root / "joybot"
    store_part.BrainStore(folder).close()
    before = witness.read(folder)
    order = []
    monkeypatch.setattr(witness.os, "fsync", lambda handle: order.append("flushed"))

    def cut(new, path):
        order.append("replaced")
        raise OSError("the power went at the replace")

    monkeypatch.setattr(witness.system, "replace_durably", cut)
    with pytest.raises(OSError):
        witness.write(folder, witness.Seen(before.store, before.made, before.count + 5))

    assert order == ["flushed", "replaced"]
    assert witness.read(folder) == before  # the old witness, whole
    assert [p.name for p in witness.folder().iterdir()] == [witness._file(folder).name]  # no half-written file left


def test_a_witness_that_cannot_be_told_at_an_open_does_not_stop_the_open(root, monkeypatch):
    folder = root / "joybot"
    store = store_part.BrainStore(folder)
    books_part.Books(store).record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p",
                                         tokens={}, cost_usd=0.1)
    store.close()  # the store is ahead of its witness: the next open tells it

    def kept(new, path):
        raise PermissionError(13, "another program has it")

    monkeypatch.setattr(witness.system, "replace_durably", kept)
    monkeypatch.setattr(witness, "TRY_FOR_S", 0.05)
    store_part.BrainStore(folder).close()  # goes; the store may be ahead of its witness

    assert witness.read(folder).count == 0


def test_the_system_replaces_a_witness_whole(tmp_path):
    old, new = tmp_path / "old.json", tmp_path / "new.json"
    old.write_text("old", encoding="utf-8")
    new.write_text("new", encoding="utf-8")

    witness.system.replace_durably(str(new), old)

    assert old.read_text(encoding="utf-8") == "new" and not new.exists()


def test_a_witness_another_program_keeps_is_tried_again_for_a_moment(monkeypatch):
    tries = []

    def kept_twice():
        tries.append(1)
        if len(tries) < 3:
            raise PermissionError(13, "another program has it")
        return "read"

    assert witness._again(kept_twice) == "read" and len(tries) == 3

    def kept():
        raise PermissionError(13, "kept")

    monkeypatch.setattr(witness, "TRY_FOR_S", 0.1)
    with pytest.raises(witness.Busy):
        witness._again(kept)


def test_a_busy_witness_holds_the_call_with_the_words_for_a_moment(world, monkeypatch):
    def busy(folder):
        raise witness.Busy("another program has it")

    monkeypatch.setattr(witness, "read", busy)
    answer = tool("read_file", {"path": "site/a.txt"}, call="b1")

    assert blocked(answer) and answer["message"].startswith(guard.STORE_BUSY)


def _link(link: Path, target: Path) -> None:
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # a junction needs no right an ordinary user lacks
    else:
        link.symlink_to(target, target_is_directory=True)


def test_a_link_put_in_place_of_the_joybot_folder_holds(world, tmp_path):
    reached(world)
    elsewhere = tmp_path / "elsewhere"
    store_folder(world).rename(elsewhere)  # the same store, reached through a link: still cannot be told
    _link(store_folder(world), elsewhere)

    held_everywhere(world)
    with pytest.raises(store_part.StoreNotTheOne, match="leads somewhere else"):
        store_part.BrainStore(store_folder(world))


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
    words = turn()["message"]
    assert "Restarting does not change this" in words
    # Send back 2: no press to start afresh exists yet; the words say what helps instead of offering one.
    assert "only the Owner can" not in words and "report in Health" in words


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


# Send back 2 of review 194: this test was "every spend and setting moves the witness on". The brief reverses it for
# spending: a setting moves it at once, spending at most once a minute in each program, and every open catches up.
def test_a_setting_moves_the_witness_at_once_and_spending_at_most_each_minute(root, monkeypatch):
    folder = root / "joybot"
    store = store_part.BrainStore(folder)
    books = books_part.Books(store)
    books.set_setting("budget.company", "1")
    assert witness.read(folder).count == 1

    books.record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=0.1)
    assert witness.read(folder).count == 1  # within the minute: the store is ahead, which it may be

    monkeypatch.setattr(store_part, "WITNESS_EVERY_S", 0.0)  # a minute later
    books.record_spend(call_id="c2", agent="frank", kind="turn", model="m", provider="p", tokens={}, cost_usd=0.1)
    assert witness.read(folder).count == 3
    store.close()


def test_the_next_open_tells_the_witness_what_was_spent_in_the_minute(root):
    folder = root / "joybot"
    store = store_part.BrainStore(folder)
    books_part.Books(store).record_spend(call_id="c1", agent="frank", kind="turn", model="m", provider="p",
                                         tokens={}, cost_usd=0.1)
    store.close()
    assert witness.read(folder).count == 0

    store_part.BrainStore(folder).close()

    assert witness.read(folder).count == 1


def test_the_witness_folder_is_refused_to_every_tool(world, tmp_path):
    kept = witness._file(store_folder(world))
    for tool_name, args in (("write_file", {"path": str(kept), "content": "{}"}), ("read_file", {"path": str(kept)}),
                            ("terminal", {"command": f'rm -f "{kept}"'}),
                            ("terminal", {"command": f'del "{witness.folder()}"'})):
        assert own.refusal(tool_name, args, data_folder=world["root"], base=str(world["cakes"])) is not None


# ── brief 211: the last faults of review 194 ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("damage", [b"\xff\xfe\x00\x81", b'{"store": "\xff"}'])
def test_a_witness_whose_bytes_are_no_text_is_mended_from_a_whole_store(world, damage):
    """Review 194, round 3, should-fix 4: it held every turn under "Restart Joyfillia" and was never mended."""
    store = store_part.BrainStore(store_folder(world))
    books_part.Books(store).set_setting("x.y", "1")
    store.close()
    witness._file(store_folder(world)).write_bytes(damage)

    assert not blocked(tool("read_file", {"path": "site/a.txt"}, call="t1"))
    assert witness.read(store_folder(world)).mended


def test_a_witness_whose_bytes_are_no_text_beside_no_store_holds_with_what_helps(world):
    store_part.BrainStore(store_folder(world)).close()
    for name in ("brain.db", "brain.db-wal", "brain.db-shm"):
        (store_folder(world) / name).unlink(missing_ok=True)
    witness._file(store_folder(world)).write_bytes(b"\xff\xfe\x81")

    answer = tool("read_file", {"path": "site/a.txt"}, call="t2")
    assert blocked(answer) and answer["message"].startswith(guard.STORE_NOT_THE_ONE)
    assert "Restart Joyfillia" not in answer["message"]
    with pytest.raises(store_part.StoreNotTheOne, match="cannot be read"):
        store_part.BrainStore(store_folder(world))


@pytest.mark.parametrize("copy", ["without the store", "with the store"])
def test_a_link_put_in_place_of_the_data_folder_holds(world, tmp_path, copy):
    """Review 194, round 3, should-fix 6: the data folder swapped for a link got a fresh witness and lost the Budget."""
    reached(world)
    elsewhere = tmp_path / "elsewhere"
    shutil.copytree(world["root"], elsewhere, symlinks=True)
    if copy == "without the store":
        shutil.rmtree(elsewhere / "joybot")
    shutil.rmtree(world["root"])
    _link(world["root"], elsewhere)

    held_everywhere(world)
    with pytest.raises(store_part.StoreNotTheOne, match="leads somewhere else"):
        store_part.BrainStore(store_folder(world))
    assert not (elsewhere / "joybot" / "brain.db").exists() or copy == "with the store"  # nothing made there


def test_a_data_folder_moved_by_a_link_opens_whole_from_its_real_place(world, tmp_path):
    """Known issues, the guard's store: what puts a held link right is the data folder's real place."""
    reached(world)
    elsewhere = tmp_path / "elsewhere"
    world["root"].rename(elsewhere)
    _link(world["root"], elsewhere)
    with pytest.raises(store_part.StoreNotTheOne, match="leads somewhere else"):
        store_part.BrainStore(store_folder(world))

    store = store_part.BrainStore(elsewhere / "joybot")  # the witness is named by the real place: it vouches
    store.close()
    assert witness.read(elsewhere / "joybot").count >= 1
