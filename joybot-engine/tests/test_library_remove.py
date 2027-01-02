"""Taking an item off a Workspace (brief 370): only what the Library wrote goes without a word, a changed skill only
with the hash its question was drawn from, and never through a link. Nothing is lost in silence."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest
from conftest import part
from test_library import (
    BAKERY,
    SKILL_TEXT,
    as_trusted,
    client,
    home,
    lib,
    shelf_folder,
    store,
    trusted,
    workspace_folder,
)

library = part("library")
library_state = part("library_state")
system = part("system")
books = part("books")

NO_LINK = pytest.mark.skipif(os.name == "nt", reason="making a link needs a right a test does not have on Windows")
WROTE = SKILL_TEXT.format("plain")


@pytest.fixture
def plain(lib, workspace_folder) -> Path:
    """The skill "plain", added; its folder."""
    lib.add(BAKERY, "plain")
    return workspace_folder / ".agents" / "skills" / "plain"


def change(skill: Path, words: str = "mine\n") -> str:
    (skill / "SKILL.md").write_text(words)
    return library.skill_digest(skill)


def beside(workspace_folder: Path) -> list[str]:
    return sorted(entry.name for entry in (workspace_folder / ".agents").iterdir())


def test_an_unchanged_skill_goes_whole_and_leaves_nothing_beside(lib, plain, workspace_folder):
    assert lib.remove(BAKERY, "plain") is None
    assert not plain.exists() and beside(workspace_folder) == ["skills"]
    assert lib.added(BAKERY) == [] and lib.states(BAKERY) == {}


def test_a_skill_git_wrote_with_other_line_ends_is_no_changed_skill_and_goes_without_a_question(lib, plain, workspace_folder):
    """Where briefs 368 and 370 meet: one rule says what a changed skill is (`skill_record.as_recorded`)."""
    (plain / "SKILL.md").write_bytes((plain / "SKILL.md").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    state = lib.states(BAKERY)["plain"]
    assert (state["why"], state["seen"]) == (None, None) and lib.trusted_folder(BAKERY) == as_trusted(workspace_folder)
    assert lib.judged(BAKERY, workspace_folder)[1] == {"plain": "same"}

    assert lib.remove(BAKERY, "plain") is None
    assert not plain.exists()


def test_a_changed_skill_is_asked_about_and_goes_with_the_hash_the_question_showed(lib, plain):
    now = change(plain)
    with pytest.raises(library.AskFirst) as asked:
        lib.remove(BAKERY, "plain")
    assert asked.value.seen == now
    assert (plain / "SKILL.md").read_text() == "mine\n" and lib.added(BAKERY) == ["plain"]
    lib.remove(BAKERY, "plain", seen=now)
    assert not plain.exists() and lib.added(BAKERY) == []


def test_a_change_made_after_the_question_is_asked_about_again(lib, plain):
    seen = change(plain)
    now = change(plain, "mine, and more\n")
    with pytest.raises(library.AskFirst) as asked:
        lib.remove(BAKERY, "plain", seen=seen)
    assert asked.value.seen == now and (plain / "SKILL.md").read_text() == "mine, and more\n"


def test_a_skill_put_back_as_it_was_goes_whatever_the_question_showed(lib, plain):
    seen = change(plain)
    change(plain, WROTE)
    lib.remove(BAKERY, "plain", seen=seen)
    assert not plain.exists()


@NO_LINK
@pytest.mark.parametrize("where", [".agents", ".agents/skills", ".agents/skills/plain", ".agents/skills/plain/SKILL.md"])
def test_a_link_that_appears_between_the_question_and_the_press_is_refused(lib, plain, workspace_folder, tmp_path, where):
    """What the link leads to holds the very bytes the Library wrote, so only the link itself can stop it."""
    assert lib.states(BAKERY)["plain"]["why"] is None  # the question is drawn
    real = tmp_path / "elsewhere"
    (workspace_folder / where).rename(real)
    (workspace_folder / where).symlink_to(real, target_is_directory=real.is_dir())
    before = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))
    with pytest.raises(ValueError, match="Nothing was removed"):
        lib.remove(BAKERY, "plain")
    assert sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*")) == before
    assert lib.added(BAKERY) == ["plain"]


@NO_LINK
def test_a_link_that_appears_between_the_check_and_the_move_is_put_back(lib, plain, workspace_folder, tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text(WROTE)
    real, calls = library.skill_digest, []

    def swapped_after_the_first_look(skill):
        found = real(skill)
        if not calls:
            plain.rename(tmp_path / "moved")
            plain.symlink_to(outside, target_is_directory=True)
        calls.append(skill)
        return found

    monkeypatch.setattr(library, "skill_digest", swapped_after_the_first_look)
    with pytest.raises(ValueError, match="Nothing was removed"):
        lib.remove(BAKERY, "plain")
    assert (outside / "SKILL.md").read_text() == WROTE and plain.is_symlink()
    assert beside(workspace_folder) == ["skills"] and lib.added(BAKERY) == ["plain"]


@NO_LINK
def test_the_way_swapped_for_a_link_after_the_first_look_deletes_nothing_there(lib, plain, workspace_folder, tmp_path, monkeypatch):
    """`.agents` becomes a link to a folder that holds the very same skill: only the second look at the way sees it."""
    outside, real, calls = tmp_path / "outside", library.skill_digest, []
    shutil.copytree(workspace_folder / ".agents", outside)

    def swapped(skill):
        found = real(skill)
        if not calls:
            (workspace_folder / ".agents").rename(tmp_path / "moved")
            (workspace_folder / ".agents").symlink_to(outside, target_is_directory=True)
        calls.append(skill)
        return found

    monkeypatch.setattr(library, "skill_digest", swapped)
    with pytest.raises(ValueError, match="Nothing was removed"):
        lib.remove(BAKERY, "plain")
    assert (outside / "skills" / "plain" / "SKILL.md").read_text() == WROTE
    assert (tmp_path / "moved" / "skills" / "plain" / "SKILL.md").read_text() == WROTE


@NO_LINK
def test_what_the_first_look_refuses_is_not_even_moved(lib, plain, workspace_folder, tmp_path, monkeypatch):
    def moved(_source, _target):
        raise AssertionError("moved")

    monkeypatch.setattr(library_state.os, "rename", moved)
    change(plain)
    with pytest.raises(library.AskFirst):
        lib.remove(BAKERY, "plain")
    change(plain, WROTE)
    monkeypatch.undo()
    (workspace_folder / ".agents").rename(tmp_path / "moved")
    (workspace_folder / ".agents").symlink_to(tmp_path / "moved", target_is_directory=True)
    monkeypatch.setattr(library_state.os, "rename", moved)
    with pytest.raises(ValueError, match=r"Nothing was removed\. \.agents/skills holds a link"):
        lib.remove(BAKERY, "plain")


def write_after_the_first_look(monkeypatch, plain: Path):
    real, calls = library.skill_digest, []

    def look(skill):
        found = real(skill)
        if not calls:
            (plain / "SKILL.md").write_text("written in the last moment\n")
        calls.append(skill)
        return found

    monkeypatch.setattr(library, "skill_digest", look)


def test_words_written_between_the_check_and_the_move_come_back_and_are_asked_about(lib, plain, workspace_folder, monkeypatch):
    write_after_the_first_look(monkeypatch, plain)
    with pytest.raises(library.AskFirst):
        lib.remove(BAKERY, "plain")
    assert (plain / "SKILL.md").read_text() == "written in the last moment\n"
    assert beside(workspace_folder) == ["skills"] and lib.added(BAKERY) == ["plain"]


def test_what_cannot_be_moved_back_is_said_with_its_place(lib, plain, workspace_folder, monkeypatch):
    write_after_the_first_look(monkeypatch, plain)
    real = os.rename

    def once(source, target):
        if Path(target) == plain:
            raise PermissionError("held")
        real(source, target)

    monkeypatch.setattr(library_state.os, "rename", once)
    with pytest.raises(ValueError) as refused:
        lib.remove(BAKERY, "plain")
    [aside] = [name for name in beside(workspace_folder) if name != "skills"]
    assert f".agents/{aside}" in str(refused.value) and "Nothing was deleted" in str(refused.value)
    assert (workspace_folder / ".agents" / aside / "SKILL.md").read_text() == "written in the last moment\n"
    assert lib.added(BAKERY) == ["plain"]


def test_a_folder_made_again_in_its_place_is_not_written_over(lib, plain, workspace_folder, monkeypatch):
    """The skill was moved, someone made its folder again, and the moved one must go back: both are kept."""
    write_after_the_first_look(monkeypatch, plain)
    real = os.rename

    def made_again(source, target):
        real(source, target)
        if Path(source) == plain:
            plain.mkdir()

    monkeypatch.setattr(library_state.os, "rename", made_again)
    with pytest.raises(ValueError, match="Nothing was deleted"):
        lib.remove(BAKERY, "plain")
    [aside] = [name for name in beside(workspace_folder) if name != "skills"]
    assert (workspace_folder / ".agents" / aside / "SKILL.md").exists() and plain.is_dir()


def test_a_skill_that_cannot_be_moved_stays_with_its_mark(lib, plain, monkeypatch):
    def held(_source, _target):
        raise PermissionError("open in another program")

    monkeypatch.setattr(library_state.os, "rename", held)
    with pytest.raises(ValueError, match=r"Nothing was removed\. \.agents/skills/plain could not be moved"):
        lib.remove(BAKERY, "plain")
    assert (plain / "SKILL.md").read_text() == WROTE and lib.added(BAKERY) == ["plain"]


def test_what_could_not_be_deleted_whole_is_said_with_its_place(lib, plain, workspace_folder, monkeypatch):
    def stuck(_path):
        raise OSError("held")

    monkeypatch.setattr(system, "remove_tree", stuck)
    left = lib.remove(BAKERY, "plain")
    [aside] = [name for name in beside(workspace_folder) if name != "skills"]
    assert left == f".agents/{aside}"
    assert not plain.exists() and lib.added(BAKERY) == []


def test_a_skill_that_cannot_be_read_whole_is_not_removed(lib, plain):
    with open(plain / "big.png", "wb") as big:
        big.truncate(library.MAX_FILE + 1)
    with pytest.raises(ValueError, match="Nothing was removed"):
        lib.remove(BAKERY, "plain")
    assert (plain / "big.png").exists() and lib.added(BAKERY) == ["plain"]


def test_a_skill_whose_folder_is_gone_only_loses_its_mark(lib, plain, workspace_folder):
    (plain / "SKILL.md").unlink()
    plain.rmdir()
    assert lib.remove(BAKERY, "plain") is None
    assert lib.added(BAKERY) == []


def test_after_a_remove_a_change_to_the_skill_added_again_is_told_anew(lib, store, plain):
    """The Owner is told once for each state the Library recorded (`skill_use.py`): a remove forgets it was told."""
    told = books.Books(store)
    key = books.SKILL_TOLD_KEY.format(workspace=BAKERY, skill="plain")
    told.set_setting(key, "what was recorded")

    lib.remove(BAKERY, "plain")

    assert told.setting(key) is None


def test_a_workspace_whose_folder_cannot_be_found_keeps_the_mark(lib, plain, workspace_folder, tmp_path):
    workspace_folder.rename(tmp_path / "away")
    with pytest.raises(ValueError, match="Nothing was removed"):
        lib.remove(BAKERY, "plain")
    assert lib.added(BAKERY) == ["plain"]


def test_removing_the_changed_skill_gives_the_others_their_trust_back(lib, home, plain, workspace_folder):
    lib.add(BAKERY, "warm")
    seen = change(plain)
    lib.trust(home)
    assert trusted(home, "frank") == []
    lib.remove(BAKERY, "plain", seen=seen)
    lib.trust(home)
    assert trusted(home, "frank") == [as_trusted(workspace_folder)]


# ── a design pack that is replaced ──────────────────────────────────────────


def test_replacing_a_pack_whose_skill_was_changed_says_so_and_needs_its_hash(lib, workspace_folder):
    lib.add(BAKERY, "warm")
    skill = workspace_folder / ".agents" / "skills" / "follow-the-design-pack"
    with pytest.raises(library.AskFirst) as plain_question:
        lib.add(BAKERY, "calm")
    assert "changed" not in str(plain_question.value) and plain_question.value.seen is None
    now = change(skill)
    for replace in (False, True, "another hash"):
        with pytest.raises(library.AskFirst) as asked:
            lib.add(BAKERY, "calm", replace=replace)
        assert "Its skill was changed after it was added, and the changes go too." in str(asked.value)
        assert asked.value.seen == now
    assert (skill / "SKILL.md").read_text() == "mine\n" and lib.added(BAKERY) == ["warm"]
    lib.add(BAKERY, "calm", replace=now)
    assert "grey" in (skill / "SKILL.md").read_text() and lib.added(BAKERY) == ["calm"]


# ── the doors ───────────────────────────────────────────────────────────────


def test_the_door_asks_about_a_changed_skill_and_removes_it_with_what_was_seen(client, home, workspace_folder):
    body = {"workspace_id": BAKERY, "item_id": "plain"}
    client.post("/library/add", json=body)
    change(workspace_folder / ".agents" / "skills" / "plain")
    asked = client.post("/library/remove", json=body)
    seen = client.get("/library", params={"workspace_id": BAKERY}).json()["states"]["plain"]["seen"]
    assert asked.status_code == 409 and asked.json() == {"detail": asked.json()["detail"], "seen": seen} and seen
    assert client.post("/library/remove", json={**body, "seen": 7}).status_code == 422
    done = client.post("/library/remove", json={**body, "seen": seen})
    assert done.status_code == 200 and done.json()["left"] is None
    assert client.get("/library", params={"workspace_id": BAKERY}).json()["added"] == []


def test_the_door_replaces_a_changed_pack_only_with_what_was_seen(client, workspace_folder):
    client.post("/library/add", json={"workspace_id": BAKERY, "item_id": "warm"})
    change(workspace_folder / ".agents" / "skills" / "follow-the-design-pack")
    body = {"workspace_id": BAKERY, "item_id": "calm", "replace": True}
    asked = client.post("/library/add", json=body)
    assert asked.status_code == 409 and asked.json()["seen"]
    assert client.post("/library/add", json={**body, "seen": asked.json()["seen"]}).status_code == 200


# ── adding again after a removal ────────────────────────────────────────────


def look_of(workspace_folder: Path, name: str) -> Path:
    return workspace_folder / "design-pack" / name


def test_the_next_design_pack_replaces_the_files_of_one_that_was_taken_off(lib, workspace_folder):
    lib.add(BAKERY, "warm")
    lib.remove(BAKERY, "warm")
    assert look_of(workspace_folder, "Design.md").read_text() == "# orange\n"  # they stay until then
    added = lib.add(BAKERY, "calm")
    assert look_of(workspace_folder, "Design.md").read_text() == "# grey\n"
    assert look_of(workspace_folder, "style.css").read_text() == "body { color: grey; }\n"
    assert (added.kept, added.skipped, added.replaced) == ([], [], None)


def test_what_was_changed_deleted_or_his_own_since_the_removal_is_left_as_it_is(lib, workspace_folder):
    look_of(workspace_folder, "").mkdir()
    look_of(workspace_folder, "style.css").write_text("his own\n")
    lib.add(BAKERY, "warm")
    lib.remove(BAKERY, "warm")
    look_of(workspace_folder, "Design.md").write_text("# orange, changed by him\n")
    look_of(workspace_folder, "logo.svg").write_text("his logo\n")
    added = lib.add(BAKERY, "calm")
    assert look_of(workspace_folder, "Design.md").read_text() == "# orange, changed by him\n"
    assert look_of(workspace_folder, "style.css").read_text() == "his own\n"
    assert look_of(workspace_folder, "logo.svg").read_text() == "his logo\n"
    assert added.kept == ["design-pack/Design.md", "design-pack/style.css"]
    assert added.yours == ["design-pack/style.css"]


def test_a_file_he_deleted_after_the_removal_is_not_spoken_of(lib, workspace_folder):
    lib.add(BAKERY, "warm")
    lib.remove(BAKERY, "warm")
    look_of(workspace_folder, "Design.md").unlink()
    added = lib.add(BAKERY, "calm")
    assert added.kept == [] and look_of(workspace_folder, "Design.md").read_text() == "# grey\n"


def test_the_same_pack_added_again_is_whole_and_replaced_as_ever(lib, workspace_folder):
    lib.add(BAKERY, "warm")
    lib.remove(BAKERY, "warm")
    assert lib.add(BAKERY, "warm").copied == ["design-pack/Design.md", "design-pack/style.css"]
    assert lib.add(BAKERY, "calm", replace=True).kept == []


def test_only_a_design_pack_takes_the_place_of_the_one_taken_off(lib, workspace_folder):
    lib.add(BAKERY, "warm")
    lib.remove(BAKERY, "warm")
    lib.add(BAKERY, "shop")
    assert look_of(workspace_folder, "Design.md").read_text() == "# orange\n"


def test_a_kits_files_are_his_from_the_removal_on(lib, workspace_folder):
    lib.add(BAKERY, "shop")
    lib.remove(BAKERY, "shop")
    again = lib.add(BAKERY, "shop")
    assert again.copied == [] and sorted(again.skipped) == ["notes/Products.md", "site/index.html"]


def test_a_file_that_could_not_be_taken_away_is_told_apart_from_one_that_was_changed(lib, workspace_folder, monkeypatch):
    lib.add(BAKERY, "warm")
    look_of(workspace_folder, "Design.md").write_text("changed\n")
    monkeypatch.setattr(library, "unlink_inside", lambda *_: False)
    added = lib.add(BAKERY, "calm", replace=True)
    assert added.kept == ["design-pack/Design.md", "design-pack/style.css"]
    assert (added.yours, added.stuck) == ([], ["design-pack/style.css"])


def test_a_prompt_that_is_already_saved_is_not_saved_twice(lib, store):
    saved = part("prompts").Prompts(store)
    lib.add(BAKERY, "shorter")
    lib.remove(BAKERY, "shorter")
    assert lib.add(BAKERY, "shorter").prompts == []
    assert [p.name for p in saved.prompts(BAKERY)] == ["Make it shorter"]
    lib.remove(BAKERY, "shorter")
    saved.rename(saved.prompts(BAKERY)[0].id, "Half")
    assert lib.add(BAKERY, "shorter").prompts == ["Make it shorter"]  # another name is another prompt


def test_a_prompt_already_saved_takes_no_place_of_the_fifty(lib, store):
    saved = part("prompts").Prompts(store)
    lib.add(BAKERY, "shorter")
    lib.remove(BAKERY, "shorter")
    for at in range(len(saved.prompts(BAKERY)), library.MAX_PROMPTS):
        saved.save(BAKERY, f"Prompt {at}", "Words.")
    assert lib.add(BAKERY, "shorter").already is False
    assert len(saved.prompts(BAKERY)) == library.MAX_PROMPTS
