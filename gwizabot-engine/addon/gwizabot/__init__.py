"""GwizaBot's Brain, as a Hermes memory add-on (a MemoryProvider).

Every Agent loads its own copy of this folder. All copies read and write one store in
the data folder the Agents share, which is what lets one Agent find what another recorded.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agent.memory_provider import MemoryProvider

from .attach import ADDON_NAME, brain_root


class BrainProvider(MemoryProvider):
    """One Agent's connection to the Brain. Hermes makes a new one for every Agent it starts."""

    def __init__(self) -> None:
        self._agent = ""
        self._folder: Path | None = None

    @property
    def name(self) -> str:
        return ADDON_NAME

    def is_available(self) -> bool:
        return True

    def initialize(self, session_id: str, **kwargs: Any) -> None:
        home = kwargs.get("hermes_home") or ""
        self._agent = str(kwargs.get("agent_identity") or "")
        self._folder = brain_root(home) / ADDON_NAME
        self._folder.mkdir(parents=True, exist_ok=True)
        seen = {
            "agent": self._agent,
            "context": str(kwargs.get("agent_context") or ""),
            "home": Path(home).name,
            "at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        with (self._folder / "seen.jsonl").open("a", encoding="utf-8") as out:
            out.write(json.dumps(seen) + "\n")

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "brain_ping",
                "description": "Check that the Brain is connected. Use it only when the Owner asks you to ping the Brain.",
                "parameters": {"type": "object", "properties": {}},
            }
        ]

    def handle_tool_call(self, tool_name: str, args: dict[str, Any], **kwargs: Any) -> str:
        return json.dumps({"ok": True, "agent": self._agent})


def register(ctx) -> None:
    ctx.register_memory_provider(BrainProvider())
