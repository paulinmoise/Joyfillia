"""Register 100 Agents on a data folder made only for this, measure the app with them, delete them.

Not a test: it makes Agents and prints numbers (stage 7, phase 8). Run with the test python, from anywhere:

    <test python> joybot-engine/tests/measure_hundred.py claim    --folder D
    (install the add-on into D, start the app on D once and close it: `claim` prints how)
    <test python> joybot-engine/tests/measure_hundred.py register --folder D
    (measure in the app's window and run proofs 1 to 6: `register` prints the steps and the table)
    <test python> joybot-engine/tests/measure_hundred.py clean    --folder D

The folder is always given; it is never taken from the environment. `claim` takes only a folder
that is missing or empty and writes a marker in it; `register` and `clean` take only a folder
with that marker, naming that same folder. The platform's own data folder is refused at every
step, empty or not. An Agent is hired through the doors the hire flow uses (`hiring/hire.ts`),
its id recorded in the marker before it is made; a failure or Ctrl+C halfway deletes every
recorded id. `clean` deletes the recorded ids and nothing else. No key is read or printed.

Exit codes: 0 done, 1 failed (what was made is deleted), 2 refused (nothing was changed).
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import io
import json
import os
import re
import statistics
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

MARKER = ".joyfillia-measure-hundred.json"
KIND = "joyfillia measure-hundred 1"
MOST = 100
ID_RE = re.compile(r"^measure-\d{3}$")
MASCOTS = ("frank", "shema", "teta", "ganza", "mutoni", "kagabo")
_REPO = Path(__file__).resolve().parents[2]
_MARKER_MOST_BYTES = 64 * 1024
_READS = 5


class Refused(Exception):
    """The folder or the request is not this script's to use. Nothing was changed."""


class Doors(Protocol):
    """The hire flow's doors (`hermes.tsx`, `hireDeps`), and the engine's delete."""

    def soul_for(self, name: str, role: str) -> str: ...
    def create(self, agent_id: str, soul: str, role: str) -> None: ...
    def record(self, agent_id: str, own: dict) -> None: ...
    def attach(self) -> list[str]: ...
    def exists(self, agent_id: str) -> bool: ...
    def delete(self, agent_id: str) -> None: ...
    def measure(self) -> dict[str, float]: ...


# The folder


def platform_data_folder(suffix: str | None = None) -> Path:
    """The engine's default data folder on this computer (`hermes_constants`), without importing the engine."""
    suffix = os.environ.get("HERMES_DATA_DIR_SUFFIX", "") if suffix is None else suffix
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "").strip()
        return (Path(local) if local else Path.home() / "AppData" / "Local") / ("hermes" + suffix)
    return Path.home() / (".hermes" + suffix)


def _key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def _refuse_the_platform_folder(folder: Path) -> None:
    """Equal to, inside or holding the default data folder, with or without its suffix."""
    mine = _key(folder)
    for theirs in {_key(platform_data_folder()), _key(platform_data_folder(""))}:
        if mine == theirs or mine.startswith(theirs.rstrip(os.sep) + os.sep) or theirs.startswith(mine.rstrip(os.sep) + os.sep):
            raise Refused(f"{folder} is, or is inside, or holds this computer's own data folder. Give a folder made only for this.")


@dataclass
class Marker:
    """The marker in a claimed folder: which folder it is, and every id this script made there."""

    folder: Path
    agents: list[str] = field(default_factory=list)

    def save(self) -> None:
        body = json.dumps({"kind": KIND, "folder": str(self.folder.resolve()), "agents": self.agents}, indent=1)
        temporary = self.folder / (MARKER + ".tmp")
        temporary.write_text(body, encoding="utf-8")
        os.replace(temporary, self.folder / MARKER)


def claim(folder: Path) -> Marker:
    """Make `folder` this script's own: it must be missing or empty. Writes the marker."""
    _refuse_the_platform_folder(folder)
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise Refused(f"{folder} is not a plain folder.")
    if folder.exists() and any(folder.iterdir()):
        raise Refused(f"{folder} is not empty. Claim a new, empty folder made only for this.")
    folder.mkdir(parents=True, exist_ok=True)
    marker = Marker(folder)
    marker.save()
    return marker


def open_folder(folder: Path) -> Marker:
    """The marker of a folder this script claimed. Anything it cannot fully read is refused."""
    _refuse_the_platform_folder(folder)
    path = folder / MARKER
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > _MARKER_MOST_BYTES:
            raise ValueError
        data = json.loads(path.read_bytes().decode("utf-8"))
        if not isinstance(data, dict) or set(data) != {"kind", "folder", "agents"} or data["kind"] != KIND:
            raise ValueError
        if not isinstance(data["folder"], str) or os.path.normcase(data["folder"]) != _key(folder):
            raise ValueError
        agents = data["agents"]
        if not isinstance(agents, list) or len(set(agents)) != len(agents):
            raise ValueError
        if not all(isinstance(agent, str) and ID_RE.match(agent) for agent in agents):
            raise ValueError
    except (OSError, ValueError, UnicodeDecodeError):
        raise Refused(f"{folder} was not claimed by this script (no readable marker of its own). Run `claim` on a new, empty folder.") from None
    return Marker(folder, list(agents))


# Making and deleting


@dataclass
class Hires:
    seconds: list[float] = field(default_factory=list)


@dataclass
class Cleaned:
    deleted: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)


class HireFailed(Exception):
    pass


def hire_one(doors: Doors, agent_id: str, n: int) -> None:
    """One hire, in `hire.ts`'s order. Left out: the key step (it reads the Agent's keys; a folder made
    for this has no mail key to drop), the Workspace step (hired into none, as the dialog allows; no
    door deletes a Workspace), and the thinking, the check for a model and the hello (a model call each)."""
    name, role = f"Measure {n:03d}", "Measuring"
    own = {"name": name, "role": role, "mascot": MASCOTS[n % len(MASCOTS)]}
    soul = doors.soul_for(name, role)
    doors.create(agent_id, soul, role)
    doors.record(agent_id, {**own, "finished": False, "hiring": {"workspaceId": None}})
    if agent_id in doors.attach():
        raise HireFailed(f"{agent_id} was not connected to the Brain")
    doors.record(agent_id, own)


def register(folder: Path, doors: Doors, count: int = MOST) -> Hires:
    """Hire `count` Agents. On any failure or Ctrl+C, every recorded id is deleted and the error stands."""
    marker = open_folder(folder)
    if not 1 <= count <= MOST:
        raise Refused(f"Between 1 and {MOST} Agents, not {count}.")
    if marker.agents:
        raise Refused(f"{folder} still holds {len(marker.agents)} Agents from an earlier run. Run `clean` first.")
    hires = Hires()
    try:
        for n in range(1, count + 1):
            agent_id = f"measure-{n:03d}"
            if doors.exists(agent_id):
                raise Refused(f"There is already an Agent {agent_id}; it is not this run's, so it is left alone.")
            marker.agents.append(agent_id)
            marker.save()  # before it is made, so a crash in the middle still leaves its id to delete
            started = time.perf_counter()
            hire_one(doors, agent_id, n)
            hires.seconds.append(time.perf_counter() - started)
    except BaseException:
        with contextlib.suppress(Exception):
            clean(folder, doors)
        raise
    return hires


def clean(folder: Path, doors: Doors) -> Cleaned:
    """Delete every id the marker records, and nothing else. An id that will not go stays recorded."""
    marker = open_folder(folder)
    report = Cleaned()
    for agent_id in list(marker.agents):
        try:
            if doors.exists(agent_id):
                doors.delete(agent_id)
        except Exception:
            report.failed.append(agent_id)
            continue
        marker.agents.remove(agent_id)
        marker.save()
        report.deleted.append(agent_id)
    return report


# The engine's doors


class EngineDoors:
    """The doors themselves, in this process: the engine's `profiles.*` methods and the installed add-on's web API."""

    def __init__(self, folder: Path):
        self.folder = folder.resolve()
        api = self.folder / "plugins" / "joybot" / "dashboard" / "plugin_api.py"
        if not api.is_file():
            raise Refused(f"The add-on is not installed in {folder}. Do the steps `claim` printed first.")
        # Set before the engine is imported, so it reads this folder and no other.
        os.environ["HERMES_HOME"] = str(self.folder)
        sys.path.insert(0, str(_REPO))
        self.server = importlib.import_module("tui_gateway.server")
        self.profiles = importlib.import_module("hermes_cli.profiles")
        spec = importlib.util.spec_from_file_location("joybot_measure_plugin_api", api)
        self.api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.api)

    def _call(self, method: str, params: dict) -> dict:
        done, frames = threading.Event(), []

        class Transport:
            def write(self, frame):
                frames.append(frame)
                done.set()
                return True

            def close(self):
                pass

        transport = Transport()
        answer = self.server.dispatch({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, transport)
        if answer is not None:
            transport.write(answer)
        if not done.wait(120):
            raise TimeoutError(f"{method} gave no answer")
        frame = frames[-1]
        if "error" in frame:
            raise RuntimeError(f"{method} refused (code {frame['error'].get('code')})")
        return frame.get("result") or {}

    def soul_for(self, name, role):
        return self.api.soul_for_a_hire({"name": name, "role": role})["text"]

    def create(self, agent_id, soul, role):
        # The same parameters as the hire flow's `create` (hermes.tsx).
        if self._call("profiles.create", {"name": agent_id, "description": role, "soul": soul, "no_alias": True}).get("ok") is not True:
            raise HireFailed(f"{agent_id} was not created")

    def record(self, agent_id, own):
        answer = self._call("profiles.configure", {"name": agent_id, "ui_meta": {"joybot": own}})
        if answer.get("ok") is not True or (answer.get("applied") or {}).get("ui_meta") is not True:
            raise HireFailed(f"the record of {agent_id} was not written")

    def attach(self):
        return [failed["agent"] for failed in self.api.attach_agents()["failed"]]

    def exists(self, agent_id):
        return os.path.lexists(self.folder / "profiles" / agent_id)

    def delete(self, agent_id):
        if not ID_RE.match(agent_id):
            raise Refused(f"{agent_id} is not an id this script makes.")
        where = Path(self.profiles.get_profile_dir(agent_id)).resolve()
        if where.parent != (self.folder / "profiles").resolve():
            raise Refused(f"{agent_id} is not in {self.folder}.")
        with contextlib.redirect_stdout(io.StringIO()):
            self.profiles.delete_profile(agent_id, yes=True)

    def measure(self):
        midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
        today_from = midnight.astimezone(UTC).isoformat()
        agents = set(open_folder(self.folder).agents)

        def roster():
            listed = {row.get("name") for row in self._call("profiles.list", {}).get("profiles", [])}
            if not agents <= listed:
                raise RuntimeError("the roster does not list every Agent made")

        def staff():
            if not agents <= {member.get("agent_id") for member in self.api.staff()["staff"]}:
                raise RuntimeError("the staff list does not hold every Agent made")

        def home():
            if self.api.summary(today_from=today_from).get("reachable") is not True:
                raise RuntimeError("Home's summary says the Brain cannot be reached")

        # A read that did not see what was made is not a measurement: it stops the run.
        reads: dict[str, Callable[[], Any]] = {
            "profiles.list (the roster, every 5 s)": roster,
            "/staff (the staff list)": staff,
            "/summary (Home)": home,
        }
        return {name: _median_seconds(read) for name, read in reads.items()}


def _median_seconds(read: Callable[[], Any]) -> float:
    times = []
    for _ in range(_READS):
        started = time.perf_counter()
        read()
        times.append(time.perf_counter() - started)
    return statistics.median(times)


def disk_bytes(folder: Path, agents: list[str]) -> int:
    total = 0
    for agent in agents:
        for path in (folder / "profiles" / agent).rglob("*"):
            with contextlib.suppress(OSError):
                if path.is_file() and not path.is_symlink():
                    total += path.stat().st_size
    return total


# The table

BY_HAND = "by hand"
PROOFS = (
    "proof 1: a Memory found by another Member, after a restart",
    "proof 2: an Agent outside the Workspace does not find it",
    "proof 3: the Owner's correction wins; a deleted Memory is gone",
    "proof 4: a low daily Budget pauses Agents, nothing more spent",
    "proof 5: no email is sent before the Owner approves it",
    "proof 6: four Agents at work, the app usable, memory written",
)


def _s(seconds: float) -> str:
    return f"{seconds:.2f} s" if seconds >= 0.1 else f"{seconds * 1000:.0f} ms"


def rows(hires: Hires, reads: dict[str, float], count: int, disk: int | None = None) -> list[tuple[str, str, str, str]]:
    """What the plan's check lists: (what, measured, limit, result). The window's rows are filled in by hand."""
    out: list[tuple[str, str, str, str]] = []
    seconds = hires.seconds
    if seconds:
        out.append((f"hire one Agent, median of {len(seconds)}", _s(statistics.median(seconds)), "", "measured"))
        out.append(("hire one Agent, slowest", _s(max(seconds)), "", "measured"))
        out.append(("hire, first ten / last ten, median", f"{_s(statistics.median(seconds[:10]))} / {_s(statistics.median(seconds[-10:]))}", "", "measured"))
    for name, value in reads.items():
        out.append((f"{name} with {count} Agents, median of {_READS}", _s(value), "", "measured"))
    if disk is not None:
        out.append((f"the {count} Agents' folders on disk", f"{disk / 1024 / 1024:.0f} MB", "", "measured"))
    out += [
        ("app start until Home is drawn, slowest of 3", "", "< 5 s", BY_HAND),
        ("an Agent opens (click to its conversation), slowest of 3", "", "< 2 s", BY_HAND),
        ("the staff list: all of them, scrolls without stalling", "", "usable", BY_HAND),
        ("memory in use, all of the app's processes", "", "written down", BY_HAND),
    ]
    out += [(proof, "", "passes", BY_HAND) for proof in PROOFS]
    return out


def table(lines: list[tuple[str, str, str, str]]) -> str:
    head = ("What", "Measured", "Limit", "Result")
    widths = [max(len(row[i]) for row in [head, *lines]) for i in range(4)]
    fmt = "  ".join(f"{{:<{width}}}" for width in widths)
    return "\n".join([fmt.format(*head), fmt.format(*("-" * width for width in widths)), *(fmt.format(*row) for row in lines)])


def after_claim(folder: Path) -> str:
    return f"""Claimed {folder}. Next, by hand, with the tools active (JOYFILLIA.md):
  1. Set HERMES_HOME to this folder in that shell only, and install the add-on: python joybot-engine/install.py
  2. Give the app storage of its own (HERMES_DESKTOP_USER_DATA_DIR, a new empty folder), start it on this
     folder, go through the first run, connect a model (proofs 4 to 6 need one), close the app and stop
     its engine (python -m hermes_cli.main gateway stop).
  3. Run: measure_hundred.py register --folder {folder}"""


def by_hand(folder: Path, count: int) -> str:
    return f"""What to do by hand now, with the app started on {folder} (HERMES_HOME set to it, its own storage):
  - Start: from the moment the app is asked to start until Home shows its Agents. Three times, closing the
    app and stopping its engine in between. Write down the slowest. Limit 5 s.
  - Open an Agent: from the click on one of the {count} in the staff list until its conversation shows. Three
    different Agents, one near the end of the list. Write down the slowest. Limit 2 s.
  - The staff list: scroll from the first Agent to the last. Write down whether it stalls.
  - Memory: with Home open, add up the memory of every one of the app's processes (Task Manager, Details,
    column "Memory (private working set)"). Write down the sum.
  - Proofs 1 to 6 (docs/plan/roadmap.md, "The eight proofs"), on this folder, using measure-001 to measure-004.
    For each: passed, or failed with what was seen. Proof 6: four of them at work at once; write down memory.
  - Fill the rows marked "{BY_HAND}" above. Then: measure_hundred.py clean --folder {folder}"""


# The command


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="measure_hundred.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    steps = parser.add_subparsers(dest="step", required=True, metavar="{claim,register,clean}")
    for step, words in (
        ("claim", "make a missing or empty folder this script's own"),
        ("register", "hire the Agents, measure, print the table and the steps by hand"),
        ("clean", "delete the Agents this script recorded, and nothing else"),
    ):
        sub = steps.add_parser(step, help=words, description=words)
        sub.add_argument("--folder", type=Path, required=True, help="the data folder made only for this; never taken from the environment")
        if step == "register":
            sub.add_argument("--agents", type=int, default=MOST, help=f"how many, 1 to {MOST} (default {MOST})")
    return parser


WRONG_PYTHON = (
    "This python is not the test python, and the engine will not run on it: it has none of the engine's packages "
    "(the engine says \"no dependency environment is committed\"). Run it with the test python, in a shell with the "
    "tools active: & $env:__HERMES_TEST_PYTHON joybot-engine/tests/measure_hundred.py <step> --folder <folder>. "
    "An elevated shell is fine; the engine's line about access \"while elevated\" is only a warning."
)


def _refuse_a_python_without_the_engines_packages() -> None:
    """Brief 166, fault 5: the tools' own python is not a venv and carries none of the engine's packages, so the engine
    stops the moment it is imported. Said at once, with the way to run it, before anything is opened or made."""
    if sys.prefix == sys.base_prefix:
        raise Refused(WRONG_PYTHON)


def main(argv: list[str] | None = None, doors: Callable[[Path], Doors] = EngineDoors) -> int:
    options = _parser().parse_args(argv)
    out = sys.stdout  # the engine points sys.stdout at stderr when it is imported (tui_gateway/server.py)
    folder: Path = options.folder.expanduser().absolute()
    try:
        if options.step == "claim":
            claim(folder)
            print(after_claim(folder), file=out)
            return 0
        _refuse_a_python_without_the_engines_packages()  # before the folder is opened or the engine imported
        open_folder(folder)  # before the engine is imported
        engine = doors(folder)
        if options.step == "clean":
            report = clean(folder, engine)
            print(f"Deleted {len(report.deleted)} Agents this script made.", file=out)
            if report.failed:
                print(f"Could not delete, still recorded: {', '.join(report.failed)}. Close the app and run clean again.", file=sys.stderr)
                return 1
            return 0
        hires = register(folder, engine, options.agents)
        try:
            reads = engine.measure()
            disk = disk_bytes(folder, open_folder(folder).agents)
        except BaseException:
            with contextlib.suppress(Exception):
                clean(folder, engine)
            raise
    except Refused as refusal:
        print(f"Refused: {refusal}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped. Every Agent this run made is deleted.", file=sys.stderr)
        return 130
    except Exception as error:
        print(f"The run failed ({type(error).__name__}: {str(error)[:200]}). Every Agent this run made is deleted.", file=sys.stderr)
        return 1
    print(table(rows(hires, reads, options.agents, disk)), "", by_hand(folder, options.agents), sep="\n", file=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
