"""`library_state.py`: one answer about an added item, "used by whom, or why not", and the trust, from one reading
(brief 370). Each reason is made in a real folder; the trust says no whenever the answer gives one of the folder's."""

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
    make_item,
    make_skill,
    shelf_folder,
    store,
    trusted,
    workspace_folder,
)

library = part("library")
library_state = part("library_state")

NO_LINK = pytest.mark.skipif(os.name == "nt", reason="making a link needs a right a test does not have on Windows")
NOTHING = {"used_by": [], "why": None, "names": [], "more": 0, "skill": None, "seen": None}


def skills(folder: Path) -> Path:
    return folder / ".agents" / "skills"


def own_skill(folder: Path, name: str, top: str = ".agents") -> None:
    (folder / top / "skills" / name).mkdir(parents=True)
    (folder / top / "skills" / name / "SKILL.md").write_text(SKILL_TEXT.format(name))


def test_a_skill_that_works_names_the_members_who_use_it(lib, workspace_folder):
    lib.add(BAKERY, "plain")
    assert lib.states(BAKERY) == {"plain": {**NOTHING, "used_by": ["frank", "shema"], "skill": ".agents/skills/plain"}}
    assert lib.trusted_folder(BAKERY) == as_trusted(workspace_folder)


@pytest.mark.parametrize("top", [".agents", ".hermes"])
def test_a_skill_beside_the_persons_own_is_used_by_nobody_and_names_it(lib, workspace_folder, top):
    own_skill(workspace_folder, "menu-words", top)
    lib.add(BAKERY, "plain")
    state = lib.states(BAKERY)["plain"]
    assert (state["why"], state["names"], state["more"], state["used_by"]) == ("others", [f"{top}/skills/menu-words"], 0, [])
    assert lib.trusted_folder(BAKERY) is None


def test_many_other_skills_are_counted_and_a_hidden_sign_in_a_name_is_shown(lib, workspace_folder):
    for name in ("a\u202eb", "b", "c", "d", "e"):
        own_skill(workspace_folder, name)
    lib.add(BAKERY, "plain")
    state = lib.states(BAKERY)["plain"]
    assert len(state["names"]) == 3 and state["more"] == 2
    assert state["names"][0] == ".agents/skills/a[U+202E]b"


def test_a_changed_skill_says_so_with_its_hash_and_the_skill_beside_it_names_it(lib, workspace_folder, shelf_folder):
    make_skill(shelf_folder, "log")
    lib.shelf = library.read_shelf(shelf_folder)
    lib.add(BAKERY, "plain")
    lib.add(BAKERY, "log")
    (skills(workspace_folder) / "plain" / "SKILL.md").write_text("mine\n")
    states = lib.states(BAKERY)
    assert states["plain"]["why"] == "changed"
    assert states["plain"]["seen"] == library.skill_digest(skills(workspace_folder) / "plain")
    assert (states["log"]["why"], states["log"]["names"], states["log"]["seen"]) == ("neighbour", ["Plain"], None)
    assert lib.trusted_folder(BAKERY) is None


def test_a_skill_whose_folder_is_gone_says_so(lib, workspace_folder):
    lib.add(BAKERY, "plain")
    shutil.rmtree(workspace_folder / ".agents")
    assert lib.states(BAKERY)["plain"]["why"] == "gone"
    assert lib.trusted_folder(BAKERY) is None


@NO_LINK
@pytest.mark.parametrize("where", [".agents", ".agents/skills", ".agents/skills/plain", ".agents/skills/plain/more"])
def test_a_link_on_the_way_or_inside_cannot_be_checked(lib, workspace_folder, tmp_path, where):
    lib.add(BAKERY, "plain")
    whole = workspace_folder / where
    if whole.exists():
        whole.rename(tmp_path / "moved")
    (tmp_path / "moved").mkdir(exist_ok=True)
    whole.symlink_to(tmp_path / "moved", target_is_directory=True)
    state = lib.states(BAKERY)["plain"]
    assert (state["why"], state["seen"]) == ("unreadable", None)
    assert lib.trusted_folder(BAKERY) is None


@NO_LINK
@pytest.mark.parametrize("where", [".agents", ".agents/skills"])
def test_a_link_that_leads_inside_the_folder_is_still_a_link(lib, workspace_folder, where):
    lib.add(BAKERY, "plain")
    (workspace_folder / where).rename(workspace_folder / "kept")
    (workspace_folder / where).symlink_to(workspace_folder / "kept", target_is_directory=True)
    assert lib.states(BAKERY)["plain"]["why"] == "unreadable"
    assert lib.trusted_folder(BAKERY) is None


def test_a_skill_nobody_foresaw_an_error_in_cannot_be_checked(lib, monkeypatch):
    lib.add(BAKERY, "plain")

    def broken(_skill):
        raise RuntimeError("something nobody foresaw")

    monkeypatch.setattr(library, "skill_digest", broken)
    assert lib.states(BAKERY)["plain"]["why"] == "unreadable"


def test_a_folder_with_no_history_is_trusted_as_before_and_said_to_be_why(lib, workspace_folder):
    """The engine looks for a folder's skills only where the folder holds a `.git`."""
    lib.add(BAKERY, "plain")
    shutil.rmtree(workspace_folder / ".git")
    state = lib.states(BAKERY)["plain"]
    assert (state["why"], state["used_by"]) == ("no-history", [])
    assert lib.trusted_folder(BAKERY) == as_trusted(workspace_folder)


def test_a_workspace_with_no_members_or_no_folder_says_so(lib, store, workspace_folder):
    lib.add(BAKERY, "plain")
    store.set_members(BAKERY, [])
    assert lib.states(BAKERY)["plain"]["why"] == "no-members"
    shutil.rmtree(workspace_folder)
    assert lib.states(BAKERY)["plain"]["why"] == "no-folder"


def test_a_kit_is_told_the_state_of_the_skill_it_brought_and_has_none_of_its_own(lib, workspace_folder):
    lib.add(BAKERY, "shop")
    assert lib.states(BAKERY)["shop"] == {**NOTHING, "used_by": ["frank", "shema"]}
    own_skill(workspace_folder, "menu-words")
    assert lib.states(BAKERY)["shop"]["why"] == "others"


def test_a_kit_whose_skill_was_left_out_for_the_persons_own_says_it_is_not_added(lib, workspace_folder):
    own_skill(workspace_folder, "plain")
    (skills(workspace_folder) / "plain" / "SKILL.md").write_text("his own\n")
    lib.add(BAKERY, "shop")
    state = lib.states(BAKERY)["shop"]
    assert (state["why"], state["names"]) == ("not-added", ["Plain"])


def test_a_design_pack_has_the_state_of_its_skill_and_words_have_none(lib):
    lib.add(BAKERY, "warm")
    lib.add(BAKERY, "shorter")
    states = lib.states(BAKERY)
    assert states["warm"]["skill"] == ".agents/skills/follow-the-design-pack" and states["warm"]["used_by"]
    assert states["shorter"] == NOTHING


def test_an_item_that_is_no_longer_on_the_shelf_still_has_its_state(lib, workspace_folder):
    lib.add(BAKERY, "plain")
    lib.add(BAKERY, "shop")
    states = library.Library(lib._store, library.Shelf({}, [])).states(BAKERY)
    assert states["plain"]["used_by"] == ["frank", "shema"] and states["shop"] == NOTHING


def test_the_shelfs_route_and_the_add_give_the_state(client, workspace_folder):
    assert client.get("/library").json()["states"] == {}
    own_skill(workspace_folder, "menu-words")
    added = client.post("/library/add", json={"workspace_id": BAKERY, "item_id": "plain"}).json()
    assert added["state"]["why"] == "others"
    assert client.get("/library", params={"workspace_id": BAKERY}).json()["states"] == {"plain": added["state"]}
