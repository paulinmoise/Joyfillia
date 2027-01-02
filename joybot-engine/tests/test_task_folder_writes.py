"""The whole way of a Mission's file (brief 406): a Plan is handed over, the Agent of a Task writes its report in the
folder it starts in, names it, and the next Task and the reviewer read it. And what that folder opens to nobody.

The real board of the engine in a throwaway data folder, moved along by the engine's own functions, and the guard as
the engine asks it: through the hooks `register` gives (`test_guard_hooks.py`). A line is judged and never run, but for
the last test, where a program at Low really writes (Windows).
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import part
from test_guard_hooks import engine, q, world  # fixtures: the guard as the engine loads it, and a person's computer
from test_low import PYTHON, _label, _low, plain_tmp, windows_only
from test_plan_board_task import TASK, _junction, its_books, put_card, record_folder, server, turn  # a Task on the plan

board = part("board")
low = part("low")
own = part("own_places")
plan = part("plan")
task_folders = part("task_folders")
MissionBooks = part("mission_books").MissionBooks

PLAN = {
    "finish_line": "A report on the market with sources.",
    "tasks": [
        {"title": "Market and competitor report", "what": "Write it.", "agent": "frank", "finish_line": "A report."},
        {"title": "Prices", "what": "Compare them.", "agent": "hana", "finish_line": "A table.", "after": [1]},
    ],
    "reviewer": "ivan",
}
REPORT = "report/market-report.md"


# ── an Agent on a key ─────────────────────────────────────────────────────────


@pytest.fixture
def mission(world, engine, monkeypatch) -> SimpleNamespace:
    """Mission 1 of the Bakery, handed over to the real board by gina, its Boss. `start` does what the engine does when
    it starts a Task, `finish` what it does when the Task's Agent says it is done."""
    from hermes_cli import kanban_db, kanban_db_workspace
    from hermes_cli.kanban_db_connect import connect_closing

    for name in ("HERMES_KANBAN_HOME", "HERMES_KANBAN_DB", "HERMES_KANBAN_ATTACHMENTS_ROOT", "HERMES_KANBAN_WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(world.root))
    monkeypatch.setenv("HERMES_KANBAN_BOARD", "joyfillia")
    for agent in ("frank", "gina", "hana", "ivan"):
        (world.root / "profiles" / agent / "config.yaml").write_text("")
    with world.books() as books:
        kept = MissionBooks(books.store)
        one = kept.open("Look at the market", world.workspace.id, "gina", "")
        answer = kept.hand_over(one.id, PLAN, agent="gina", session="lead-1", board=board)
        assert answer.ok, answer.words
        ids = [task.board_id for task in kept.tasks(one.id)]

    def start(number: int) -> Path:
        with connect_closing(board="joyfillia") as conn:
            card = kanban_db.claim_task(conn, ids[number])
            assert card is not None, "the Task was not ready to start"
            engine.run("kanban_task_claimed", task_id=ids[number], board="joyfillia", assignee=card.assignee, run_id=1)
            folder = kanban_db_workspace.resolve_workspace(card, board="joyfillia")
        world.agent(card.assignee)
        world.in_task(ids[number])
        world.stand(folder)
        monkeypatch.setenv("HERMES_KANBAN_WORKSPACE", str(folder))
        return Path(folder)

    def finish(number: int, files: list[str]) -> None:
        with connect_closing(board="joyfillia") as conn:
            run = kanban_db.get_task(conn, ids[number]).current_run_id
            assert kanban_db.complete_task(conn, ids[number], summary="Done.", metadata={"artifacts": files}, expected_run_id=run)

    def told(number: int) -> str:
        with connect_closing(board="joyfillia") as conn:
            return kanban_db.build_worker_context(conn, ids[number])

    return SimpleNamespace(ids=ids, start=start, finish=finish, told=told)


@pytest.mark.parametrize("name", ["by its whole path", "by a short name"])
def test_the_report_of_a_task_is_written_named_and_read_by_the_next_task_and_the_reviewer(mission, engine, name):
    folder = mission.start(0)
    report = folder / REPORT

    for path in (REPORT, str(report)):
        assert engine.tool("write_file", {"path": path, "content": "# The market\n"}).kind == "go", path
    for command in (f"mkdir -p report && printf 'x' > {REPORT}", f"printf 'x' > {q(report.as_posix())}",
                    f"cd $HERMES_KANBAN_WORKSPACE && printf 'x' > {REPORT}",
                    "printf 'x' > $HERMES_KANBAN_WORKSPACE/report.md", "cd $HERMES_KANBAN_WORKSPACE", f"cat {REPORT}", "ls"):
        assert engine.tool("terminal", {"command": command}).kind == "go", command
    report.parent.mkdir()
    report.write_text("# The market\n", encoding="utf-8")
    named = str(report) if name == "by its whole path" else REPORT
    assert engine.tool("kanban_complete", {"summary": "Done.", "artifacts": [named]}).kind == "go"
    mission.finish(0, [named])

    for later, files in ((1, []), (2, None)):
        mission.start(later)
        told = mission.told(later).replace("\\\\", "\\")
        assert named in told and f"Task 1's files are in {folder}." in told.splitlines()
        assert engine.tool("read_file", {"path": str(report)}).kind == "go"
        assert engine.tool("terminal", {"command": f"cat {q(report.as_posix())}"}).kind == "go"
        if files is not None:
            mission.finish(later, files)

    kept = board.states(mission.ids)[mission.ids[0]].files
    assert [Path(one).read_text(encoding="utf-8") for one in kept] == ["# The market\n"], "and the Mission page offers it"


def test_a_tasks_folder_opens_no_way_back_into_joyfillias_own_files(mission, world, engine):
    folder = mission.start(0)
    store = world.store_folder / "brain.db"
    keys = world.root / "profiles" / "hana" / ".env"
    _junction(folder / "led", world.store_folder)
    climbs = [os.path.relpath(store, folder), os.path.relpath(keys, folder), str(store), str(folder / "led" / "brain.db"),
              "led/brain.db"]

    for path in climbs:
        line = path.replace("\\", "/")
        assert engine.tool("write_file", {"path": path, "content": "x"}).kind == "refuse", path
        assert engine.tool("terminal", {"command": f"printf 'x' > {q(line)}"}).kind == "refuse", path


def test_a_folder_deleted_before_its_task_starts_is_there_again_and_can_be_written(mission, engine):
    with_folder = mission.start(0)
    mission.finish(0, [])
    gone = with_folder.parent / "2-Prices"
    gone.rmdir()

    folder = mission.start(1)

    assert folder == gone and folder.is_dir()
    assert engine.tool("write_file", {"path": "prices.md", "content": "x"}).kind == "go"


def test_a_card_made_by_hand_naming_a_place_among_the_missions_gets_no_file_of_it_kept(mission):
    """A Task made with `kanban_create` may name any folder: `Missions` whole, or a Mission's own folder."""
    from hermes_cli import kanban_db
    from hermes_cli.kanban_db_connect import connect_closing

    folder = mission.start(0)
    (folder / "report.md").write_text("theirs", encoding="utf-8")
    with connect_closing(board="joyfillia") as conn:
        for named in (low.missions_place(), folder.parent, folder.parent.parent.parent):
            one = kanban_db.create_task(conn, title="By hand", assignee="hana", workspace_kind="dir",
                                        workspace_path=str(named), board="joyfillia")
            run = kanban_db.claim_task(conn, one).current_run_id
            assert kanban_db.complete_task(conn, one, summary="Done.", expected_run_id=run,
                                           metadata={"artifacts": [str(folder / "report.md")]})
            assert board.states([one])[one].files == (), named


# ── who writes in a Task's folder (brief 407) ─────────────────────────────────

THEIRS = ("belongs to a Mission's Task, and only the Agent at work on that Task changes it. Read it with the file tools if "
          "you need it, and write in your own folder.")
ON_WINDOWS = os.name == "nt"


def _changes(place: Path, named: str | None = None) -> list[tuple[str, dict]]:
    """Every road by which an Agent changes `prices.md` in `place`, or `place` itself; `named`: the file as written."""
    file = named or str(place / "prices.md")
    line, folder = q(file.replace("\\", "/")), q(file.replace("\\", "/").rpartition("/")[0])
    patch = f"*** Begin Patch\n*** Update File: {file}\n@@\n-a\n+b\n*** End Patch"
    return [
        ("write_file", {"path": file, "content": "x"}),
        ("patch", {"mode": "replace", "path": file, "old_string": "a", "new_string": "b"}),
        ("patch", {"mode": "patch", "patch": patch}),
        *(("terminal", {"command": command}) for command in (
            f"printf 'x' > {line}", f"printf 'x' >> {line}", f"cp mine.md {line}", f"cp mine.md {folder}/", f"mv mine.md {line}",
            f"mv {line} mine.md", f"rm {line}", f"rm -rf {folder}", f"sed -i s/a/b/ {line}", f"git -C {folder} commit -am x",
            f"tee {line} < mine.md", f"touch {line}", f"bash -c 'printf x > {line}'",
            f"cd {folder} && printf 'x' > prices.md")),
    ]


def _not_refused(engine, calls: list[tuple[str, dict]]) -> list[tuple[str, dict, object]]:
    """The calls that were not refused in the words of brief 407, with what each was answered."""
    answers = [(tool, args, engine.tool(tool, args)) for tool, args in calls]
    return [(tool, args, (said.kind, said.message)) for tool, args, said in answers
            if said.kind != "refuse" or THEIRS not in (said.message or "")]


def _places(mission, world) -> dict[str, Path]:
    """The places among the Missions that are not the first Task's folder, with a file in each."""
    folder = mission.start(0)
    found = {
        "another Task's folder": folder.parent / "2-Prices",
        "another Mission's Task": Path(task_folders.make(9, ["Prices"], data_folder=world.root)[0]),
        "the Mission's own folder": folder.parent,
        "Missions itself": folder.parent.parent,
    }
    for place in (folder, *found.values()):
        (place / "prices.md").write_text("a\n", encoding="utf-8")
    (folder / "mine.md").write_text("mine\n", encoding="utf-8")
    return found


WHERE = ["another Task's folder", "another Mission's Task", "the Mission's own folder", "Missions itself"]


@pytest.mark.parametrize("where", WHERE)
def test_a_task_changes_nothing_among_the_missions_but_its_own_folder(mission, world, engine, where):
    place = _places(mission, world)[where]

    assert _not_refused(engine, _changes(place)) == []


@pytest.mark.parametrize("where", ["its own Task's folder, now done", *WHERE])
def test_in_a_conversation_no_agent_changes_a_missions_files_not_even_the_one_that_made_them(mission, world, engine, monkeypatch, where):
    places = _places(mission, world)
    places["its own Task's folder, now done"] = places["another Task's folder"].parent / "1-Market-and-competitor-report"
    mission.finish(0, [])
    monkeypatch.delenv("HERMES_KANBAN_TASK")
    world.stand(world.home)

    for agent in ("frank", "gina"):
        world.agent(agent)
        assert _not_refused(engine, _changes(places[where])) == [], agent


@pytest.mark.parametrize("spelled", ["a climb", "a climb after a folder", "through a link", "through the variable",
                                     "in capitals", "a short name", "as Git Bash writes it"])
def test_no_spelling_of_another_tasks_file_is_written(mission, world, engine, spelled):
    other = _places(mission, world)["another Task's folder"]
    folder = other.parent / "1-Market-and-competitor-report"
    if spelled in ("in capitals", "a short name", "as Git Bash writes it") and not ON_WINDOWS:
        pytest.skip("only Windows reads this as the same file")
    if spelled == "through a link":
        _junction(folder / "led", other)
    named = {
        "a climb": "../2-Prices/prices.md", "a climb after a folder": "report/../../2-Prices/prices.md",
        "through a link": "led/prices.md", "through the variable": "$HERMES_KANBAN_WORKSPACE/../2-Prices/prices.md",
        "in capitals": str(other / "prices.md").upper(), "a short name": _short(other) + "\\prices.md",
        "as Git Bash writes it": f"/{other.drive[:1].lower()}{other.as_posix()[2:]}/prices.md",
    }[spelled]
    calls = _changes(other, named)
    if spelled in ("through the variable", "as Git Bash writes it"):  # a shell's spelling: a file tool reads it as a name
        calls = [call for call in calls if call[0] == "terminal"]
    if spelled == "through a link":  # `rm -rf led` takes the link away, which is the Task's own
        calls = [call for call in calls if "rm -rf" not in str(call[1])]

    assert _not_refused(engine, calls) == []


def _short(folder: Path) -> str:
    """The folder by Windows's short names, or as it is where there are none."""
    if not ON_WINDOWS:
        return str(folder)
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    return buffer.value if ctypes.windll.kernel32.GetShortPathNameW(str(folder), buffer, 32768) else str(folder)


@pytest.mark.parametrize("at", ["the Task at work", "a conversation"])
def test_every_agent_reads_a_missions_files_and_copies_from_them(mission, world, engine, monkeypatch, at):
    other = _places(mission, world)["another Task's folder"]
    if at == "a conversation":
        monkeypatch.delenv("HERMES_KANBAN_TASK")
        world.agent("gina")
        world.stand(world.home)
    file, line = str(other / "prices.md"), q((other / "prices.md").as_posix())
    calls = [
        ("read_file", {"path": file}), ("search_files", {"pattern": "a", "path": str(other)}),
        ("image_generate", {"prompt": "the same in blue", "image_url": str(other / "cake.png")}),
        *(("terminal", {"command": command}) for command in (
            f"cat {line}", f"cp {line} mine.md", f"cp -r {q(other.as_posix())} theirs", f"grep -rn a {q(other.as_posix())}",
            f"sort {line} > mine.md", f"sort < {line} > mine.md", f"wc -l {line}", f"head -5 {line} | tee mine.md",
            f"sed 's/a/b/' {line} > mine.md", f"awk '{{print $1}}' {line}", f"diff mine.md {line}", f"ls -la {q(other.as_posix())}",
            f"git -C {q(other.as_posix())} log", f"tar czf mine.tgz {q(other.as_posix())}", f"cd {q(other.as_posix())} && ls")),
    ]
    if at == "the Task at work":  # a reviewer names what it read when it finishes
        calls.append(("kanban_complete", {"summary": "Done.", "artifacts": [file]}))

    assert [(args, said.message) for tool, args in calls if (said := engine.tool(tool, args)).kind != "go"] == []


@pytest.mark.parametrize("command", [
    "python -c \"print(open('{file}').read())\"", "node -e \"console.log(require('fs').readFileSync('{file}', 'utf8'))\"",
])
@pytest.mark.parametrize("named", ["by its whole path", "by a climb"])
def test_code_that_names_another_tasks_file_is_refused_even_when_it_only_reads(mission, world, engine, command, named):
    """The one reading that is refused (the orchestrator's ruling on review 413, F2): nobody can tell whether code only
    reads, and a file written by code is the road this rule closes. The words name the file tools, which read it."""
    other = _places(mission, world)["another Task's folder"]
    file = (other / "prices.md").as_posix() if named == "by its whole path" else "../2-Prices/prices.md"

    assert _not_refused(engine, [("terminal", {"command": command.format(file=file)})]) == []
    assert engine.tool("read_file", {"path": str(other / "prices.md")}).kind == "go"


def test_a_line_that_takes_another_tasks_files_one_by_one_is_refused(mission, world, engine):
    _places(mission, world)

    assert _not_refused(engine, [("terminal", {"command": command}) for command in (
        "for f in ../2-Prices/*; do rm \"$f\"; done", "ls ../2-Prices/* | xargs rm", "find ../2-Prices -delete")]) == []


def test_a_line_there_is_no_time_to_read_is_refused_and_never_let_through(mission, world, monkeypatch):
    """Review 413, N1. Asked of the rule itself: through the hooks an earlier reading runs out of the same time first."""
    _places(mission, world)

    def ask() -> str | None:
        return own.task_verdict("terminal", {"command": "ls"}, base=str(world.home), resolve=None, own=None)

    assert ask() is None

    monkeypatch.setattr(own, "WALK_S", -1.0)

    assert ask() == own.NOT_CHECKED


UNFINISHED = {
    "its told start leads there": "echo x > {other}/$(date +%F).md",
    "a climb leads there": "echo x > ../2-Prices/$(date +%F).md",
    "Missions, after a variable nobody set": 'echo x > "$NOT_SET_407/Missions/Mission-1/2-Prices/x.md"',
    "a Mission's folder, after what a command prints": 'rm "$(cat where.txt)/Mission-1/2-Prices/prices.md"',
    "a Mission's second folder, after a home nobody knows": "cp mine.md ~nobody-407/Joyfillia/Missions/Mission-1-2/x.md",
    "handed to a program that is not read through": "flock lock rm {other}/prices.md",
}


@pytest.mark.parametrize("what", UNFINISHED)
def test_a_line_that_cannot_be_read_to_its_end_and_names_a_place_among_the_missions_is_refused(mission, world, engine, what):
    """The orchestrator's ruling of 2 January 2027. A home nobody knows is refused by an earlier rule, in its own words."""
    other = _places(mission, world)["another Task's folder"]

    said = engine.tool("terminal", {"command": UNFINISHED[what].format(other=other.as_posix())})

    assert said.kind == "refuse" and (THEIRS in said.message or "a home nobody knows" in what), said.message


@pytest.mark.parametrize("command", [
    'echo x > "$(cat where.txt)/x.md"', 'echo x > "$NOT_SET_407/x.md"', 'rm "$(cat where.txt)"', "cp mine.md ~nobody-407/x.md",
    "flock lock make", "git some-alias", 'python -c "import os; open(os.path.join(os.path.expanduser(\'~\'), n)).read()"',
    'echo x > "$HERMES_KANBAN_WORKSPACE/$(date +%F).md"', 'echo x > "report-$(date +%F).md"', "for f in *.md; do rm \"$f\"; done",
])
def test_a_line_that_cannot_be_read_to_its_end_and_names_no_mission_is_answered_as_before(mission, world, engine, monkeypatch, command):
    _places(mission, world)

    said = engine.tool("terminal", {"command": command})
    monkeypatch.setattr(own, "task_verdict", lambda *args, **more: None)
    before = engine.tool("terminal", {"command": command})

    assert (said.kind, said.message) == (before.kind, before.message)


def test_the_folders_above_missions_are_not_taken_away_or_unpacked_into(mission, world, engine, monkeypatch):
    joyfillia = low.missions_place().parent
    mission.start(0)
    for command in (f"rm -rf {q(joyfillia.as_posix())}", f"mv {q(joyfillia.as_posix())} gone", "rm -rf ../../..",
                    f"tar xf pack.tar -C {q(joyfillia.as_posix())}"):
        assert _not_refused(engine, [("terminal", {"command": command})]) == [], command
    assert engine.tool("terminal", {"command": f"cp mine.md {q(joyfillia.as_posix())}/"}).kind == "go", "one file beside them"


# ── a Task's folder that became a link (review 408, N7) ───────────────────────


def _lead_away(mission, folder: Path, at: str, to: Path) -> None:
    """What a program at Low can do with its own emptied folder; or somebody with the Mission's."""
    if at == "the Task's folder":
        folder.rmdir()
        _junction(folder, to)
    else:
        folder.parent.rename(to.parent / "moved away")
        (to / folder.name).mkdir(exist_ok=True)
        _junction(folder.parent, to)


@pytest.mark.parametrize("at, to", [("the Task's folder", "another Task's folder"), ("the Task's folder", "a folder elsewhere"),
                                    ("the Mission's folder", "a folder elsewhere")])
def test_a_task_on_a_key_whose_folder_became_a_link_is_stopped_in_words_and_writes_nothing(mission, world, engine, at, to):
    folder = mission.start(0)
    _lead_away(mission, folder, at, folder.parent / "2-Prices" if to == "another Task's folder" else world.out)
    words = (f"JoyBot: this Task's folder, {folder}, has become a link to another folder, so the Task was not started and "
             "nothing was written. Remove the link, then start the work again from the Mission.")

    answers = engine.run("pre_llm_call", session_id="s_407", task_id="", turn_id="t_407", user_message="Go on", model="m",
                         is_first_turn=True, conversation_history=[])

    assert {"action": "block", "message": words} in answers
    for tool, args in [("write_file", {"path": "x.md", "content": "x"}), ("write_file", {"path": str(folder / "x.md"), "content": "x"}),
                       ("terminal", {"command": "echo x > x.md"}), ("terminal", {"command": "make"})]:
        said = engine.tool(tool, args)
        assert (said.kind, said.message) == ("refuse", words), args
    assert engine.tool("kanban_block", {"reason": "My folder is a link."}).kind == "go", "it may still say it is stuck"


def test_a_task_whose_folder_is_its_own_starts_its_turn(mission, engine):
    mission.start(0)

    answers = engine.run("pre_llm_call", session_id="s_407", task_id="", turn_id="t_407", user_message="Go on", model="m",
                         is_first_turn=True, conversation_history=[])

    assert not [one for one in answers if isinstance(one, dict) and one.get("action") == "block"]


# ── an Agent on the plan: the wall of brief 025, at the new place ─────────────


@pytest.fixture
def mine(turn, monkeypatch) -> Path:
    """The folder made for keza's Task `t_mine`, recorded, with its card."""
    folder = Path(task_folders.make(1, ["Report", "Prices"], data_folder=turn._folder().parent)[0])
    record_folder(turn._folder(), "t_mine", folder)
    put_card(monkeypatch, "t_mine", kind="dir", path=str(folder))
    monkeypatch.setenv(TASK, "t_mine")
    return folder


def _starts(turn, books, monkeypatch, task: str) -> str | None:
    monkeypatch.setenv(TASK, task)
    return turn._plan_run("keza", task, {}, books)


def test_a_task_on_the_plan_starts_in_the_folder_made_for_it(turn, its_books, monkeypatch, mine):
    assert _starts(turn, its_books, monkeypatch, "t_mine") is None


@pytest.mark.parametrize("where", ["another Task's folder", "the Mission's folder", "Missions itself", "Joyfillia itself",
                                   "deeper inside", "an Agent's own folder", "through another folder and back"])
def test_a_card_made_by_hand_naming_a_folder_there_does_not_start(turn, its_books, monkeypatch, mine, where):
    place = low.missions_place().resolve()
    folder = {
        "another Task's folder": mine, "the Mission's folder": mine.parent, "Missions itself": place,
        "Joyfillia itself": place.parent, "deeper inside": mine / "inner",
        "an Agent's own folder": place.parent / "Agents" / "frank",
        "through another folder and back": mine.parent / "2-Prices" / ".." / mine.name,
    }[where]
    folder.mkdir(parents=True, exist_ok=True)
    put_card(monkeypatch, "t_by_hand", kind="dir", path=str(folder))

    assert _starts(turn, its_books, monkeypatch, "t_by_hand") == plan.NOT_OWN_FOLDER


@pytest.mark.parametrize("where", ["the Mission's folder", "deeper inside", "anywhere"])
def test_a_record_alone_opens_no_folder_that_is_not_a_tasks_folder(turn, its_books, monkeypatch, mine, tmp_path, where):
    """Record and card agree, and the place is still asked."""
    folder = {"the Mission's folder": mine.parent, "deeper inside": mine / "inner", "anywhere": tmp_path / "anywhere"}[where]
    folder.mkdir(exist_ok=True)
    record_folder(turn._folder(), "t_odd", folder)
    put_card(monkeypatch, "t_odd", kind="dir", path=str(folder))

    assert _starts(turn, its_books, monkeypatch, "t_odd") == plan.NOT_OWN_FOLDER


def test_a_card_that_names_another_folder_than_the_record_does_not_start(turn, its_books, monkeypatch, mine):
    record_folder(turn._folder(), "t_moved", mine.parent / "2-Prices")
    put_card(monkeypatch, "t_moved", kind="dir", path=str(mine))

    assert _starts(turn, its_books, monkeypatch, "t_moved") == plan.NOT_OWN_FOLDER


@pytest.mark.parametrize("at", ["the Task's folder", "the Mission's folder"])
def test_a_folder_that_became_a_link_does_not_start(turn, its_books, monkeypatch, mine, tmp_path, at):
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / mine.name).mkdir(parents=True)
    if at == "the Task's folder":
        mine.rmdir()
        _junction(mine, elsewhere)
    else:
        mine.parent.rename(tmp_path / "moved away")
        _junction(mine.parent, elsewhere)

    assert _starts(turn, its_books, monkeypatch, "t_mine") == plan.NOT_OWN_FOLDER


def test_a_record_that_became_a_link_to_the_folder_its_card_names_does_not_start(turn, its_books, monkeypatch, mine):
    """Review 408: the card names another Task's real folder, and the Task's own recorded one is a junction to it. Record
    and card lead to one place, and it is a Task's folder: only the record's own link says it is not this Task's."""
    other = mine.parent / "2-Prices"
    mine.rmdir()
    _junction(mine, other)
    put_card(monkeypatch, "t_led", kind="dir", path=str(other))
    record_folder(turn._folder(), "t_led", mine)

    assert _starts(turn, its_books, monkeypatch, "t_led") == plan.NOT_OWN_FOLDER


def test_on_the_plan_a_folder_that_became_a_link_is_said_in_words_before_the_turn(turn, its_books, monkeypatch, mine, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    mine.rmdir()
    _junction(mine, elsewhere)

    answer = turn.before_turn(session_id="s_407", model="gpt-5.5", user_message="Go on")

    assert answer["action"] == "block" and answer["message"].startswith(f"JoyBot: this Task's folder, {mine}, has become a link")


def test_without_the_records_no_folder_there_starts(turn, monkeypatch, mine):
    assert _starts(turn, None, monkeypatch, "t_mine") == plan.NOT_OWN_FOLDER


# ── a real program at Low (Windows) ───────────────────────────────────────────


@windows_only
def test_a_low_program_writes_its_tasks_folder_and_cannot_move_it_or_write_beside_it(plain_tmp, monkeypatch):
    data = plain_tmp / "data"
    data.mkdir()
    monkeypatch.setattr(low, "agents_place", lambda: plain_tmp / "home" / "Joyfillia" / "Agents")
    (plain_tmp / "home").mkdir()
    folder = Path(task_folders.make(5, ["Report"], data_folder=data)[0])
    assert "Low" in _label(folder) and "Low" not in _label(folder.parent) + _label(folder.parent.parent)

    script = (
        "import os, sys\n"
        "def attempt(name, work):\n"
        "    try:\n"
        "        work(); print(name, 'done')\n"
        "    except OSError:\n"
        "        print(name, 'refused')\n"
        "mine, data = sys.argv[1], sys.argv[2]\n"
        "def report():\n"
        "    os.mkdir(mine + '/report'); open(mine + '/report/market-report.md', 'w').write('# The market')\n"
        "attempt('report', report)\n"
        "attempt('beside', lambda: os.mkdir(mine + '/../4-Mine'))\n"
        "attempt('above', lambda: os.mkdir(mine + '/../../Mission-6'))\n"
        "attempt('data', lambda: open(data + '/x.txt', 'w').write('x'))\n"
        "attempt('rename', lambda: os.rename(mine, mine + ' moved'))\n"
    )
    said = _low(PYTHON, "-c", script, str(folder), str(data))

    assert said.stdout.split("\n")[:5] == ["report done", "beside refused", "above refused", "data refused", "rename refused"], (
        said.stdout + said.stderr[-300:])
    assert (folder / "report" / "market-report.md").read_text(encoding="utf-8") == "# The market"
