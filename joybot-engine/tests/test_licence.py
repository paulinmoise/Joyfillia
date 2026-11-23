"""Free's limits, held in the add-on (stage 7, phase 3a): the one module that answers "may", and the doors that ask it.

The limits are read back from the table in docs/product/free-and-pro.md, so the code cannot drift from it.
Against a real (temporary) store; the team doors reuse the team tests' real git and board.
"""

from __future__ import annotations

import re
import threading
from pathlib import Path

import pytest
from conftest import part
from test_mission_api import load_api, serve

# The team doors' own fixtures: a Workspace with a folder, git, and a task board, all temporary.
from test_team_api import WORKERS, asked, cakes, home as team_home, own_git_settings

licence = part("licence")
store_part = part("store")
books_part = part("books")

FREE_AND_PRO = Path(__file__).resolve().parents[2] / "docs" / "product" / "free-and-pro.md"

WORKSPACES_ON_FREE = "On Free, you can have 3 Workspaces. Get Pro for more."
SESSIONS_ON_FREE = "On Free, a Workspace has 5 open Sessions. Close one, or get Pro."
WORKERS_ON_FREE = "On Free, a team is a Boss with 3 workers. Start fewer, or get Pro."
AGENTS_ON_FREE = "On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more."
AGENTS_ON_PRO = "Pro has up to 100 Agents."

TODAY = "2026-11-23T00:00:00Z"


# ── the limits are the table's ───────────────────────────────────────────────


def table_row(label: str) -> tuple[str, str]:
    """A row of the Free and Pro table: its Free cell and its Pro cell."""
    for line in FREE_AND_PRO.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] == label:
            return cells[1], cells[2]
    raise AssertionError(f"No row {label!r} in the Free and Pro table.")


def first_number(cell: str) -> int | None:
    found = re.search(r"\d+", cell)
    return int(found.group()) if found else None


def test_the_limits_are_those_of_the_free_and_pro_table():
    assert first_number(table_row("Workspaces")[0]) == licence.FREE.workspaces == 3
    assert first_number(table_row("Open Sessions in each Workspace")[0]) == licence.FREE.sessions == 5
    # "1 Boss with 3 workers": the number after "with".
    assert first_number(table_row("A team at work")[0].split("with")[1]) == licence.FREE.workers == 3
    free_agents, pro_agents = table_row("JoyBot Agents (the standing staff)")
    assert first_number(free_agents) == licence.FREE.agents == 4
    assert first_number(pro_agents) == licence.PRO.agents == 100
    # Everything else on Pro has no limit.
    for label in ("Workspaces", "Open Sessions in each Workspace", "A team at work"):
        assert table_row(label)[1] == "no limit"
    assert (licence.PRO.workspaces, licence.PRO.sessions, licence.PRO.workers) == (None, None, None)


# ── the module's answers ─────────────────────────────────────────────────────


@pytest.fixture
def free(tmp_path):
    store = store_part.BrainStore(tmp_path / "joybot")
    yield licence.Licence(books_part.Books(store))
    store.close()


@pytest.fixture
def pro(tmp_path):
    store = store_part.BrainStore(tmp_path / "joybot")
    books = books_part.Books(store)
    books.set_setting(licence.PRO_KEY, "1")
    yield licence.Licence(books)
    store.close()


@pytest.mark.parametrize(
    ("kind", "within", "at_limit", "sentence"),
    [
        ("workspaces", 2, 3, WORKSPACES_ON_FREE),
        ("sessions", 4, 5, SESSIONS_ON_FREE),
        ("agents", 3, 4, AGENTS_ON_FREE),
    ],
)
def test_on_free_one_more_is_refused_at_the_limit_with_its_sentence(free, kind, within, at_limit, sentence):
    assert free.is_pro() is False
    assert free.may(kind, within).may is True
    assert free.may(kind, within).sentence is None
    refused = free.may(kind, at_limit)
    assert (refused.may, refused.sentence) == (False, sentence)
    assert free.may(kind, at_limit + 7).may is False  # over the limit (Pro ended): still only more is refused


def test_on_free_a_team_may_start_three_workers_and_not_four(free):
    assert free.may("workers", 0, adding=3).may is True
    refused = free.may("workers", 0, adding=4)
    assert (refused.may, refused.sentence) == (False, WORKERS_ON_FREE)


def test_with_pro_there_is_no_limit_but_a_hundred_agents(pro):
    assert pro.is_pro() is True
    for kind in ("workspaces", "sessions"):
        assert pro.may(kind, 10_000).may is True
    assert pro.may("workers", 0, adding=6).may is True
    assert pro.may("agents", 99).may is True
    refused = pro.may("agents", 100)
    assert (refused.may, refused.sentence) == (False, AGENTS_ON_PRO)


@pytest.mark.parametrize("kept", [None, "", "0", "yes", "true", "1 ", "pro"])
def test_only_one_exact_value_means_pro(tmp_path, kept):
    store = store_part.BrainStore(tmp_path / "joybot")
    books = books_part.Books(store)
    if kept is not None:
        books.set_setting(licence.PRO_KEY, kept)
    assert licence.Licence(books).is_pro() is False
    store.close()


def test_a_kind_nobody_knows_is_a_mistake_not_a_yes(free):
    with pytest.raises(ValueError):
        free.may("computers", 0)
    with pytest.raises(ValueError):
        free.may("workspaces", -1)
    with pytest.raises(ValueError):
        free.may("workers", 0, adding=0)


# ── the doors /workspaces and /teams ─────────────────────────────────────────


@pytest.fixture
def data(root, monkeypatch) -> Path:
    """An empty data folder with the Chief of Staff and three more Agents hired, and no Workspace."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


@pytest.fixture
def api(data):
    return serve(load_api("licence_api_under_test"))


def in_store(root: Path, work):
    store = store_part.BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def make_workspaces(root: Path, how_many: int, *, pro: bool = False) -> None:
    def work(store):
        for number in range(how_many):
            store.create_workspace(f"Workspace {number}")
        if pro:
            books_part.Books(store).set_setting(licence.PRO_KEY, "1")

    in_store(root, work)


def set_pro(root: Path, on: bool) -> None:
    in_store(root, lambda store: books_part.Books(store).set_setting(licence.PRO_KEY, "1" if on else None))


def workspace_names(api) -> list[str]:
    return [one["name"] for one in api.get("/summary", params={"today_from": TODAY}).json()["workspaces"]]


def test_the_fourth_workspace_is_refused_at_its_door_on_free_with_its_sentence(api, data):
    for name in ("One", "Two", "Three"):
        assert api.post("/workspaces", json={"name": name}).status_code == 200

    refused = api.post("/workspaces", json={"name": "Four"})

    assert (refused.status_code, refused.json()["detail"]) == (402, WORKSPACES_ON_FREE)
    assert workspace_names(api) == ["One", "Two", "Three"]


def test_with_pro_a_fourth_workspace_is_made(api, data):
    make_workspaces(data, 3, pro=True)
    assert api.post("/workspaces", json={"name": "Four"}).status_code == 200
    assert len(workspace_names(api)) == 4


def test_with_eleven_workspaces_and_pro_ended_all_eleven_open_and_a_twelfth_is_refused(api, data):
    make_workspaces(data, 11, pro=True)
    set_pro(data, False)

    assert len(workspace_names(api)) == 11  # nothing hidden, nothing deleted
    one = api.patch("/workspaces/5", json={"name": "Still mine"})  # what exists still works
    assert one.status_code == 200 and one.json()["workspace"]["name"] == "Still mine"
    refused = api.post("/workspaces", json={"name": "Twelve"})
    assert (refused.status_code, refused.json()["detail"]) == (402, WORKSPACES_ON_FREE)
    assert len(workspace_names(api)) == 11


def test_two_workspaces_made_at_once_on_free_never_pass_the_limit(api, data):
    make_workspaces(data, 2)
    answers = []

    def make(name):
        answers.append(api.post("/workspaces", json={"name": name}).status_code)

    threads = [threading.Thread(target=make, args=(f"Race {n}",)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(answers) == [200, 402, 402, 402]
    assert len(workspace_names(api)) == 3


def test_a_refused_workspace_for_another_reason_keeps_its_own_words(api, data):
    """A mistake in what was asked is still a 422 with its own sentence, not the licence's."""
    answer = api.post("/workspaces", json={"name": "Bad", "tint": 5})
    assert answer.status_code == 422


@pytest.fixture
def team_client(team_home):
    with serve(load_api("licence_team_api_under_test")) as started:
        yield started


def more_workers() -> list[dict]:
    return [*WORKERS, {"agent": "zola", "job": "The delivery page", "effort": "through"}]


def three_workers(data: Path) -> list[dict]:
    """Three workers who are Members of Workspace 1 (the Boss is teta)."""
    in_store(data, lambda store: store.set_members(1, ["frank", "shema", "teta", "zola"]))
    return more_workers()


def test_a_team_of_three_workers_starts_on_free(team_client, team_home, cakes):
    answer = team_client.post("/teams", json=asked(workers=three_workers(team_home)))
    assert answer.status_code == 200, answer.text
    assert len(answer.json()["team"]["workers"]) == 3


def test_the_second_teams_fourth_worker_is_refused_with_its_sentence_and_nothing_is_made(team_client, team_home, cakes):
    first = team_client.post("/teams", json=asked(workers=three_workers(team_home)))
    assert first.status_code == 200, first.text
    four = [*more_workers(), {"agent": "extra", "job": "One too many", "effort": "quickly"}]

    refused = team_client.post("/teams", json=asked(workers=four, session_id="second-boss"))

    assert (refused.status_code, refused.json()["detail"]) == (402, WORKERS_ON_FREE)
    assert not (cakes / ".worktrees" / "mission-2-1").exists()
    only = team_client.get("/missions", params={"today_from": TODAY}).json()["missions"]
    assert len(only) == 1


def test_with_pro_a_fourth_worker_passes_the_licence(team_client, team_home, cakes):
    """Pro lifts the limit; the engine's own rule of six workers is not Pro's to lift."""
    (team_home / "profiles" / "kito").mkdir(parents=True)
    (team_home / "profiles" / "kito" / "config.yaml").write_text("")
    in_store(team_home, lambda store: store.set_members(1, ["frank", "shema", "teta", "zola", "kito"]))
    set_pro(team_home, True)
    four = [*more_workers(), {"agent": "kito", "job": "The map page", "effort": "quickly"}]

    answer = team_client.post("/teams", json=asked(workers=four))

    assert answer.status_code == 200, answer.text
    assert len(answer.json()["team"]["workers"]) == 4


# ── the door /licence ────────────────────────────────────────────────────────


def test_licence_gives_the_counts_and_the_answers_on_free(api, data):
    make_workspaces(data, 2)

    answer = api.get("/licence").json()

    assert answer["pro"] is False
    assert answer["workspaces"] == {"used": 2, "limit": 3, "may": True, "sentence": None}
    # Three Agents in profiles and the Chief of Staff, whose folder is the data folder itself.
    assert answer["agents"] == {"used": 4, "limit": 4, "may": False, "sentence": AGENTS_ON_FREE}
    # Not asked about: no count, and no "no".
    assert answer["sessions"] == {"used": None, "limit": 5, "may": True, "sentence": None}
    assert answer["workers"] == {"used": None, "limit": 3, "may": True, "sentence": None}


def test_licence_says_no_to_the_sixth_open_session(api, data):
    one = api.get("/licence", params={"open_sessions": 5}).json()["sessions"]
    assert one == {"used": 5, "limit": 5, "may": False, "sentence": SESSIONS_ON_FREE}
    fifth = api.get("/licence", params={"open_sessions": 4}).json()["sessions"]
    assert fifth["may"] is True and fifth["sentence"] is None


def test_licence_says_no_to_a_fourth_worker(api, data):
    four = api.get("/licence", params={"workers": 4}).json()["workers"]
    assert four == {"used": 4, "limit": 3, "may": False, "sentence": WORKERS_ON_FREE}
    assert api.get("/licence", params={"workers": 3}).json()["workers"]["may"] is True


def test_licence_says_no_to_the_fifth_agent(api, data):
    (data / "profiles" / "vera").mkdir(parents=True)
    (data / "profiles" / "vera" / "config.yaml").write_text("")
    # Four exist now (the Chief of Staff and three) plus this one: five.
    assert api.get("/licence").json()["agents"] == {"used": 5, "limit": 4, "may": False, "sentence": AGENTS_ON_FREE}


def test_licence_with_pro_has_no_limit(api, data):
    make_workspaces(data, 12, pro=True)

    answer = api.get("/licence", params={"open_sessions": 40, "workers": 6}).json()

    assert answer["pro"] is True
    assert answer["workspaces"] == {"used": 12, "limit": None, "may": True, "sentence": None}
    assert answer["sessions"] == {"used": 40, "limit": None, "may": True, "sentence": None}
    assert answer["workers"] == {"used": 6, "limit": None, "may": True, "sentence": None}
    assert answer["agents"] == {"used": 4, "limit": 100, "may": True, "sentence": None}


def test_licence_with_pro_ended_counts_what_exists_and_refuses_only_more(api, data):
    make_workspaces(data, 11, pro=True)
    set_pro(data, False)

    answer = api.get("/licence").json()

    assert answer["pro"] is False
    assert answer["workspaces"] == {"used": 11, "limit": 3, "may": False, "sentence": WORKSPACES_ON_FREE}


@pytest.mark.parametrize("params", [{"open_sessions": -1}, {"open_sessions": "many"}, {"workers": 0},
                                    {"workers": 7}, {"open_sessions": 10**9}, {"workers": "3; DROP TABLE"}])
def test_licence_refuses_a_count_that_is_not_a_count(api, data, params):
    assert api.get("/licence", params=params).status_code == 422


def test_licence_changes_nothing(api, data):
    make_workspaces(data, 1)
    before = api.get("/licence").json()
    api.get("/licence", params={"open_sessions": 2, "workers": 2})
    assert api.get("/licence").json() == before
    assert workspace_names(api) == ["Workspace 0"]


def test_nothing_in_a_licence_answer_is_a_name_a_path_or_a_key(api, data):
    in_store(data, lambda store: store.create_workspace("Secret Client Plan", folder=None))
    text = api.get("/licence").text
    assert "Secret" not in text and str(data) not in text


def test_licence_takes_as_many_workers_as_the_engine_allows_in_a_team_and_no_more(api, data):
    most = part("teams").MOST_WORKERS
    assert api.get("/licence", params={"workers": most}).status_code == 200
    assert api.get("/licence", params={"workers": most + 1}).status_code == 422


def test_more_workers_than_the_engine_allows_keep_the_engines_own_words_on_free(team_client, team_home, cakes):
    seven = [{"agent": f"a{n}", "job": "Help", "effort": "hard"} for n in range(7)]
    refused = team_client.post("/teams", json=asked(workers=seven))
    assert refused.status_code == 422 and "6" in refused.json()["detail"]
