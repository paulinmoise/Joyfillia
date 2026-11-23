"""A Mission from the box on Home (brief 040; stage 3, design item 10).

The Chief of Staff answers a job for a team with the split layout every Agent already knows, plus the
Workspace it proposes: the app shows a card, and only the Owner's press opens the built dialog. The
dialog's own "Start N workers" is what calls the team door, with the Chief of Staff as Boss and its
own conversation, which is in no Workspace's folder, as the Boss's conversation (ruling a, 040).
"""

from __future__ import annotations

from conftest import part
from test_team_api import (  # the fixtures too
    asked,
    board_tasks,
    cakes,
    client,
    conn,
    copy_names,
    home,
    in_store,
    kb,
    kept_tasks,
    own_git_settings,
)
from test_teams import provider

teams = part("teams")
BrainStore = part("store").BrainStore


def test_the_team_door_takes_the_chief_of_staff_as_boss_from_its_own_conversation(client, home, cakes, kb, conn):
    answer = client.post("/teams", json=asked(lead="default", session_id="the-chief-of-staffs-own-conversation"))
    assert answer.status_code == 200, answer.text

    body = answer.json()
    assert body["mission"]["lead"] == "default"
    assert body["team"]["boss_session"] == "the-chief-of-staffs-own-conversation"
    # The copies are made in the named Workspace's folder, not where the Boss's conversation is.
    assert copy_names(cakes) == ["mission-1-1", "mission-1-2"]
    assert [task.copy for task in kept_tasks(home)] == ["mission-1-1", "mission-1-2"]
    assert len(board_tasks(kb, conn)) == 2


def test_no_mission_exists_until_the_team_door_is_called(client, home, cakes):
    assert client.get("/missions", params={"today_from": "2026-01-01T00:00:00Z"}).json()["missions"] == []
    assert copy_names(cakes) == []


def test_only_the_chief_of_staff_is_taught_to_name_the_workspace_of_a_team(root):
    store = BrainStore(root / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank"])
    store.close()
    (root / "profiles" / "frank").mkdir(parents=True, exist_ok=True)

    chief = provider(root, "default").system_prompt_block()
    frank = provider(root, "frank").system_prompt_block()
    assert teams.HOME_MISSION_BRIEFING in chief and teams.HOME_MISSION_BRIEFING not in frank
    assert "IN:" in teams.HOME_MISSION_BRIEFING and "Nothing starts" in teams.HOME_MISSION_BRIEFING
    assert teams.SPLIT_BRIEFING in chief
