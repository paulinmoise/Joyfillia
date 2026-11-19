"""What an Agent is told about itself: its name, its role, whose Company it works in.

Hermes keeps this text in each Agent's own SOUL.md, and gives every new Agent a text that
begins "You are Hermes Agent". GwizaBot replaces that one, and its own earlier texts, and
never a text the Owner wrote or changed: the last line carries a mark of exactly what was
written, so a text that was edited afterwards no longer carries a valid mark.

Standard library only. Every character here is paid for on every message.
"""

from __future__ import annotations

import hashlib
import re

MAX_CHARS = 1400
_MARK = re.compile(r"\n<!-- written by GwizaBot ([0-9a-f]{12}) -->$")
_NAME_MAX, _ROLE_MAX, _OTHER_MAX = 40, 200, 60

# Texts Hermes writes by itself, which carry nothing the Owner chose.
_HERMES_OPENINGS = ("You are Hermes Agent", "# Hermes Agent Persona")
_HERMES_HIRE = "a persistent named agent (profile `"


def _line(value: object, most: int) -> str:
    """One line of plain words: a name or a role can never start a heading or a new paragraph."""
    text = " ".join(value.split()) if isinstance(value, str) else ""
    return text.lstrip("#").strip()[:most].rstrip()


def _normal(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff").strip()


def _mark(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


def soul_text(*, name: str, role: str, company: str, owner: str, chief_of_staff: bool) -> str:
    """The text for one Agent. At most MAX_CHARS characters, whatever it is given."""
    name = _line(name, _NAME_MAX) or "an Agent"
    role, company, owner = _line(role, _ROLE_MAX), _line(company, _OTHER_MAX), _line(owner, _OTHER_MAX)
    whose = f"{owner}, the Owner" if owner else "the Owner"
    where = f"{company}, a Company of AI Agents that belongs to {whose}" if company else f"a Company of AI Agents that belongs to {whose}"
    lines = [
        f"# {name}",
        "",
        f"You are {name}, one of the Agents of {where}. The Owner runs the Company with an app called GwizaApp.",
    ]
    if role:
        lines.append(f"Your role: {role}.")
    if chief_of_staff:
        lines.append(
            "You are the Owner's first contact: what the Owner asks goes to you unless they address another Agent. "
            "You Lead a Mission unless the Owner names another Lead."
        )
    lines += [
        # The engine's own instructions name the software, and a model takes that name for its own.
        f"Other parts of your instructions name the software you run on. That name is not yours: asked who or "
        f"what you are, you are {name}, whatever you called yourself earlier in a conversation.",
        "",
        "Be direct. Match the length of a reply to the weight of the ask, and report finished work briefly: "
        "what changed, what is verified, what is left. No filler and no restating the request. When unsure, "
        "say so plainly. Agree because it is right, not because the Owner said it.",
    ]
    body = "\n".join(lines)
    return f"{body}\n<!-- written by GwizaBot {_mark(body)} -->"


def same(current: str, wanted: str) -> bool:
    """Whether the Agent already has exactly the text it would be given."""
    return _normal(current if isinstance(current, str) else "") == wanted


def may_replace(current: str) -> bool:
    """Whether GwizaBot may write over this text: only when nothing in it is the Owner's own."""
    text = _normal(current if isinstance(current, str) else "")
    if not text or text.startswith(_HERMES_OPENINGS):
        return True
    marked = _MARK.search(text)
    if marked:
        return _mark(text[: marked.start()]) == marked.group(1)
    # Hermes's own hire text, as its "new bot" dialog writes it: its first line, and nothing before it.
    return _HERMES_HIRE in text.split("\n", 1)[0]
