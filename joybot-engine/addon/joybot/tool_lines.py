"""What every tool opens (brief 220): one line per tool, the one table `own_places.py` judges by.

Four times a tool the guard's rule did not know made the hole (review 194, rounds 3 to 6: the search, a skill's files,
the search of past conversations, speech). Each line names every field of its tool and says what the field opens, how,
and from which folder a relative value is read. A field that opens nothing is `TEXT`. Only `own_places.py` reads this
table; `tests/test_tool_lines.py` holds it against the engine's live registry, so an engine that gains or renames a
tool or a field fails a test instead of opening a hole. The test reads each tool's fixed schema and what its
`dynamic_schema_overrides` show with every setting that adds a field switched on (a picture model that edits, a voice
service, the other patch form, a browser consent).

What no test can know (review 222, block 3): a field a handler reads that no schema shows, and the fields a delegation
provider of another maker adds to a Task (`tools/delegate_tool_routes.py:schema_extension`; the engine ships only the
default, which adds none). Such fields are on the lines as `declared=False`, found by reading every handler of the
registry by hand (brief 220, send-back 1); a later engine is read again by whoever brings it in.
A field behind a capability flag the test does not switch on is not seen; the test fails when a schema builder reads
a key it does not know (the engine keeps no one list of its capability flags).

What every tool meets whatever its line says (the floor, in `own_places._judged_call`): the Vault's rule; a `file:`
address, read from the engine's own folder too; a whole value that is a path by its form, read as a write from where the
Agent stands; a field that names an Agent (`AGENT`, `SESSION`, `DELIVER` below, read in every tool at any depth); and a
command's fields (`vault._COMMAND_FIELDS`), read word by word. A line never takes the floor away.

A tool with no line (a later engine's, a connector's, a plugin's) meets the widest reading on top of the floor
(`own_places._unknown_held`).
"""

from __future__ import annotations

from typing import Any, NamedTuple

STANDS, ENGINE, HOME, OWNER, ATTACHMENTS = "stands", "engine", "home", "owner", "attachments"
"""The folders a relative value may be read from: where the Agent's work stands, the engine's own folder (where its
process stands: on Windows the data folder, or `hermes-agent/` inside it), the Agent's home, and the Owner's own home
(the desktop app's: the preview pane looks there for a name it does not find where the work stands), and, by its
base name, the data folder's `attachments/` (the preview pane's last try)."""

TEXT = "text"
"""Opens nothing: words, numbers, ids, choices."""
FILE_READ = "file-read"
"""A file tool's path, read (`read_file`): judged as the engine's file tools read it (`resolve`)."""
LIST = "list"
"""A file tool's folder, read with every file below it (`search_files`): a walk of what is below (brief 211)."""
FILE_WRITE = "file-write"
"""A file tool's path, written (`write_file`, `patch`, with the files a patch's text names): nothing in the data folder."""
READ = "read"
"""A path the tool opens and reads, other than the file tools'."""
WRITE = "write"
"""A path the tool writes, other than the file tools'."""
SKILL_FILE = "skill-file"
"""A file below one of the Agent's skills, by the skill's name (`skill_view`, review 194 round 3)."""
COMMAND = "command"
"""A command line the tool runs (`terminal`): read word by word, past the shells it is handed to."""
TYPED = "typed"
"""Text typed into a running command when the call's `action` is write or submit (`process_manage`): a command."""
AGENT = "agent"
"""Names an Agent whose home the tool opens for it (brief 211). Read in every tool, at any depth (the floor)."""
SESSION = "session"
"""Names a conversation, `<Agent>/<id>` for another Agent's. Read in every tool, at any depth (the floor)."""
DELIVER = "deliver"
"""Where an answer is delivered: `bot-chat:<Agent>` is that Agent's chat. Read in every field that says deliver."""
SEND = "send"
"""An address the tool sends to or fetches from, outside the computer. The guard's send rules judge it; a `file:`
address is a path by its form (the floor)."""
STAND = "stand"
"""Moves where the Agent's work stands: it opens nothing itself, and every later call is judged where it then stands
(`folder.hermes_base`). An absolute path in it is judged by the floor."""
DOOR = "door"
"""A place the tool's own code holds inside its own folder (the engine's, or Joyfillia's): the comment says where."""
BOARD = "board"
"""The board's or a Mission's own: their tools say who may see what (brief 211)."""
RUNS = "runs"
"""Code, clicks or keys the tool runs where this reading cannot follow: off at Low (`low.SHUT_TOOLS`)."""

JUDGED = frozenset({FILE_READ, LIST, FILE_WRITE, READ, WRITE, SKILL_FILE, COMMAND, TYPED})
"""The kinds `own_places._judged_call` judges by the line. The others are judged by the floor; the line says why."""


class Opens(NamedTuple):
    how: str
    froms: frozenset[str] = frozenset()
    declared: bool = True
    """False: a field the engine's code reads that its schema does not show (`patch`'s `patch`)."""


_TEXT = Opens(TEXT)
_FROM_BOTH = frozenset({STANDS, ENGINE})
_PICTURE = Opens(READ, _FROM_BOTH)
"""A picture or a video read from a path: the engine opens a relative one from its own folder
(`tools/image_source.py`, `agent/image_routing.py:550`); judged from where the Agent stands as well."""


def _line(text: str = "", opened: dict[str, Opens] | None = None, hidden: str = "") -> dict[str, Opens]:
    """A tool's line: the fields named in `text` open nothing; `opened` says what the others open; `hidden` names
    fields its handler reads that no schema shows (they open nothing; one that opens is in `opened`, not declared)."""
    line = dict.fromkeys(text.split(), _TEXT)
    line.update(dict.fromkeys(hidden.split(), Opens(TEXT, declared=False)))
    line.update(opened or {})
    return line


def _kanban(text: str, opened: dict[str, Opens] | None = None) -> dict[str, Opens]:
    """A board tool's line: its `board` and `task_id` are the board's own."""
    return _line(text, {"board": Opens(BOARD), "task_id": Opens(BOARD), **(opened or {})})


LINES: dict[str, dict[str, Opens]] = {
    # ── the file tools ──
    "read_file": _line("offset limit", {
        "path": Opens(FILE_READ, frozenset({STANDS})),
        # Aliases the rule has always read as the path (brief 183).
        "file": Opens(FILE_READ, frozenset({STANDS}), declared=False),
        "file_path": Opens(FILE_READ, frozenset({STANDS}), declared=False),
    }),
    "search_files": _line("pattern target file_glob limit offset order output_mode context", {
        "path": Opens(LIST, frozenset({STANDS})),
        "file": Opens(LIST, frozenset({STANDS}), declared=False),
        "file_path": Opens(LIST, frozenset({STANDS}), declared=False),
    }),
    "write_file": _line("content", {"path": Opens(FILE_WRITE, frozenset({STANDS}))}, hidden="cross_profile"),
    "patch": _line("old_string new_string replace_all mode", {
        "path": Opens(FILE_WRITE, frozenset({STANDS})),
        "patch": Opens(FILE_WRITE, frozenset({STANDS})),  # a patch's text names files (`folder.named_paths`)
    }, hidden="cross_profile"),
    # ── commands and code ──
    "terminal": _line("background timeout pty notify heartbeat persist_on_release", hidden="notify_on_complete watch_patterns", opened={
        "command": Opens(COMMAND, frozenset({STANDS})),
        "workdir": Opens(STAND),  # read with the command, as where it runs (`own_places._command_refusal`)
    }),
    "process_manage": _line("action session_id timeout offset limit", {"data": Opens(TYPED, frozenset({STANDS}))}),
    "close_terminal": _line("process_id"),
    "read_terminal": _line("start_line count"),
    "read_window_below": _line(),
    "execute_code": _line("reset", {"code": Opens(RUNS)}),
    "browser_exec": _line("session timeout_s local", {"code": Opens(RUNS)}),
    "browser_cdp": _line("target_id frame_id timeout", {"method": Opens(RUNS), "params": Opens(RUNS)}),
    "computer_use": _line(
        "action mode app pid window_id element coordinate button modifiers from_element to_element from_coordinate "
        "to_coordinate direction amount seconds raise_window delivery_mode bring_to_front capture_after",
        {"value": Opens(RUNS), "text": Opens(RUNS), "keys": Opens(RUNS)}),
    # ── pictures, video, speech ──
    "vision_analyze": _line("question region", {"image_url": _PICTURE}),
    "video_analyze": _line("question", {"video_url": _PICTURE}),
    "text_to_speech": _line(
        "text speed instructions voice_id find_voices.query find_voices.page find_voices.page_size find_voices.sort "
        "find_voices.source find_voices.gender find_voices.age find_voices.accent find_voices.language "
        "find_voices.use_case", {
        # The engine writes a relative path from its own folder (`tools/tts_tool.py:_resolve_output_base`): review
        # 194, round 6, point 3. Judged from where the Agent stands as well.
        "output_path": Opens(WRITE, _FROM_BOTH),
    }),
    # The source pictures are read through the picture readers' resolver, from the engine's own folder too
    # (`image_generation_tool.py:_inline_fal_sources`; review 222, block 2).
    "image_generate": _line("prompt aspect_ratio upscale creativity thinking resolution intensity complexity movement",
                            {"image_url": _PICTURE, "reference_image_urls": _PICTURE}),
    "video_generate": _line("prompt duration aspect_ratio resolution negative_prompt audio seed upscale",
                            {"image_url": _PICTURE, "reference_image_urls": _PICTURE}),
    "xai_video_edit": _line("prompt", {"video_url": Opens(SEND)}),  # an https address only (`xai_video_tools.py:92`)
    "xai_video_extend": _line("prompt duration", {"video_url": Opens(SEND)}),
    # ── skills, memory, conversations ──
    "skill_view": _line("name", {"file_path": Opens(SKILL_FILE, frozenset({HOME}))}),
    "skills_list": _line("category"),
    "skill_manage": _line(
        "operations[].action operations[].name operations[].category operations[].content operations[].old_string "
        "operations[].new_string operations[].replace_all operations[].file_content operations[].absorbed_into",
        # The engine's door to the Agent's own skills: held inside the skill's folder (`skill_manager_tool.py:387`).
        {"operations[].file_path": Opens(DOOR, frozenset({HOME}))}),
    "memory": _line("target operations[].action operations[].content operations[].old_text"),
    "session_search": _line(
        "query limit sort detail after before exclude_session_ids around_message_id window role_filter",
        {"profile": Opens(AGENT), "session_id": Opens(SESSION)}),
    "todo_list": _line("merge todos[].id todos[].content todos[].status todos[].parent"),
    "clarify": _line("questions[].question questions[].choices questions[].multi_select"),
    # ── work handed on ──
    "delegate_task": _line(
        "action subagent_id message tasks[].goal tasks[].context tasks[].output_schema tasks[].group",
        hidden="goal context max_iterations role output_schema background", opened=
        {"tasks[].images": _PICTURE,
         "images": Opens(READ, _FROM_BOTH, declared=False)}),  # the older top-level field (`delegate_tool.py:942`)
    "cronjob_manage": _line(
        "action job_id paused paused_reason pinned prompt schedule name repeat skills catch_up no_agent context_from "
        "continuity enabled_toolsets timezone attach_to_session",
        hidden="skill model provider reasoning_effort include_disabled grace_minutes", opened={
         "deliver": Opens(DELIVER), "failure_deliver": Opens(DELIVER),
         "session_id": Opens(SESSION, declared=False),
         "base_url": Opens(SEND, declared=False), "monitor_url": Opens(SEND, declared=False),
         "monitor_script": Opens(DOOR, frozenset({HOME}), declared=False),
         # An absolute path to an existing Python only (`cron/scheduler_script.py:369`); the floor judges it.
         "interpreter": Opens(RUNS, declared=False),
         # A script under the home's `scripts/`, held inside it (`cronjob_job_args.py:416`); a command's field.
         "script": Opens(DOOR, frozenset({HOME})), "monitor": Opens(DOOR, frozenset({HOME})),
         "workdir": Opens(STAND)}),  # an absolute path only (`cron/jobs.py:1670`)
    # ── the board ──
    "kanban_attach": _kanban("content_base64 content_type", {
        "filename": Opens(BOARD)}),  # cut to a bare name in the board's own folder (`kanban_db.py:1759`)
    "kanban_attach_url": _kanban("content_type", {"url": Opens(SEND), "filename": Opens(BOARD)}),
    "kanban_attachments": _kanban(""),
    "kanban_block": _kanban("reason kind"),
    "kanban_comment": _kanban("body"),
    # Artifacts are copied only from inside the Task's own scratch folder (`kanban_db.py:2957`).
    "kanban_complete": _kanban("summary metadata result created_cards", {"artifacts": Opens(BOARD)}),
    "kanban_create": _line(
        "title body parents tenant priority workspace_kind project triage idempotency_key max_runtime_seconds "
        "initial_status skills goal_mode completion_contract goal_max_turns model provider",
        {"board": Opens(BOARD), "assignee": Opens(BOARD), "workspace_path": Opens(STAND),
         "session_id": Opens(SESSION, declared=False)}, hidden="project_id"),
    "kanban_heartbeat": _kanban("note"),
    "kanban_link": _line("parent_id child_id", {"board": Opens(BOARD)}),
    "kanban_list": _line("status tenant include_archived limit", {"board": Opens(BOARD), "assignee": Opens(BOARD)}),
    "kanban_request_changes": _kanban("reason"),
    "kanban_request_review": _kanban("summary metadata", {"reviewer": Opens(BOARD), "artifacts": Opens(BOARD)}),
    "kanban_schedule": _kanban("reason"),
    "kanban_show": _kanban(""),
    "kanban_unblock": _kanban(""),
    # ── the web and other Agents' services ──
    "web_search": _line("query limit"),
    "web_extract": _line("char_limit", {"urls": Opens(SEND)}),  # addresses, held by `url_safety`
    "x_search": _line("query allowed_x_handles excluded_x_handles from_date to_date enable_image_understanding "
                      "enable_video_understanding"),
    "a2a_call": _line("message context_id", {  # a peer's name or an http address, by any of three names
        "agent": Opens(SEND), "agent_name": Opens(SEND, declared=False), "name": Opens(SEND, declared=False)}),
    # A `file:` address reads only `<it>/.well-known/agent-card.json` (`a2a/tools.py:_fetch_card`); the floor judges it.
    "a2a_discover": _line("", {"url": Opens(SEND)}),
    "a2a_history": _line("context_id limit"),
    "a2a_list": _line(),
    "a2a_orchestrate": _line("capability message mode context_id"),
    "discord": _line("action guild_id channel_id user_id role_id message_id query name limit before after "
                     "auto_archive_duration"),
    "discord_admin": _line("action guild_id channel_id user_id role_id message_id query name limit before after "
                           "auto_archive_duration"),
    "feishu_doc_read": _line("doc_token"),
    "feishu_drive_add_comment": _line("file_token content file_type"),
    "feishu_drive_list_comment_replies": _line("file_token comment_id file_type page_size page_token"),
    "feishu_drive_list_comments": _line("file_token file_type is_whole page_size page_token"),
    "feishu_drive_reply_comment": _line("file_token comment_id content file_type"),
    "react_to_message": _line("emoji message_row_id messages_back"),
    # The engine's earlier messaging tool, still named by its code (`agent/display.py:478`): a chat address and words.
    "send_message": _line("action message", {"target": Opens(SEND)}),
    "manage_connections": _line("action force connectors connectors[].name connectors[].mcp connectors[].alias "
                                "connectors[].to"),
    "manage_catalog": _line("action kind query items[].kind items[].id reason"),
    # ── the desktop app ──
    # A file path is shown in the preview pane, and its `read` gives the Agent the text
    # (`open_preview_tool.py:_local_fs_path`): a relative one from the engine's own folder too.
    # Where a relative name is not found, the app tries `<the Owner's home>/<name>` (`apps/desktop/electron/main.ts:
    # 5678-5685`, `hardening.ts:474-484`): read from there too (review 222, round 7, should-fix 4); then
    # `<data folder>/attachments/<its base name>` (`hardening.ts:483`): read from there too (round 8, should-fix 4).
    "desktop_preview": _line("action label start count",
                             {"url": Opens(READ, frozenset({STANDS, ENGINE, OWNER, ATTACHMENTS}))}),
    "desktop_project": _line("action name", {"path": Opens(STAND)}),  # `project_tools.py:112`: where the work stands
    "drive_preview": _line("action ref selector text submit key allow_shortcut amount to max full"),
    "annotate_preview": _line("action ref selector label"),
    "browser_dialog": _line("action prompt_text dialog_id"),
    "browser_vault": _line("action handle backend label target"),  # the Vault's own handles, never a value
    "focus_pane": _line("pane"),
    "gui_tour": _line("action surface selector title text side steps[].selector steps[].title steps[].text "
                      "steps[].side preset step_index"),
    "set_theme": _line("accent mode layout picker"),
    "setup_beat": _line("beat question value skip suggest options[].id options[].label"),
    "show_tip": _line("text selector title side"),
    # ── Joyfillia's own tools (`BrainProvider.get_tool_schemas`) ──
    "brain_remember": _line("text stated_by_owner workspace page"),  # the Brain's own door, in its store
    "brain_search": _line("query"),
    "mission_plan": _line("mission finish_line tasks[].title tasks[].what tasks[].finish_line tasks[].after",
                          {"tasks[].agent": Opens(BOARD), "reviewer": Opens(BOARD)}),  # Members only (`missions.py`)
    "roadmap": _line("action workspace card title text column priority area"),
    # Files named inside the Workspace's folder, held there by `publish.check`.
    "publish_copy": _line("workspace title link", {"files": Opens(DOOR)}),
    "show_live": _line("port program hours title", {"path": Opens(TEXT)}),  # a program's path, named, never opened
    "plugin_start": _line("id kind name workspace"),
    # A plugin's folder inside the Workspace's folder, held there by `plugin_shelf.folder_in`.
    "plugin_check": _line("examples workspace", {"path": Opens(DOOR)}),
    "plugin_install": _line("workspace", {"path": Opens(DOOR)}),
    "plugins_list": _line(),
    "plugin_use": _line("plugin action input workspace"),  # `plugin_door.judge` owns its rule
}


def line(tool_name: object) -> dict[str, Opens] | None:
    """The line of a tool, or None when it has none."""
    return LINES.get(tool_name) if isinstance(tool_name, str) else None


def fields(how: str) -> dict[str, frozenset[str]]:
    """Every tool's fields judged `how`, with the folders each is read from: {"tool.field": froms}."""
    return {f"{tool}.{name}": opens.froms for tool, one in LINES.items() for name, opens in one.items()
            if opens.how == how}


def field_names(how: str) -> frozenset[str]:
    """The last name of every field judged `how`, of any tool (`profile` for `AGENT`)."""
    return frozenset(name.rsplit(".", 1)[-1] for tool, one in LINES.items() for name, opens in one.items()
                     if opens.how == how)


def values(args: object, field: str) -> list[str]:
    """The strings a call gives a field of its line (`tasks[].images`: every task's pictures), lists entered."""
    found: list[Any] = [args]
    for name in field.replace("[]", "").split("."):
        step: list[Any] = []
        for one in found:
            for item in (one if isinstance(one, list) else [one]):
                if isinstance(item, dict) and name in item:
                    step.append(item[name])
        found = step
    flat: list[str] = []
    for one in found:
        flat += [item for item in (one if isinstance(one, list) else [one]) if isinstance(item, str)]
    return flat


def schema_fields(schema: object, name: str = "") -> set[str]:
    """Every field a tool's schema shows (its `parameters`), as the lines write them: `a.b` for an object's field,
    `a[].b` for one of a list's objects; a list of plain values is its own field."""
    if not isinstance(schema, dict):
        return {name} if name else set()
    found: set[str] = set()
    for alternative in [*schema.get("anyOf", []), *schema.get("oneOf", [])]:
        found |= schema_fields(alternative, name)
    for key, one in (schema.get("properties") or {}).items():
        found |= schema_fields(one, f"{name}.{key}" if name else key)
    items = schema.get("items")
    if isinstance(items, dict):
        found |= {name if one == f"{name}[]" else one for one in schema_fields(items, f"{name}[]")}
    if not found and name:
        found = {name}
    return found
