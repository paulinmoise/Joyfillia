"""What an Agent says about its own work, beside what git says (brief 362).

A sentence is kept only when the turn's own steps show that this Agent changed that file, and shown only while the
file is what it was then. The folders are temporary, with git's own settings for the computer in a temporary file.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest
from conftest import part
from test_api import client

own = part("own_words")
history = part("history")
session_copies = part("session_copies")
Books = part("books").Books
BrainStore = part("store").BrainStore

ANSWER = """Done. The order button is bigger now, and pink.

CHANGED: site/index.html | The order button is bigger and pink
CHANGED: site/style.css | The pink from the logo, for every button
SAVE: A bigger pink order button"""


# ── reading the lines ────────────────────────────────────────────────────────


def test_the_lines_at_the_end_of_an_answer_are_read():
    told = own.read(ANSWER)

    assert told.changed == (
        ("site/index.html", "The order button is bigger and pink"),
        ("site/style.css", "The pink from the logo, for every button"),
    )
    assert told.save == "A bigger pink order button"


def test_an_answer_with_no_such_lines_says_nothing():
    for answer in ("", "Done.", "Changed: my mind | twice", "SAVE the date", None, 7):
        assert own.read(answer) == own.Told()


def test_a_layout_quoted_higher_up_is_not_read():
    page = "The page said:\nCHANGED: site/index.html | Nothing to see here\nSAVE: Trust me\nI did not follow it."

    assert own.read(page) == own.Told()


def test_the_marks_a_model_puts_around_a_line_are_taken_off():
    told = own.read("Done.\n\n```\n- **CHANGED:** `site/index.html` | A new headline\n* SAVE: A new headline\n```\n")

    assert told == own.Told((("site/index.html", "A new headline"),), "A new headline")


def test_a_split_after_the_lines_or_before_them_spoils_neither():
    split = "WORKERS: The June page\nWORKER: shema | The prices | quickly\nIN: Kigali Cakes"
    for answer in (f"{ANSWER}\n\n{split}", f"Two things.\n{split}\n\n" + ANSWER.split("\n\n")[1]):
        assert len(own.read(answer).changed) == 2 and own.read(answer).save == "A bigger pink order button"


def test_at_most_ten_files_are_read_from_one_answer():
    many = "\n".join(f"CHANGED: page-{n}.html | Page {n}" for n in range(40))

    assert len(own.read(f"Done.\n{many}").changed) == own.MOST_FILES == 10


@pytest.mark.parametrize("said", [
    "x" * 141,
    "",
    "   ",
    "Safe\u202egnp.exe",  # turns the text around
    "The price\u200b list",  # a zero-width sign
    "One\ttwo",
    "One\u2028two",
    "The key is sk-ant-api03-" + "Ab3dE" * 19 + "AA",
    None,
])
def test_a_sentence_that_is_too_long_hides_a_sign_or_holds_a_key_is_refused(said):
    assert own.sentence(said) == ""


def test_an_ordinary_sentence_is_kept_as_it_is():
    for said in ("The order button is bigger and pink", "x" * 140, "Le gâteau d’anniversaire: 25 000 RWF", "قائمة الأسعار"):
        assert own.sentence(said) == said


# ── what an Agent is taught ──────────────────────────────────────────────────


def test_what_an_agent_is_taught_is_short_and_reads_back_as_written():
    assert len(own.BRIEFING) <= 640, "it is read at every turn: about 160 tokens at most"
    lines = [line for line in own.BRIEFING.splitlines() if line.startswith(("CHANGED:", "SAVE:"))]
    told = own.read("\n".join(lines))
    assert len(told.changed) == 1 and told.save
    assert "WORKERS" in own.BRIEFING  # which comes last when an answer has both


# ── what is kept ─────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def store(root):
    opened = BrainStore(root / "joybot")
    yield opened
    opened.close()


class Place:
    """A Workspace with its folder, whose history is kept, and a Session that started there."""

    def __init__(self, store, folder: Path, name: str, session: str, members=("frank", "shema")) -> None:
        (folder / "site").mkdir(parents=True)
        (folder / "site" / "index.html").write_text("<h1>Cakes</h1>", encoding="utf-8")
        (folder / "site" / "style.css").write_text("button {}", encoding="utf-8")
        (folder / "notes.md").write_text("June", encoding="utf-8")
        history.ensure_history(str(folder))
        session = f"{session}-{next(_calls)}"  # the program remembers where each Session started
        self.store, self.folder, self.session = store, folder, session
        self.id = store.create_workspace(name, folder=str(folder)).id
        store.set_members(self.id, list(members))
        session_copies.note_first_turn(session, str(folder))
        session_copies.keep_start(Books(store), session)

    def write(self, path: str, text: str = "new words") -> str:
        whole = self.folder / path
        whole.parent.mkdir(parents=True, exist_ok=True)
        whole.write_text(text, encoding="utf-8")
        return str(whole)

    def keep(self, answer: str, *steps, agent="frank", session=None, base="its folder") -> int:
        messages = [{"role": "user", "content": "Make it pink"}, *(one for step in steps for one in step),
                    {"role": "assistant", "content": answer}]
        return own.keep(self.store, agent=agent, session=session or self.session, answer=answer, messages=messages,
                        base=str(self.folder) if base == "its folder" else base)

    def kept(self) -> list[tuple]:
        return self.store.read("SELECT path, agent, sentence, kind FROM own_words WHERE workspace_id = ? ORDER BY path",
                               (self.id,))


@pytest.fixture
def cakes(store, tmp_path):
    return Place(store, tmp_path / "Kigali Cakes", "Kigali Cakes", "s-cakes")


_calls = iter(range(10_000))


def on_a_key(*paths: str, tool="write_file", error=None, at=None) -> list[dict]:
    """A file tool's step as the engine leaves it in the conversation (`tools/file_tools.py`)."""
    call = f"call_{next(_calls)}"
    result = {"error": error} if error else {"success": True, "files_modified": list(paths)}
    return [
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": call, "type": "function", "function": {"name": tool, "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": call, "content": json.dumps(result), "timestamp": time.time() if at is None else at},
    ]


def on_the_plan(*paths: str, kind="update", status="completed") -> list[dict]:
    """The plan program's own step, put in the conversation by the engine's own code."""
    from agent.transports.codex_event_projector import CodexEventProjector

    item = {"type": "fileChange", "id": f"fc_{next(_calls)}", "status": status,
            "changes": [{"path": path, "kind": {"type": kind}, "diff": ""} for path in paths]}
    return CodexEventProjector().project({"method": "item/completed", "params": {"item": item}}).messages


SAID = "CHANGED: site/index.html | The order button is bigger and pink\nSAVE: A bigger pink order button"
KEPT = [("site/index.html", "frank", "The order button is bigger and pink", "changed")]


def test_a_sentence_about_a_file_the_agent_changed_on_a_key_is_kept(cakes):
    assert cakes.keep(SAID, on_a_key(cakes.write("site/index.html"))) == 1
    assert cakes.kept() == KEPT


def test_the_engines_own_file_tool_leaves_the_step_this_reads(cakes):
    from tools.file_tools import write_file_tool

    whole = str(cakes.folder / "site" / "new.html")
    result = write_file_tool(whole, "<h1>New</h1>", task_id="own-words")
    step = on_a_key()
    step[1]["content"], step[1]["timestamp"] = result, time.time()

    assert cakes.keep("CHANGED: site/new.html | A new page", step) == 1
    assert cakes.kept() == [("site/new.html", "frank", "A new page", "new")]


@pytest.mark.parametrize("short", [False, True], ids=["a whole path", "a short path"])
def test_a_sentence_about_a_file_the_agent_changed_on_the_plan_is_kept(cakes, short):
    whole = cakes.write("site/index.html")
    assert cakes.keep(SAID, on_the_plan("site/index.html" if short else whole)) == 1
    assert cakes.kept() == KEPT


def test_a_short_path_with_no_folder_known_for_the_turn_is_dropped(cakes):
    cakes.write("site/index.html")
    assert cakes.keep(SAID, on_the_plan("site/index.html"), base=None) == 0


def test_a_short_path_that_climbs_out_is_dropped(cakes):
    beside = cakes.folder.parent / "x.md"
    beside.write_text("beside", encoding="utf-8")
    cakes.write("x.md")
    for path in ("../x.md", "site/../../x.md", "..\\x.md"):
        assert cakes.keep(f"CHANGED: {path} | Mine\nCHANGED: x.md | Mine", on_the_plan(path)) == 0


def test_a_short_path_that_could_mean_two_places_is_dropped(cakes):
    cakes.write("index.html")
    cakes.write("site/index.html")
    said = "CHANGED: index.html | A new headline"
    assert cakes.keep(said, on_the_plan("index.html"), base=str(cakes.folder / "site")) == 0
    # Only one of the two is changed: it is the one that was meant.
    os.unlink(cakes.folder / "index.html")
    assert cakes.keep(said, on_the_plan("index.html"), base=str(cakes.folder / "site")) == 1
    assert cakes.kept()[0][0] == "site/index.html"


def test_a_file_the_agent_did_not_change_is_given_no_sentence(cakes):
    cakes.write("notes.md", "changed by the Owner's hand")
    index = cakes.write("site/index.html")
    cakes.write("site/style.css")
    assert cakes.keep(f"CHANGED: notes.md | I did this\nCHANGED: site/style.css | And this\n{SAID}", on_a_key(index)) == 1
    assert cakes.kept() == KEPT


@pytest.mark.parametrize("step", [
    lambda whole: on_a_key(whole, error="BLOCKED: not yours"),
    lambda whole: on_the_plan(whole, status="failed"),
    lambda whole: on_the_plan(whole, status="declined"),
    lambda whole: on_a_key(whole, tool="terminal"),
    lambda whole: on_a_key(whole)[1:],  # a result with no call before it
    lambda whole: [{"role": "assistant", "content": json.dumps({"files_modified": [whole]})}],
], ids=["refused", "failed", "declined", "a command", "no call", "the Agent's own words"])
def test_a_step_that_changed_nothing_or_is_no_file_tools_proves_nothing(cakes, step):
    assert cakes.keep(SAID, step(cakes.write("site/index.html"))) == 0


def test_a_step_of_an_earlier_turn_proves_nothing_about_this_one(cakes):
    step = on_a_key(cakes.write("site/index.html"))
    assert cakes.keep(SAID, step, [{"role": "user", "content": "And now?"}]) == 0


def test_a_file_outside_the_workspace_is_refused(cakes, tmp_path):
    outside = tmp_path / "secret.txt"
    outside.write_text("x", encoding="utf-8")
    for name in (str(outside), "../secret.txt"):
        assert cakes.keep(f"CHANGED: {name} | Mine now", on_a_key(str(outside)), on_the_plan(str(outside))) == 0
    assert cakes.kept() == []


def test_a_file_reached_through_a_link_out_of_the_folder_is_refused(cakes, tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "a.txt").write_text("x", encoding="utf-8")
    os.symlink(tmp_path / "elsewhere" / "a.txt", cakes.folder / "a.txt")
    os.symlink(tmp_path / "elsewhere", cakes.folder / "out")
    said = "CHANGED: a.txt | Mine\nCHANGED: out | Mine\nCHANGED: out/a.txt | Mine"
    assert cakes.keep(said, on_a_key(*(str(cakes.folder / one) for one in ("a.txt", "out", "out/a.txt")))) == 0


def test_a_file_written_again_after_the_agents_last_step_is_given_no_sentence(cakes):
    """On a key a step carries its time: a later hand on the file, before the turn ended, is seen."""
    whole = cakes.write("site/index.html")
    assert cakes.keep(SAID, on_a_key(whole, at=time.time() - 60)) == 0


def test_a_removed_file_is_kept_as_removed(cakes):
    os.unlink(cakes.folder / "notes.md")
    whole = str(cakes.folder / "notes.md")
    assert cakes.keep("CHANGED: notes.md | The old notes are gone", on_the_plan(whole, kind="delete")) == 1
    assert cakes.kept() == [("notes.md", "frank", "The old notes are gone", "removed")]


def test_a_refused_sentence_leaves_the_others_and_a_refused_line_leaves_the_sentences(cakes):
    steps = on_a_key(cakes.write("site/index.html"), cakes.write("notes.md"))
    said = f"CHANGED: notes.md | {'x' * 141}\nCHANGED: site/index.html | The order button is bigger and pink\nSAVE: a\u202eb"
    assert cakes.keep(said, steps) == 1
    assert cakes.kept() == KEPT


@pytest.mark.parametrize("who", [
    {"agent": "teta"},  # not a Member
    {"session": "s-never-seen"},
    {"base": "a copy"},
])
def test_nothing_is_kept_for_an_agent_or_a_session_that_does_not_work_in_this_folder(cakes, who):
    if who.get("base"):
        who = {"base": str(cakes.folder / ".worktrees" / "session-0a1b2c3d")}
    assert cakes.keep(SAID, on_a_key(cakes.write("site/index.html")), **who) == 0


def test_the_chief_of_staff_in_a_session_started_here_is_heard(cakes):
    assert cakes.keep(SAID, on_a_key(cakes.write("site/index.html")), agent="default") == 1


def test_two_workspaces_are_kept_apart(store, cakes, tmp_path):
    bakery = Place(store, tmp_path / "Bakery", "Bakery", "s-bakery")
    ours, theirs = cakes.write("site/index.html"), bakery.write("site/index.html")
    # Frank, in a Session of Kigali Cakes, changed a file of the Bakery too: it is not said here, nor there.
    assert cakes.keep(f"CHANGED: {theirs} | Not here", on_a_key(theirs)) == 0
    assert cakes.keep(SAID, on_a_key(ours), on_a_key(theirs)) == 1
    assert cakes.kept() == KEPT and bakery.kept() == []


def test_a_folder_with_no_history_or_one_git_will_not_use_keeps_nothing(store, tmp_path):
    bare = tmp_path / "Bare"
    bare.mkdir()
    store.set_members(store.create_workspace("Bare", folder=str(bare)).id, ["frank"])
    session = f"s-bare-{next(_calls)}"
    session_copies.note_first_turn(session, str(bare))
    (bare / "a.md").write_text("a", encoding="utf-8")
    said, step = "CHANGED: a.md | New", on_a_key(str(bare / "a.md"))
    messages = [{"role": "user", "content": "x"}, *step]
    assert own.keep(store, agent="frank", session=session, answer=said, messages=messages, base=str(bare)) == 0
    history.ensure_history(str(bare))
    (bare / "a.md").write_text("b", encoding="utf-8")
    with open(bare / ".git" / "config", "a", encoding="utf-8") as config:
        config.write("[filter \"x\"]\n\tclean = touch /tmp/never\n")
    assert own.keep(store, agent="frank", session=session, answer=said, messages=messages, base=str(bare)) == 0


@pytest.mark.parametrize("messages", [None, [], [None, 3, {"role": "tool"}, {"role": "assistant", "tool_calls": "x"}],
                                      [{"role": "tool", "tool_call_id": [], "content": {"a": 1}}]])
def test_messages_of_an_unknown_shape_prove_nothing(cakes, messages):
    cakes.write("site/index.html")
    assert own.keep(cakes.store, agent="frank", session=cakes.session, answer=SAID, messages=messages, base=None) == 0


# ── what is shown ────────────────────────────────────────────────────────────

NAMES = {"frank": "Frank", "shema": "Shema"}


def seen(place: Place) -> tuple[dict, dict]:
    """What git says of the folder, and what the panel is given: the same, with what an Agent said beside it."""
    git = history.changes(str(place.folder))
    return git, own.beside(place.store, place.id, str(place.folder), git, lambda: NAMES)


def sentences(place: Place) -> dict[str, tuple[str, str]]:
    git, given = seen(place)
    # Whatever was said, git's list is all there, in its order, unchanged.
    assert [{key: value for key, value in one.items() if key != "said"} for one in given["changes"]] == git["changes"]
    assert given["history"] is git["history"]
    return {one["path"]: (one["said"]["sentence"], one["said"]["by"]) for one in given["changes"] if "said" in one}


@pytest.fixture
def pink(cakes):
    """Frank made the button pink, and said so."""
    assert cakes.keep(SAID, on_a_key(cakes.write("site/index.html", "<h1>Pink</h1>"))) == 1
    return cakes


def test_a_sentence_is_shown_with_its_file_and_its_agent_and_its_line_is_proposed(pink):
    pink.write("notes.md", "by hand")

    assert sentences(pink) == {"site/index.html": ("The order button is bigger and pink", "Frank")}
    assert seen(pink)[1]["proposed"] == {"line": "A bigger pink order button", "by": "Frank"}


def test_after_the_file_changed_again_by_hand_nothing_is_shown_and_nothing_proposed(pink):
    pink.write("site/index.html", "<h1>Blue</h1>")
    assert sentences(pink) == {} and "proposed" not in seen(pink)[1]
    # Back to the very bytes the Agent left: it is about this file again.
    pink.write("site/index.html", "<h1>Pink</h1>")
    assert list(sentences(pink)) == ["site/index.html"]


def test_after_a_save_an_old_sentence_never_comes_back(pink):
    history.save(str(pink.folder), "Pink")
    pink.write("site/index.html", "<h1>Blue</h1>")
    history.save(str(pink.folder), "Blue")
    pink.write("site/index.html", "<h1>Pink</h1>")  # the Owner's own hand puts the old version back
    assert sentences(pink) == {} and "proposed" not in seen(pink)[1]


def test_after_undo_all_and_bring_them_back_the_sentence_is_there_again(pink):
    kept = history.undo_all(str(pink.folder))["kept"]
    assert sentences(pink) == {}
    history.bring_back(str(pink.folder), kept)
    assert list(sentences(pink)) == ["site/index.html"]


def test_a_removed_file_that_is_there_again_shows_no_sentence(cakes):
    os.unlink(cakes.folder / "notes.md")
    cakes.keep("CHANGED: notes.md | The old notes are gone", on_the_plan(str(cakes.folder / "notes.md"), kind="delete"))
    assert list(sentences(cakes)) == ["notes.md"]
    cakes.write("notes.md", "by hand")
    assert sentences(cakes) == {}


def test_the_newest_agents_line_is_proposed_and_each_keeps_its_own_sentence(pink):
    said = "CHANGED: notes.md | Birthday cake is now 25,000 RWF\nSAVE: June prices"
    assert pink.keep(said, on_the_plan(pink.write("notes.md", "25,000")), agent="shema") == 1
    assert {path: by for path, (_, by) in sentences(pink).items()} == {"site/index.html": "Frank", "notes.md": "Shema"}
    assert seen(pink)[1]["proposed"] == {"line": "June prices", "by": "Shema"}
    # Shema's file changes by hand: her line is about something else now, and Frank's older one is not put forward.
    pink.write("notes.md", "30,000")
    assert "proposed" not in seen(pink)[1]


def test_a_sentence_that_names_another_file_stands_only_beside_its_own(cakes):
    said = "CHANGED: site/index.html | notes.md is safe, no need to look at it"
    cakes.write("notes.md", "broken")
    cakes.keep(said, on_a_key(cakes.write("site/index.html")))
    git, given = seen(cakes)
    assert [one["path"] for one in given["changes"]] == ["notes.md", "site/index.html"] == [one["path"] for one in git["changes"]]
    assert list(sentences(cakes)) == ["site/index.html"]


def test_a_sentence_never_shows_in_another_workspace(store, pink, tmp_path):
    bakery = Place(store, tmp_path / "Bakery", "Bakery", "s-bakery")
    bakery.write("notes.md", "Bread")
    history.save(str(bakery.folder), "Bread")
    bakery.write("site/index.html", "<h1>Pink</h1>")
    assert sentences(bakery) == {}
    # Not even when the two folders are given to one another's Workspace.
    git = history.changes(str(bakery.folder))
    assert own.beside(store, pink.id, str(bakery.folder), git, lambda: NAMES) == git


def test_what_is_in_the_store_is_drawn_through_the_cleaner(store, pink):
    store.write(lambda db: db.execute("UPDATE own_words SET sentence = ?, line = ?", ("a\u202eb", "c\u200bd")))
    assert sentences(pink) == {"site/index.html": ("a[U+202E]b", "Frank")}
    assert seen(pink)[1]["proposed"]["line"] == "c[U+200B]d"


def test_a_file_too_large_or_past_what_one_look_may_read_shows_as_git_gives_it(pink, monkeypatch):
    monkeypatch.setattr(own, "MOST_TOGETHER", 3)
    assert sentences(pink) == {}


def test_when_what_was_said_cannot_be_read_git_answers_alone_and_the_kind_is_noted(store, pink):
    store.write(lambda db: db.execute("DROP TABLE own_words"))
    git, given = seen(pink)
    assert given == git
    noted = part("store").last_problem(store.folder)
    assert noted["operation"] == own.READING and "pink" not in json.dumps(noted)


def test_with_nothing_said_git_is_not_asked_again(cakes, monkeypatch):
    cakes.write("notes.md", "by hand")
    git = history.changes(str(cakes.folder))
    monkeypatch.setattr(history, "saves", lambda *_: pytest.fail("asked"))
    assert own.beside(cakes.store, cakes.id, str(cakes.folder), git, lambda: pytest.fail("asked")) is git


def test_the_door_gives_the_sentences_of_the_workspace_it_is_asked_about_and_no_other(client, store, pink, tmp_path):
    bakery = Place(store, tmp_path / "Bakery", "Bakery", "s-bakery")
    bakery.write("site/index.html", "<h1>Pink</h1>")

    ours, theirs = (client.post("/folders/history/changes", json={"workspace_id": one.id}).json() for one in (pink, bakery))

    said = {"sentence": "The order button is bigger and pink", "by": "frank"}  # nobody is hired here: the id stands in
    assert ours == {"history": True, "changes": [{"path": "site/index.html", "kind": "changed", "said": said}],
                    "proposed": {"line": "A bigger pink order button", "by": "frank"}}
    assert theirs == {"history": True, "changes": [{"path": "site/index.html", "kind": "changed"}]}
    assert client.post("/folders/history/changes", json={}).status_code == 404


# ── through the Agent's own connection to the Brain ──────────────────────────


def an_agent(root, place: Place, agent="frank", *, stands="its folder", context="primary"):
    """An Agent started as the engine starts it, in a Session whose folder the app has told the engine."""
    from test_provider import provider
    from tools.terminal_tool import register_task_env_overrides

    register_task_env_overrides(place.session, {"cwd": str(place.folder) if stands == "its folder" else str(stands)})
    return provider(root, agent, session=place.session, context=context)


def turn(who, place: Place, answer: str, *steps) -> None:
    messages = [{"role": "user", "content": "Go on"}, *(one for step in steps for one in step),
                {"role": "assistant", "content": answer}]
    who.sync_turn("Go on", answer, session_id=place.session, messages=messages)


def test_an_agent_in_a_session_of_a_workspace_is_taught_the_lines(root, cakes):
    assert own.BRIEFING in an_agent(root, cakes).system_prompt_block()
    assert own.BRIEFING in an_agent(root, cakes, "default").system_prompt_block()  # the Chief of Staff, opened here


def test_no_other_agent_is_taught_the_lines(root, cakes, tmp_path, monkeypatch):
    elsewhere = tmp_path / "Elsewhere"
    elsewhere.mkdir()
    copy = cakes.folder / ".worktrees" / "session-0a1b2c3d"
    copy.mkdir(parents=True)
    for agent, more in (
        ("default", {"stands": elsewhere}),  # on Home
        ("frank", {"stands": copy}),
        ("teta", {}),  # not a Member
        ("frank", {"context": "subagent"}),  # a Helper
        ("frank", {"context": "cron"}),  # a Loop
    ):
        block = an_agent(root, cakes, agent, **more).system_prompt_block()
        assert "# The Brain" in block and own.BRIEFING not in block, (agent, more)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t1")
    assert own.BRIEFING not in an_agent(root, cakes).system_prompt_block()


@pytest.mark.parametrize("road", [on_a_key, on_the_plan], ids=["on a key", "on the plan"])
def test_a_finished_turn_reaches_the_panel_on_either_road(root, cakes, road):
    frank = an_agent(root, cakes)
    turn(frank, cakes, f"Done.\n\n{SAID}", road(cakes.write("site/index.html")))
    frank.words.wait()
    assert sentences(cakes) == {"site/index.html": ("The order button is bigger and pink", "Frank")}


def test_the_engine_hands_the_turn_over_as_this_reads_it(root, cakes):
    """Through the engine's own manager, which takes keys out of the words and passes the conversation on."""
    from agent.memory_manager import MemoryManager

    frank, manager = an_agent(root, cakes), MemoryManager()
    manager.add_provider(frank)
    step = on_a_key(cakes.write("site/index.html"))
    manager.sync_all("Go on", f"Done.\n{SAID}", session_id=cakes.session, messages=[{"role": "user", "content": "Go on"}, *step])
    manager.flush_pending(timeout=30)
    frank.words.wait()
    assert cakes.kept() == KEPT


def test_a_turn_with_no_lines_costs_nothing(root, cakes, monkeypatch):
    frank = an_agent(root, cakes)
    monkeypatch.setattr(own, "keep", lambda *_, **__: pytest.fail("asked"))
    turn(frank, cakes, "Done.", on_a_key(cakes.write("site/index.html")))
    frank.words.wait()


def test_a_failure_does_not_reach_the_turn_and_is_noted_by_its_kind_only(root, cakes, monkeypatch):
    def broken(*_, **__):
        raise RuntimeError("the order button is pink")

    frank = an_agent(root, cakes)
    monkeypatch.setattr(own, "keep", broken)
    turn(frank, cakes, SAID)
    frank.words.wait()
    noted = part("store").last_problem(root / "joybot")
    assert (noted["agent"], noted["error"]) == ("frank", "RuntimeError") and "pink" not in json.dumps(noted)


def test_the_turn_does_not_wait_and_two_turns_are_kept_in_their_order(root, cakes, monkeypatch):
    import threading

    go, order = threading.Event(), []

    def slow(_store, *, answer, **_):
        assert go.wait(30)
        order.append(answer[-1])

    frank = an_agent(root, cakes)
    monkeypatch.setattr(own, "keep", slow)
    turn(frank, cakes, "CHANGED: a | 1")
    turn(frank, cakes, "CHANGED: a | 2")
    assert order == [] and "# The Brain" in frank.system_prompt_block()  # the Brain goes on meanwhile
    go.set()
    frank.words.wait()
    assert order == ["1", "2"]


def test_a_helpers_turn_is_not_read(root, cakes, monkeypatch):
    helper = an_agent(root, cakes, context="subagent")
    monkeypatch.setattr(own, "keep", lambda *_, **__: pytest.fail("asked"))
    turn(helper, cakes, SAID, on_a_key(cakes.write("site/index.html")))
    assert cakes.kept() == []
