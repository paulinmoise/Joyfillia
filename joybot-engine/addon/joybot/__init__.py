"""JoyBot's Brain, as a Hermes memory add-on (a MemoryProvider).

Every Agent loads its own copy of this folder. All copies read and write one store in
the data folder the Agents share, which is what lets one Agent find what another recorded.

Hermes catches and logs anything an add-on raises, where the Owner never looks. So
nothing here raises into a turn: a failure is noted for the Brain screen and the Agent
carries on without the Brain.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

from agent.memory_provider import MemoryProvider

from . import (
    attach, handoff, library, missions, notes, online, own_words, plan, plugin_door, plugin_shelf, publish, recall,
    roadmap, session_copies, teams,
)
from . import live  # stage 7, phase 11
from .access import CHIEF_OF_STAFF, home_for, scope_for, target_for, writable_for
from .attach import ADDON_NAME, brain_root
from .books import Books
from .folder import hermes_base
from .guard import on_agent_loaded, register_hooks
from .mission_books import MissionBooks
from .staff import Staff
from .store import MAX_TEXT, BrainStore, Workspace, note_problem

_VERSION = int((Path(__file__).resolve().parent / "VERSION").read_text(encoding="utf-8").strip())
_SEARCH_LIMIT = 10
_UNREACHABLE = "The Brain could not be reached."
_SENTENCE_ENDS = (". ", "! ", "? ", ".\n", "!\n", "?\n")


def agent_id_for(identity: str, hermes_home: str | Path) -> str:
    """The Agent's id. Hermes names it, except for a data folder in an unusual place ('custom')."""
    if identity and identity != "custom":
        return identity
    home = Path(hermes_home)
    return home.name if home.parent.name == "profiles" else "default"


def fit(text: str) -> str:
    """`text`, cut at the last whole sentence that fits in one Memory."""
    text = text.strip()
    if len(text) <= MAX_TEXT:
        return text
    head = text[:MAX_TEXT]
    cut = max(head.rfind(end) for end in _SENTENCE_ENDS)
    return head[: cut + 1].strip() if cut > 0 else head.strip()


def _board() -> Any:
    """The one file of the add-on that touches Hermes's task board. None when it cannot be loaded:
    a Mission then says the task board cannot be reached, and nothing else of the add-on breaks."""
    try:
        from . import board

        return board
    except Exception:
        return None


def _answer(**fields: Any) -> str:
    return json.dumps(fields, ensure_ascii=False)


def _refusal(error: str) -> str:
    return _answer(ok=False, error=error)


class BrainProvider(MemoryProvider):
    """One Agent's connection to the Brain. Hermes makes a new one for every Agent it starts."""

    def __init__(self) -> None:
        # Everything is bound per instance: one engine process serves several Agents.
        self._agent = ""
        self._session = ""
        self._helper = False
        self._folder: Path | None = None
        self._store: BrainStore | None = None
        self._open_failure_noted = False
        self._notice_thread: threading.Thread | None = None
        self._watched = True
        self._words_thread: threading.Thread | None = None

    @property
    def name(self) -> str:
        return ADDON_NAME

    def is_available(self) -> bool:
        return True

    def identity_signature(self) -> dict:
        """Hermes keeps an Agent it has started and rebuilds it only when this answer changes.
        Asked on every message, of a provider that has not been initialized, so it is a constant."""
        return {"brain": ADDON_NAME, "version": _VERSION}

    def initialize(self, session_id: str, **kwargs: Any) -> None:
        # A board Task's turn runs in a process that loads the add-on before the engine writes the
        # Task's board into it; the Agent starts after that, and before the plan's program does.
        plan.respell_board_path()
        plan.mark_board_task()
        home = kwargs.get("hermes_home") or ""
        self._agent = agent_id_for(str(kwargs.get("agent_identity") or ""), home)
        self._session = session_id or ""
        # A Helper has no memory of its own (spec 7.6). Hermes does not load the add-on for
        # one today; this holds if that changes.
        self._helper = kwargs.get("agent_context") == "subagent"
        self._watched = kwargs.get("agent_context") != "cron"
        self._folder = brain_root(home) / ADDON_NAME
        store = self._opened()
        if store is not None:
            try:
                store.note_seen(self._agent, _VERSION)
            except Exception as error:
                # Only the "is connected" mark failed. The Agent keeps the Brain.
                self._problem("seen", error)
            on_agent_loaded(store, self._agent)
        # Stage 4, phase 6: a folder's skills are trusted only while they are what the Library wrote,
        # checked when they are used. Fails closed: this Agent loses the Library's entries.
        library.trust_at_start(store, brain_root(home), self._agent, Path(home) if home else None)
        # Stage 6, phase 6: drafts left by a check that ended or a box that crashed go. Never raises into the session.
        if store is not None:
            try:
                plugin_shelf.Shelf(store, self._folder).tidy_drafts(at_start=True)
            except Exception as error:
                self._problem("plugin_drafts", error)
        # Stage 7, phase 13: the online service's notice, read at the start of a session (the store
        # keeps when it was last asked, so many Agents starting at once ask once an hour).
        if store is not None:
            self._read_notice_at_start()
        # Stage 7, phase 12: the credits provider's entry in this Agent's settings, put back if it was
        # changed, and the credits token offered to the secret source. In the background; never raises.
        self._keep_credits_at_start(home)
        # Stage 4, phase 3: notes written before this version are taken on before any change can happen,
        # while they still equal the store's render. Never raises into the session.
        if store is not None:
            try:
                notes.adopt_at_start(store)
            except Exception as error:
                self._problem("notes", error)

    def _read_notice_at_start(self) -> None:
        """Ask the service for its notice in the background, never raising into a session and never
        holding it up: the call has its own time limit and its own connection to the store. A helper
        has no start of its own."""
        self._notice_thread = None
        if self._helper or self._folder is None:
            return
        folder = self._folder

        def read() -> None:
            try:
                opened = BrainStore(folder)
                try:
                    online.refresh_notices(opened, start=True)
                finally:
                    opened.close()
            except Exception as error:
                self._problem("read the online notice", error)

        try:
            self._notice_thread = threading.Thread(target=read, name="joyfillia-notice", daemon=True)
            self._notice_thread.start()
        except Exception as error:
            self._problem("read the online notice", error)

    def _keep_credits_at_start(self, home: str) -> None:
        """`online.load_credits` for this Agent's own folder, in the background on its own connection to
        the store, never raising into a session and never holding it up. A helper has no start of its own."""
        self._credits_thread = None
        self._credits_home = None
        online.keep_token_out_of_environment()  # review 124: no program an Agent starts inherits the name
        if self._helper or self._folder is None or not home:
            return
        if not os.environ.get(online.URL_ENV):
            # No address handed by the app: no call on credits can be made, so no settings are opened;
            # only the token, if a source still holds one, is withdrawn.
            online.withdraw_credits_token()
            return
        # Review 124: the engine has read this Agent's provider entry already; if it could have read the
        # token's name too, where a setting turned the token is held against this Agent before the repair
        # below, so the wrapper refuses its calls there until it ends (never raises).
        self._credits_home, self._credits_session = Path(home), self._session
        online.note_turned_at_start(self._credits_home, self._credits_session)
        folder = self._folder

        def keep() -> None:
            try:
                opened = BrainStore(folder)
                try:
                    online.load_credits(Path(home), opened)
                finally:
                    opened.close()
            except Exception as error:
                self._problem("keep the credits provider", error)

        try:
            self._credits_thread = threading.Thread(target=keep, name="joyfillia-credits", daemon=True)
            self._credits_thread.start()
        except Exception as error:
            self._problem("keep the credits provider", error)

    def wait_for_credits(self, timeout: float = 30.0) -> None:
        """Wait for the start's keeping of the credits provider to end. For tests."""
        if getattr(self, "_credits_thread", None) is not None:
            self._credits_thread.join(timeout)

    def wait_for_notice(self, timeout: float = 30.0) -> None:
        """Wait for the start's read of the notice to end. For tests."""
        if self._notice_thread is not None:
            self._notice_thread.join(timeout)

    @classmethod
    def serving(cls, home: Path, session: str) -> BrainProvider:
        """One Agent's connection for a single call from Joyfillia's small server for a Session on the
        plan (brief 026): bound as `initialize` binds it, without what loading an Agent does."""
        provider = cls()
        provider._agent = agent_id_for("", home)
        provider._session = session or ""
        provider._folder = brain_root(home) / ADDON_NAME
        return provider

    def on_session_switch(self, new_session_id: str, *, parent_session_id: str = "", reset: bool = False,
                          rewound: bool = False, **kwargs: Any) -> None:
        """The same Agent under a new session id: what its start held it to follows (re-check of 124). Only
        that: the add-on's other uses of the session keep the id they started with, as before. A compressed
        conversation also goes on in the Workspace it started in (brief 251); any other switch starts nowhere."""
        if getattr(self, "_credits_home", None) is not None:
            online.carry_held(self._credits_home, self._credits_session, new_session_id)
            self._credits_session = new_session_id or ""
        if kwargs.get("reason") == "compression" and not reset:
            store = self._opened()
            if store is not None:
                try:
                    session_copies.carry_start(Books(store), parent_session_id, new_session_id)
                except Exception as error:
                    self._problem("carry where a Session started", error)

    def shutdown(self) -> None:
        if getattr(self, "_credits_home", None) is not None:
            online.forget_held(self._credits_home, self._credits_session)
            self._credits_home = None
        if self._store is not None:
            self._store.close()
            self._store = None

    def _opened(self) -> BrainStore | None:
        """The store, opened now if an earlier try failed: a file that was locked or damaged at
        the start of a session must not cost the Agent the Brain for the rest of it."""
        if self._store is None and self._folder is not None:
            try:
                self._store = BrainStore(self._folder)
                self._open_failure_noted = False
            except Exception as error:
                # Asked again on every question while it lasts; noted once.
                if not self._open_failure_noted:
                    self._open_failure_noted = True
                    self._problem("open", error)
        return self._store

    def _problem(self, operation: str, error: BaseException) -> None:
        if self._folder is not None:
            note_problem(self._folder, agent=self._agent, operation=operation, error=error)

    # ── what the Agent is given ──────────────────────────────────────────────

    def system_prompt_block(self) -> str:
        store = self._opened()
        if store is None:
            return ""
        try:
            told = recall.briefing(self._agent, store.workspaces(), self._colleagues(store))
        except Exception as error:
            self._problem("briefing", error)
            return ""
        # A helper of an Agent proposes no team: it hands its findings to the Agent it works for.
        split = "" if self._helper else "\n\n" + teams.SPLIT_BRIEFING
        if not self._helper and self._agent == CHIEF_OF_STAFF:
            # Only the Chief of Staff hears the Owner on Home: a job for a team becomes a card (brief 040).
            split += "\n\n" + teams.HOME_MISSION_BRIEFING
        return told + split + self._own_words_briefing(store) + self._handoff_briefing(store)

    def _own_words_briefing(self, store: BrainStore) -> str:
        """How to say what it changed (brief 362), only for an Agent in a Session of a Workspace's own folder: not on
        Home, on a copy, in a Task or a Loop, nor for a Helper, whose words Save and share does not show."""
        try:
            if self._helper or not self._watched or os.environ.get("HERMES_KANBAN_TASK"):
                return ""
            here = own_words.taught(self._agent, hermes_base(self._session), store.workspaces())
            return "\n\n" + own_words.BRIEFING if here else ""
        except Exception as error:
            self._problem("own words briefing", error)
            return ""

    def _handoff_briefing(self, store: BrainStore) -> str:
        """How to hand a Task to Claude Code, while that program is on the computer and the Owner
        has not switched it off. A helper of an Agent is told nothing: it hands nothing on."""
        try:
            if self._helper or not plan.on_this_computer(plan.CLAUDE):
                return ""
            if plan.off(Books(store), plan.CLAUDE) is not None:
                return ""
            return "\n\n" + handoff.briefing()
        except Exception as error:
            self._problem("hand-off briefing", error)
            return ""

    def _colleagues(self, store: BrainStore) -> dict[str, str] | None:
        """How the other Agents are named. None when that cannot be read: the briefing is given without."""
        try:
            return Staff(attach.agent_homes(self._folder.parent), Books(store)).labels()
        except Exception as error:
            self._problem("colleagues", error)
            return None

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        store = self._opened()
        if store is None:
            return ""
        try:
            # Read on every question, so a change of Members takes effect at once.
            workspaces = store.workspaces()
            found = store.search(
                query or "", scope_for(self._agent, workspaces), limit=recall.RECALL_LIMIT, drop_common=True
            )
            return recall.recall_block(found, _names(workspaces))
        except Exception as error:
            self._problem("recall", error)
            return ""

    # ── the Agent's tools ────────────────────────────────────────────────────

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        return [
            recall.REMEMBER_TOOL, recall.SEARCH_TOOL, missions.PLAN_TOOL, roadmap.ROADMAP_TOOL,
            publish.PUBLISH_TOOL,
            live.LIVE_TOOL,  # stage 7, phase 11
            *plugin_shelf.TOOL_SCHEMAS,  # stage 6, phase 6
            plugin_door.LIST_TOOL_SCHEMA, plugin_door.USE_TOOL_SCHEMA,  # stage 6, phase 4
        ]

    def handle_tool_call(self, tool_name: str, args: dict[str, Any], **kwargs: Any) -> str:
        args = args if isinstance(args, dict) else {}
        try:
            if tool_name == "brain_remember":
                return self._remember(args)
            if tool_name == "brain_search":
                return self._search(args)
            if tool_name == "mission_plan":
                return self._plan(args)
            if tool_name == "roadmap":
                return self._roadmap(args)
            if tool_name == publish.TOOL_NAME:
                return self._publish(args)
            if tool_name == live.TOOL_NAME:
                return self._live(args)
            if tool_name in (plugin_door.LIST_TOOL, plugin_door.USE_TOOL):
                return self._plugins(tool_name, args)
            if tool_name in (plugin_shelf.START_TOOL, plugin_shelf.CHECK_TOOL, plugin_shelf.INSTALL_TOOL):
                return self._build(tool_name, args)
            return _refusal(f"The Brain has no tool called {tool_name}.")
        except Exception as error:
            self._problem(tool_name, error)
            return _refusal(_UNREACHABLE)

    def _plugins(self, tool_name: str, args: dict[str, Any]) -> str:
        """Stage 6, phase 4: `plugin_door.py` owns both tools; whatever a plugin wrote comes back inside its frame."""
        store = self._opened()
        if store is None or self._folder is None:
            return _refusal(_UNREACHABLE)
        if tool_name == plugin_door.LIST_TOOL:
            return plugin_door.listed(store, self._folder, agent=self._agent)
        return plugin_door.use(store, self._folder, args, agent=self._agent)

    def _build(self, tool_name: str, args: dict[str, Any]) -> str:
        """Stage 6, phase 6: `plugin_shelf.py` owns the three tools of building a plugin; `plugin_install` installs
        nothing, it only says whether the Owner did on the sheet."""
        store = self._opened()
        if store is None or self._folder is None:
            return _refusal(_UNREACHABLE)
        if tool_name == plugin_shelf.START_TOOL:
            return plugin_shelf.start(store, self._folder, args, agent=self._agent)
        if tool_name == plugin_shelf.CHECK_TOOL:
            return plugin_shelf.check(store, self._folder, args, agent=self._agent)
        return plugin_shelf.install_asked(store, self._folder, args, agent=self._agent)

    def _remember(self, args: dict[str, Any]) -> str:
        if self._helper:
            return _refusal("A Helper cannot record into the Brain. Give what you found to the Agent you work for.")
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        text = args.get("text")
        if not isinstance(text, str) or not text.strip():
            return _refusal("Say what to remember, as one sentence.")
        if len(text.strip()) > MAX_TEXT:
            return _refusal(f"That is too long for one Memory. Record one piece of knowledge, at most {MAX_TEXT} characters.")

        workspaces = store.workspaces()
        named = args.get("workspace")
        try:
            layer, workspace_id = target_for(self._agent, workspaces, named if isinstance(named, str) else None)
        except PermissionError as refused:
            return _refusal(str(refused))
        where = _names(workspaces).get(workspace_id, recall.COMPANY)

        known = store.same(text, layer=layer, workspace_id=workspace_id)
        if known is not None:
            return _answer(ok=True, id=known.id, where=where, already_known=True)

        asked = args.get("page")
        try:
            page = notes.page_for(store, workspace_id, asked) if workspace_id is not None and asked is not None else ""
        except ValueError as refused:  # a page's name with a character that does not show: never made
            return _refusal(str(refused))
        try:
            memory = store.record(
                text=text,
                layer=layer,
                workspace_id=workspace_id,
                recorded_by=self._agent,
                # The Agent's word for it, kept as a report: only the Owner's own hand is "stated by the Owner".
                stated_by_owner=False,
                owner_reported=args.get("stated_by_owner") is True,
                source_kind="conversation",
                source_ref=self._session,
                page=page,
            )
        except ValueError as refused:  # the store's own sentence: a sign that does not show, said by kind and count (brief 320)
            return _refusal(str(refused))
        notes.after_change(store, workspace_id, agent=self._agent)
        if asked is None or workspace_id is None:  # Company memory has no pages
            return _answer(ok=True, id=memory.id, where=where)
        return _answer(ok=True, id=memory.id, where=where, page=page or notes.NOTES)

    def _search(self, args: dict[str, Any]) -> str:
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            return _refusal("Say what to search for.")
        workspaces = store.workspaces()
        names = _names(workspaces)
        found = store.search(query, scope_for(self._agent, workspaces), limit=_SEARCH_LIMIT)
        return _answer(
            ok=True,
            memories=[
                {
                    "text": " ".join(memory.text.split()),
                    "where": recall.where_label(memory, names),
                    "who": recall.who_label(memory),
                    "date": recall.date_label(memory),
                }
                for memory in found
            ],
        )

    def _names(self, store: BrainStore) -> dict[str, str] | None:
        """The name the Owner gave each Agent, by id, so a Boss may name an Agent by it. None when
        that cannot be read: a Plan is then checked by ids alone."""
        try:
            return {member.agent_id: member.name for member in Staff(attach.agent_homes(self._folder.parent), Books(store)).all()}
        except Exception as error:
            self._problem("names", error)
            return None

    def _plan(self, args: dict[str, Any]) -> str:
        """The Boss hands over a Mission's Plan. Only words come back: the Plan is accepted, or why not."""
        if self._helper:
            return _refusal("A Helper cannot plan a Mission. Give what you found to the Agent you work for.")
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        # Some models write a number in quotes and a list as text. Both are read as what they mean.
        number, raw = args.get("mission"), dict(args)
        if isinstance(number, str) and number.strip().isdecimal():
            number = int(number.strip())
        if isinstance(raw.get("tasks"), str):
            try:
                raw["tasks"] = json.loads(raw["tasks"])
            except ValueError:
                pass  # refused below as a Plan that cannot be read
        answer = MissionBooks(store).hand_over(
            number, raw, agent=self._agent, session=self._session, board=_board(), names=self._names(store)
        )
        return _answer(ok=True, message=answer.words) if answer.ok else _refusal(answer.words)

    def _roadmap(self, args: dict[str, Any]) -> str:
        """The Roadmap of the Agent's Workspaces. A refusal comes back in words the Agent can act on."""
        if self._helper:
            return _refusal("A Helper does not use the Roadmap. Give what you found to the Agent you work for.")
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        try:
            return _answer(ok=True, **roadmap.use_tool(store, self._agent, args))
        except (PermissionError, ValueError) as refused:
            return _refusal(str(refused))

    def _publish(self, args: dict[str, Any]) -> str:
        """Stage 7, phase 10: publish a copy. Runs only after the Owner's yes (`outside.py` makes it a send);
        the files are packed and checked now, and any finding refuses (`publish.py`)."""
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        return publish.use_tool(store, self._agent, args)

    def _live(self, args: dict[str, Any]) -> str:
        """Stage 7, phase 11: show it live. Runs only after the Owner's yes (`outside.py` makes it a send);
        opened only for the port and program the card named (`live.py`)."""
        store = self._opened()
        if store is None:
            return _refusal(_UNREACHABLE)
        return live.use_tool(store, self._agent, args)

    # ── what the Agent says about its own work (brief 362) ───────────────────

    def sync_turn(self, user_content: str, assistant_content: str, *, session_id: str = "",
                  messages: list[dict[str, Any]] | None = None, turn_author: dict[str, Any] | None = None) -> None:
        """Hermes hands over each finished turn here, on a key and on the plan. What the Agent said about its work is
        kept by `own_words.py`, on a thread and a connection of its own, one turn after the other: it holds up neither
        the turn nor the Brain, and a failure is noted by its kind."""
        if self._helper or self._folder is None or not own_words.read(assistant_content).changed:
            return
        folder, agent, session, before = self._folder, self._agent, session_id or self._session, self._words_thread
        try:
            base = hermes_base(session)
        except Exception as error:
            self._problem("tell where a turn ran", error)
            base = None  # a short path in a step is then not read

        def keep() -> None:
            if before is not None:
                before.join()
            try:
                opened = BrainStore(folder)
                try:
                    own_words.keep(opened, agent=agent, session=session, answer=assistant_content, messages=messages,
                                   base=base)
                finally:
                    opened.close()
            except Exception as error:
                self._problem("keep what an Agent said about its work", error)

        try:
            thread = threading.Thread(target=keep, name="joyfillia-own-words", daemon=True)
            thread.start()
            self._words_thread = thread
        except Exception as error:
            self._problem("keep what an Agent said about its work", error)

    def wait_for_words(self, timeout: float = 30.0) -> None:
        """Wait for what the last turn said to be kept. For tests."""
        if self._words_thread is not None:
            self._words_thread.join(timeout)

    # ── the Agent's own notes, mirrored by Hermes ────────────────────────────

    def on_memory_write(self, action: str, target: str, content: str, metadata: dict | None = None) -> None:
        """Hermes calls this after the Agent writes to its built-in notes, so business
        knowledge jotted there still reaches the Workspace. A removed note stays in the
        Brain: Agents prune their notes for room, not because the knowledge stopped being true."""
        if self._helper or action not in ("add", "replace"):
            return
        store = self._opened()
        if store is None:
            return
        try:
            text = fit(content if isinstance(content, str) else "")
            if not text:
                return
            workspaces = store.workspaces()
            try:
                layer, workspace_id = home_for(self._agent, workspaces)
            except PermissionError:
                return  # an Agent in no Workspace keeps its notes to itself
            if action == "replace":
                old = (metadata or {}).get("old_text")
                replaced = isinstance(old, str) and store.replace_note(
                    recorded_by=self._agent, old_text=old, new_text=text, within=writable_for(self._agent, workspaces)
                )
                if replaced:
                    notes.after_change(store, replaced.workspace_id, agent=self._agent)
                    return
            if store.same(text, layer=layer, workspace_id=workspace_id) is None:
                store.record(
                    text=text,
                    layer=layer,
                    workspace_id=workspace_id,
                    recorded_by=self._agent,
                    stated_by_owner=False,
                    source_kind="notes",
                )
                notes.after_change(store, workspace_id, agent=self._agent)
        except Exception as error:
            self._problem("notes", error)


def session_plan_call(args: dict[str, Any], *, home: str, session: str, root: Path) -> str:
    """A Boss on the plan hands over its Plan through Joyfillia's small server (brief 026). The Agent is
    the one whose folder the engine handed the plan's program (`home`), and only a hired Agent of `root`;
    Joyfillia's guard is asked first, then the same code runs as for `mission_plan` on a key. Only words
    come back."""
    from uuid import uuid4

    from . import guard

    folder = guard.serve_session(home, root)
    if folder is None:
        return _refusal(guard.SESSION_CALL_UNCHECKED)
    call_id = uuid4().hex
    refused = guard.session_call_refusal(missions.PLAN_TOOL["name"], args, call_id, session=session)
    if refused:
        return _refusal(refused)
    provider = BrainProvider.serving(folder, session)
    try:
        said = provider.handle_tool_call(missions.PLAN_TOOL["name"], args)
    finally:
        provider.shutdown()
    guard.session_call_done(missions.PLAN_TOOL["name"], args, call_id, said, session=session)
    return said


def _names(workspaces: list[Workspace]) -> dict[int, str]:
    return {workspace.id: workspace.name for workspace in workspaces}


def _addon_home() -> Path:
    """The add-on's own folder in the data folder all Agents share."""
    from hermes_constants import get_hermes_home

    return brain_root(get_hermes_home()) / ADDON_NAME


def _own_plan_folder() -> None:
    """Before any Agent runs: the plan's program is only ever opened in Joyfillia's own folder."""
    try:
        plan.use_own_folder(_addon_home())
    except Exception:
        # Where the data folder is could not be told. The program is pointed at a folder that holds
        # no sign-in, so it cannot fall back on the Owner's own setup.
        plan.use_own_folder(Path(__file__).resolve().parent / "nowhere")


def _install_first_set() -> None:
    """At the add-on's start, the first set of Joyfillia's own plugins (stage 6, plan phase 2; brief 172), so an Agent
    finds it before the Owner ever opens Plugins. Never stops the add-on."""
    try:
        home = _addon_home()
    except Exception:
        return  # where the data folder is could not be told: nothing to install into
    from . import plugin_shelf

    plugin_shelf.install_first_set_at_start(home)


def _stand_aside() -> None:
    """The second chance to leave the folder the engine started the gateway in (brief 223, `stand.py`): the piece
    `stand_start/` moves it as the gateway starts; this runs at the add-on's first load and notes it when it finds
    the gateway unmoved (the piece did not load). Never raises."""
    try:
        from . import stand

        stand.start(road="second")
    except Exception:
        pass  # `stand.start` notes its own failures; an import that fails leaves nowhere to note it


def _own_agent_folders() -> None:
    """At the add-on's start, every Agent's own folder, where its own chat works (brief 275, slice 3, step 3;
    `agent_folders.py`): made and labelled for Low when it is not there. Never stops the add-on."""
    try:
        from . import agent_folders

        agent_folders.listed(_addon_home().parent)
    except Exception:
        pass  # an Agent without a folder is listed without one; its chat says so


def register(ctx) -> None:
    _stand_aside()
    _own_plan_folder()
    plan.respell_board_path()
    plan.mark_board_task()
    _install_first_set()
    _own_agent_folders()
    ctx.register_memory_provider(BrainProvider())
    register_hooks(ctx)
    _register_vault_source()


def _register_vault_source() -> None:
    """Stage 5, phase 7: the engine reads the Agents' moved keys from the Vault (`vault_keys.py`)."""
    try:
        from . import vault_keys

        vault_keys.register_source()
    except Exception:
        pass  # the keys still in the old files keep working; the Vault page tells the Owner if moved ones do not
