"""Joyfillia's Vault at the engine's start (stage 5, phase 7).

`attach.py` copies this folder into an Agent's `plugins/joybot_vault` when that Agent's keys move into the Vault,
and switches it on in that Agent's settings; "Put them back" takes it away. The engine loads it when it finds its
plugins, before it first reads a model key, which the add-on itself (loaded as an Agent's memory, later) cannot
do. Its one job is to put the Vault's secret source in place: it holds no key and no rule of its own and calls
`vault_keys.register_source` in the add-on beside it (`plugins/joybot`). Only that file and what it imports are
loaded, not the add-on's `__init__`. If the source cannot be put in place, it says so in Joyfillia's words and
hands nothing: the engine then finds no key, never an old one.
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
from pathlib import Path

_PARTS = "joybot_vault_start_parts"
NOT_IN_PLACE = ("Joyfillia's Vault could not be opened when the engine started, so no key was handed from it. "
                "Open the Vault in Joyfillia, or press “Put them back”.")


def _vault_keys():
    addon = Path(__file__).resolve().parent.parent / "joybot"
    if _PARTS not in sys.modules:
        spec = importlib.util.spec_from_file_location(_PARTS, addon / "__init__.py",
                                                      submodule_search_locations=[str(addon)])
        sys.modules[_PARTS] = importlib.util.module_from_spec(spec)  # the package, its __init__ not run
    return importlib.import_module(f"{_PARTS}.vault_keys")


def register(ctx) -> None:
    try:
        _vault_keys().register_source()
    except Exception:
        logging.getLogger(__name__).warning(NOT_IN_PLACE)
