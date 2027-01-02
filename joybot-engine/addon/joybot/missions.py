"""What a Mission and a Plan are: the rules a Plan must keep, the states a Mission can be in,
and how a reviewer's verdict is read.

Rules only, standard library only: no store, no task board, no Hermes. A Plan comes from a
model, so everything about it is checked here before anything is created, and every refusal
is one sentence the Boss can act on.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

MIN_TASKS, MAX_TASKS = 2, 6
TITLE_MAX = 120
TEXT_MAX = 2000

STATES = ("planning", "working", "in_review", "for_owner", "accepted", "sent_back", "stopped", "failed")
"""Every state a Mission can be in. `for_owner`: the Review has ended and the Owner decides."""
OWNERS_CALLS = ("accepted", "sent_back")

TASK_STATUSES = ("waiting", "ready", "running", "done", "failed", "paused", "stopped")
"""What one Task is doing, in JoyBot's words. `waiting`: for the Tasks it comes after.
`paused`: held back by JoyBot (see `paused_for`), not failed. `stopped`: taken off the board."""
FAILURES = ("crashed", "timed_out", "could_not_start", "asked_for_help", "parked", "missing")
"""Why a Task failed: the run died, ran too long or never started and Hermes gave up on it; the
Agent itself stopped and asked for help; it was parked for another reason; it is not on the board."""
PAUSES = ("budget", "approvals_off")

_SHOWN_MAX = 60
_LISTED_MAX = 12


@dataclass(frozen=True)
class PlannedTask:
    title: str
    what: str
    agent: str
    finish_line: str
    after: tuple[int, ...] = ()
    """The numbers of the Tasks this one waits for. The first Task of a Plan is number 1."""


@dataclass(frozen=True)
class Plan:
    finish_line: str
    tasks: tuple[PlannedTask, ...]
    reviewer: str


@dataclass(frozen=True)
class TaskState:
    """What the task board says of one Task, as the rest of the add-on reads it."""

    status: str
    agent: str
    started_at: str | None
    ended_at: str | None
    result: str
    summary: str
    metadata: dict
    files: tuple[str, ...]
    failed_reason: str | None
    paused_for: str | None = None


@dataclass(frozen=True)
class Verdict:
    passes: bool | None
    """None: the reviewer gave no verdict anyone can read. That is never a pass."""
    reasons: str


REASONS_MOST = 6
"""How many broken rules one refusal names. More than that is no longer something to act on."""


class PlanRefused(ValueError):
    """A Plan that breaks a rule. `reason` is what the Boss is told, in one line; `reasons` are
    the rules it broke, one sentence each, as far as they are named."""

    def __init__(self, reason: str, reasons: tuple[str, ...] = ()) -> None:
        super().__init__(reason)
        self.reason = reason
        self.reasons = reasons or (reason,)

    @classmethod
    def of(cls, problems: list[str]) -> PlanRefused:
        """One broken rule is said in its one sentence. Several are said together, numbered, so
        the Boss can put all of them right in its next try."""
        if len(problems) == 1:
            return cls(problems[0])
        named = tuple(problems[:REASONS_MOST])
        more = len(problems) - len(named)
        listed = " ".join(f"({number}) {problem}" for number, problem in enumerate(named, start=1))
        return cls(
            f"This Plan breaks {len(problems)} rules. Put all of them right, then hand it over again. {listed}"
            + (f" And {more} more." if more else ""),
            named,
        )


class NoTaskFolder(ValueError):
    """The folders a Mission's Tasks work in cannot be made (task_folders.py). Its text is one sentence for a person."""


# ── a Plan's rules ───────────────────────────────────────────────────────────


def _shown(value: object) -> str:
    """Something the Boss wrote, safe to say back in one line."""
    text = " ".join(str(value).split())
    return text if len(text) <= _SHOWN_MAX else text[: _SHOWN_MAX - 1] + "…"


def _text(value: object, most: int, *, one_line: bool = False) -> str | None:
    """The text, or None when it is missing, empty or longer than `most`."""
    if not isinstance(value, str):
        return None
    text = " ".join(value.split()) if one_line else value.strip()
    return text if 0 < len(text) <= most else None


def _agent_id(value: object) -> str:
    return value.strip().lstrip("@").strip().lower() if isinstance(value, str) else ""


def _listed(members: Sequence[str]) -> str:
    names = sorted(members)
    if len(names) > _LISTED_MAX:
        return ", ".join(names[:_LISTED_MAX]) + f" and {len(names) - _LISTED_MAX} more"
    return ", ".join(names)


def _after(value: object) -> tuple[int, ...] | None:
    """The Task numbers in `value`, each once, in order. None when it is not a list of numbers."""
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        return None
    if not all(isinstance(number, int) and not isinstance(number, bool) and number >= 1 for number in value):
        return None
    return tuple(sorted(set(value)))


_STRANGERS = "<the Agents named that are not Members>"


def _name_key(value: object) -> str:
    """A name as it is compared: whatever its capitals, its spaces or an @ before it."""
    return " ".join(value.split()).lstrip("@").strip().casefold() if isinstance(value, str) else ""


def checked_plan(
    raw: object, *, members: set[str], lead: str, workspace: str = "", names: Mapping[str, str] | None = None
) -> Plan:
    """The Plan in `raw`, or `PlanRefused` with every rule it breaks, so that one more try can
    put all of it right: a Boss has few tries, and each one is a call the Owner pays for.

    `members` are the Agents of the Mission's Workspace. The Boss may take a Task or the Review
    of its own Mission without being one of them. `workspace` is the Workspace's name, for the
    reasons. `names` are the names the Owner gave the Agents, by id: an Agent may be named by its
    id or by that name, when no other Agent that may be named has the same one.
    """
    place = workspace.strip() or "this Mission's Workspace"
    if not isinstance(raw, dict) or not isinstance(raw.get("tasks"), (list, tuple)):
        raise PlanRefused(
            "A Plan is a finish line for the Mission, a list of 2 to 6 Tasks and a reviewer. "
            "Hand it over again in that form."
        )
    problems: list[str] = []

    def wrong(problem: str) -> None:
        if problem not in problems:
            problems.append(problem)

    given = list(raw["tasks"])
    counted = MIN_TASKS <= len(given) <= MAX_TASKS
    if not counted:
        wrong(f"A Plan has {MIN_TASKS} to {MAX_TASKS} Tasks. This one has {len(given) or 'none'}.")
    finish_line = _text(raw.get("finish_line"), TEXT_MAX)
    if finish_line is None:
        wrong("The Mission needs a finish line: 1 to 2,000 characters that say when it is done.")

    allowed = {_agent_id(member) for member in members} | {_agent_id(lead)}
    allowed.discard("")
    known = f"Members: {_listed(members)}." if members else f"{place} has no Members yet."
    shown_names = names if isinstance(names, Mapping) else {}
    by_name: dict[str, list[str]] = {}
    for agent_id, name in shown_names.items():
        if _agent_id(agent_id) in allowed and _name_key(name):
            by_name.setdefault(_name_key(name), []).append(_agent_id(agent_id))

    def member(named: object) -> str | None:
        """The id of the Agent named, by its id first, else by the one name that is only its own."""
        agent = _agent_id(named)
        if agent in allowed:
            return agent
        called = by_name.get(_name_key(named), [])
        if len(called) == 1:
            return called[0]
        if _shown(named) not in strangers:
            strangers.append(_shown(named))
        wrong(_STRANGERS)  # said once, for all of them, where the first one was met
        return None

    strangers: list[str] = []
    tasks: list[PlannedTask | None] = []
    titles: set[str] = set()
    # A Plan of forty Tasks is told that, not forty other things as well.
    for number, item in enumerate(given if len(given) <= MAX_TASKS else [], start=1):
        if not isinstance(item, dict):
            wrong(f"Task {number} cannot be read. Give it a title, what to do, an Agent and a finish line.")
            tasks.append(None)
            continue
        title = _text(item.get("title"), TITLE_MAX, one_line=True)
        this = f"Task {number}" if title is None else f'Task {number} ("{_shown(title)}")'
        if title is None:
            wrong(f"Task {number} needs a title of 1 to {TITLE_MAX} characters.")
        elif title.lower() in titles:
            wrong(f'Two Tasks are called "{_shown(title)}". Give every Task a title of its own.')
        else:
            titles.add(title.lower())
        what = _text(item.get("what"), TEXT_MAX)
        if what is None:
            wrong(f"{this} must say what to do, in 1 to 2,000 characters.")
        task_line = _text(item.get("finish_line"), TEXT_MAX)
        if task_line is None:
            wrong(f"{this} needs a finish line of 1 to 2,000 characters.")
        agent = None
        if not _agent_id(item.get("agent")):
            wrong(f"{this} names no Agent. {known.replace('Members:', f'Members of {place}:', 1)}")
        else:
            agent = member(item["agent"])
        after = _after(item.get("after"))
        if after is None:
            wrong(f'{this}: "after" is a list of the numbers of earlier Tasks, like [1].')
        for earlier in after or ():
            if earlier == number:
                wrong(f"{this} waits for itself. A Task can only come after earlier Tasks.")
            elif earlier > number:
                # Only earlier Tasks: so no Task can wait in a circle, and none for a Task that is not there.
                wrong(f"{this} cannot come after Task {earlier}. A Task can only come after earlier Tasks.")
        whole = None not in (title, what, task_line, agent, after)
        tasks.append(PlannedTask(title=title, what=what, agent=agent, finish_line=task_line, after=after) if whole else None)

    reviewer = None
    if not _agent_id(raw.get("reviewer")):
        wrong(
            "The Plan names no reviewer. Name an Agent that has no Task in it. "
            + known.replace("Members:", f"Members of {place}:", 1)
        )
    else:
        reviewer = member(raw["reviewer"])
        if reviewer is not None and any(task is not None and task.agent == reviewer for task in tasks):
            wrong(
                f"{_shown(raw['reviewer'])} has a Task in this Plan, so it cannot do the Review. "
                "Name a reviewer that has no Task."
            )
    if strangers:
        who = strangers[0] if len(strangers) == 1 else ", ".join(strangers[:-1]) + " and " + strangers[-1]
        outside = f"{who} {'is not a Member' if len(strangers) == 1 else 'are not Members'} of {place}. {known}"
        problems[problems.index(_STRANGERS)] = outside
    if problems:
        raise PlanRefused.of(problems)
    return Plan(finish_line=finish_line, tasks=tuple(tasks), reviewer=reviewer)


# ── a Mission's state ────────────────────────────────────────────────────────


def paused(state: TaskState, reason: str | None) -> TaskState:
    """`state` as it reads when JoyBot held that Task back for `reason`: paused, and not failed.
    A Task that is done or was stopped is never paused, and an unknown reason changes nothing."""
    if reason not in PAUSES or state.status in ("done", "stopped"):
        return state
    return replace(state, status="paused", failed_reason=None, paused_for=reason)


def state_of(
    tasks: Sequence[TaskState], review: TaskState | None, *, stopped: bool, owners_call: str | None
) -> str:
    """The state of a Mission, from its Tasks, its Review, and what the Owner did.

    A Mission with a failed Task is failed, never "working": nothing would move it on. So is one
    with a Task that left the board while the Mission was not stopped, because Hermes lets the
    Tasks that waited for it start without its result.
    """
    if owners_call == "accepted":
        return "accepted"
    if stopped:
        return "stopped"
    if owners_call == "sent_back":
        return "sent_back"
    if not tasks:
        return "planning"
    everything = [*tasks, review] if review is not None else list(tasks)
    if any(task.status in ("failed", "stopped") for task in everything):
        return "failed"
    if any(task.status != "done" for task in tasks):
        return "working"
    return "for_owner" if review is None or review.status == "done" else "in_review"


def waiting_reason(tasks: Sequence[TaskState], review: TaskState | None) -> str | None:
    """What holds the Mission's Tasks back, if anything does. A Budget is named first: raising it
    is something the Owner can do at once."""
    everything = [*tasks, review] if review is not None else list(tasks)
    held = {task.paused_for for task in everything if task.status == "paused"}
    return next((reason for reason in PAUSES if reason in held), None)


def finished(state: str) -> bool:
    """Whether nothing more will happen in a Mission in that state. A failed Mission is not
    finished: it waits for the Owner to stop it."""
    return state in ("accepted", "stopped")


# ── the reviewer's verdict ───────────────────────────────────────────────────

_VERDICTS = {"pass": True, "passes": True, "passed": True, "changes": False, "needs changes": False}
# What a reviewer's first words may be about before they come to the verdict: "Review of Mission
# 4: pass", "Mission 4 passes", "Review passed".
_ABOUT = r"(?:(?:the\s+)?(?:review(?:\s+of\s+(?:the\s+)?mission(?:\s+\d+)?)?|mission(?:\s+\d+)?|verdict|result)\W+)?"
_OPENS_WITH_PASS = re.compile(rf"[^A-Za-z]*{_ABOUT}(?:is\s+(?:a\s+)?)?pass(?:es|ed)?\b", re.IGNORECASE)
_OPENS_WITH_CHANGES = re.compile(
    rf"[^A-Za-z]*{_ABOUT}"
    r"(?:(?:needs\s+)?changes\b|(?:does\s+not|did\s+not|doesn't|didn't|cannot|can't)\s+pass\b|fail(?:s|ed)?\b)",
    re.IGNORECASE,
)
# A pass taken back in the same sentence is no pass: "Mission 4 passes, but two prices have no source."
_TAKEN_BACK = re.compile(r"\b(?:but|except|however|although|unless|not)\b|n't", re.IGNORECASE)
# The verdict named as one anywhere in the reasons: "… cannot be verified — verdict: changes."
_NAMED = re.compile(r"\bverdict\W{1,4}(?:is\W{1,4})?(pass(?:es|ed)?|(?:needs\s+)?changes)\b", re.IGNORECASE)


def verdict(result: object, metadata: object) -> Verdict:
    """What the reviewer decided. Read, in this order, from: `metadata['verdict']`, when it is
    "pass" or "changes"; the verdict where the reasons name it ("verdict: changes"); the words the
    reasons open with ("Pass.", "Mission 4 passes", "Review of Mission 4: pass", "Needs changes").

    A reviewer does not always fill in the verdict the tool asks for: two in eight wrote "pass"
    in their reasons and nothing else (17 November 2026). Anything that is not plainly one or the
    other is no verdict, and so is a pass taken back in the same sentence."""
    reasons = result.strip() if isinstance(result, str) else ""
    said = metadata.get("verdict") if isinstance(metadata, dict) else None
    word = said.strip().lower() if isinstance(said, str) else ""
    if word in _VERDICTS:
        return Verdict(_VERDICTS[word], reasons)
    named = {found.group(1).lower().startswith("pass") for found in _NAMED.finditer(reasons)}
    if named:
        # Named once, that is the verdict. Named both ways, nobody can say which was meant.
        return Verdict(named.pop() if len(named) == 1 else None, reasons)
    if _OPENS_WITH_CHANGES.match(reasons):
        return Verdict(False, reasons)
    opening = _OPENS_WITH_PASS.match(reasons)
    if opening and not _TAKEN_BACK.search(re.split(r"[.;\n]", reasons[opening.end():], maxsplit=1)[0]):
        return Verdict(True, reasons)
    return Verdict(None, reasons)


# ── how the Boss hands a Plan over ───────────────────────────────────────────

PLAN_TOOL = {
    "name": "mission_plan",
    "description": (
        "Hand over the Plan for a Mission you were asked to plan. Give 2 to 6 Tasks, each for one Member of the "
        "Mission's Workspace, and a reviewer that has no Task. JoyBot checks the Plan and puts the Tasks on the "
        "task board itself: do not create them, and do not start the work. If the Plan is refused you are told "
        "why: correct that and call again."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "mission": {"type": "integer", "description": "The Mission's number, as JoyBot gave it to you."},
            "finish_line": {"type": "string", "description": "When the whole Mission is done, in one or two sentences."},
            "tasks": {
                "type": "array",
                "minItems": MIN_TASKS,
                "maxItems": MAX_TASKS,
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "A short title, unlike the other Tasks' titles."},
                        "what": {"type": "string", "description": "What to do, written for the Agent that does it."},
                        "agent": {"type": "string", "description": "The id of the Agent that does it."},
                        "finish_line": {"type": "string", "description": "When this Task is done."},
                        "after": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "The numbers of the earlier Tasks this one waits for. The first Task is 1.",
                        },
                    },
                    "required": ["title", "what", "agent", "finish_line"],
                },
            },
            "reviewer": {"type": "string", "description": "The id of the Agent that does the Review. It has no Task."},
        },
        "required": ["mission", "finish_line", "tasks", "reviewer"],
    },
}

TEXT_LAYOUT = """\
MISSION FINISH LINE: <when the whole Mission is done>
REVIEWER: <the id of an Agent that has no Task>
TASK 1: <a short title>
AGENT: <the id of the Agent that does it>
WHAT: <what to do>
FINISH LINE: <when this Task is done>
AFTER: <the numbers of the earlier Tasks it waits for, or none>"""
"""The layout a Boss writes a Plan in when its model cannot fill in the tool. `plan_from_text` reads it."""

_READ_MOST = 20_000
_DRESSING = re.compile(r"^[\s>*#\-`_•]+")
_LABEL = re.compile(
    r"(mission finish line|finish line|reviewer|task\s*(\d+)|agent|what|after)\s*[*_`]*\s*[:：]\s*[*_`]*\s*(.*)",
    re.IGNORECASE,
)
_MANY_LINES = ("what", "finish_line")


def plan_from_text(text: object) -> object:
    """The Plan a Boss wrote as text in `TEXT_LAYOUT`, in the shape `checked_plan` takes.

    Nothing is judged here: what is missing or wrong is refused by `checked_plan`, with the same
    reasons as a Plan handed over through the tool. {} when the text has nothing of the layout.
    """
    if not isinstance(text, str):
        return {}
    plan: dict = {}
    tasks: list[dict] = []
    into: dict | None = None  # where a line with no label of its own carries on
    field = ""
    for line in text[:_READ_MOST].splitlines():
        found = _LABEL.fullmatch(_DRESSING.sub("", line).rstrip())
        if found is None:
            if into is not None and field in _MANY_LINES and line.strip():
                into[field] += "\n" + line.strip()
            else:
                into = None  # an empty line, or words after a one-line answer, end what came before
            continue
        label, value = " ".join(found.group(1).lower().split()), found.group(3).strip()
        one_line = value.strip("*_`").strip()
        if found.group(2) is not None:
            tasks.append({"title": one_line})
            into, field = tasks[-1], "title"
        elif label == "mission finish line" or (label == "finish line" and not tasks):
            plan["finish_line"] = value
            into, field = plan, "finish_line"
        elif label == "reviewer":
            plan["reviewer"] = one_line
            into, field = plan, "reviewer"
        elif tasks:
            name = label.replace(" ", "_")
            tasks[-1][name] = (
                [int(number) for number in re.findall(r"\d+", value)] if name == "after"
                else value if name in _MANY_LINES else one_line
            )
            into, field = tasks[-1], name
    if not plan and not tasks:
        return {}
    return {**plan, "tasks": tasks}


# ── what the Boss is told ────────────────────────────────────────────────────

_NAME_MAX, _ROLE_MAX = 40, 200
_FILES_MAX = 10


def _one_line(value: object, most: int) -> str:
    return " ".join(value.split())[:most].rstrip() if isinstance(value, str) else ""


def plan_brief(
    *, mission: int, sentence: str, workspace: str, lead: str, members: Sequence[tuple[str, str, str]],
    as_text: bool = False,
) -> str:
    """What the Boss is sent when the Owner states a Mission. `members` are the Workspace's
    Members as (id, name, role). With `as_text` the Boss answers in `TEXT_LAYOUT` instead of
    calling the tool."""
    listed = []
    for agent_id, name, role in members:
        label = ", ".join(part for part in (_one_line(name, _NAME_MAX), _one_line(role, _ROLE_MAX)) if part)
        listed.append(f"- {agent_id}: {label or agent_id}")
    how = (
        "Answer with the Plan in exactly this layout and nothing else. Add TASK 2 and so on, the same way:\n"
        + TEXT_LAYOUT
        if as_text
        else "Answer by calling mission_plan."
    )
    return "\n".join(
        [
            f"JoyBot: the Owner gives you Mission {mission} to run as its Boss, for the Workspace {workspace}.",
            "",
            f'The Mission: "{sentence.strip()}"',
            "",
            "Plan it, and do not do the work yourself. Split it into 2 to 6 Tasks, each for one Agent, with a "
            "finish line for each Task and one for the whole Mission. Name a reviewer who has no Task.",
            f"Members of {workspace}, by id:",
            *listed,
            f"You may also give a Task, or the Review, to yourself ({lead}). Name every Agent by its id.",
            how,
        ]
    )


def accept_brief(*, mission: int, sentence: str, owner_email: str, files: Sequence[str], result: str) -> str:
    """What the Boss is sent once the Owner has accepted the Mission. `files` are the files its
    Tasks handed back; `result` is what the last Task said, for when there is no file."""
    files = [name for name in files if isinstance(name, str) and name.strip()][:_FILES_MAX]
    result = result.strip() if isinstance(result, str) else ""
    lines = [f'The Owner accepted Mission {mission}: "{sentence.strip()}".']
    where = "Its files:\n" + "\n".join(f"- {name}" for name in files) if files else ""
    if not files and not result:
        lines.append("No Task handed back a result, so there is nothing to send. Tell the Owner so in one sentence.")
    elif not owner_email.strip():
        lines.append(
            "No address is set for emailing the Owner, so send nothing. Tell the Owner here, in a few sentences, "
            "what the result is."
        )
        lines.append(where or f"What the last Task handed back:\n{result}")
    else:
        # Told that the Owner is "asked to approve", a Boss asked the Owner itself, waited, and
        # sent nothing (17 November 2026). So it is told to send, and who does the asking.
        lines.append(
            f"Email the result to {owner_email.strip()} now, by calling your tool for sending email. "
            "Do not ask the Owner first and do not wait for a go-ahead: JoyBot holds the email until the Owner "
            "has approved it, like any other, and tells you if it was declined."
        )
        if files:
            lines.append("Attach these files, or put what they say into the email:\n" + "\n".join(f"- {n}" for n in files))
        else:
            lines.append(f"No Task handed back a file, so put this result into the email itself:\n{result}")
    return "\n".join(lines)


def send_back_brief(
    *, mission: int, sentence: str, reviewer: str, verdict: Verdict | None, as_text: bool = False
) -> str:
    """What the Boss is sent when the Owner sends the Mission back: the reviewer's verdict and
    reasons, and the request for a new Plan that puts right what they name."""
    passes = None if verdict is None else verdict.passes
    said = "it passes" if passes else "it needs changes" if passes is False else "and gave no clear verdict"
    reasons = "" if verdict is None else verdict.reasons.strip()
    how = (
        f"Hand over a new Plan for Mission {mission} in exactly this layout and nothing else. Add TASK 2 and so on, "
        "the same way:\n" + TEXT_LAYOUT
        if as_text
        else f"Hand over a new Plan for Mission {mission} by calling mission_plan."
    )
    return "\n".join(
        [
            f'The Owner sent Mission {mission} back: "{sentence.strip()}".',
            f"The reviewer, {reviewer}, said {said}." if passes is not None else f"The reviewer, {reviewer}, did the Review {said}.",
            f"The reviewer's reasons:\n{reasons}" if reasons else "The reviewer gave no reasons.",
            "Plan only the Tasks that are needed to put this right, again with a reviewer who has no Task. The new "
            "Tasks are given what the earlier ones handed over. Do not do the work yourself.",
            how,
        ]
    )
