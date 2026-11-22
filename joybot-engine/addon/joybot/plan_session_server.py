"""Joyfillia's small tool server for a Session on the plan (brief 026): a Boss hands over its Plan.

On the plan an Agent is offered only the tools of the servers in the plan program's settings, and the
engine's server does not offer Joyfillia's. This one offers `mission_plan`, as every Agent on a key is
offered it. The program waits for it before a Session's turn starts (`required`), and the engine gives
that start 15 seconds, so until the first call this file uses the standard library only.

Who calls is the Agent whose folder the engine handed the plan's program when it started it
(`HERMES_HOME`, passed on by name in the settings), never a name in the call. Joyfillia's guard is asked
first, then the call runs the same code as on a key (`joybot.session_plan_call`). In a board Task's launch
(`JOYFILLIA_BOARD_TASK`) it offers nothing.

Started by the plan's program as `python -P <this file>` from `<data folder>/plugins/joybot`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

NAME = "joyfillia"
TOOL = "mission_plan"
REFUSED = "Joyfillia could not check this call, so it was not made. No Plan was handed over."
BOARD_TASK_ENV = "JOYFILLIA_BOARD_TASK"
"""Kept the same as `plan.BOARD_TASK_ENV`."""

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
"""The data folder: this file lies in `<data folder>/plugins/joybot`."""
_PACKAGE = "joyfillia_plan_session_addon"


def _board_task() -> bool:
    return os.environ.get(BOARD_TASK_ENV) == "1"


def _key_tool() -> dict:
    """`mission_plan` exactly as an Agent on a key is offered it. `missions.py` uses the standard
    library only, so it is read on its own, without the rest of the add-on."""
    name = f"{_PACKAGE}_missions"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / "missions.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module  # its dataclasses look their module up there
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return sys.modules[name].PLAN_TOOL


def _addon() -> Any:
    """The add-on beside this file, loaded once as a package of its own, on the first call."""
    if _PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(_PACKAGE, HERE / "__init__.py", submodule_search_locations=[str(HERE)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[_PACKAGE] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(_PACKAGE, None)
            raise
    return sys.modules[_PACKAGE]


def _call(args: dict) -> str:
    """The Boss's call: Joyfillia's answer in words, a refusal included. Anything that fails refuses."""
    try:
        return _addon().session_plan_call(
            args, home=os.environ.get("HERMES_HOME", ""), session=os.environ.get("HERMES_SESSION_ID", ""), root=ROOT
        )
    except Exception:
        return json.dumps({"ok": False, "error": REFUSED})


def _answer(method: str, params: dict) -> dict | None:
    """The result for one request, or None for a method this server does not have."""
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if isinstance(asked, str) and asked else "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": NAME, "version": "1"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        if _board_task():
            return {"tools": []}
        tool = _key_tool()
        return {"tools": [{"name": TOOL, "description": tool["description"], "inputSchema": tool["parameters"]}]}
    if method == "tools/call":
        if _board_task() or params.get("name") != TOOL:
            raise LookupError(f"This server has no tool called {params.get('name')!r} here.")
        args = params.get("arguments")
        text = _call(args if isinstance(args, dict) else {})
        return {"content": [{"type": "text", "text": text}], "isError": False}
    return None


def _reply(message: dict) -> dict | None:
    if not isinstance(message, dict) or "id" not in message:
        return None  # a notification: nothing is answered
    ident, method = message["id"], message.get("method")
    params = message.get("params") if isinstance(message.get("params"), dict) else {}
    try:
        result = _answer(method, params) if isinstance(method, str) else None
    except LookupError as missing:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32602, "message": str(missing)}}
    except Exception:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32603, "message": REFUSED}}
    if result is None:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": f"No method {method!r}."}}
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def main() -> int:
    out = sys.stdout.buffer  # the wire: nothing else is ever written here
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        try:
            reply = _reply(json.loads(line))
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "That line is not JSON."}}
        if reply is not None:
            out.write(json.dumps(reply, ensure_ascii=False).encode("utf-8") + b"\n")
            out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
