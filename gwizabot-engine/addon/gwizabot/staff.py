"""Who works in the Company: each Agent's name, role and character, and the Company's own names.

An Agent's name, role and character live in the Agent's own record in the engine (the
`gwizabot` entry of `ui_meta` in its profile.yaml), where the desktop's "Customise" and
"Hire" dialogs write them through Hermes's own call. They are only read here: one place
for a name cannot disagree with itself. The Company's name, the Owner's name and the
address Agents email the Owner at are GwizaBot's own settings.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from . import identity
from .access import CHIEF_OF_STAFF
from .books import Books

FIRST_AGENT_NAME = "Gwiza"
CHIEF_ROLE = "Chief of Staff"
_FIRST_AGENT_MASCOT = "gwiza"
NAME_MAX = 80
AGENT_NAME_MAX = 40
ROLE_MAX = 200
_EMAIL_MAX = 254
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

COMPANY_KEY, OWNER_KEY, OWNER_EMAIL_KEY = "company.name", "owner.name", "owner.email"
SETUP_KEY = "setup.done"


@dataclass(frozen=True)
class Member:
    """One Agent, as the Owner named and dressed it."""

    agent_id: str
    name: str
    role: str
    mascot: str
    finished: bool
    """False while hiring it broke off half-way: it exists, and is not ready."""


@dataclass(frozen=True)
class Company:
    name: str
    owner: str
    owner_email: str


def _one_line(value: object, what: str, most: int, *, may_be_empty: bool) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{what} must be text.")
    text = value.strip()
    if "\n" in text or "\r" in text:
        raise ValueError(f"{what} must be one line.")
    if len(text) > most:
        raise ValueError(f"{what} can be at most {most} characters.")
    if not text and not may_be_empty:
        raise ValueError(f"{what} cannot be empty.")
    return text


def checked_role(value: object) -> str:
    """An Agent's role: one sentence, 1 to 200 characters."""
    return _one_line(value, "A role", ROLE_MAX, may_be_empty=False)


def checked_name(value: object, what: str) -> str:
    """The Company's or the Owner's name. Empty means "not given"."""
    return _one_line(value, what, NAME_MAX, may_be_empty=True)


def checked_email(value: object) -> str:
    """An email address, checked for its shape only: whether it exists is not GwizaBot's to know."""
    text = _one_line(value, "An email address", _EMAIL_MAX, may_be_empty=True)
    if text and not _EMAIL.fullmatch(text):
        raise ValueError("That does not look like an email address.")
    return text


def _own_record(home: Path) -> dict:
    """The `gwizabot` entry of the Agent's record. {} when there is none or it cannot be read."""
    try:
        import hermes_yaml

        path = home / "profile.yaml"
        loaded = hermes_yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
        own = loaded["ui_meta"]["gwizabot"]
        return own if isinstance(own, dict) else {}
    except Exception:
        return {}


def _text(own: dict, key: str) -> str:
    value = own.get(key)
    return " ".join(value.split()) if isinstance(value, str) else ""


def member(agent_id: str, home: Path) -> Member:
    own = _own_record(home)
    first = agent_id == CHIEF_OF_STAFF
    return Member(
        agent_id=agent_id,
        # An Agent nobody named goes by its id, written the way the screens write it: "keza" as "Keza".
        name=_text(own, "name") or (FIRST_AGENT_NAME if first else re.sub(r"\b\w", lambda m: m.group().upper(), agent_id)),
        role=_text(own, "role") or (CHIEF_ROLE if first else ""),
        mascot=_text(own, "mascot") or (_FIRST_AGENT_MASCOT if first else ""),
        finished=own.get("finished") is not False,
    )


class Staff:
    """The Company's Agents and names. `homes` is every Agent's own folder by its id."""

    def __init__(self, homes: Mapping[str, Path], books: Books) -> None:
        self._homes = homes
        self._books = books

    def get(self, agent_id: str) -> Member | None:
        home = self._homes.get(agent_id)
        return None if home is None else member(agent_id, home)

    def all(self) -> list[Member]:
        """Every Agent, the first Agent first."""
        ids = sorted(self._homes, key=lambda agent: (agent != CHIEF_OF_STAFF, agent))
        return [member(agent, self._homes[agent]) for agent in ids]

    def labels(self) -> dict[str, str]:
        """How each Agent is named to the others: "Keza (Researcher)"."""
        return {m.agent_id: f"{m.name} ({m.role})" if m.role else m.name for m in self.all()}

    def company(self) -> Company:
        read = self._books.setting
        return Company(read(COMPANY_KEY) or "", read(OWNER_KEY) or "", read(OWNER_EMAIL_KEY) or "")

    def set_company(self, *, name: object = None, owner: object = None, owner_email: object = None) -> Company:
        """Change the names that are given. Every one is checked before any is kept."""
        kept: dict[str, str] = {}
        if name is not None:
            kept[COMPANY_KEY] = checked_name(name, "The Company's name")
        if owner is not None:
            kept[OWNER_KEY] = checked_name(owner, "Your name")
        if owner_email is not None:
            kept[OWNER_EMAIL_KEY] = checked_email(owner_email)
        for key, value in kept.items():
            self._books.set_setting(key, value or None)
        return self.company()

    def setup_done(self) -> bool:
        """Whether the Owner has been through the first run. A Company that was in use before the
        first run existed (more than one Agent, or a model call on the books) counts as through it."""
        said = self._books.setting(SETUP_KEY)
        if said is not None:
            return said == "1"
        if len(self._homes) > 1 or self._books.has_spend():
            return True
        # A new Company. The first run is owed from now on and that is written down: the Owner can
        # hire an Agent or talk to one before finishing it, and must still be led back to it.
        try:
            self._books.set_setting(SETUP_KEY, "0")
        except Exception:
            pass  # asked again at the next look
        return False

    def set_setup_done(self, done: bool) -> bool:
        self._books.set_setting(SETUP_KEY, "1" if done else "0")
        return done

    def soul_for(self, name: object, role: object) -> str:
        """What an Agent about to be hired under that name and role is told about itself."""
        name = _one_line(name, "An Agent's name", AGENT_NAME_MAX, may_be_empty=False)
        role = checked_role(role) if role not in (None, "") else ""
        company = self.company()
        return identity.soul_text(name=name, role=role, company=company.name, owner=company.owner, chief_of_staff=False)

    def soul(self, agent_id: str) -> str | None:
        """What that Agent is told about itself. None when there is no such Agent."""
        who = self.get(agent_id)
        if who is None:
            return None
        company = self.company()
        return identity.soul_text(
            name=who.name, role=who.role, company=company.name, owner=company.owner,
            chief_of_staff=agent_id == CHIEF_OF_STAFF,
        )
