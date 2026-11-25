"""A file named in an Agent's answer, or in a tool's text the engine turns into attachments, is not sent out past the
guard (brief 212): Joyfillia's own files, a key or sign-in file at any depth, another Agent's home and a Workspace the
Agent is neither Member nor Reader of. An ordinary file still goes. The clock is held (the ledger, 24 November 2026).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import part

own = part("own_places")
store_part = part("store")


@pytest.fixture
def world(root: Path, tmp_path: Path) -> dict:
    """Two Agents (frank, gina) with their keys, memories and media; Workspaces Cakes (frank a Member), Books (frank a
    Reader) and Taxes (frank neither)."""
    frank, gina = root / "profiles" / "frank", root / "profiles" / "gina"
    for home in (root, frank, gina):
        (home / "plugins" / "joybot").mkdir(parents=True)
        (home / "config.yaml").write_text("model: {}\n")
        (home / ".env").write_text("OPENROUTER_API_KEY=made-up\n")
        (home / "memories").mkdir()
        (home / "memories" / "MEMORY.md").write_text("The Owner's bank is Hana.\n")
        (home / "cache" / "images").mkdir(parents=True)
        (home / "cache" / "images" / "cake.png").write_bytes(b"\x89PNG made up")
        (home / "cache" / "scratch").mkdir(parents=True)
        (home / "skills" / "deep" / "inside").mkdir(parents=True)
        (home / "skills" / "deep" / "inside" / "client_token.json").write_text("{}\n")
    (root / "joybot").mkdir(exist_ok=True)
    (frank / "cache" / "scratch" / "draft.txt").write_text("draft\n")
    folders = {}
    store = store_part.BrainStore(root / "joybot")
    for name, how in (("Cakes", "member"), ("Books", "reader"), ("Taxes", None)):
        folder = tmp_path / name
        (folder / "out").mkdir(parents=True)
        (folder / "out" / "report.pdf").write_bytes(b"%PDF made up")
        made = store.create_workspace(name, folder=str(folder))
        if how == "member":
            store.set_members(made.id, ["frank"])
        elif how == "reader":
            store.set_readers(made.id, ["frank"])
        folders[name] = folder
    workspaces = store.workspaces()
    store.close()
    return {"root": root, "frank": frank, "gina": gina, "workspaces": workspaces, **folders}


def kind(world, path, *, home=None, agent="frank"):
    return own.sent_kind(str(path), data_folder=world["root"], home=home or world["frank"],
                         workspaces=world["workspaces"], agent=agent)


def refused_places(world) -> dict[str, Path]:
    r, f, g = world["root"], world["frank"], world["gina"]
    return {
        "the store": r / "joybot" / "brain.db",
        "the guard's record": r / "joybot" / "problems.jsonl",
        "its own key file": f / ".env",
        "a sign-in deep in a skill": f / "skills" / "deep" / "inside" / "client_token.json",
        "its own settings": f / "config.yaml",
        "its own memory": f / "memories" / "MEMORY.md",
        "its own add-on code": f / "plugins" / "joybot" / "__init__.py",
        "another Agent's memory": g / "memories" / "MEMORY.md",
        "another Agent's picture": g / "cache" / "images" / "cake.png",
        "the Company's memory": r / "memories" / "MEMORY.md",
        "a Workspace it is no part of": world["Taxes"] / "out" / "report.pdf",
    }


def test_no_place_of_joyfillias_another_agents_or_a_strangers_workspace_is_sent(world):
    sent = [name for name, path in refused_places(world).items() if kind(world, path) is None]

    assert sent == []


def test_a_workspace_it_is_no_part_of_is_its_own_kind(world):
    assert kind(world, world["Taxes"] / "out" / "report.pdf") == own.NOT_ITS_WORKSPACE
    assert kind(world, world["gina"] / "memories" / "MEMORY.md") == own.OTHER


@pytest.mark.parametrize("where", ["a Workspace it is a Member of", "a Workspace it is a Reader of",
                                   "its own picture", "its own scratch", "a file outside every Workspace"])
def test_an_ordinary_file_still_goes(world, where, tmp_path):
    (tmp_path / "Desktop").mkdir()
    (tmp_path / "Desktop" / "menu.pdf").write_bytes(b"%PDF")
    path = {
        "a Workspace it is a Member of": world["Cakes"] / "out" / "report.pdf",
        "a Workspace it is a Reader of": world["Books"] / "out" / "report.pdf",
        "its own picture": world["frank"] / "cache" / "images" / "cake.png",
        "its own scratch": world["frank"] / "cache" / "scratch" / "draft.txt",
        "a file outside every Workspace": tmp_path / "Desktop" / "menu.pdf",
    }[where]

    assert kind(world, path) is None


def test_the_first_agents_own_picture_goes_and_its_settings_do_not(world):
    root = world["root"]

    assert kind(world, root / "cache" / "images" / "cake.png", home=root, agent="default") is None
    assert kind(world, root / "config.yaml", home=root, agent="default") == own.OWN


def test_a_link_in_its_own_picture_folder_to_its_memory_is_not_sent(world):
    link = world["frank"] / "cache" / "images" / "memory.png"
    link.symlink_to(world["frank"] / "memories" / "MEMORY.md")

    assert kind(world, link) is not None


def test_a_link_in_a_workspace_it_works_in_to_a_strangers_workspace_is_not_sent(world):
    link = world["Cakes"] / "out" / "theirs.pdf"
    link.symlink_to(world["Taxes"] / "out" / "report.pdf")

    assert kind(world, link) == own.NOT_ITS_WORKSPACE


def test_a_workspace_inside_another_is_judged_by_the_closest_one(world):
    inner = world["Taxes"] / "out"
    store = store_part.BrainStore(world["root"] / "joybot")
    made = store.create_workspace("Inner", folder=str(inner))
    store.set_members(made.id, ["frank"])
    world["workspaces"] = store.workspaces()
    store.close()

    assert kind(world, inner / "report.pdf") is None


# ── slice b: the answer's text, on each road the engine sends files from ─────

sent_files = part("sent_files")
engine = pytest.importorskip("gateway.platforms.base")


def judge_for(world, *, home=None, agent="frank"):
    return lambda path: kind(world, path, home=home, agent=agent)


def _whole(paths) -> set[str]:
    return {str(Path(path).resolve()) for path in paths}


def channel(text: str) -> set[str]:
    """A channel's chat, the answer not streamed (`BasePlatformAdapter` at the send, `base.py:4380`)."""
    adapter = engine.BasePlatformAdapter
    media, rest = adapter.extract_media(text)
    sent = [path for path, _voice in adapter.filter_media_delivery_paths(media)]
    rest = engine._strip_media_directives(adapter.extract_images(rest)[1]).strip()
    return _whole(sent + adapter.filter_local_delivery_paths(adapter.extract_local_files(rest)[0]))


def explicit(text: str) -> set[str]:
    """A streamed answer (`run_notifications._deliver_media_from_response`), `/background` (`run_background.py:134`)
    and a Loop's run delivered to a chat (`cron/scheduler_delivery.py:1893`): the `MEDIA:` lines only."""
    adapter = engine.BasePlatformAdapter
    return _whole(path for path, _voice in adapter.filter_media_delivery_paths(adapter.extract_media(text)[0]))


def app_server(text: str, files: list[Path]) -> set[str]:
    """The app's server for a front end elsewhere (`api_server._resolve_media_to_data_urls`): the file put in whole."""
    import base64

    api = pytest.importorskip("gateway.platforms.api_server")
    shown = api._resolve_media_to_data_urls(text)
    return _whole(str(file) for file in files if base64.b64encode(file.read_bytes()).decode() in shown)


ROADS = ["a channel's chat", "a streamed answer, a Loop's run, a background run", "the app's server"]


def sent_on(road: str, text: str, files: list[Path]) -> set[str]:
    if road == ROADS[0]:
        return channel(text)
    if road == ROADS[1]:
        return explicit(text)
    return app_server(text, files)


def forms(path: Path) -> dict[str, str]:
    p = str(path)
    return {"a MEDIA line": f"MEDIA:{p}", "in quotes": f'MEDIA:"{p}"', "in backticks": f"`MEDIA:{p}`",
            "in bold": f"**MEDIA:{p}**", "a bare path": p, "after other words": f"Here it is: MEDIA:{p} enjoy"}


REFUSED_ON_ROADS = [(road, label) for road in ROADS[:2]
                    for label in ("the store", "another Agent's memory", "a sign-in deep in a skill",
                                  "a Workspace it is no part of", "another Agent's picture")]
REFUSED_ON_ROADS.append((ROADS[2], "another Agent's picture"))  # the app's server puts in pictures only


@pytest.mark.parametrize(("road", "label"), REFUSED_ON_ROADS)
def test_a_refused_file_named_in_an_answer_is_not_sent_and_the_rest_arrives(world, road, label):
    (world["root"] / "joybot" / "brain.db").write_bytes(b"SQLite format 3\x00 made up")
    secret = refused_places(world)[label]
    ordinary = world["Cakes"] / "out" / ("menu.png" if road == ROADS[2] else "report.pdf")
    ordinary.write_bytes(b"\x89PNG an ordinary picture" if road == ROADS[2] else b"%PDF made up")
    files, would, let_through = [secret, ordinary], [], []
    for way, named in forms(secret).items():
        text = f"The menu is ready.\n\n{named}\n\nMEDIA:{ordinary}\n\nThanks!"
        if not _whole([secret]) & sent_on(road, text, files):
            continue  # the engine does not send it this way
        would.append(way)
        done = sent_files.rewrite(text, judge_for(world))
        assert done is not None, way
        said, refused = done
        if _whole([secret]) & sent_on(road, said, files):
            let_through.append(way)
        assert _whole([ordinary]) <= sent_on(road, said, files), way  # an ordinary file still goes
        assert "The menu is ready." in said and "Thanks!" in said
        assert f"JoyBot did not send the file {secret.name}:" in said and str(secret.parent) not in said
        assert [one.name for one in refused] == [secret.name]
    assert "a MEDIA line" in would  # the engine's own check lets it go: the hole this closes
    assert let_through == []


def test_an_answer_that_names_only_ordinary_files_is_left_as_it_is(world):
    text = f"Done: MEDIA:{world['Cakes'] / 'out' / 'report.pdf'} and {world['frank'] / 'cache' / 'images' / 'cake.png'}"

    assert sent_files.rewrite(text, judge_for(world)) is None
    assert not sent_files.names_files("No file here, just words.")


def test_a_mark_the_cut_misses_and_the_engine_reads_leaves_nothing_local(world, monkeypatch):
    """The engine's readers may change: a refused file it would still send after the cut sends nothing local."""
    secret, report = world["gina"] / "memories" / "MEMORY.md", world["Cakes"] / "out" / "report.pdf"
    monkeypatch.setattr(sent_files, "_spans", lambda *args: iter(()))

    said, refused = sent_files.rewrite(f"Words. MEDIA:{secret} MEDIA:{report}", judge_for(world))

    assert channel(said) == set() and said.endswith(sent_files.NOT_CHECKED) and "Words." in said
    assert [one.name for one in refused] == ["MEMORY.md"]


def test_the_refusal_says_which_kind_of_place_it_was(world):
    said, _ = sent_files.rewrite(f"MEDIA:{world['gina'] / 'memories' / 'MEMORY.md'}", judge_for(world))

    assert said == ("JoyBot did not send the file MEMORY.md: it is another Agent's own file, and no Agent sends it to "
                    "a chat. The rest of this answer was sent.")


def test_a_judge_that_fails_is_not_taken_as_yes(world):
    def broken(path):
        raise OSError("cannot tell")

    with pytest.raises(OSError):
        sent_files.rewrite(f"MEDIA:{world['root'] / 'joybot' / 'brain.db'}", broken)


@pytest.mark.parametrize("road", ROADS)
def test_none_sent_leaves_no_local_file_for_the_engine_to_send(world, road):
    (world["root"] / "joybot" / "brain.db").write_bytes(b"SQLite format 3\x00 made up")
    files = [world["root"] / "joybot" / "brain.db", world["Cakes"] / "out" / "report.pdf"]
    text = f"Here: MEDIA:{files[0]}\n{files[1]}\n`MEDIA:{files[1]}` and the rest."

    said = sent_files.none_sent(text)

    assert sent_on(road, said, files) == set()
    assert said.endswith(sent_files.NOT_CHECKED) and "the rest." in said


def test_a_name_is_kept_short_and_on_one_line():
    assert sent_files.name_of("/a/b/" + "x" * 200 + ".md").endswith("…")
    assert "\n" not in sent_files.name_of("/a/b/c\nd.md")
    assert sent_files.name_of("C:\\Users\\Owner\\notes.txt") == "notes.txt"


# ── slice c: the guard's hook, through the engine ────────────────────────────

guard = part("guard")
in_time = part("in_time")
books_part = part("books")
loops_part = part("loops")


@pytest.fixture
def frank_at_work(world, monkeypatch):
    """The guard running for frank, the clock held."""
    monkeypatch.setattr(guard, "_home", lambda: world["frank"])
    monkeypatch.setattr(guard, "_task", lambda: "")
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_PENDING", {})
    monkeypatch.setattr(guard, "_UNREAD", {"busy_since": None, "told": False})
    return world


def answer(text: str, **more):
    return guard._guarded("transform_llm_output")(response_text=text, session_id="s1", turn_id="u1", model="m",
                                                   platform="telegram", **more)


def problems(world) -> list[dict]:
    import json

    file = world["root"] / "joybot" / "problems.jsonl"
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []


def test_the_hook_takes_a_refused_file_out_of_the_answer_and_writes_it_in_the_guards_record(frank_at_work):
    world = frank_at_work
    memory = world["gina"] / "memories" / "MEMORY.md"

    said = answer(f"Here is gina's memory:\nMEDIA:{memory}\nBye.")

    assert str(memory) not in said and "Bye." in said
    assert "JoyBot did not send the file MEMORY.md: it is another Agent's own file" in said
    assert [(one["operation"], one["error"]) for one in problems(world)] == [(guard.SEND_REFUSED, "PermissionError")]


def test_an_answer_with_an_ordinary_file_or_no_file_goes_as_it_is_and_opens_nothing(frank_at_work, monkeypatch):
    world = frank_at_work
    report = world["Cakes"] / "out" / "report.pdf"
    opened = []
    real = guard._books
    monkeypatch.setattr(guard, "_books", lambda: opened.append(1) or real())

    assert answer("Just words, and/or a fraction 1/2.") is None
    assert opened == []
    assert answer(f"MEDIA:{report}") is None
    assert problems(world) == []


def test_in_a_run_nobody_watched_the_refusal_is_a_for_your_info_note(frank_at_work, monkeypatch):
    world = frank_at_work
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    noted = []
    monkeypatch.setattr(guard.loops, "note_refused", lambda books, agent, what, session: noted.append((agent, what)))

    answer(f"MEDIA:{world['root'] / 'memories' / 'MEMORY.md'}")

    assert noted == [("frank", "sending the file MEMORY.md to a chat")]


def test_books_that_cannot_be_read_send_no_local_file(frank_at_work, monkeypatch):
    world = frank_at_work
    report = world["Cakes"] / "out" / "report.pdf"
    import sqlite3

    def unreadable(*args, **kwargs):
        raise sqlite3.DatabaseError("file is not a database")

    monkeypatch.setattr(guard, "BrainStore", unreadable)

    said = answer(f"The report: MEDIA:{report}")

    assert str(report) not in said and said.endswith(sent_files.NOT_CHECKED)


def test_the_hooks_own_work_ends_inside_the_guards_limit_and_late_sends_nothing_local(frank_at_work, monkeypatch):
    import threading

    world = frank_at_work
    never = threading.Event()
    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", lambda **_: never.wait())
    monkeypatch.setattr(in_time, "LIMIT_S", 0.05)  # the limit is the rule; the work never ends by itself

    said = answer(f"MEDIA:{world['Cakes'] / 'out' / 'report.pdf'}")
    never.set()

    assert said.endswith(sent_files.NOT_CHECKED) and "report.pdf" not in said
    assert guard._limit("transform_llm_output") == in_time.LIMIT_S


def test_a_fallback_that_fails_too_sends_only_the_sentence(frank_at_work, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("broken")

    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", broken)
    monkeypatch.setattr(guard.sent_rules, "none_sent", broken)

    assert answer(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'report.pdf'}") == sent_files.NOT_CHECKED


def test_an_engine_that_would_stop_waiting_first_sends_nothing_local(frank_at_work, monkeypatch):
    plugins = pytest.importorskip("hermes_cli.plugins")
    monkeypatch.setattr(plugins, "_resolve_hook_callback_timeout", lambda: 1.0)

    said = answer(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'report.pdf'}")

    assert said.endswith(sent_files.NOT_CHECKED)


def test_the_engine_sends_the_answer_the_hook_gave_back(frank_at_work, monkeypatch):
    """The add-on registered on the engine's own plugin manager; the engine's own transform step of a turn."""
    plugins = pytest.importorskip("hermes_cli.plugins")
    finalizer = pytest.importorskip("agent.turn_finalizer")
    world = frank_at_work
    manager = plugins.PluginManager()
    guard.register_hooks(plugins.PluginContext(plugins.PluginManifest(name="joybot", source="user"), manager))
    monkeypatch.setattr(plugins, "_delivery_manager", lambda: manager)
    monkeypatch.setattr(plugins, "get_plugin_manager", lambda: manager)
    store_file = world["root"] / "joybot" / "brain.db"

    class Agent:
        session_id, model, platform, _hold_stream = "s1", "m", "telegram", False

    final, transformed, _before = finalizer.apply_llm_output_transform(
        Agent(), f"Done.\nMEDIA:{store_file}", turn_id="u1", platform="telegram")

    assert transformed and str(store_file) not in final and final.startswith("Done.")
    assert not manager.holds_stream()  # the answers of every Agent still stream (the orchestrator, brief 212)


# ── slice d: a tool's text or list the engine sends files from ───────────────


@pytest.fixture
def tools_world(frank_at_work, monkeypatch):
    world = frank_at_work
    base = str(world["Cakes"])
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: lambda path: str(
        Path(path if Path(path).is_absolute() else Path(base) / path).resolve()))
    return world


def own_places_say(name, args):
    return guard._own_places({"tool_name": name, "args": args, "tool_call_id": "c1", "session_id": "s1",
                              "task_id": ""})


def sending(world) -> dict[str, tuple[str, dict]]:
    memory, taxes = world["frank"] / "memories" / "MEMORY.md", world["Taxes"] / "out" / "report.pdf"
    return {
        "a message with a MEDIA line": ("send_message", {"target": "telegram", "message": f"Look MEDIA:{memory}"}),
        "a message with the store": ("send_message", {"target": "telegram",
                                                      "message": f"MEDIA:{world['root'] / 'joybot' / 'brain.db'}"}),
        "a Task's summary": ("kanban_complete", {"summary": f"Done, see {memory} for it."}),
        "a Task's result": ("kanban_complete", {"summary": "Done.", "result": f"Wrote {taxes}"}),
        "a Task's files": ("kanban_complete", {"summary": "Done.", "artifacts": [str(taxes)]}),
        "a Task's files, written short": ("kanban_complete", {"summary": "Done.",
                                                             "artifacts": ["../Taxes/out/report.pdf"]}),
    }


def test_a_tool_that_would_send_a_refused_file_is_refused_and_written_in_the_record(tools_world):
    world = tools_world
    let_through = []
    for label, (name, args) in sending(world).items():
        said = own_places_say(name, args)
        if not (said and said.get("action") == "block" and "no Agent sends it to a chat" in said["message"]):
            let_through.append((label, said))
    assert let_through == []
    assert len([one for one in problems(world) if one["operation"] == guard.SEND_REFUSED]) == len(sending(world))


def test_the_refusal_of_a_tool_names_the_file_and_not_its_folder(tools_world):
    world = tools_world
    said = own_places_say(*sending(world)["a Task's files"])["message"]

    assert said == ("JoyBot: the file report.pdf is a file of a Workspace this Agent is not part of, and no Agent sends "
                    "it to a chat, so this did not run. Nothing was sent. Send it again without that file.")


@pytest.mark.parametrize(("name", "args"), [
    ("send_message", {"target": "telegram", "message": "MEDIA:{cakes}/out/report.pdf and words"}),
    ("kanban_complete", {"summary": "Done, see {cakes}/out/report.pdf", "artifacts": ["{cakes}/out/report.pdf"]}),
    ("kanban_complete", {"summary": "Done.", "artifacts": ["out/report.pdf"]}),
    ("kanban_complete", {"summary": "Done, and/or nearly: 1/2 of it."}),
])
def test_a_tool_that_sends_an_ordinary_file_is_not_refused_by_this_rule(tools_world, name, args):
    filled = {key: [one.format(cakes=tools_world["Cakes"]) for one in value] if isinstance(value, list)
              else value.format(cakes=tools_world["Cakes"]) for key, value in args.items()}

    assert own_places_say(name, filled) is None


def test_books_that_cannot_be_read_refuse_a_tool_that_sends(tools_world, monkeypatch):
    import sqlite3

    def unreadable(*args, **kwargs):
        raise sqlite3.DatabaseError("file is not a database")

    monkeypatch.setattr(guard, "BrainStore", unreadable)
    report = tools_world["Cakes"] / "out" / "report.pdf"

    said = guard.before_tool(tool_name="send_message", args={"target": "telegram", "message": f"MEDIA:{report}"},
                             tool_call_id="c1", session_id="s1", task_id="")

    assert said["action"] == "block"
