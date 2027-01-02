"""Joyfillia's own record of the folder it made for each Task of a Mission (brief 025).

A Task on the plan may write only its own folder. The board's card names that folder, but a card can be
made by hand (`kanban_create`) naming any folder, another Task's among them. So Joyfillia records, in its
own store, which folder it made for which Task when it makes it, and the guard lets a board Task's turn
on the plan start only in the folder recorded for that very Task.

And the folders themselves (`task_folders.py`, brief 406): where they are, their names, their making, and what is
refused. Every folder is in the test's own home folder (conftest), never the computer's.
"""

from __future__ import annotations

import os
import string
import threading
import unicodedata
from pathlib import Path

import pytest
from conftest import part

board = part("board")
mission_books = part("mission_books")
store_part = part("store")
missions = part("missions")
task_folders = part("task_folders")
agent_folders = part("agent_folders")
low = part("low")


@pytest.fixture
def home(root: Path, monkeypatch) -> Path:
    monkeypatch.setenv("HERMES_HOME", str(root))
    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_TASK"):
        monkeypatch.delenv(name, raising=False)
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


def a_plan():
    plan = {
        "finish_line": "A one-page recommendation with sources.",
        "tasks": [
            {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three suppliers."},
            {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
        ],
        "reviewer": "teta",
    }
    return missions.checked_plan(plan, members={"frank", "shema", "teta"}, lead="default", workspace="Bakery")


def recorded(home: Path, task_id: str) -> str | None:
    store = store_part.BrainStore(home / "joybot")
    try:
        return mission_books.MissionBooks(store).task_folder(task_id)
    finally:
        store.close()


def cards(ids):
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board="joyfillia") as conn:
        return [kanban_db.get_task(conn, one) for one in ids]


# ── the store ────────────────────────────────────────────────────────────────


def test_a_fresh_store_has_the_record_of_task_folders(root):
    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert mission_books.MissionBooks(store).task_folder("t_none") is None
    finally:
        store.close()


def test_a_store_at_13_gains_the_record_and_keeps_what_it_held(root, monkeypatch):
    with monkeypatch.context() as earlier:
        earlier.setattr(store_part, "_SCHEMA", store_part._SCHEMA[:13])
        old = store_part.BrainStore(root / "joybot")
        workspace = old.create_workspace("Bakery")
        assert old.read("PRAGMA user_version") == [(13,)]
        assert old.read("SELECT name FROM sqlite_master WHERE name = 'task_folders'") == []
        old.close()

    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
        assert [found.name for found in store.workspaces()] == ["Bakery"] and store.workspaces()[0].id == workspace.id
        assert mission_books.MissionBooks(store).task_folder("t_made_before") is None
    finally:
        store.close()


def test_a_store_already_at_14_opens_again_unchanged(root):
    store_part.BrainStore(root / "joybot").close()
    store = store_part.BrainStore(root / "joybot")
    try:
        assert store.read("PRAGMA user_version") == [(len(store_part._SCHEMA),)]
    finally:
        store.close()


# ── a Plan's Tasks are recorded as they are made ─────────────────────────────

RAW = {
    "finish_line": "A one-page recommendation with sources.",
    "tasks": [
        {"title": "Find three suppliers", "what": "Search.", "agent": "frank", "finish_line": "Three suppliers."},
        {"title": "Compare the prices", "what": "Compare.", "agent": "shema", "finish_line": "A table.", "after": [1]},
    ],
    "reviewer": "teta",
}


@pytest.fixture
def books(home):
    store = store_part.BrainStore(home / "joybot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["frank", "shema", "teta"])
    yield mission_books.MissionBooks(store)
    store.close()


def test_the_board_gives_back_the_folder_it_made_for_each_task(home):
    ids = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="")

    assert ids is not None and len(ids) == 3
    assert ids.folders == {card.id: card.workspace_path for card in cards(ids)}
    assert len(set(ids.folders.values())) == 3


def test_a_handed_over_plan_records_each_tasks_folder_with_it(home, books):
    mission = books.open("Compare two cake-box suppliers", 1, "default", "")

    answer = books.hand_over(mission.id, RAW, agent="default", session="s1", board=board)

    assert answer.ok, answer.words
    ids = [task.board_id for task in books.tasks(mission.id)]
    folders = [books.task_folder(one) for one in ids]
    assert folders == [card.workspace_path for card in cards(ids)]
    mine = low.missions_place().resolve() / "Mission-1"
    assert [Path(folder) for folder in folders] == [
        mine / "1-Find-three-suppliers", mine / "2-Compare-the-prices", mine / "3-Review"]


def test_a_plan_whose_folders_cannot_be_recorded_leaves_no_task_that_could_run(home, books, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("the store cannot be written")

    monkeypatch.setattr(mission_books, "_record_folders", broken)
    mission = books.open("Compare two cake-box suppliers", 1, "default", "")

    answer = books.hand_over(mission.id, RAW, agent="default", session="s1", board=board)

    assert not answer.ok and books.tasks(mission.id) == []
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board="joyfillia") as conn:
        assert {task.status for task in kanban_db.list_tasks(conn, tenant="mission-1")} <= {"archived"}
    assert not any(low.missions_place().iterdir()), "nor a folder"


# ── the folders themselves (brief 406) ───────────────────────────────────────


@pytest.fixture
def data(tmp_path: Path) -> Path:
    place = tmp_path / "data"
    place.mkdir()
    return place


@pytest.fixture
def labels(monkeypatch) -> list[Path]:
    """The folders labelled for Low, as on Windows, on every system."""
    put: list[Path] = []
    monkeypatch.setattr(agent_folders, "_LABELS", True)
    monkeypatch.setattr(agent_folders, "label_low_held", lambda folder, *, data_folder, identity: put.append(Path(folder)) or True)
    return put


@pytest.fixture
def no_labels(monkeypatch) -> None:
    """A computer that refuses the label."""
    monkeypatch.setattr(agent_folders, "_LABELS", True)
    monkeypatch.setattr(agent_folders, "label_low_held", lambda folder, *, data_folder, identity: False)


def place() -> Path:
    return low.missions_place()


def names(folder: Path) -> list[str]:
    return sorted(one.name for one in folder.iterdir()) if folder.is_dir() else []


def lead_to(link: Path, target: Path) -> None:
    """A junction on Windows, which any program may make; a link elsewhere."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


SENTENCE = "Joyfillia could not make the folder for this Mission's work in {place}, so the Mission was not started."


def test_a_missions_folders_are_in_the_persons_own_folder_by_number_and_title_the_review_last(data, labels):
    made = task_folders.make(5, ["Market and competitor report", "Prices"], data_folder=data)

    mission = place().resolve() / "Mission-5"
    assert made == [str(mission / "1-Market-and-competitor-report"), str(mission / "2-Prices"), str(mission / "3-Review")]
    assert all(Path(one).is_dir() for one in made)


def test_only_a_tasks_folder_is_labelled_never_missions_or_the_missions_own_folder(data, labels):
    """A command at Low can make things in a labelled folder: none beside a Task's own."""
    made = task_folders.make(5, ["Report"], data_folder=data)

    assert labels == [Path(one) for one in made]


def test_every_hand_over_gets_a_mission_folder_of_its_own_and_what_is_there_is_left_alone(data, labels):
    first = task_folders.make(5, ["Report"], data_folder=data)
    (Path(first[0]) / "report.md").write_text("the first round", encoding="utf-8")

    second = task_folders.make(5, ["Report"], data_folder=data)
    third = task_folders.make(5, ["Report"], data_folder=data)

    assert names(place()) == ["Mission-5", "Mission-5-2", "Mission-5-3"]
    assert len({*first, *second, *third}) == 6
    assert (Path(first[0]) / "report.md").read_text(encoding="utf-8") == "the first round"


@pytest.mark.parametrize("title,name", [
    ("Market and competitor report", "1-Market-and-competitor-report"),
    ("../../profiles/frank", "1-profiles-frank"),
    ("..", "1"),
    ("C:\\Windows\\System32", "1-C-Windows-System32"),
    ("\\\\server\\share", "1-server-share"),
    ("con", "1-con"),
    ("nul.txt", "1-nul-txt"),
    ("COM1.", "1-COM1"),
    ("$(whoami) `id` %PATH% $HOME", "1-whoami-id-PATH-HOME"),
    ("a\x00b\nc\td", "1-a-b-c-d"),
    ("REPORT~1", "1-REPORT-1"),
    ("report:stream", "1-report-stream"),
    ("   ", "1"),
    ("Kalkül für Bäcker", "1-Kalkül-für-Bäcker"),
    ("Cafe\u0301", "1-Caf\u00e9"),
    ("नमस्ते", "1-नमस्ते"),
    ("Market - and -- competitors", "1-Market-and-competitors"),
    ("-n --help", "1-n-help"),
    ("x" * 120, "1-" + "x" * 40),
    ("x" * 39 + " y", "1-" + "x" * 39),
])
def test_a_folders_name_keeps_the_words_of_the_title_and_nothing_a_path_or_a_shell_reads(title, name):
    assert task_folders.folder_name(1, title) == name


def test_no_name_made_here_holds_a_sign_a_shell_splits_or_reads_whatever_the_title(data, labels):
    """The engine tells an Agent `cd $HERMES_KANBAN_WORKSPACE`, without quotes: every character there is, between words."""
    for start in range(0, 0x110000, 32):  # few enough at a time that none is lost to the cut at 40
        every = "".join(chr(code) for code in range(start, start + 32))
        name = task_folders.folder_name(3, f"a {every} b")
        assert all(char in "-_" or char.isalnum() or unicodedata.category(char)[0] == "M" for char in name), hex(start)
        assert name.startswith("3-a-") and len(name.split()) == 1, hex(start)
    ascii_kept = {char for code in range(128) for char in task_folders.folder_name(3, f"a{chr(code)}b")}
    assert ascii_kept == set(string.ascii_letters + string.digits + "-_")

    made = [*task_folders.make(5, ["Market and competitor report"], data_folder=data),
            *task_folders.make(5, ["Second round"], data_folder=data)]
    below = [Path(one).relative_to(place().resolve()).as_posix() for one in made]
    assert below == ["Mission-5/1-Market-and-competitor-report", "Mission-5/2-Review",
                     "Mission-5-2/1-Second-round", "Mission-5-2/2-Review"]


def test_titles_that_lose_every_letter_still_get_a_folder_each(data, labels):
    made = task_folders.make(5, ["...", "???"], data_folder=data)

    assert [Path(one).name for one in made] == ["1", "2", "3-Review"]


@pytest.mark.parametrize("at", ["Joyfillia", "Missions"])
def test_nothing_is_made_through_a_link_on_the_way(data, labels, tmp_path, at):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    lead_to(place() if at == "Missions" else place().parent, elsewhere)

    with pytest.raises(missions.NoTaskFolder) as refused:
        task_folders.make(5, ["Report"], data_folder=data)

    assert str(refused.value) == SENTENCE.format(place=place())
    assert names(elsewhere) == [] and labels == []


def test_a_link_at_the_missions_folder_is_passed_over_never_followed(data, labels, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    lead_to(place() / "Mission-5", elsewhere)

    made = task_folders.make(5, ["Report"], data_folder=data)

    assert Path(made[0]).parent == place().resolve() / "Mission-5-2"
    assert names(elsewhere) == []


def test_a_link_put_at_a_tasks_folder_while_it_is_made_is_not_used_and_what_was_made_goes(data, labels, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "theirs.md").write_text("theirs", encoding="utf-8")
    real = agent_folders._make

    def raced(folder: Path) -> None:
        if folder.name == "2-Prices":
            lead_to(folder, elsewhere)
        real(folder)

    monkeypatch.setattr(agent_folders, "_make", raced)

    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report", "Prices"], data_folder=data)

    assert names(elsewhere) == ["theirs.md"]
    assert names(place() / "Mission-5") == ["2-Prices"], "only the link somebody else put there"
    assert [one.name for one in labels] == ["1-Report"]


def test_a_label_that_is_refused_makes_no_mission_and_leaves_no_folder(data, no_labels):
    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report", "Prices"], data_folder=data)

    assert names(place()) == []


def test_a_full_disk_makes_no_mission(data, labels, monkeypatch):
    def full(folder: Path) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(agent_folders, "_make", full)

    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report"], data_folder=data)

    assert labels == []


def test_no_tasks_folder_is_made_in_joyfillias_own_files(labels):
    """A data folder set round the person's own folder, by hand: no Agent may be given a place in it."""
    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report"], data_folder=place().parent)

    assert names(place()) == []


def test_folders_taken_back_go_only_while_they_are_empty(data, labels):
    made = [Path(one) for one in task_folders.make(5, ["Report", "Prices"], data_folder=data)]
    (made[0] / "report.md").write_text("work", encoding="utf-8")

    task_folders.take_back([str(one) for one in made])

    assert names(place() / "Mission-5") == ["1-Report"]
    assert (made[0] / "report.md").read_text(encoding="utf-8") == "work"


def test_a_link_at_a_folder_taken_back_stays_and_what_it_leads_to_stays(data, labels, tmp_path):
    made = [Path(one) for one in task_folders.make(5, ["Report"], data_folder=data)]
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    made[0].rmdir()
    lead_to(made[0], elsewhere)

    task_folders.take_back([str(one) for one in made])

    assert elsewhere.is_dir() and os.path.lexists(made[0])


# ── is this a Task's folder? ─────────────────────────────────────────────────


def test_a_tasks_folder_is_one_right_inside_a_mission_or_in_the_earlier_place(data, labels, tmp_path):
    made = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    earlier = data / "kanban" / "joyfillia-tasks" / "mission-1-0123456789abcdef"

    assert task_folders.is_one(made, data) and task_folders.is_one(earlier, data)
    for other in (made.parent, place(), place().parent, made / "inner", earlier.parent, earlier / "inner",
                  data / "kanban" / "boards" / "joyfillia", data, tmp_path / "Missions" / "Mission-5" / "1-Report",
                  made / ".." / ".." / ".." / "Agents" / "frank"):
        assert not task_folders.is_one(other, data), other


def test_a_link_among_the_tasks_folders_is_what_it_leads_to(data, labels, tmp_path):
    made = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    lead_to(made.parent / "9-Led-away", elsewhere)

    assert not task_folders.is_one(made.parent / "9-Led-away", data)


def test_a_mission_gets_ninety_nine_folders_and_no_more(data, labels):
    """Its first Plan, and one for each time it was sent back or its hand-over failed (review 408: no test held it)."""
    for number in range(1, 99):
        (place() / ("Mission-5" if number == 1 else f"Mission-5-{number}")).mkdir(parents=True)

    last = task_folders.make(5, ["Report"], data_folder=data)
    assert Path(last[0]).parent.name == "Mission-5-99"
    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report"], data_folder=data)
    assert len(names(place())) == 99


def test_a_mission_folder_that_cannot_be_made_is_tried_by_one_name_only(data, labels, monkeypatch):
    """Nothing took the name meanwhile, so no other name would do better (review 408: no test held it)."""
    tried = []
    monkeypatch.setattr(task_folders, "hold", lambda folder, **_: tried.append(folder.name))

    with pytest.raises(missions.NoTaskFolder):
        task_folders.make(5, ["Report"], data_folder=data)

    assert tried == ["Mission-5"]


# ── a folder that became a link (brief 407) ──────────────────────────────────


@pytest.mark.parametrize("at", ["the Task's folder", "the Mission's folder"])
def test_a_recorded_folder_that_became_a_link_is_told_and_one_that_is_its_own_or_gone_is_not(data, labels, tmp_path, at):
    made = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / made.name).mkdir(parents=True)
    assert task_folders.led_away(str(made)) is None
    if at == "the Mission's folder":
        made.parent.rename(tmp_path / "moved away")
        assert task_folders.led_away(str(made)) is None, "gone"
        lead_to(made.parent, elsewhere)
    else:
        made.rmdir()
        assert task_folders.led_away(str(made)) is None, "gone"
        lead_to(made, elsewhere)

    assert task_folders.led_away(str(made)) == (
        f"JoyBot: this Task's folder, {made}, has become a link to another folder, so the Task was not started and nothing "
        "was written. Remove the link, then start the work again from the Mission.")


def test_a_folder_made_before_or_by_hand_is_never_told_to_be_a_link(data, labels, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    earlier = data / "kanban" / "joyfillia-tasks" / "mission-1-0123456789abcdef"
    lead_to(earlier, elsewhere)

    for folder in (None, "", str(earlier), str(elsewhere)):
        assert task_folders.led_away(folder) is None, folder


# ── a folder that is gone when its Task starts ───────────────────────────────


@pytest.mark.parametrize("gone", ["the Task's folder", "the whole Mission's"])
def test_a_recorded_folder_that_is_gone_is_made_and_labelled_again(data, labels, gone):
    made = [Path(one) for one in task_folders.make(5, ["Report"], data_folder=data)]
    for one in made if gone == "the whole Mission's" else made[:1]:
        one.rmdir()
    if gone == "the whole Mission's":
        made[0].parent.rmdir()
    labels.clear()

    task_folders.put_back(str(made[0]), data_folder=data)

    assert made[0].is_dir() and labels == [made[0]]


def test_a_recorded_folder_that_is_there_is_left_as_it_is(data, labels):
    made = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    (made / "report.md").write_text("work", encoding="utf-8")
    labels.clear()

    task_folders.put_back(str(made), data_folder=data)

    assert labels == [] and names(made) == ["report.md"]


@pytest.mark.parametrize("what", ["a file", "a link", "a link to nothing", "a link at the Mission's folder"])
def test_when_something_else_stands_there_nothing_is_made_and_nothing_labelled(data, labels, tmp_path, what):
    made = [Path(one) for one in task_folders.make(5, ["Report"], data_folder=data)]
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    for one in made:
        one.rmdir()
    if what == "a file":
        made[0].write_text("a file", encoding="utf-8")
    elif what == "a link at the Mission's folder":
        made[0].parent.rmdir()
        lead_to(made[0].parent, elsewhere)
    else:
        lead_to(made[0], elsewhere)
        if what == "a link to nothing":
            elsewhere.rmdir()
    labels.clear()

    task_folders.put_back(str(made[0]), data_folder=data)

    assert labels == [] and names(elsewhere) == []
    assert not made[0].is_dir() or what == "a link"


def test_only_a_folder_of_a_mission_is_ever_put_back(data, labels, tmp_path):
    earlier = data / "kanban" / "joyfillia-tasks" / "mission-1-0123456789abcdef"
    real = Path(os.path.realpath(place()))
    for other in (None, "", str(earlier), str(tmp_path / "anywhere"), str(real), str(real / "Mission-5"),
                  str(real / "Mission-5" / "1-Report" / "deeper"), str(real / ".." / "Agents"), "Mission-5/1-Report"):
        task_folders.put_back(other, data_folder=data)

    assert labels == [] and not earlier.exists() and not (tmp_path / "anywhere").exists()
    assert not place().exists() and not (place().parent / "Agents").exists()


# ── before a Mission is opened ───────────────────────────────────────────────


def test_asking_whether_folders_can_be_made_leaves_none_however_often_it_is_asked(data, labels):
    for _ in range(20):
        task_folders.ready([("Cakes", None), ("Bakery", str(data.parent / "Bakery"))], data_folder=data)

    assert names(place()) == [] and len(labels) == 20


def test_asked_by_many_at_once_every_one_is_answered_and_none_is_left(data, labels):
    refused: list[BaseException] = []

    def ask() -> None:
        try:
            task_folders.ready([], data_folder=data)
        except missions.NoTaskFolder as error:
            refused.append(error)

    runs = [threading.Thread(target=ask) for _ in range(12)]
    for run in runs:
        run.start()
    for run in runs:
        run.join(timeout=20)

    assert refused == [] and names(place()) == [] and len(labels) == 12


def test_a_computer_that_refuses_the_label_is_told_so_and_no_folder_is_left(data, no_labels):
    for _ in range(3):
        with pytest.raises(missions.NoTaskFolder) as refused:
            task_folders.ready([], data_folder=data)
        assert str(refused.value) == SENTENCE.format(place=place())

    assert names(place()) == []


def test_a_link_at_the_folder_that_is_asked_with_is_refused_and_not_followed(data, labels, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    lead_to(place() / "Checking", elsewhere)

    with pytest.raises(missions.NoTaskFolder):
        task_folders.ready([], data_folder=data)

    assert labels == [] and elsewhere.is_dir()


@pytest.mark.parametrize("inside", ["", "Mission-5", "Bakery/site"])
def test_a_workspace_in_the_missions_place_lets_no_mission_start_and_is_named(data, labels, inside):
    """One made before the rule: its Agents would work among the Missions' files."""
    with pytest.raises(missions.NoTaskFolder) as refused:
        task_folders.ready([("Cakes", None), ("Bakery", str(place() / inside))], data_folder=data)

    assert str(refused.value) == ("Bakery keeps its files where Missions do their work, so no Mission can start. "
                                  "Move that Workspace to another folder.")
    assert labels == [] and not place().exists()


# ── the hand-over ────────────────────────────────────────────────────────────


def test_a_plan_whose_folders_cannot_be_made_is_not_kept_and_the_boss_is_told_why(home, books, no_labels):
    mission = books.open("Compare two cake-box suppliers", 1, "default", "")

    answer = books.hand_over(mission.id, RAW, agent="default", session="s1", board=board)

    assert not answer.ok
    assert answer.words == SENTENCE.format(place=place()) + " Tell the Owner. Do not do the Tasks yourself."
    assert books.tasks(mission.id) == [] and books.get(mission.id).state == "planning"
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board="joyfillia") as conn:
        assert kanban_db.list_tasks(conn, include_archived=True) == []


def test_a_board_that_breaks_while_the_tasks_are_made_leaves_no_folder(home, labels, monkeypatch):
    from hermes_cli import kanban_db

    def broken(*_args, **_kwargs):
        raise RuntimeError("the disk is full")

    monkeypatch.setattr(kanban_db, "create_task", broken)

    assert board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="") is None
    assert names(place()) == []


def test_a_mission_sent_back_works_in_new_folders_and_keeps_the_first_rounds_files(home, labels):
    first = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="")
    report = Path(first.folders[first[0]]) / "report.md"
    report.write_text("the first round", encoding="utf-8")
    gone = first.folders[first[1]]
    Path(gone).rmdir()

    second = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="", earlier=list(first),
                          earlier_folders=list(first.folders.values()))

    assert {Path(one).parent.name for one in second.folders.values()} == {"Mission-1-2"}
    assert report.read_text(encoding="utf-8") == "the first round"
    for card in cards(second):
        before = [line for line in card.body.splitlines() if "the round before" in line]
        assert before == [f"Files of the round before are in {first.folders[one]}." for one in (first[0], first[2])], card.title


def test_a_plan_after_send_back_hands_the_board_the_folders_recorded_for_the_round_before(home, books, labels):
    given: list[list[str]] = []

    class Watched:
        stop = staticmethod(board.stop)
        take_back = staticmethod(board.take_back)

        @staticmethod
        def create(plan, **fields):
            given.append(list(fields["earlier_folders"]))
            return board.create(plan, **fields)

    mission = books.open("Compare two cake-box suppliers", 1, "default", "")
    assert books.hand_over(mission.id, RAW, agent="default", session="s1", board=Watched).ok
    recorded_first = [books.task_folder(task.board_id) for task in books.tasks(mission.id)]
    books.set_state(mission.id, "for_owner")
    books.owners_call(mission.id, "sent_back")

    assert books.hand_over(mission.id, RAW, agent="default", session="s1", board=Watched).ok
    assert given == [[], recorded_first]


def test_a_mission_sent_back_after_its_folder_was_deleted_is_not_told_its_own_empty_folders_hold_the_round_before(home, labels):
    """Review 408, S3: the new round then gets the names of the round before."""
    first = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="")
    for folder in first.folders.values():
        Path(folder).rmdir()
    (place() / "Mission-1").rmdir()

    second = board.create(a_plan(), mission_id=1, lead="default", lead_session="s1", model="", earlier=list(first),
                          earlier_folders=list(first.folders.values()))

    assert list(second.folders.values()) == list(first.folders.values())
    assert [card.title for card in cards(second) if "the round before" in card.body] == []
