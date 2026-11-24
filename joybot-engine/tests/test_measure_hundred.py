"""The 100 Agents script's own parts: the folder it may use, and that it deletes only what it made."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import measure_hundred as mh

REPO = Path(__file__).resolve().parents[2]
SCRIPT = Path(mh.__file__)


class FakeDoors:
    """The hire flow's doors, as folders under `<folder>/profiles`, failing where a test says."""

    def __init__(self, folder: Path, *, fail_at: str | None = None, fail_step: str = "attach", error=RuntimeError):
        self.profiles = folder / "profiles"
        self.fail_at, self.fail_step, self.error = fail_at, fail_step, error
        self.steps: list[tuple[str, str]] = []
        self.deleted: list[str] = []

    def _step(self, step: str, agent_id: str) -> None:
        self.steps.append((step, agent_id))
        if agent_id == self.fail_at and step == self.fail_step:
            raise self.error(f"{step} failed for {agent_id}")

    def soul_for(self, name, role):
        return f"You are {name}, {role}."

    def create(self, agent_id, soul, role):
        (self.profiles / agent_id).mkdir(parents=True)
        self._step("create", agent_id)

    def record(self, agent_id, own):
        self._step("record" if own.get("finished") is False else "finish", agent_id)

    def attach(self):
        last = self.steps[-1][1] if self.steps else ""
        self._step("attach", last)
        return []

    def exists(self, agent_id):
        return (self.profiles / agent_id).is_dir()

    def delete(self, agent_id):
        (self.profiles / agent_id).rmdir()
        self.deleted.append(agent_id)

    def measure(self):
        return {}


def ours(folder: Path) -> list[str]:
    return json.loads((folder / mh.MARKER).read_text(encoding="utf-8"))["agents"]


@pytest.fixture
def claimed(tmp_path: Path) -> Path:
    folder = tmp_path / "measure"
    mh.claim(folder)
    return folder


@pytest.fixture
def busy(tmp_path: Path) -> Path:
    """A folder in use, like a development data folder."""
    folder = tmp_path / "company"
    (folder / "profiles" / "frank").mkdir(parents=True)
    (folder / "config.yaml").write_text("model: x\n", encoding="utf-8")
    return folder


def snapshot(folder: Path) -> list[str]:
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*"))


# The folder it may use


def test_claim_makes_the_folder_and_writes_its_marker(claimed):
    assert [path.name for path in claimed.iterdir()] == [mh.MARKER]
    assert mh.open_folder(claimed).agents == []


def test_claim_takes_an_empty_folder(tmp_path):
    mh.claim(tmp_path)
    assert (tmp_path / mh.MARKER).is_file()


def test_claim_refuses_a_folder_with_anything_in_it(busy):
    before = snapshot(busy)
    with pytest.raises(mh.Refused):
        mh.claim(busy)
    assert snapshot(busy) == before


def test_claim_refuses_a_folder_it_claimed_already(claimed):
    with pytest.raises(mh.Refused):
        mh.claim(claimed)


def test_a_folder_never_claimed_is_refused(busy, tmp_path):
    before = snapshot(busy)
    for folder in (busy, tmp_path / "missing"):
        with pytest.raises(mh.Refused):
            mh.open_folder(folder)
        with pytest.raises(mh.Refused):
            mh.register(folder, FakeDoors(folder), 2)
        with pytest.raises(mh.Refused):
            mh.clean(folder, FakeDoors(folder))
    assert snapshot(busy) == before
    assert not (tmp_path / "missing").exists()


@pytest.mark.parametrize(
    "marker",
    [b"not json", b"[]", b'{"kind": "something else"}', b"\xff\xfe"],
    ids=["text", "list", "kind", "bytes"],
)
def test_a_marker_it_cannot_read_is_refused(claimed, marker):
    (claimed / mh.MARKER).write_bytes(marker)
    with pytest.raises(mh.Refused):
        mh.open_folder(claimed)


def test_a_marker_that_is_a_folder_is_refused(tmp_path):
    (tmp_path / mh.MARKER).mkdir()
    with pytest.raises(mh.Refused):
        mh.open_folder(tmp_path)


def test_a_marker_copied_from_another_folder_is_refused(claimed, busy):
    (busy / mh.MARKER).write_bytes((claimed / mh.MARKER).read_bytes())
    with pytest.raises(mh.Refused):
        mh.open_folder(busy)


def test_a_marker_with_ids_that_are_not_its_own_is_refused(claimed):
    data = json.loads((claimed / mh.MARKER).read_text(encoding="utf-8"))
    data["agents"] = ["default"]
    (claimed / mh.MARKER).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(mh.Refused):
        mh.open_folder(claimed)


@pytest.fixture
def default_home(tmp_path, monkeypatch) -> Path:
    """The platform's own data folder, moved into the test's folder."""
    monkeypatch.setenv("HOME", str(tmp_path / "user"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "user"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "user" / "AppData" / "Local"))
    monkeypatch.delenv("HERMES_DATA_DIR_SUFFIX", raising=False)
    home = mh.platform_data_folder()
    assert str(home).startswith(str(tmp_path))
    return home


def test_the_platforms_own_data_folder_is_refused_even_empty(default_home):
    for folder in (default_home, default_home / "inside", default_home.parent):
        with pytest.raises(mh.Refused):
            mh.claim(folder)
    assert not default_home.exists()


def test_the_platforms_own_data_folder_is_refused_with_a_marker(default_home):
    default_home.mkdir(parents=True)
    (default_home / mh.MARKER).write_text(json.dumps({"kind": mh.KIND, "folder": str(default_home.resolve()), "agents": []}), encoding="utf-8")
    with pytest.raises(mh.Refused):
        mh.open_folder(default_home)


def test_the_folder_is_never_taken_from_the_environment(busy, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(busy))
    before = snapshot(busy)
    for step in ("claim", "register", "clean"):
        with pytest.raises(SystemExit) as stopped:
            mh.main([step], doors=FakeDoors)
        assert stopped.value.code == 2
    assert snapshot(busy) == before
    capsys.readouterr()


def test_main_says_refused_and_exits_2_on_a_folder_not_its_own(busy, capsys):
    assert mh.main(["register", "--folder", str(busy)], doors=FakeDoors) == 2
    assert "refused" in capsys.readouterr().err.lower()


# Brief 166, fault 5: round 3 ran register and clean with the tools' python in an elevated shell. The engine refuses
# to run on that interpreter ("no dependency environment is committed …"); the line about "while elevated" before it
# is only the engine's warning. The script now says so at once, before it imports the engine.


@pytest.mark.parametrize("step", ["register", "clean"])
def test_register_and_clean_refuse_at_once_on_a_python_that_is_not_the_test_python(claimed, monkeypatch, capsys, step):
    monkeypatch.setattr(mh.sys, "prefix", mh.sys.base_prefix)
    opened = []

    assert mh.main([step, "--folder", str(claimed)], doors=lambda folder: opened.append(folder)) == 2

    said = capsys.readouterr().err
    assert opened == [] and "test python" in said and "__HERMES_TEST_PYTHON" in said
    assert mh.open_folder(claimed).agents == []  # nothing was changed


def test_the_count_is_between_1_and_100(claimed):
    for count in (0, 101):
        with pytest.raises(mh.Refused):
            mh.register(claimed, FakeDoors(claimed), count)


# What it makes, and what it deletes


def test_register_hires_in_the_hire_flows_order_and_records_each_id(claimed):
    doors = FakeDoors(claimed)
    hires = mh.register(claimed, doors, 3)
    assert ours(claimed) == ["measure-001", "measure-002", "measure-003"]
    assert [step for step, agent in doors.steps if agent == "measure-002"] == ["create", "record", "attach", "finish"]
    assert len(hires.seconds) == 3


def test_register_refuses_a_second_run_before_clean(claimed):
    mh.register(claimed, FakeDoors(claimed), 1)
    with pytest.raises(mh.Refused):
        mh.register(claimed, FakeDoors(claimed), 1)


@pytest.mark.parametrize("step", ["create", "record", "attach", "finish"])
def test_a_failure_halfway_deletes_everything_it_made(claimed, step):
    doors = FakeDoors(claimed, fail_at="measure-003", fail_step=step)
    with pytest.raises(RuntimeError):
        mh.register(claimed, doors, 5)
    assert sorted(doors.deleted) == ["measure-001", "measure-002", "measure-003"]
    assert ours(claimed) == []
    assert list((claimed / "profiles").iterdir()) == []


def test_ctrl_c_halfway_deletes_everything_it_made(claimed):
    doors = FakeDoors(claimed, fail_at="measure-002", error=KeyboardInterrupt)
    with pytest.raises(KeyboardInterrupt):
        mh.register(claimed, doors, 5)
    assert sorted(doors.deleted) == ["measure-001", "measure-002"]
    assert ours(claimed) == []


def test_a_failure_halfway_exits_1_from_main(claimed, capsys):
    def failing(folder):
        return FakeDoors(folder, fail_at="measure-002")

    assert mh.main(["register", "--folder", str(claimed), "--agents", "3"], doors=failing) == 1
    assert ours(claimed) == []
    assert "deleted" in capsys.readouterr().err.lower()


def test_a_measurement_that_fails_deletes_everything_it_made(claimed, capsys):
    class Blind(FakeDoors):
        def measure(self):
            raise RuntimeError("the staff list does not hold every Agent made")

    assert mh.main(["register", "--folder", str(claimed), "--agents", "2"], doors=Blind) == 1
    assert ours(claimed) == []
    assert list((claimed / "profiles").iterdir()) == []
    capsys.readouterr()


def test_an_id_that_exists_already_stops_the_run_and_is_never_touched(claimed):
    (claimed / "profiles" / "measure-002").mkdir(parents=True)
    doors = FakeDoors(claimed)
    with pytest.raises(mh.Refused):
        mh.register(claimed, doors, 3)
    assert doors.deleted == ["measure-001"]
    assert (claimed / "profiles" / "measure-002").is_dir()
    assert ours(claimed) == []


def test_clean_deletes_only_the_recorded_ids(claimed):
    mh.register(claimed, FakeDoors(claimed), 2)
    (claimed / "profiles" / "frank").mkdir()
    (claimed / "profiles" / "measure-003").mkdir()
    doors = FakeDoors(claimed)
    report = mh.clean(claimed, doors)
    assert sorted(doors.deleted) == ["measure-001", "measure-002"]
    assert report.deleted == ["measure-001", "measure-002"]
    assert sorted(path.name for path in (claimed / "profiles").iterdir()) == ["frank", "measure-003"]
    assert ours(claimed) == []


def test_clean_keeps_an_id_it_could_not_delete_and_says_so(claimed):
    mh.register(claimed, FakeDoors(claimed), 2)

    class Stuck(FakeDoors):
        def delete(self, agent_id):
            if agent_id == "measure-001":
                raise OSError("in use")
            super().delete(agent_id)

    report = mh.clean(claimed, Stuck(claimed))
    assert report.deleted == ["measure-002"] and report.failed == ["measure-001"]
    assert ours(claimed) == ["measure-001"]


def test_the_table_has_a_row_for_each_thing_the_card_lists():
    text = mh.table(mh.rows(mh.Hires(seconds=[0.2, 0.3]), {"profiles.list": 0.01}, 100))
    for what in ("hire", "profiles.list", "start", "Home", "opens", "staff list", "memory", *(f"proof {n}" for n in range(1, 7))):
        assert what.lower() in text.lower(), what


def test_help_says_how_to_run_it():
    shown = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, timeout=60, check=False)
    assert shown.returncode == 0
    for word in ("claim", "register", "clean", "--folder"):
        assert word in shown.stdout


# The real engine, at a small size


def test_the_real_doors_register_measure_and_clean_without_printing_a_key(tmp_path):
    folder = tmp_path / "measure"
    canary = "sk-canary-" + "7" * 32
    env = {key: value for key, value in os.environ.items() if not key.startswith("HERMES_HOME")}
    env["HOME"] = env["USERPROFILE"] = str(tmp_path / "user")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=tmp_path, timeout=300, check=False)

    assert run("claim", "--folder", str(folder)).returncode == 0
    install = (
        "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import install;"
        " raise SystemExit(install.install(Path(sys.argv[2]), copy_git=False))"
    )
    installed = subprocess.run(
        [sys.executable, "-c", install, str(REPO / "joybot-engine"), str(folder)],
        capture_output=True, text=True, env={**env, "HERMES_HOME": str(folder)}, cwd=tmp_path, timeout=300, check=False,
    )
    assert installed.returncode == 0, installed.stderr[-2000:]
    (folder / ".env").write_text(f"OPENROUTER_API_KEY={canary}\n", encoding="utf-8")

    registered = run("register", "--folder", str(folder), "--agents", "2")
    assert registered.returncode == 0, registered.stderr[-2000:]
    assert ours(folder) == ["measure-001", "measure-002"]
    assert all((folder / "profiles" / agent / "profile.yaml").is_file() for agent in ours(folder))
    assert "proof 6" in registered.stdout.lower()

    cleaned = run("clean", "--folder", str(folder))
    assert cleaned.returncode == 0, cleaned.stderr[-2000:]
    assert ours(folder) == []
    assert not (folder / "profiles" / "measure-001").exists()
    for output in (registered, cleaned):
        assert canary not in output.stdout + output.stderr
