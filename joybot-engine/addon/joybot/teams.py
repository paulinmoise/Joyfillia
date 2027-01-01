"""A Session becomes a Boss: a team of workers, started by the Owner's press (brief 016).

The Owner asks for workers in a Session; its Agent proposes the split, the dialog shows it, and only
the Owner's press of "Start N workers" starts anything. The team is a Mission whose Boss is the
Session's Agent, with no Plan of a Boss and no Review: each worker is one Task on the engine's board,
run in its own copy of the Workspace's folder (`history_copies`), at the effort the dialog gave it.
The Owner brings the work back with "Merge what is done", one copy at a time.

Here are the rules a team keeps, what a worker is told, and the start itself: everything made for a
team is made in one call, or taken back.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Any

from . import budget as budget_rules
from .copies_found import THIS

MOST_WORKERS = 6
COPIES = ".worktrees"
JOB_MAX = 120
SENTENCE_MAX = 200
"""The whole job in one line, as the Owner saw it and could change it in the dialog (review 018)."""
EFFORTS = {"quickly": "low", "through": "medium", "hard": "high"}
"""How hard a worker thinks, in the dialog's words ("Thinks quickly", "Thinks it through", "Thinks
hard"), and as the engine's board takes it for one Task."""

NO_HISTORY = (
    "This folder has no history yet. Start the workers from the dialog, which says first that Joyfillia starts "
    "one and saves what is in the folder."
)
HISTORY_STAYS = "The folder's history was started, with a first save, and stays."
"""Said with a refusal that came after the first save: that save is whole, and a save is never thrown away."""
UNSAVED = (
    "This folder has unsaved changes. Start the workers from the dialog, which saves them first, so every "
    "worker starts from them."
)
NO_TASKS = "The task board cannot be reached, so no worker was started."
NO_BOARD = f"{NO_TASKS} Nothing was left behind."
NO_BUDGET = "A Mission's Budget is an amount in dollars from $0.01 to $10,000."


SPLIT_BRIEFING = "\n".join(
    [
        "# Workers",
        "When the Owner asks you to split work between workers, do not start anything and do not do the work. "
        "End your answer with the split in exactly this layout, one WORKER line for each, at most 6, never "
        "yourself, each Agent once, naming each by its id:",
        "WORKERS: <the whole job in one line>",
        "WORKER: <Agent id> | <its job in a few words> | quickly, it through or hard",
        "Joyfillia shows it to the Owner in a dialog. Nothing starts until the Owner presses Start there, and "
        "then you are the Boss of those workers.",
    ]
)
"""What every Agent is taught, so the split it proposes fills the dialog of JF-12, on a key or on the plan."""

HOME_MISSION_BRIEFING = "\n".join(
    [
        "# A job for a team",
        "When the Owner asks you for a job that needs several Agents working at once, do not start it and do "
        "not do it yourself. Propose a team: end your answer with the split in the layout of Workers, then one "
        "more line naming the Workspace it belongs to, exactly as the Workspace is named:",
        "IN: <Workspace name>",
        "Name only Agents that are Members of that Workspace. Joyfillia shows the Owner a card. Nothing starts, "
        "and nothing is paid for, until the Owner presses it and then Start in the dialog it opens; then you are "
        "the Boss of those workers.",
    ]
)
"""What only the Chief of Staff is taught, so a request on Home that is a job for a team becomes the card
of brief 040: the same split as `SPLIT_BRIEFING`, with the Workspace it proposes."""


class NoCopy(Exception):
    """A Task is a team's worker, but where its copy is cannot be told: its every call is held."""


def worker_copy(store: Any, task_id: str) -> str | None:
    """The copy a team's worker runs in, as a whole path, when that Task of the board is one; None
    for any other work. Raised (`NoCopy`) when it is a worker whose Workspace has no folder."""
    if not task_id:
        return None
    rows = store.read(
        "SELECT t.copy, m.workspace_id FROM mission_tasks t JOIN missions m ON m.id = t.mission_id"
        " WHERE t.board_id = ? AND t.copy != '' ORDER BY t.round DESC LIMIT 1",
        (task_id,),
    )
    if not rows:
        return None
    copy, workspace_id = rows[0]
    folder = next((found.folder for found in store.workspaces() if found.id == workspace_id and found.folder), None)
    if not folder:
        raise NoCopy(task_id)
    return os.path.join(folder, COPIES, copy)


def agent_copies(store: Any, agent: str) -> list[str]:
    """Every copy a Mission gave `agent` to work in, as whole paths (the Boss's own Task's copy too: a Boss need
    not be a Member). The guard's rule for another Workspace's folder takes such a copy as this Agent's place while
    it stands in it (brief 209); `worker_copy` says which one a Task is held to."""
    if not agent:
        return []
    rows = store.read(
        "SELECT DISTINCT t.copy, m.workspace_id FROM mission_tasks t JOIN missions m ON m.id = t.mission_id"
        " WHERE t.agent = ? AND t.copy != ''",
        (agent,),
    )
    folders = {found.id: found.folder for found in store.workspaces() if found.folder}
    return [os.path.join(folders[workspace_id], COPIES, copy) for copy, workspace_id in rows if workspace_id in folders]


def whose(store: Any, workspace_id: int, names: Collection[str]) -> dict[str, dict]:
    """The worker each of these copies of this Workspace belongs to, by the copy's name; a copy that is no worker's,
    or whose worker's work was thrown away, is not in it (brief 365). Raised when the store cannot be read."""
    rows = store.read(
        "SELECT t.copy, t.mission_id, t.position, t.agent, t.title, m.lead, m.lead_session"
        " FROM mission_tasks t JOIN missions m ON m.id = t.mission_id"
        " WHERE m.workspace_id = ? AND t.copy != '' AND COALESCE(t.copy_ended, '') != 'thrown_away' ORDER BY t.round",
        (workspace_id,),
    )
    return {
        copy: {"kind": "worker", "mission_id": mission, "position": position, "agent": agent, "title": title,
               "lead": lead, "session_id": session or None}
        for copy, mission, position, agent, title, lead, session in rows if copy in names
    }


class NoBoard(Exception):
    """The board made no Tasks for the team. Everything made for it was taken back. Its words are for the person."""

    def __init__(self, words: str = NO_BOARD) -> None:
        super().__init__(words)


@dataclass(frozen=True)
class Worker:
    agent: str
    job: str
    effort: str
    """One of `EFFORTS`, in the dialog's words."""


def copy_name(mission_id: int, position: int) -> str:
    """The name of a worker's copy: from its Mission and its place in the team."""
    return f"mission-{mission_id}-{position}"


def checked_workers(raw: object, *, agents: Collection[str], members: Collection[str], boss: str) -> tuple[Worker, ...]:
    """The workers as the Owner left them in the dialog, or a refusal in one sentence. `agents` are
    the Agents that exist, `members` the Workspace's Members."""
    if not isinstance(raw, list) or not raw:
        raise ValueError("A team needs at least one worker, chosen in the dialog.")
    if len(raw) > MOST_WORKERS:
        raise ValueError(f"A team has at most {MOST_WORKERS} workers.")
    workers: list[Worker] = []
    for one in raw:
        if not isinstance(one, dict) or not isinstance(one.get("agent"), str) or not one["agent"].strip():
            raise ValueError("Name each worker's Agent.")
        agent = one["agent"].strip()
        if agent == boss:
            raise ValueError("The Boss is not one of its own workers.")
        if any(worker.agent == agent for worker in workers):
            raise ValueError("Each Agent is a worker once in a team: how it thinks is its own setting.")
        if agent not in agents:
            raise ValueError(f"There is no Agent {agent}.")
        if agent not in members:
            raise ValueError(f"{agent} is not a Member of this Workspace. Add it on the Brain screen first.")
        job = " ".join(one["job"].split()) if isinstance(one.get("job"), str) else ""
        if not 0 < len(job) <= JOB_MAX:
            raise ValueError(f"Give each worker its job in a few words, at most {JOB_MAX} characters.")
        if one.get("effort") not in EFFORTS:
            raise ValueError("Say how hard each worker thinks: quickly, it through or hard.")
        workers.append(Worker(agent=agent, job=job, effort=one["effort"]))
    return tuple(workers)


def worker_body(*, job: str, sentence: str, boss: str, number: int, total: int, copy_path: str) -> str:
    """What a worker's Task tells it."""
    return "\n".join(
        [
            job,
            "",
            f'This is your part of "{sentence}": worker {number} of {total} of a team whose Boss is {boss}.',
            f"You work in your own copy of the Workspace's folder: {copy_path}",
            "Read and change files only in that copy. The folder itself and the other workers' copies are not "
            "yours: a change there waits for the Owner.",
            "Do not run git. Joyfillia saves your work and merges it into the folder when the Owner says so.",
            "Record what you learn with brain_remember, with its source.",
            'Finish with kanban_complete: say what you did in the summary, and name every file you changed in "artifacts".',
            "Nothing is sent outside the Company from a Task. If the work needs something sent, say so in your summary.",
        ]
    )


def start(
    asked: Mapping[str, Any],
    *,
    folder: str,
    workspace: Any,
    agents: Collection[str],
    names: Mapping[str, str],
    books: Any,
    board: Any,
    copies: Any,
    history: Any,
    look: Callable[[], None],
    taken_in: Callable[[list[str]], None],
) -> tuple[Any, list[Any]]:
    """Start the team the Owner pressed "Start N workers" for. Returns the Mission and its workers.

    Everything is checked before anything is made. A folder with no history is then given one, with a first save
    of what is there (`history.ensure_history`), only when `first_save` says that the dialog told the person so
    before the press (ledger, 1 January 2027). Then the history check looks once, so whatever
    appeared in the folder's history before the start is held; the Mission is opened, one copy is made
    per worker (the folder's unsaved changes saved first, with the Owner's `line`), the history check
    takes in only what those copies made, and one Task per worker is put on the board, each in its copy.
    If any step fails, the board's Tasks are taken off, the fresh copies (which hold no work) are
    removed, and the Mission is stopped."""
    lead = asked.get("lead")
    if not isinstance(lead, str) or lead not in agents:
        raise ValueError(f"There is no Agent {lead} to be the Boss.")
    session = asked.get("session_id")
    if not isinstance(session, str) or not session.strip():
        raise ValueError("A team is started from a Session.")
    workers = checked_workers(asked.get("workers"), agents=agents, members=workspace.member_ids, boss=lead)
    sentence = asked.get("sentence")
    sentence = " ".join(sentence.split()) if isinstance(sentence, str) else ""
    if not sentence or len(sentence) > SENTENCE_MAX:
        raise ValueError(f"Say the whole job in one line of at most {SENTENCE_MAX} letters.")
    line = asked.get("line")
    if line is not None and not isinstance(line, str):
        raise ValueError("Say in a line what the save before the workers start is about.")
    # The team's own Budget, as the dialog set it (brief 027): $2.00 when none is given, never "no limit".
    budget = budget_rules.checked_amount(asked["budget"]) if "budget" in asked else budget_rules.DEFAULT_MISSION
    if budget is None:
        raise ValueError(NO_BUDGET)
    now = history.changes(folder)
    first = not now["history"]
    if first and asked.get("first_save") is not True:
        raise ValueError(NO_HISTORY)
    if now["changes"] and not line:
        raise ValueError(UNSAVED)
    if first:
        if board is None:
            raise NoBoard
        with copies.one_at_a_time(folder):
            history.ensure_history(folder)

    look()
    mission = books.open_team(sentence, workspace.id, lead, session, budget=budget)
    made: list[str] = []
    ids: list[str] = []
    try:
        paths = []
        for position in range(1, len(workers) + 1):
            name = copy_name(mission.id, position)
            paths.append(copies.make_copy(folder, name, line if position == 1 else None)["path"])
            made.append(name)
        taken_in([place for name in made for place in (
            os.path.join(folder, ".git", "worktrees", name), os.path.join(folder, COPIES, name))])
        boss = names.get(lead) or lead
        tasks = [
            (worker.job, worker_body(job=worker.job, sentence=mission.sentence, boss=boss, number=number,
                                     total=len(workers), copy_path=path), worker.agent, EFFORTS[worker.effort], path)
            for number, (worker, path) in enumerate(zip(workers, paths, strict=True), start=1)
        ]
        created = None if board is None else board.create_team(tasks, mission_id=mission.id, lead=lead, lead_session=session)
        if not isinstance(created, list) or len(created) != len(workers):
            raise NoBoard
        ids = created
        books.keep_team(mission.id, [
            (board_id, worker.job, worker.agent, name)
            for board_id, worker, name in zip(ids, workers, made, strict=True)
        ])
    except BaseException as failed:
        kept = _take_back(mission.id, ids, made, folder=folder, books=books, board=board, copies=copies)
        if kept:
            raise ValueError(
                f"The workers did not start. {', '.join(kept)} already held work, so Joyfillia kept it: "
                "it is in Save and share, under Copies, where you can throw it away."
            ) from failed
        if first and isinstance(failed, (NoBoard, ValueError)):
            if isinstance(failed, NoBoard):
                raise NoBoard(f"{NO_TASKS} {HISTORY_STAYS}") from failed
            raise ValueError(f"{failed} {HISTORY_STAYS}") from failed
        raise
    return books.get(mission.id), books.tasks(mission.id)


def _take_back(mission_id: int, ids: list[str], made: list[str], *, folder: str, books: Any, board: Any, copies: Any) -> list[str]:
    """Undo a start that failed part-way: nothing of it may run, and no empty copy is left. Nothing is
    ever merged: a copy that already holds work is kept, and its name comes back (review 018). Each is looked at whole,
    as before any removal (`history_copies.held`)."""
    if board is not None:
        try:
            board.stop(ids, mission_id=mission_id)
        except Exception:
            pass
    kept = []
    for name in made:
        try:
            held = copies.held(folder, name)
        except Exception:
            held = None
        if held is None or held:
            kept.append(name)  # work in it, or it cannot be told: kept, listed, for the Owner
            continue
        try:
            copies.throw_away(folder, name, True)  # made a moment ago, with no work in it
        except Exception:
            pass  # kept and listed, with no work in it: the Owner sees it and can throw it away
    try:
        books.set_state(mission_id, "stopped")
    except Exception:
        pass
    return kept


# ── bringing the work back ───────────────────────────────────────────────────

LONGEST_LINE = 200
"""As a save's line may be (`history.LONGEST_LINE`)."""
MERGING = "This team's work is being merged now. Wait until it is done."
"""A second "Merge what is done" while one goes on (brief 330): it starts nothing."""


def merge_done(
    seen: Any, *, folder: str, books: Any, copies: Any, names: Mapping[str, str], stop_at_kept: bool = False,
) -> dict:
    """"Merge what is done": each worker whose Task the board says is done, and whose copy is still
    there, is merged into the folder, one copy at a time, in the workers' order. What a worker left
    unsaved in its copy is saved first, with a line naming it and its job. Nothing that is not done
    is ever merged, nor is a worker the board cannot be read for.

    Stops at the first clash: that copy is kept, the folder unchanged by it, and the clash comes back
    with the worker it belongs to. A refusal before anything was merged is raised; one after it is
    returned with what was merged before it. A merged copy that had to be kept is a note, and the merge goes on;
    with `stop_at_kept` ("Save, merge and close all") it stops there, as a refusal does."""
    merged: list[int] = []
    notes: list[str] = []
    for kept, state in seen.tasks:
        if not kept.copy or kept.copy_ended is not None or state is None or state.status != "done":
            continue
        name = names.get(kept.agent) or kept.agent
        line = f"Work of {name}: {kept.title}"[:LONGEST_LINE]
        try:
            answer = copies.merge_copy(folder, kept.copy, line)
        except LookupError:
            notes.append(f"{name}'s copy is no longer there, so its work was not merged.")
            continue
        except ValueError as refused:
            said = str(refused)
            if said.startswith(THIS):
                said = f"{name}'s copy{said[len(THIS):]}"
            if not merged:
                raise ValueError(said) from refused
            return {"merged": merged, "clash": None, "notes": notes, "refused": said}
        if not answer.get("merged"):
            clash = {"position": kept.position, "agent": kept.agent, "title": kept.title, "files": answer.get("clash", [])}
            return {"merged": merged, "clash": clash, "notes": notes}
        books.end_copy(seen.mission.id, kept.position, "merged")
        merged.append(kept.position)
        if answer.get("note"):
            if stop_at_kept:
                return {"merged": merged, "clash": None, "notes": notes, "refused": _kept(name, answer.get("why"))}
            notes.append(answer["note"])
    return {"merged": merged, "clash": None, "notes": notes}


def worker_at(seen: Any, position: object) -> tuple[Any, Any]:
    """The worker of that number whose copy is still there, with its state on the board. Refused in
    words for a number that is no worker, or a worker whose copy was merged or thrown away."""
    if not isinstance(position, int) or isinstance(position, bool):
        raise ValueError("Say which worker, by its number.")
    for kept, state in seen.tasks:
        if kept.position == position and kept.copy:
            if kept.copy_ended is not None:
                raise ValueError("That worker's copy has ended: its work was merged or thrown away.")
            return kept, state
    raise LookupError(f"There is no worker {position} in this team.")


def ended(state: Any) -> bool:
    """Whether the board says a worker's Task has ended for good, so it will not write in its copy again:
    done, stopped, or gone from the board. A parked Task (`blocked`, `triage`, `scheduled`, all read as
    failed) may be set going again, so it has not ended (review 018)."""
    if state is None:
        return False
    return state.status in ("done", "stopped") or (state.status == "failed" and state.failed_reason == "missing")


# ── "Save, merge and close all" (brief 364) ──────────────────────────────────

BOARD_UNREAD = "The task board cannot be read, so Joyfillia cannot tell whether every worker has stopped."
NOTHING_DONE = "Nothing was done."
NO_LINE = "The folder has changes that are not saved. Say in a line what the save is about, then press again."
LONG_LINE = f"The line of a save is at most {LONGEST_LINE} letters."
CHANGED = "The folder changed while this ran. The new changes are still there, not saved."
BROKE = "Something went wrong, so this stopped here. What was done stays done."


def _still_on_it(name: str) -> str:
    return f"{name} is still working, or may be set going again. Wait until it is done, or stop the team."


def _kept(name: str, why: str | None) -> str:
    """A worker's work is in, and its copy is still there: for what it holds that no save keeps (`why`, the history's
    own words, `history_holds.Held.why`), or for files in use."""
    if why:
        still = f"its copy {why[3:]}" if why.startswith("it ") else f"its copy is still there, because {why}"
        return f"{name}'s work was merged, but {still}. Keep what you need, then throw the copy away in the Terminal tool."
    return (f"{name}'s work was merged, but something on this computer is using the files of its copy, so the copy "
            "is still there. Close what uses them.")


def _copy_in_the_way(kept: Any, name: str, *, folder: str, copies: Any) -> str | None:
    """Why a copy whose work was merged is still there, or None once it is gone. One that was only in use is
    tried again: its work is in the folder already, so this merge only removes it."""
    held = copies.held(folder, kept.copy)
    if held is None:
        return None
    if not held and copies.merge_copy(folder, kept.copy).get("removed"):
        return None
    return _kept(name, held.why())


def _not_in(seen: Any, *, folder: str, copies: Any, history: Any, names: Mapping[str, str]) -> str | None:
    """What is not in yet, once every step was taken: the first thing that needs the person, or None."""
    if not seen.board:
        return f"{BOARD_UNREAD} Try again."
    for kept, state in seen.tasks:
        if not kept.copy or kept.copy_ended is not None:
            continue
        name = names.get(kept.agent) or kept.agent
        if copies.kept_files(folder, kept.copy) is None:
            return f"{name}'s copy is no longer there, and Joyfillia cannot tell whether its work was merged."
        if not ended(state):
            return _still_on_it(name)
        if state.status == "done":
            return BROKE  # the merge went past it: never said to be in, nor the worker to have failed
        return f"{name} did not finish its work. Look at its copy, then throw it away in the Terminal tool."
    return CHANGED if history.changes(folder)["changes"] else None


def may_close(seen: Any, line: object, *, folder: str, history: Any, names: Mapping[str, str]) -> str | None:
    """Whether "Save, merge and close all" may start, asked before anything is done: the board is read, every
    worker whose copy is there has ended for good, and there is a line for what is not saved. Refused in words
    that name the worker. The line as it will be saved comes back; None when none was given."""
    if not seen.board:
        raise ValueError(f"{BOARD_UNREAD} {NOTHING_DONE} Try again.")
    for kept, state in seen.tasks:
        if kept.copy and kept.copy_ended is None and not ended(state):
            raise ValueError(f"{_still_on_it(names.get(kept.agent) or kept.agent)} {NOTHING_DONE}")
    if line is not None and (not isinstance(line, str) or not line.strip()):
        raise ValueError(NO_LINE)
    line = " ".join(line.split()) if line is not None else None
    if line is not None and len(line) > LONGEST_LINE:
        raise ValueError(LONG_LINE)
    if line is None and history.changes(folder)["changes"]:
        raise ValueError(NO_LINE)
    return line


def close_all(
    line: object, *, look: Callable[[], Any], folder: str, books: Any, copies: Any, history: Any, names: Mapping[str, str],
    problem: Callable[[BaseException], None],
) -> dict:
    """"Save, merge and close all": the steps of a finished team in their one order. The folder's unsaved changes
    are saved with the person's `line`, a copy kept by an earlier merge is looked at again, each finished worker's
    copy is merged (`merge_done`), and the team is read again to see that everything is in. `look` reads the team
    as it is now; a failure that is no refusal is handed to `problem`.

    Refused, with nothing done, unless `may_close`. After that nothing is raised: the first step that needs the
    person stops it, and the answer says what was done and why it stopped (`stopped`, or the clash). `ready` is
    true only when all of it is in: then the window closes the Boss's Session, which only it can do."""
    seen = look()
    line = may_close(seen, line, folder=folder, history=history, names=names)
    done: dict = {"saved": False, "merged": [], "clash": None, "notes": [], "ready": False, "stopped": None}

    def save() -> str | None:
        with copies.one_at_a_time(folder):
            if not history.changes(folder)["changes"]:
                return None
            if line is None:
                return NO_LINE
            history.save(folder, line)
        done["saved"] = True
        return None

    def kept_before() -> str | None:
        still = (_copy_in_the_way(kept, names.get(kept.agent) or kept.agent, folder=folder, copies=copies)
                 for kept, _ in seen.tasks if kept.copy_ended == "merged")
        return next((why for why in still if why), None)

    def merge() -> str | None:
        answer = merge_done(seen, folder=folder, books=books, copies=copies, names=names, stop_at_kept=True)
        done["clash"] = answer["clash"]
        return answer.get("refused")

    def everything_is_in() -> str | None:
        return _not_in(look(), folder=folder, copies=copies, history=history, names=names)

    for step in (save, kept_before, merge, everything_is_in):
        try:
            done["stopped"] = step()
        except (ValueError, LookupError) as refused:
            done["stopped"] = str(refused)
        except Exception as error:
            problem(error)
            done["stopped"] = BROKE
        if done["stopped"] or done["clash"]:
            break
    done["ready"] = not (done["stopped"] or done["clash"])
    # Read from the store, so a merge that broke off half-way still says which workers' work is in.
    before = {kept.position for kept, _ in seen.tasks if kept.copy_ended is not None}
    done["merged"] = [task.position for task in books.tasks(seen.mission.id)
                      if task.copy_ended == "merged" and task.position not in before]
    return done


# ── problems go to the Chief of Staff (brief 027) ────────────────────────────

GIVEN_UP = ("crashed", "timed_out", "could_not_start")
"""Why the engine parks a worker's Task for good: its run died, it got stuck, or it could not start. The
engine tries a failed run once more by itself (`board.WORKER_TRIES`), but it parks a Task at its first
failure when the error cannot pass (a key revoked, a model gone), so a parked Task failed once or twice."""
OWNERS_TO_FIX = ("could_not_start",)
"""A program that cannot start is the Owner's to fix: a key or a plan's sign-in. The rest can be tried
another way."""


def problems(seen: Any) -> list[dict]:
    """The team's workers that stopped and will not be tried again, in order, each once: what the Chief of Staff tells the Owner
    in Needs you. Worked out from the board each time it is read, never kept, so a worker never has two
    lines. A worker held back by a Budget is paused, not failed; one that asked for help said so itself."""
    found = []
    for kept, state in seen.tasks:
        if not kept.copy or kept.copy_ended is not None or state is None:
            continue
        if state.status != "failed" or state.failed_reason not in GIVEN_UP:
            continue
        found.append({
            "position": kept.position, "agent": kept.agent, "title": kept.title, "reason": state.failed_reason,
            "owner_only": state.failed_reason in OWNERS_TO_FIX,
        })
    return found


def _still(name: str) -> str:
    return f"{name} is still on this job, or may be set going again. Stop the team first."


def keep_folders(seen: Any, position: object, paths: object, *, folder: str, copies: Any, names: Mapping[str, str]) -> dict:
    """"Keep the folder's ...": only for a worker whose Task is done, into its own copy only."""
    kept, state = worker_at(seen, position)
    if state is None or state.status != "done":
        raise ValueError(_still(names.get(kept.agent) or kept.agent))
    return copies.keep_folders_version(folder, kept.copy, paths)


def throw_away(seen: Any, position: object, yes: object, *, folder: str, books: Any, copies: Any, names: Mapping[str, str]) -> dict:
    """"Throw this away": a worker's copy is removed with its work, only with the Owner's yes (`yes`
    True itself) and only when the board says its Task has ended. A copy merged but kept, for files its
    history leaves out, can be thrown away too."""
    if yes is not True:
        raise ValueError("Throwing a worker's work away loses it. It needs the Owner's yes.")
    if not isinstance(position, int) or isinstance(position, bool):
        raise ValueError("Say which worker, by its number.")
    found = next(((kept, state) for kept, state in seen.tasks if kept.position == position and kept.copy), None)
    if found is None:
        raise LookupError(f"There is no worker {position} in this team.")
    kept, state = found
    if kept.copy_ended == "thrown_away":
        raise ValueError("That worker's work was thrown away already.")
    if state is None:
        raise ValueError("The task board cannot be read, so Joyfillia cannot tell whether this worker has stopped. Try again.")
    if not ended(state):
        raise ValueError(_still(names.get(kept.agent) or kept.agent) + " Then throw its work away.")
    copies.throw_away(folder, kept.copy, True)
    if kept.copy_ended is None:
        books.end_copy(seen.mission.id, kept.position, "thrown_away")
    return {"thrown_away": position}
