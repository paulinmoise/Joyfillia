"""Joyfillia's small tool server for a board Task on the plan (brief 023).

The plan's program waits for this server before a board Task's turn starts (`required`), and the
engine gives a turn 15 seconds to start. The engine's own server loads every tool first and can take
longer; this one loads only the board's tools and offers only the two a Mission's Task finishes with.

Before each call, Joyfillia's guard is asked here, from the add-on that lies beside this file: the
engine may load no hook of Joyfillia in this process (review 024), so the server does not rely on it.
A guard that refuses, cannot be loaded, or raises: the call is not made. Then the call goes through
the engine's own `handle_function_call`, as on the engine's server. Both are loaded on the first
call, not at the start.

Started by the plan's program as `python -P <this file>` from `<data folder>/plugins/joybot`.
"""

from __future__ import annotations

if __name__ == "__main__":
    try:
        import hermes_bootstrap  # the engine's stdio and import-path fixes, as for its own server
    except ModuleNotFoundError:
        pass

import importlib
import importlib.util
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

OFFERED = ("kanban_complete", "kanban_block")
"""Kept the same as `plan.BOARD_TOOLS`."""

REFUSED = "Joyfillia could not check this call, so it was not made. Nothing was changed on the board."

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
"""The data folder: this file lies in `<data folder>/plugins/joybot`."""
_PACKAGE = "joyfillia_plan_board_addon"

logger = logging.getLogger("joyfillia.plan_board_server")


def _guard() -> Any:
    """Joyfillia's guard, from the add-on beside this file, loaded once as a package of its own."""
    if _PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(_PACKAGE, HERE / "__init__.py", submodule_search_locations=[str(HERE)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[_PACKAGE] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(_PACKAGE, None)
            raise
    return importlib.import_module(f"{_PACKAGE}.guard")


def _refused(name: str, words: str) -> str:
    return json.dumps({"error": words, "tool": name})


def _dispatch(name: str, args: dict[str, Any]) -> str:
    call_id = uuid4().hex
    try:
        guard = _guard()
        refusal = guard.board_call_refusal(name, args, call_id, root=ROOT)
    except Exception:
        logger.exception("Joyfillia's guard could not check %s", name)
        return _refused(name, REFUSED)
    if refusal:
        return _refused(name, str(refusal))
    try:
        import model_tools  # loads every engine tool and the plugins, as the engine's server does

        result = model_tools.handle_function_call(name, args)
    except Exception as error:
        logger.exception("tool %s raised", name)
        return json.dumps({"error": str(error), "tool": name})
    try:
        guard.board_call_done(name, args, call_id, result)
    except Exception:
        logger.exception("Joyfillia's guard could not finish %s", name)
    return result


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
