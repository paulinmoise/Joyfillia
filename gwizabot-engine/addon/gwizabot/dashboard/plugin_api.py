"""The Owner's web API for the Brain. Hermes mounts `router` at /api/plugins/gwizabot/.

Hermes imports this file by itself, under a name of its own, so the rest of the add-on
is loaded here from the folder above as a package of its own.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

from fastapi import APIRouter

_ADDON_DIR = Path(__file__).resolve().parent.parent
_PACKAGE = "gwizabot_owner_api"


def _part(name: str):
    """One file of the add-on, e.g. _part('store')."""
    if _PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            _PACKAGE, _ADDON_DIR / "__init__.py", submodule_search_locations=[str(_ADDON_DIR)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[_PACKAGE] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{_PACKAGE}.{name}")


def _version() -> int:
    return int((_ADDON_DIR / "VERSION").read_text(encoding="utf-8").strip())


router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"ok": True, "version": _version()}
