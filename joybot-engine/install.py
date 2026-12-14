"""Install JoyBot's Brain add-on into the data folder and attach every Agent to it.

Run from the fork's root with Hermes's pinned tools active (see JOYFILLIA.md):

    python joybot-engine/install.py

It copies `addon/joybot` to `<data folder>/plugins/joybot` and the Library's shelf
(`library/`) to `<data folder>/joybot/library`, allows Hermes to load its web API, then gives every Agent a copy and the setting that selects it. Running it
again changes nothing. Restart the engine afterwards:

    python -m hermes_cli.main gateway restart --detach

Read-only flags look into the store instead of installing:

    python joybot-engine/install.py --list             each Memory's id, place and first words
    python joybot-engine/install.py --contains TEXT    yes or no: do those bytes occur anywhere in the store's files
    python joybot-engine/install.py --spend            what was spent today, per Agent, against the Budgets
    python joybot-engine/install.py --requests         what Agents asked to send outside: waiting, then decided

The packaged app runs it at every start, before the engine (stage 7, phase 7b):

    python joybot-engine/install.py --if-needed        install only when the add-on is missing or older

It also places the nightly tidy-up (stage 4, choice 11): its script in `<data folder>/scripts/` and one job of the
engine's scheduler, with no Agent, at 03:00. Taking it away again:

    python joybot-engine/install.py --remove-night     remove the nightly tidy-up's job and its script
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "addon" / "joybot"
# A script's own folder is on the import path, not the fork's root, where Hermes lives.
sys.path.insert(0, str(HERE.parent))


def part(name: str):
    """One file of the add-on, loaded from the repository."""
    package = "joybot_install"
    if package not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            package, SOURCE / "__init__.py", submodule_search_locations=[str(SOURCE)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[package] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{package}.{name}")


def install_shelf(root: Path) -> bool:
    """Copy the Library's shelf to where the add-on reads it. True when anything changed."""
    return part("attach").place_copy(HERE / "library", part("library").installed_shelf(root))


# ── the nightly tidy-up's job ────────────────────────────────────────────────
# The job is the engine's: made, read and removed through the road the Loops take (`dashboard/loops_api.py`,
# `EngineJobs`), which calls the engine's own route functions. They are not published for add-ons: any failure of
# theirs is one sentence in the install's output, and the rest of the install goes on.

NIGHT_SCRIPT = "joyfillia_tidy_night.py"
NIGHT_JOB = {"name": "Joyfillia nightly tidy-up", "schedule": "0 3 * * *", "script": NIGHT_SCRIPT, "no_agent": True,
             "catch_up": True, "deliver": "local"}
"""03:00 by the computer's clock (no zone of its own), no Agent and no model, and nights missed while the computer
was off run once at the engine's next start. Its output stays in the engine's own record of the job."""
NIGHT_PROFILE = "default"
"""The data folder's own job list, not an Agent's: the tidy-up is the Company's."""
NIGHT_NOT_PLACED = "not placed; the engine's scheduler could not be reached, so the next start tries again"
NIGHT_NOT_REMOVED = "not removed; the engine's scheduler could not be reached"
NIGHT_ELSEWHERE = "left alone; the engine's home is another data folder"


def engine_jobs():
    """The engine's scheduled jobs, through the road the Loops take."""
    return part("dashboard.loops_api").EngineJobs()


def _engine_is_home(root: Path) -> bool:
    """Whether the engine's job list belongs to `root`: the road reads the engine's home, not the folder installed."""
    from hermes_cli.profiles import get_profile_dir

    return Path(get_profile_dir(NIGHT_PROFILE)).resolve() == root.resolve()


def _nightly(jobs) -> list[dict]:
    return [job for job in jobs.list() if job.get("profile") == NIGHT_PROFILE and job.get("script") == NIGHT_SCRIPT]


def _as_placed(job: dict) -> bool:
    """The job as `NIGHT_JOB` makes it, and able to run: one paused (an Agent may pause it with no card) or ended is
    not, and is placed again."""
    runnable = (job.get("enabled") is True and not job.get("paused_at")
                and job.get("state") not in ("paused", "completed", "error"))
    return runnable and ((job.get("schedule") or {}).get("expr") == NIGHT_JOB["schedule"] and job.get("no_agent") is True
            and job.get("catch_up") is True and job.get("deliver") == "local" and not job.get("prompt")
            and not job.get("model") and not job.get("timezone"))


def _place_script(root: Path) -> None:
    """`tidy_night.py` as `<root>/scripts/joyfillia_tidy_night.py`, written whole or not at all."""
    system = part("system")
    scripts = root / "scripts"
    if system.is_link(scripts):
        raise OSError("the scripts folder is a link")
    scripts.mkdir(parents=True, exist_ok=True)
    wanted, target = (SOURCE / "tidy_night.py").read_bytes(), scripts / NIGHT_SCRIPT
    if target.is_file() and not system.is_link(target) and target.read_bytes() == wanted:
        return
    fresh = scripts / f".{NIGHT_SCRIPT}.new"
    fresh.write_bytes(wanted)
    system.replace_durably(fresh, target)


def place_night(root: Path) -> str:
    """The nightly tidy-up's script and its one job. A job of an older version, or a second one, is removed by its id;
    one already as it should be is kept. What happened, in words."""
    try:
        if not _engine_is_home(root):
            return NIGHT_ELSEWHERE
        _place_script(root)
        jobs = engine_jobs()
        found = _nightly(jobs)
        kept = next((job for job in found if _as_placed(job)), None)
        for job in found:
            if job is not kept:
                jobs.remove(NIGHT_PROFILE, job["id"])
        if kept is None:
            jobs.create(NIGHT_PROFILE, NIGHT_JOB)
    except Exception:  # an engine part missing or changed: said in one sentence, never its message; the install goes on
        return NIGHT_NOT_PLACED
    return "already placed" if kept is not None and len(found) == 1 else "replaced" if found else "placed"


def remove_night(root: Path) -> str:
    """Take the nightly tidy-up's jobs and script away. What happened, in words."""
    try:
        if not _engine_is_home(root):
            return NIGHT_ELSEWHERE
        jobs = engine_jobs()
        found = _nightly(jobs)
        for job in found:
            jobs.remove(NIGHT_PROFILE, job["id"])
    except Exception:  # as in `place_night`
        return NIGHT_NOT_REMOVED
    script = root / "scripts" / NIGHT_SCRIPT
    had = script.is_file()
    script.unlink(missing_ok=True)
    return "removed" if found or had else "not there"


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


def show_spend(folder: Path) -> int:
    """Today's spending as the Budget hooks see it: the PC's own day, priced calls only."""
    from datetime import datetime

    store_part, budget = part("store"), part("budget")
    store = store_part.BrainStore(folder)
    try:
        books = part("books").Books(store)
        since = budget.start_of_day(datetime.now().astimezone())
        spent, budgets = books.spent(since=since), budget.read_budgets(books.setting)
        calls = store.read("SELECT count(*) FROM spend WHERE at >= ?", (since,))[0][0]
    finally:
        store.close()

    def limit(amount: float | None) -> str:
        return "no limit" if amount is None else f"${amount:,.2f}"

    print(f"today since {since}: {calls} calls")
    print(f"Company: ${spent.company:.4f} of {limit(budgets.company_per_day)}")
    for agent, amount in spent.by_agent.items():
        print(f"  {agent}: ${amount:.4f} of {limit(budgets.agent_per_day)}")
    if spent.unpriced_calls:
        print(f"not priced: {spent.unpriced_calls} calls ({', '.join(spent.unpriced_models)})")
    return 0


def show_requests(folder: Path) -> int:
    """What Agents asked to send outside the Company. One line each; never the text that would be sent."""
    store = part("store").BrainStore(folder)
    try:
        books = part("books").Books(store)
        waiting, decided = books.requests(waiting=True), books.requests(waiting=False, limit=20)
    finally:
        store.close()
    print(f"waiting: {len(waiting)}")
    for request in waiting:
        print(f"  {request.asked_at}  {request.agent:<10}  {request.kind:<8}  {request.summary}")
    print(f"decided (latest {len(decided)}):")
    for request in decided:
        print(f"  {request.decided_at}  {request.agent:<10}  {request.outcome:<10}  {request.summary}")
    return 0


def version_of(folder: Path) -> int | None:
    """The add-on's version in `folder`; None when it is missing, unreadable or behind a link, which is never trusted."""
    try:
        if folder.is_symlink() or os.path.isjunction(folder):
            return None
        return int((folder / "VERSION").read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def install_if_needed(root: Path) -> int:
    """What the packaged app runs at every start, before the engine: install only when the data folder's add-on is
    missing or older than this one. An equal or newer one is left as it is, never downgraded."""
    ours = version_of(SOURCE)
    theirs = version_of(root / "plugins" / part("attach").ADDON_NAME)
    if ours is None:
        print("add-on: this app's copy has no version; nothing installed")
        return 1
    if theirs is not None and theirs >= ours:
        state = "already up to date" if theirs == ours else "newer than this app's"
        print(f"add-on: {state} (version {theirs})")
        if theirs == ours:  # a newer add-on's job is its own app's to place
            # At every start, before the engine: the nightly job and its script only, never a copy of the add-on.
            print("tidy-up: " + place_night(root))
        return 0
    # The Agents' copy of Git (about 400 MB) is left to the guard, which makes it in the background when first needed.
    return install(root, copy_git=False)


def install(root: Path, *, copy_git: bool) -> int:
    """Copy the add-on and the Library into the data folder and attach every Agent. Running it again changes nothing."""
    attach = part("attach")
    installed = root / "plugins" / attach.ADDON_NAME
    print(f"data folder: {root}")
    print("add-on: " + ("installed" if attach.place_copy(SOURCE, installed) else "already up to date"))
    print("Library: " + ("installed" if install_shelf(root) else "already up to date"))
    print("tidy-up: " + place_night(root))
    print("web API: " + ("allowed" if attach.enable_web_api(root) else "already allowed"))
    memory_gb = attach.installed_memory_gb()
    changed = attach.write_company_settings(root, memory_gb=memory_gb)
    print("Company settings: " + ("written" if changed else "already right") + f" ({attach.tasks_at_once(memory_gb)} Tasks at once)")

    if copy_git and os.name == "nt":
        # Agents on a key run their commands at Low, in a copy of Git of their own (brief 031). About 400 MB.
        copied = part("low").copy_from_engine()
        print("Agents' copy of Git: " + {True: "made", False: "already up to date",
                                          None: "no Git found; key Agents' commands are refused until there is one"}[copied])
        # Programs at Low may not read the data folder, where the keys are (after the real-app round of
        # 24 November). Each key Agent's command checks it again before it starts, and runs nothing if it is open.
        # It also opens the tools store again where 031's first label walked into it (review 118).
        low = part("low")
        print("Data folder shut to programs at Low: " + ("yes" if low.shut_reads(root) and low.reads_shut(root) else
                                                          "no; key Agents' commands are refused until it is"))

    report = attach.attach_all(root, installed, write_setting=attach.write_agent_settings)
    for agent in report.attached:
        print(f"{agent}: attached")
    for agent in report.unchanged:
        print(f"{agent}: unchanged")
    for failure in report.failed:
        print(f"{failure['agent']}: FAILED ({failure['reason']})")
    return 1 if report.failed else 0


def main() -> int:
    from hermes_constants import get_default_hermes_root

    parser = argparse.ArgumentParser(description="Install the Brain add-on, or look into its store.")
    parser.add_argument("--list", action="store_true", help="print the Memories instead of installing")
    parser.add_argument("--contains", metavar="TEXT", help="print yes or no: do these bytes occur in the store's files")
    parser.add_argument("--spend", action="store_true", help="print today's spending against the Budgets")
    parser.add_argument("--requests", action="store_true", help="print what Agents asked to send outside")
    parser.add_argument("--if-needed", action="store_true",
                        help="install only when the add-on is missing or older (what the packaged app runs at start)")
    parser.add_argument("--remove-night", action="store_true", help="remove the nightly tidy-up's job and its script")
    options = parser.parse_args()

    attach = part("attach")
    root = Path(get_default_hermes_root())
    if options.list:
        return list_memories(root / attach.ADDON_NAME)
    if options.contains is not None:
        return contains(root / attach.ADDON_NAME, options.contains)
    if options.spend:
        return show_spend(root / attach.ADDON_NAME)
    if options.requests:
        return show_requests(root / attach.ADDON_NAME)

    if options.remove_night:
        print("tidy-up: " + remove_night(root))
        return 0
    if options.if_needed:
        return install_if_needed(root)
    return install(root, copy_git=True)


if __name__ == "__main__":
    raise SystemExit(main())
