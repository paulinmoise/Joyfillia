"""Joyfillia's folder for the engine at its start (brief 223).

The add-on is a Memory provider, which the engine loads only at the first message, Loop or Memory call. This small
piece is an ordinary plugin of the engine's, which it loads with its general plugins as the gateway starts. `attach.py`
copies it into `plugins/joybot_stand` of the data folder and of each Agent's folder, and switches it on in
`plugins.enabled`. Its one job is to call `stand.start` in the add-on beside it (`plugins/joybot`); only that file and
what it imports are loaded, not the add-on's `__init__`. It holds no rule of its own.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

_PARTS = "joybot_stand_start_parts"


def _stand():
    addon = Path(__file__).resolve().parent.parent / "joybot"
    if _PARTS not in sys.modules:
        spec = importlib.util.spec_from_file_location(_PARTS, addon / "__init__.py",
                                                      submodule_search_locations=[str(addon)])
        sys.modules[_PARTS] = importlib.util.module_from_spec(spec)  # the package, its __init__ not run
    return importlib.import_module(f"{_PARTS}.stand")


def register(ctx) -> None:
    try:
        _stand().start()
    except Exception:
        pass  # the add-on's own load moves the gateway later, and notes what failed
