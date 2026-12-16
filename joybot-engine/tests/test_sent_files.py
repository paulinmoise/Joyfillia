"""A file named in an Agent's answer, or in a tool's text the engine turns into attachments, is not sent out past the
guard (brief 212): Joyfillia's own files, a key or sign-in file at any depth, another Agent's home and a Workspace the
Agent is neither Member nor Reader of. An ordinary file still goes. The clock is held (the ledger, 24 November 2026).
"""

from __future__ import annotations

import base64
import json
import random
import sqlite3
import threading
import time
from pathlib import Path

import pytest
from conftest import part
from gateway.platforms import api_server  # an engine that moves fails these tests, never skips them
from gateway.platforms import base as engine
from hermes_cli import plugins

from agent import turn_finalizer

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
    assert kind(world, root / "config.yaml", home=root, agent="default") == own.SECRET  # a key file since brief 211; before it, Joyfillia's own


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


def test_a_file_the_board_keeps_for_the_task_it_works_on_goes_and_another_tasks_does_not(world):
    kept = world["root"] / "kanban" / "attachments" / "t_7" / "report.pdf"
    kept.parent.mkdir(parents=True)
    kept.write_bytes(b"%PDF")

    assert own.sent_kind(str(kept), data_folder=world["root"], home=world["frank"], workspaces=world["workspaces"],
                         agent="frank", task="t_7") is None
    assert own.sent_kind(str(kept), data_folder=world["root"], home=world["frank"], workspaces=world["workspaces"],
                         agent="frank", task="t_8") == own.OWN
    assert own.sent_kind(str(kept), data_folder=world["root"], home=world["frank"], workspaces=world["workspaces"],
                         agent="frank") == own.OWN


def test_a_link_among_a_tasks_files_to_its_memory_is_not_sent(world):
    link = world["root"] / "kanban" / "attachments" / "t_7" / "notes.md"
    link.parent.mkdir(parents=True)
    link.symlink_to(world["frank"] / "memories" / "MEMORY.md")

    assert own.sent_kind(str(link), data_folder=world["root"], home=world["frank"], workspaces=world["workspaces"],
                         agent="frank", task="t_7") is not None  # every spelling must be the Task's own file


# ── the guard's real hooks, then the engine's own send functions on what they gave back (review 213) ──────────

sent_files = part("sent_files")
guard = part("guard")
in_time = part("in_time")
Adapter = engine.BasePlatformAdapter


def _whole(paths) -> set[str]:
    return {str(Path(path).resolve()) for path in paths}


def channel(text: str) -> set[str]:
    """A channel's chat, the answer not streamed (`BasePlatformAdapter`, at the send, `base.py:4380-4391`)."""
    media, rest = Adapter.extract_media(text)
    sent = [path for path, _voice in Adapter.filter_media_delivery_paths(media)]
    rest = engine._strip_media_directives(Adapter.extract_images(rest)[1]).strip()
    return _whole(sent + Adapter.filter_local_delivery_paths(Adapter.extract_local_files(rest)[0]))


def explicit(text: str) -> set[str]:
    """A streamed answer, `/background`, a Loop's run delivered to a chat, `send_message`: the `MEDIA:` lines."""
    return _whole(path for path, _voice in Adapter.filter_media_delivery_paths(Adapter.extract_media(text)[0]))


def task_text(text: str) -> set[str]:
    """A Task's `summary` or `result` (`kanban_watchers._deliver_kanban_artifacts`)."""
    return _whole(Adapter.filter_local_delivery_paths(Adapter.extract_local_files(text)[0]))


def app_server(text: str, files) -> set[str]:
    """The app's server: a picture put in whole (`api_server._resolve_media_to_data_urls`)."""
    shown = api_server._resolve_media_to_data_urls(text)
    return _whole(str(file) for file in files if base64.b64encode(Path(file).read_bytes()).decode() in shown)


def sent_anywhere(text: str, files) -> set[str]:
    return channel(text) | explicit(text) | task_text(text) | app_server(text, files)


@pytest.fixture
def frank_at_work(world, monkeypatch):
    """The guard running for frank, the clock held; every refused place there, a picture among them."""
    monkeypatch.setattr(guard, "_home", lambda: world["frank"])
    monkeypatch.setattr(guard, "_task", lambda: "")
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_PENDING", {})
    monkeypatch.setattr(guard, "_UNREAD", {"busy_since": None, "told": False})
    (world["Taxes"] / "out" / "chart.png").write_bytes(b"\x89PNG a stranger's chart")
    (world["Cakes"] / "out" / "menu.png").write_bytes(b"\x89PNG an ordinary picture")
    return world


def answer(text: str) -> str:
    """What the guard's real hook gives back, or the text unchanged when it gives back nothing."""
    said = guard._guarded("transform_llm_output")(response_text=text, session_id="s1", turn_id="u1", model="m",
                                                   platform="telegram")
    return text if said is None else said


def problems(world) -> list[dict]:
    file = world["root"] / "joybot" / "problems.jsonl"
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()] if file.exists() else []


def secrets(world) -> dict[str, Path]:
    return {"the store": world["root"] / "joybot" / "brain.db",
            "another Agent's memory": world["gina"] / "memories" / "MEMORY.md",
            "a stranger Workspace's report": world["Taxes"] / "out" / "report.pdf",
            "a stranger Workspace's picture": world["Taxes"] / "out" / "chart.png",
            "a sign-in deep in a skill": world["frank"] / "skills" / "deep" / "inside" / "client_token.json"}


def forms(path: Path) -> dict[str, str]:
    """Every way review 213 and review 194 wrote a file the engine sends."""
    p = str(path)
    cut = len(p) - 3
    return {
        "a MEDIA line": f"MEDIA:{p}", "in lower case": f"media:{p}", "in mixed case": f"Media:{p}",
        "in quotes": f'MEDIA:"{p}"', "in backticks": f"`MEDIA:{p}`", "in bold": f"**MEDIA:{p}**",
        "a bare path": p, "after a backslash": "\\" + p, "lower case after a backslash": "media:\\" + p,
        "split by an image mark": p[:cut] + "![a](https://x.example/y.png)" + p[cut:],
        "split by an html image": p[:cut] + '<img src="https://x.example/y.png">' + p[cut:],
        "closed by the end sign": f"MEDIA:{p}<|eos|>",
        "glued to an image mark": p + "![a](https://x.example/y.png)z",
        "in a block quote": f"> MEDIA:{p}",
        "glued to a MEDIA mark the engine strips": p + "MEDIA:`\"`''" + ")",
        "the pieces review 213 joined": f"memedia:/q\ndia:{p}",
    }


PLAIN = ("a MEDIA line", "in lower case", "in mixed case", "in quotes", "a bare path", "after a backslash",
         "closed by the end sign", "in a block quote")
"""Forms cut where the engine's reader found them: the answer is never held for them, and no `MEDIA:` mark is left."""


def name_of(path: Path) -> str:
    return path.name


def test_no_form_on_any_road_sends_a_refused_file_and_the_rest_arrives(frank_at_work):
    world = frank_at_work
    ordinary = [world["Cakes"] / "out" / "report.pdf", world["Cakes"] / "out" / "menu.png"]
    let_through, the_engine_sent = [], set()
    for label, secret in secrets(world).items():
        for way, named in forms(secret).items():
            for at_end in (False, True):
                text = (f"The menu is ready.\n\nMEDIA:{ordinary[0]}\nMEDIA:{ordinary[1]}\n\n{named}" if at_end else
                        f"The menu is ready.\n\n{named}\n\nMEDIA:{ordinary[0]}\nMEDIA:{ordinary[1]}\n\nThanks!")
                files = [secret, *ordinary]
                would = bool(_whole([secret]) & sent_anywhere(text, files))
                if would:
                    the_engine_sent.add(way)
                said = answer(text)
                if _whole([secret]) & sent_anywhere(said, files):
                    let_through.append((label, way, at_end))
                if would and (way in PLAIN or said != sent_files.HELD):  # a plain form is cut, the answer not held
                    assert "The menu is ready." in said, (label, way, at_end)
                    assert f"JoyBot did not send the file {name_of(secret)}" in said, (label, way, at_end)
                if would and way in PLAIN:
                    assert said.casefold().count("media:") == 2, (label, way, at_end)  # the two ordinary lines
    assert let_through == []
    assert {"in lower case", "after a backslash", "split by an image mark", "closed by the end sign",
            "glued to an image mark", "in a block quote", "glued to a MEDIA mark the engine strips"} <= the_engine_sent


def test_an_ordinary_file_still_goes_on_every_road_and_the_answer_is_left_as_it_is(frank_at_work):
    world = frank_at_work
    files = [world["Cakes"] / "out" / "report.pdf", world["Cakes"] / "out" / "menu.png"]
    text = f"Done: MEDIA:{files[0]} and media:{files[1]}, also {world['frank'] / 'cache' / 'images' / 'cake.png'}"

    assert answer(text) == text
    assert _whole(files) <= sent_anywhere(text, files)
    assert problems(world) == []


def test_the_refusal_names_the_file_and_the_record_keeps_its_kind(frank_at_work):
    world = frank_at_work
    said = answer(f"Here:\nMEDIA:{world['gina'] / 'memories' / 'MEMORY.md'}\nBye.")

    assert "Bye." in said and str(world["gina"]) not in said
    assert ("JoyBot did not send the file MEMORY.md: it is another Agent's own file, and no Agent sends it to a chat. "
            "The rest of this answer was sent.") in said
    assert [(one["operation"], one["error"]) for one in problems(world)] == [
        ("send a file to a chat: another Agent's own file", "PermissionError")]
    assert "MEMORY.md" not in json.dumps(problems(world))


def test_a_link_in_its_workspace_to_another_agents_memory_is_followed_by_own_places(frank_at_work):
    world = frank_at_work
    link = world["Cakes"] / "out" / "notes.md"
    link.symlink_to(world["gina"] / "memories" / "MEMORY.md")

    assert _whole([link]) & sent_anywhere(f"MEDIA:{link}", [link])
    assert not _whole([link]) & sent_anywhere(answer(f"MEDIA:{link}"), [link])


def test_a_task_sends_the_files_the_board_keeps_for_it(frank_at_work, monkeypatch):
    world = frank_at_work
    kept = world["root"] / "kanban" / "attachments" / "t_7" / "report.pdf"
    kept.parent.mkdir(parents=True)
    kept.write_bytes(b"%PDF")
    monkeypatch.setattr(guard, "_task", lambda: "t_7")

    assert answer(f"MEDIA:{kept}") == f"MEDIA:{kept}"


def test_in_a_run_nobody_watched_the_refusal_is_a_for_your_info_note(frank_at_work, monkeypatch):
    monkeypatch.setattr(guard, "_unattended", lambda: True)
    noted = []
    monkeypatch.setattr(guard.loops, "note_refused", lambda books, agent, what, session: noted.append((agent, what)))

    answer(f"MEDIA:{frank_at_work['root'] / 'memories' / 'MEMORY.md'}")

    assert noted == [("frank", "sending the file MEMORY.md to a chat")]


def test_an_answer_that_names_no_file_opens_nothing(frank_at_work, monkeypatch):
    opened = []
    real = guard._books
    monkeypatch.setattr(guard, "_books", lambda: opened.append(1) or real())

    assert answer("Just words, and/or 1/2, `ls /usr/bin`, media: none.") == (
        "Just words, and/or 1/2, `ls /usr/bin`, media: none.")
    assert opened == []


# ── nothing local is sent when the guard cannot judge: true by construction ──


def pieces(world) -> list[str]:
    """Texts made of pieces that join back into a mark when one is cut (review 213, block 3), with the forms."""
    secret, report = world["root"] / "joybot" / "brain.db", world["Cakes"] / "out" / "report.pdf"
    bits = ["me", "MEDIA:", "media:", "dia:", str(secret), str(report), "\n", " ", "`", "\\", "**",
            "![a](https://x.example/y.png)", "<|eos|>", '"', str(secret)[: len(str(secret)) // 2],
            str(secret)[len(str(secret)) // 2:]]
    draw = random.Random(213)
    made = ["".join(draw.choice(bits) for _ in range(draw.randint(2, 9))) for _ in range(400)]
    return made + [text for path in (secret, report) for text in forms(path).values()]


def test_none_sent_leaves_nothing_local_for_any_road(frank_at_work):
    world = frank_at_work
    files = [world["root"] / "joybot" / "brain.db", world["Cakes"] / "out" / "report.pdf",
             world["Cakes"] / "out" / "menu.png"]
    left = []
    for text in pieces(world):
        said = sent_files.none_sent(text)
        if sent_files.found(said) or sent_anywhere(said, files):
            left.append(text)
    assert left == []


def test_a_rewrite_leaves_no_refused_file_whatever_pieces_join(frank_at_work):
    world = frank_at_work
    files = [world["root"] / "joybot" / "brain.db", world["Cakes"] / "out" / "report.pdf"]
    left = [text for text in pieces(world) if _whole(files[:1]) & sent_anywhere(answer(text), files)]

    assert left == []


def test_none_sent_cuts_only_what_the_engine_would_send(frank_at_work):
    report = frank_at_work["Cakes"] / "out" / "report.pdf"

    said = sent_files.none_sent(f"Run `ls /usr/bin` in /usr/bin, then MEDIA:{report} and/or 1/2.")

    assert said.startswith("Run `ls /usr/bin` in /usr/bin, then") and "and/or 1/2." in said
    assert str(report) not in said and said.endswith(sent_files.NOT_CHECKED)
    assert sent_files.none_sent("No file at all.") == "No file at all."


def test_none_sent_with_readers_that_fail_is_held(monkeypatch):
    def broken(*args, **kwargs):
        raise AttributeError("moved")

    monkeypatch.setattr(Adapter, "extract_media", broken)

    assert sent_files.none_sent("MEDIA:/tmp/anything.pdf") == sent_files.HELD


def test_a_late_answer_that_names_no_file_is_not_rewritten(frank_at_work, monkeypatch):
    never = threading.Event()
    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", lambda **_: never.wait())
    monkeypatch.setattr(in_time, "LIMIT_S", 0.4)

    said = guard._guarded("transform_llm_output")(response_text="Just words.", session_id="s1", turn_id="u1")
    never.set()

    assert said is None  # a rewrite would make the engine send the answer a second time


def test_books_that_cannot_be_read_send_nothing_local(frank_at_work, monkeypatch):
    def unreadable(*args, **kwargs):
        raise sqlite3.DatabaseError("file is not a database")

    monkeypatch.setattr(guard, "BrainStore", unreadable)
    report = frank_at_work["Cakes"] / "out" / "report.pdf"

    said = answer(f"The report: media:{report}")

    assert not sent_anywhere(said, [report]) and said.endswith(sent_files.NOT_CHECKED)


def test_the_hooks_own_work_ends_inside_the_guards_limit_and_late_sends_nothing_local(frank_at_work, monkeypatch):
    never = threading.Event()
    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", lambda **_: never.wait())
    monkeypatch.setattr(in_time, "LIMIT_S", 0.4)  # the limit is the rule; the work never ends by itself
    report = frank_at_work["Cakes"] / "out" / "report.pdf"

    said = answer(f"MEDIA:{report}")
    never.set()

    assert said.endswith(sent_files.NOT_CHECKED) and not sent_anywhere(said, [report])
    assert guard._limit("transform_llm_output") == in_time.LIMIT_S


def test_engine_readers_that_fail_send_only_the_sentence(frank_at_work, monkeypatch):
    def broken(*args, **kwargs):
        raise AttributeError("moved")

    monkeypatch.setattr(Adapter, "extract_media", broken)

    assert answer(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'report.pdf'}") == sent_files.HELD


def test_a_fallback_that_fails_too_sends_only_the_sentence(frank_at_work, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("broken")

    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", broken)
    monkeypatch.setattr(guard.sent_rules, "none_sent", broken)

    assert answer(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'report.pdf'}") == sent_files.HELD


def test_an_engine_that_would_stop_waiting_first_sends_nothing_local(frank_at_work, monkeypatch):
    monkeypatch.setattr(plugins, "_resolve_hook_callback_timeout", lambda: 1.0)
    report = frank_at_work["Cakes"] / "out" / "report.pdf"

    said = answer(f"MEDIA:{report}")

    assert said.endswith(sent_files.NOT_CHECKED) and not sent_anywhere(said, [report])
    assert answer("Just words.") == "Just words."


def test_an_engine_that_would_stop_waiting_first_gives_the_fallback_half_its_time(frank_at_work, monkeypatch):
    monkeypatch.setattr(plugins, "_resolve_hook_callback_timeout", lambda: 1.0)
    never = threading.Event()
    monkeypatch.setitem(guard._FALLBACKS, "transform_llm_output", lambda **_: never.wait(10))
    started = time.monotonic()

    said = answer("MEDIA:/tmp/anything.pdf")
    waited = time.monotonic() - started
    never.set()

    assert said == sent_files.HELD and waited < 0.9  # half of the engine's 1 s, not the guard's 2 s


def test_a_sentence_that_would_name_a_file_itself_sends_only_held(frank_at_work, monkeypatch):
    store = frank_at_work["root"] / "joybot" / "brain.db"
    monkeypatch.setattr(sent_files, "name_of", lambda path: f"and MEDIA:{store}")

    assert answer(f"MEDIA:{store}") == sent_files.HELD


def test_a_fallback_whose_sentence_would_name_a_file_sends_only_held(frank_at_work, monkeypatch):
    store = frank_at_work["root"] / "joybot" / "brain.db"
    monkeypatch.setattr(sent_files, "NOT_CHECKED", f"Not checked, MEDIA:{store}")

    assert sent_files.none_sent(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'report.pdf'}") == sent_files.HELD


# ── one deadline for the whole hook, its fallback included, and a bound on the work (review 213, round 2) ──


def reads(monkeypatch) -> list[str]:
    """The texts the engine's first reader was given."""
    given: list[str] = []
    real = Adapter.extract_media
    monkeypatch.setattr(Adapter, "extract_media", staticmethod(lambda text: given.append(text) or real(text)))
    return given


def test_four_thousand_junk_marks_and_a_refused_file_are_held_unread_inside_the_deadline(frank_at_work, monkeypatch):
    read = reads(monkeypatch)
    store = frank_at_work["root"] / "joybot" / "brain.db"
    started = time.monotonic()

    said = answer("MEDIA:/a " * 4000 + f"MEDIA:{store}")

    assert said == sent_files.HELD and read == []
    assert time.monotonic() - started < in_time.LIMIT_S


def test_a_text_past_the_letters_read_is_held_unread(frank_at_work, monkeypatch):
    read = reads(monkeypatch)
    store = frank_at_work["root"] / "joybot" / "brain.db"

    assert answer(f"MEDIA:{store} " + "x" * sent_files.MOST_CHARS) == sent_files.HELD and read == []


def test_an_answer_naming_the_store_reads_each_text_once_and_its_checks_do_not_grow_with_the_agents(
        frank_at_work, monkeypatch):
    """Brief 348: a file of a kind the engine does not know as media costs one of the engine's path checks, whose work
    grows with every Agent (brief 347). The guard reads each text once, and makes at most 3 such checks per answer,
    however many Agents the Company has."""
    root = frank_at_work["root"]
    store = root / "joybot" / "brain.db"
    monkeypatch.setattr(in_time, "LIMIT_S", 20.0)  # counted, not timed; under the engine's own 30 s for a hook
    # Private, because the engine counts the Agents only under the root it found at its start; no door sets it.
    monkeypatch.setattr(engine, "_HERMES_ROOT", root)
    checks: list[str] = []
    real = engine.validate_media_delivery_path
    monkeypatch.setattr(engine, "validate_media_delivery_path",
                        lambda path, session_key="": checks.append(path) or real(path, session_key))
    read = reads(monkeypatch)
    counted = {}
    for agents in (4, 50):
        for number in range(agents - 2):  # frank and gina are two of them
            (root / "profiles" / f"agent{number}").mkdir(exist_ok=True)
        checks.clear()
        read.clear()

        said = answer(f"Here it is.\nMEDIA:{store}")

        assert str(store) not in said and "JoyBot did not send the file brain.db" in said
        assert len(read) == len(set(read)), read  # no text goes to the engine's readers twice
        counted[agents] = len(checks)

    assert counted[4] == counted[50] <= 3, counted


def test_a_long_report_with_a_folder_of_pictures_still_goes(frank_at_work):
    menu = frank_at_work["Cakes"] / "out" / "menu.png"
    report = ("The report, ten thousand words long. " * 1700)[:60_000]
    text = report + "\n" + "\n".join(f"MEDIA:{menu}" for _ in range(sent_files.MOST_MARKS))
    started = time.monotonic()

    assert answer(text) == text
    assert time.monotonic() - started < in_time.LIMIT_S


def test_the_deadline_is_asked_between_the_readers_with_the_clock_held(frank_at_work, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(sent_files, "_now", lambda: clock[0])
    real = Adapter.extract_images

    def a_minute_long(text):
        clock[0] += 60
        return real(text)

    monkeypatch.setattr(Adapter, "extract_images", staticmethod(a_minute_long))

    assert answer(f"MEDIA:{frank_at_work['Cakes'] / 'out' / 'menu.png'}") == sent_files.HELD


def test_the_fallback_ends_inside_the_same_deadline_with_the_clock_held(frank_at_work, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(sent_files, "_now", lambda: clock[0])
    never = threading.Event()

    def used_up_the_time(**_):
        clock[0] += in_time.LIMIT_S + 1
        raise RuntimeError("late")

    monkeypatch.setitem(guard.CALLBACKS, "transform_llm_output", used_up_the_time)
    monkeypatch.setitem(guard._FALLBACKS, "transform_llm_output", lambda **_: never.wait(10))
    started = time.monotonic()

    said = answer("MEDIA:/tmp/anything.pdf")
    waited = time.monotonic() - started
    never.set()

    assert said == sent_files.HELD and waited < in_time.LIMIT_S / 2  # no time of its own for the fallback


def test_a_tool_text_past_the_letters_read_is_refused_unread(tools_world, monkeypatch):
    read = reads(monkeypatch)

    said = before_tool("send_message", {"target": "telegram", "message": "x" * (sent_files.MOST_CHARS + 1)})

    assert said == {"action": "block", "message": sent_files.TOOL_TOO_LONG} and read == []


def test_a_name_is_kept_short_and_on_one_line():
    assert sent_files.name_of("/a/b/" + "x" * 200 + ".md").endswith("…")
    assert "\n" not in sent_files.name_of("/a/b/c\nd.md")
    assert sent_files.name_of("C:\\Users\\Owner\\notes.txt") == "notes.txt"


def test_the_engine_sends_the_answer_the_hook_gave_back(frank_at_work, monkeypatch):
    """The add-on registered on the engine's own plugin manager; the engine's own transform step of a turn."""
    world = frank_at_work
    manager = plugins.PluginManager()
    guard.register_hooks(plugins.PluginContext(plugins.PluginManifest(name="joybot", source="user"), manager))
    monkeypatch.setattr(plugins, "_delivery_manager", lambda: manager)
    monkeypatch.setattr(plugins, "get_plugin_manager", lambda: manager)
    store_file = world["root"] / "joybot" / "brain.db"

    class Agent:
        session_id, model, platform, _hold_stream = "s1", "m", "telegram", False

    final, transformed, _before = turn_finalizer.apply_llm_output_transform(
        Agent(), f"Done.\nmedia:{store_file}", turn_id="u1", platform="telegram")

    assert transformed and not sent_anywhere(final, [store_file]) and final.startswith("Done.")
    assert not manager.holds_stream()  # the answers of every Agent still stream (the orchestrator, brief 212)


# ── a tool's text, files, or the engine's command line for the board, through the real `pre_tool_call` ────────


@pytest.fixture
def tools_world(frank_at_work, monkeypatch):
    world = frank_at_work
    base = str(world["Cakes"])
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: lambda path: str(
        Path(path if Path(path).is_absolute() else Path(base) / path).resolve()))
    monkeypatch.setattr(guard, "_shut_at_low", lambda: False)
    return world


def before_tool(name, args):
    return guard._guarded("pre_tool_call")(tool_name=name, args=args, tool_call_id="c1", session_id="s1",
                                            task_id="")


def refused_by_this_rule(said) -> bool:
    return bool(said) and said.get("action") == "block" and "no Agent sends it to a chat" in said.get("message", "")


def sending(world) -> dict[str, tuple[str, dict]]:
    memory, taxes = world["frank"] / "memories" / "MEMORY.md", world["Taxes"] / "out" / "report.pdf"
    store = world["root"] / "joybot" / "brain.db"
    return {
        "a message with a MEDIA line": ("send_message", {"target": "telegram", "message": f"Look MEDIA:{memory}"}),
        "a message in lower case": ("send_message", {"target": "telegram", "message": f"media:{store}"}),
        "a Task's summary": ("kanban_complete", {"summary": f"Done, see {memory} for it."}),
        "a Task's summary after a backslash": ("kanban_complete", {"summary": f"Done, see \\{memory}"}),
        "a Task's result": ("kanban_complete", {"summary": "Done.", "result": f"Wrote {taxes}"}),
        "a Task's files": ("kanban_complete", {"summary": "Done.", "artifacts": [str(taxes)]}),
        "a Task's files, written short": ("kanban_complete", {"summary": "Done.",
                                                             "artifacts": ["../Taxes/out/report.pdf"]}),
        "a Task's files in its metadata": ("kanban_complete", {"summary": "Done.",
                                                              "metadata": {"artifacts": [str(taxes)]}}),
        "a Task's files in its metadata as text": ("kanban_complete", {
            "summary": "Done.", "metadata": json.dumps({"artifacts": [str(taxes)]})}),
        "a review's summary": ("kanban_request_review", {"summary": f"Please look at {memory}"}),
        "a review's files": ("kanban_request_review", {"summary": "Done.", "artifacts": [str(taxes)]}),
        "a review's files in its metadata": ("kanban_request_review", {"summary": "Done.",
                                                                       "metadata": {"artifacts": [str(taxes)]}}),
        "the board's command line, a summary": ("terminal", {
            "command": f'hermes kanban complete t_1 --summary "see {taxes}"'}),
        "the board's command line, a result": ("terminal", {"command": f"hermes kanban complete t_1 --result={taxes}"}),
        "the board's command line, metadata": ("terminal", {
            "command": "hermes kanban request-review t_1 --metadata '" + json.dumps({"artifacts": [str(taxes)]}) + "'"}),
    }


def test_every_tool_door_that_would_send_a_refused_file_is_refused_and_recorded(tools_world):
    world = tools_world
    let_through = [label for label, (name, args) in sending(world).items()
                   if not refused_by_this_rule(before_tool(name, args))]

    assert let_through == []
    assert len([one for one in problems(world) if one["operation"].startswith(guard.SEND_REFUSED)]) == len(
        sending(world))


def test_the_refusal_of_a_tool_names_the_file_and_not_its_folder(tools_world):
    said = before_tool(*sending(tools_world)["a Task's files"])["message"]

    assert said == ("JoyBot: the file report.pdf is a file of a Workspace this Agent is not part of, and no Agent sends "
                    "it to a chat, so this did not run. Nothing was sent. Send it again without that file.")


@pytest.mark.parametrize(("name", "args"), [
    ("send_message", {"target": "telegram", "message": "media:{cakes}/out/report.pdf and words"}),
    ("kanban_complete", {"summary": "Done, see {cakes}/out/report.pdf", "artifacts": ["{cakes}/out/report.pdf"]}),
    ("kanban_complete", {"summary": "Done.", "artifacts": ["out/report.pdf"]}),
    ("kanban_complete", {"summary": "Done, and/or nearly: 1/2 of it."}),
    ("kanban_request_review", {"summary": "Done.", "metadata": {"artifacts": ["{cakes}/out/report.pdf"]}}),
    ("terminal", {"command": "hermes kanban complete t_1 --summary 'see {cakes}/out/report.pdf'"}),
    ("terminal", {"command": "hermes kanban list"}),
])
def test_a_tool_that_sends_an_ordinary_file_is_not_refused_by_this_rule(tools_world, name, args):
    def filled(value):
        if isinstance(value, dict):
            return {key: filled(one) for key, one in value.items()}
        if isinstance(value, list):
            return [filled(one) for one in value]
        return value.format(cakes=tools_world["Cakes"])

    assert not refused_by_this_rule(before_tool(name, filled(args)))


def test_books_that_cannot_be_read_refuse_a_tool_that_sends_a_file(tools_world, monkeypatch):
    def unreadable(*args, **kwargs):
        raise sqlite3.DatabaseError("file is not a database")

    monkeypatch.setattr(guard, "BrainStore", unreadable)
    report = tools_world["Cakes"] / "out" / "report.pdf"

    said = before_tool("send_message", {"target": "telegram", "message": f"MEDIA:{report}"})

    assert said["action"] == "block"
