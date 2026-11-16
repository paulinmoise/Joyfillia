"""Who may read and write which part of the Brain.

- Company memory: every Agent reads it.
- Workspace memory: Members read and write it. Readers read it. Nobody else sees it.
- An Agent records into the Workspace it belongs to. An Agent that belongs to none
  (the Chief of Staff) records into Company memory.

Pure functions over the Workspace list, so the rules can be read and tested in one place.
"""

from __future__ import annotations

from collections.abc import Sequence

from .store import Scope, Workspace

COMPANY_NAMES = ("company", "company memory")


def scope_for(agent_id: str, workspaces: Sequence[Workspace]) -> Scope:
    """What that Agent may read."""
    visible = frozenset(w.id for w in workspaces if agent_id in w.member_ids or agent_id in w.reader_ids)
    return Scope(company=True, workspace_ids=visible)


def _memberships(agent_id: str, workspaces: Sequence[Workspace]) -> list[Workspace]:
    return sorted((w for w in workspaces if agent_id in w.member_ids), key=lambda w: w.id)


def home_for(agent_id: str, workspaces: Sequence[Workspace]) -> tuple[str, int | None]:
    """Where that Agent records when it names no place: its oldest Workspace, else Company memory."""
    mine = _memberships(agent_id, workspaces)
    return ("workspace", mine[0].id) if mine else ("company", None)


def target_for(agent_id: str, workspaces: Sequence[Workspace], named: str | None) -> tuple[str, int | None]:
    """Where that Agent records when it names `named`. Raises PermissionError, in plain words, when it may not."""
    wanted = (named or "").strip().lower()
    if not wanted:
        return home_for(agent_id, workspaces)

    mine = _memberships(agent_id, workspaces)
    if wanted in COMPANY_NAMES:
        if not mine:
            return ("company", None)
        raise PermissionError(
            "Only the Owner moves a Memory into Company memory. " + _allowed(mine)
        )
    for workspace in mine:
        if workspace.name.strip().lower() == wanted:
            return ("workspace", workspace.id)
    raise PermissionError(f'You are not a Member of a Workspace called "{(named or "").strip()}". ' + _allowed(mine))


def _allowed(mine: Sequence[Workspace]) -> str:
    if not mine:
        return "You are not a Member of any Workspace, so you record into Company memory."
    return "You can record into: " + ", ".join(w.name for w in mine) + "."
