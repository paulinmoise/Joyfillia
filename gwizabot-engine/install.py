"""Install GwizaBot's Brain add-on into the data folder and attach every Agent to it.

Run from the fork's root with Hermes's pinned tools active (see GWIZABOT.md):

    python gwizabot-engine/install.py

It copies `addon/gwizabot` to `<data folder>/plugins/gwizabot`, allows Hermes to load
its web API, then gives every Agent a copy and the setting that selects it. Running it
again changes nothing. Restart the engine afterwards:

    python -m hermes_cli.main gateway restart --detach
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "addon" / "gwizabot"
# A script's own folder is on the import path, not the fork's root, where Hermes lives.
sys.path.insert(0, str(HERE.parent))


def part(name: str):
    """One file of the add-on, loaded from the repository."""
    package = "gwizabot_install"
    if package not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            package, SOURCE / "__init__.py", submodule_search_locations=[str(SOURCE)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[package] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{package}.{name}")


def main() -> int:
    from hermes_constants import get_default_hermes_root

    attach = part("attach")
    root = Path(get_default_hermes_root())
    installed = root / "plugins" / attach.ADDON_NAME

    print(f"data folder: {root}")
    print("add-on: " + ("installed" if attach.place_copy(SOURCE, installed) else "already up to date"))
    print("web API: " + ("allowed" if attach.enable_web_api(root) else "already allowed"))

    report = attach.attach_all(root, installed, write_setting=attach.write_brain_setting)
    for agent in report.attached:
        print(f"{agent}: attached")
    for agent in report.unchanged:
        print(f"{agent}: unchanged")
    for failure in report.failed:
        print(f"{failure['agent']}: FAILED ({failure['reason']})")
    return 1 if report.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
