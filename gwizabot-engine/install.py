"""Install GwizaBot's Brain add-on into the data folder and attach every Agent to it.

Run from the fork's root with Hermes's pinned tools active (see GWIZABOT.md):

    python gwizabot-engine/install.py

It copies `addon/gwizabot` to `<data folder>/plugins/gwizabot`, allows Hermes to load
its web API, then gives every Agent a copy and the setting that selects it. Running it
again changes nothing. Restart the engine afterwards:

    python -m hermes_cli.main gateway restart --detach

Two read-only flags look into the store instead of installing:

    python gwizabot-engine/install.py --list             each Memory's id, place and first words
    python gwizabot-engine/install.py --contains TEXT    yes or no: do those bytes occur anywhere in the store's files
"""

from __future__ import annotations

import argparse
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


def list_memories(folder: Path) -> int:
    store_part = part("store")
    store = store_part.BrainStore(folder)
    try:
        names = {workspace.id: workspace.name for workspace in store.workspaces()}
        memories = store.recent(store_part.EVERYTHING, limit=500)
        for memory in reversed(memories):
            place = "Company memory" if memory.layer == "company" else names.get(memory.workspace_id, "a Workspace")
            print(f"{memory.id:>4}  {place:<18}  {memory.recorded_by:<10}  {memory.text[:60]}")
        print(f"{len(memories)} shown")
    finally:
        store.close()
    return 0


def contains(folder: Path, text: str) -> int:
    """Whether the bytes of `text` occur in any of the store's files. Prints only yes or no."""
    needle = text.encode("utf-8")
    found = any(needle in path.read_bytes() for path in folder.glob("brain.db*") if path.is_file())
    print("yes" if found else "no")
    return 0


def main() -> int:
    from hermes_constants import get_default_hermes_root

    parser = argparse.ArgumentParser(description="Install the Brain add-on, or look into its store.")
    parser.add_argument("--list", action="store_true", help="print the Memories instead of installing")
    parser.add_argument("--contains", metavar="TEXT", help="print yes or no: do these bytes occur in the store's files")
    options = parser.parse_args()

    attach = part("attach")
    root = Path(get_default_hermes_root())
    installed = root / "plugins" / attach.ADDON_NAME
    if options.list:
        return list_memories(root / attach.ADDON_NAME)
    if options.contains is not None:
        return contains(root / attach.ADDON_NAME, options.contains)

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
