"""Who may read and write which part of the Brain.

- Company memory: every Agent reads it. Only the Chief of Staff records into it, because
  that is where the Owner states preferences and decisions. The Owner moves anything else there.
- Workspace memory: Members read and write it. Readers read it. Nobody else sees it.
- An Agent that is a Member of no Workspace, and is not the Chief of Staff, records nothing:
  a newly hired Agent, a Reader, or one removed from its Workspace must not write where
  every Agent reads.

- A Workspace's folder: its Members change its files, and so does the Chief of Staff in a watched Session that
  started there (`works_in`). That is about the folder only: it records and reads in the Brain as above.

Pure functions over the Workspace list, so the rules can be read and tested in one place.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .store import Scope, Workspace

CHIEF_OF_STAFF = "default"
"""The engine's first profile, which JoyBot presents as the Chief of Staff."""
COMPANY_NAMES = ("company", "company memory")

_NO_WORKSPACE = (
    "You are not a Member of any Workspace yet, so you cannot record into the Brain. "
    "You can still read Company memory. The Owner adds you to a Workspace on the Brain screen."
)


def scope_for(agent_id: str, workspaces: Sequence[Workspace]) -> Scope:
    """What that Agent may read."""
    visible = frozenset(w.id for w in workspaces if agent_id in w.member_ids or agent_id in w.reader_ids)
    return Scope(company=True, workspace_ids=visible)


def writable_for(agent_id: str, workspaces: Sequence[Workspace]) -> Scope:
    """Where that Agent may write now."""
    mine = frozenset(w.id for w in _memberships(agent_id, workspaces))
    return Scope(company=agent_id == CHIEF_OF_STAFF and not mine, workspace_ids=mine)


def works_in(
    agent_id: str, workspace: Workspace, *, watched: Callable[[], bool], started_in: Callable[[], int | None],
) -> bool:
    """Whether that Agent changes the files of that Workspace's folder as its Members do (brief 251): its Members,
    wherever their work runs; and the Chief of Staff, which speaks with the Owner and manages every other Agent,
    in every Workspace, but only in a Session somebody watches (`watched`) that started in that Workspace's folder
    (`started_in`, its id). So an instruction it picks up reaches one folder, the one the Owner opened the Session
    in, and never one where nobody watches. The two facts are asked only when they decide, so a call of any other
    Agent reads nothing more. Being let in here writes no Member: what it may record and read in the Brain, and what
    may be sent from the folder, stay with the stored Members."""
    if agent_id in workspace.member_ids:
        return True
    return agent_id == CHIEF_OF_STAFF and watched() and started_in() == workspace.id


def _memberships(agent_id: str, workspaces: Sequence[Workspace]) -> list[Workspace]:
    return sorted((w for w in workspaces if agent_id in w.member_ids), key=lambda w: w.id)


def home_for(agent_id: str, workspaces: Sequence[Workspace]) -> tuple[str, int | None]:
    """Where that Agent records when it names no place: its oldest Workspace, or Company memory
    for the Chief of Staff. Raises PermissionError, in plain words, when it may record nowhere."""
    mine = _memberships(agent_id, workspaces)
    if mine:
        return ("workspace", mine[0].id)
    if agent_id == CHIEF_OF_STAFF:
        return ("company", None)
    raise PermissionError(_NO_WORKSPACE)


def target_for(agent_id: str, workspaces: Sequence[Workspace], named: str | None) -> tuple[str, int | None]:
    """Where that Agent records when it names `named`. Raises PermissionError, in plain words, when it may not."""
    wanted = (named or "").strip().lower()
    if not wanted:
        return home_for(agent_id, workspaces)

    mine = _memberships(agent_id, workspaces)
    if wanted in COMPANY_NAMES:
        if not mine and agent_id == CHIEF_OF_STAFF:
            return ("company", None)
        raise PermissionError("Only the Owner moves a Memory into Company memory. " + _allowed(agent_id, mine))
    for workspace in mine:
        if workspace.name.strip().lower() == wanted:
            return ("workspace", workspace.id)
    raise PermissionError(
        f'You are not a Member of a Workspace called "{(named or "").strip()}". ' + _allowed(agent_id, mine)
    )


def _allowed(agent_id: str, mine: Sequence[Workspace]) -> str:
    if mine:
        return "You can record into: " + ", ".join(w.name for w in mine) + "."
    if agent_id == CHIEF_OF_STAFF:
        return "You record into Company memory."
    return _NO_WORKSPACE
