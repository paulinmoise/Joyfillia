"""Joyfillia's small tool server for a board Task on the plan (brief 023).

The plan's program waits for this server before a board Task's turn starts (`required`), and the
engine gives a turn 15 seconds to start. The engine's own server loads every tool first and can take
longer; this one loads only the board's tools and offers only the two a Mission's Task finishes with.
Each call goes through the engine's own `handle_function_call`, as on the engine's server, so every
tool hook of the plugins runs the same; that is loaded on the first call, not at the start.

Started by the plan's program as `python -P <this file>`, never imported by the add-on.
"""

from __future__ import annotations

if __name__ == "__main__":
    try:
        import hermes_bootstrap  # the engine's stdio and import-path fixes, as for its own server
    except ModuleNotFoundError:
        pass

import json
import logging
import os
import sys
from typing import Any

OFFERED = ("kanban_complete", "kanban_block")
"""Kept the same as `plan.BOARD_TOOLS`; this file is started on its own and imports nothing of the add-on."""

logger = logging.getLogger("joyfillia.plan_board_server")


def _dispatch(name: str, args: dict[str, Any]) -> str:
    try:
        import model_tools  # loads every engine tool and the plugins, as the engine's server does

        return model_tools.handle_function_call(name, args)
    except Exception as error:
        logger.exception("tool %s raised", name)
        return json.dumps({"error": str(error), "tool": name})


def _handler(name: str, description: str, schema: dict) -> Any:
    from agent.transports.hermes_tools_mcp_server import _signature_from_schema

    sig, annots = _signature_from_schema(schema)

    def handler(**kwargs: Any) -> str:
        # Unset optionals are not passed on, as on the engine's server.
        return _dispatch(name, {k: v for k, v in kwargs.items() if v is not None})

    handler.__name__, handler.__doc__, handler.__signature__ = name, description, sig
    handler.__annotations__ = {**annots, "return": str}
    return handler


def build() -> Any:
    from mcp.server import MCPServer

    import tools.kanban_tools  # registers the board's tools, and nothing else
    from agent.transports.hermes_tools_mcp_server import HERMES_TOOLS_MCP_SERVER_NAME
    from tools.registry import registry

    server = MCPServer(HERMES_TOOLS_MCP_SERVER_NAME, instructions="The task board's calls to finish a Task: done, or blocked.")
    for name in OFFERED:
        schema = registry.get_entry(name).schema
        description = schema.get("description") or name
        parameters = schema.get("parameters") or {"type": "object", "properties": {}}
        server.add_tool(_handler(name, description, parameters), name=name, description=description)
    return server


def main() -> int:
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)  # stdout is the wire
    os.environ.setdefault("HERMES_QUIET", "1")
    os.environ.setdefault("HERMES_REDACT_SECRETS", "true")
    try:
        build().run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
