"""install.py's "only if needed" mode: what the packaged app runs at every start, before the engine.

It installs the add-on into a data folder that lacks it or holds an older one, and otherwise changes nothing.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ADDON_DIR, part

INSTALL = ADDON_DIR.parents[1] / "install.py"
PACKAGED_VERSION = int((ADDON_DIR / "VERSION").read_text(encoding="utf-8").strip())


@pytest.fixture(scope="module")
def install():
    spec = importlib.util.spec_from_file_location("install_if_needed_under_test", INSTALL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def quiet_computer(install, monkeypatch):
    """The computer's memory is read, never guessed: a fixed figure keeps the settings the same on every run."""
    monkeypatch.setattr(install.part("attach"), "installed_memory_gb", lambda: 16.0)


def installed(root: Path) -> Path:
    return root / "plugins" / "joybot"


def files(root: Path) -> dict[str, bytes]:
    """Every file under the data folder, with its bytes."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def stamps(root: Path) -> dict[str, int]:
    return {p.relative_to(root).as_posix(): p.stat().st_mtime_ns for p in root.rglob("*")}


def agent(root: Path, name: str) -> Path:
    home = root / "profiles" / name
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("model:\n  default: some-model\n", encoding="utf-8")
    return home


def link(target: Path, at: Path) -> None:
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(at))
    else:
        os.symlink(target, at, target_is_directory=True)


def test_a_new_data_folder_gets_the_add_on(install, root, capsys):
    assert install.install_if_needed(root) == 0

    assert install.part("attach").fingerprint(installed(root)) == install.part("attach").fingerprint(ADDON_DIR)
    assert (installed(root) / "VERSION").read_text(encoding="utf-8").strip() == str(PACKAGED_VERSION)
    assert (root / "joybot" / "library").is_dir()
    assert "add-on: installed" in capsys.readouterr().out


def test_a_second_run_changes_nothing(install, root, capsys):
    agent(root, "frank")
    install.install_if_needed(root)
    before, times = files(root), stamps(root)
    capsys.readouterr()

    assert install.install_if_needed(root) == 0

    assert files(root) == before
    assert stamps(root) == times
    out = capsys.readouterr().out
    assert f"add-on: already up to date (version {PACKAGED_VERSION})" in out
    assert "attached" not in out


def test_an_older_add_on_is_brought_up_to_date(install, root):
    frank = agent(root, "frank")
    install.install_if_needed(root)
    for folder in (installed(root), frank / "plugins" / "joybot"):
        (folder / "VERSION").write_text(f"{PACKAGED_VERSION - 1}\n", encoding="utf-8")
        (folder / "left_from_before.py").write_text("OLD = True\n", encoding="utf-8")

    assert install.install_if_needed(root) == 0

    fingerprint = install.part("attach").fingerprint
    assert fingerprint(installed(root)) == fingerprint(ADDON_DIR)
    assert fingerprint(frank / "plugins" / "joybot") == fingerprint(ADDON_DIR)
    assert not (installed(root) / "left_from_before.py").exists()


def test_an_unreadable_version_counts_as_older(install, root):
    install.install_if_needed(root)
    (installed(root) / "VERSION").write_text("not a number\n", encoding="utf-8")

    install.install_if_needed(root)

    assert (installed(root) / "VERSION").read_text(encoding="utf-8").strip() == str(PACKAGED_VERSION)


def test_a_newer_add_on_is_left_alone(install, root, capsys):
    install.install_if_needed(root)
    (installed(root) / "VERSION").write_text(f"{PACKAGED_VERSION + 1}\n", encoding="utf-8")
    before = files(root)
    capsys.readouterr()

    assert install.install_if_needed(root) == 0

    assert files(root) == before
    assert f"newer than this app's (version {PACKAGED_VERSION + 1})" in capsys.readouterr().out


def test_a_link_in_the_add_on_s_place_is_replaced_and_its_target_untouched(install, root, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "VERSION").write_bytes(b"99999\n")
    installed(root).parent.mkdir(parents=True)
    link(elsewhere, installed(root))

    assert install.install_if_needed(root) == 0

    assert not installed(root).is_symlink() and not os.path.isjunction(installed(root))
    assert (installed(root) / "VERSION").read_text(encoding="utf-8").strip() == str(PACKAGED_VERSION)
    assert files(elsewhere) == {"VERSION": b"99999\n"}


def test_it_does_not_copy_git_before_the_first_window(install, root, monkeypatch):
    copied = []
    monkeypatch.setattr(install.part("low"), "copy_from_engine", lambda: copied.append(True))

    install.install_if_needed(root)

    assert copied == []


# ── the nightly tidy-up's job (brief 321) ─────────────────────────────────────

REPO = ADDON_DIR.parents[2]
OURS = "joyfillia_tidy_night.py"


@pytest.fixture
def engine_home(root, monkeypatch):
    """The engine's home is the data folder being installed, as when the app runs the installer."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    return root


def nightly(install) -> list[dict]:
    """The data folder's own jobs that run the tidy-up's script."""
    jobs = install.part("dashboard.loops_api").EngineJobs().list()
    return [job for job in jobs if job.get("profile") == "default" and job.get("script") == OURS]


def test_the_installer_places_one_job_at_three_with_no_agent_and_the_script_beside_it(install, engine_home):
    assert install.place_night(engine_home) == "placed"

    [job] = nightly(install)
    assert job["schedule"]["expr"] == "0 3 * * *" and job.get("timezone") is None  # the computer's own clock
    assert (job["no_agent"], job["catch_up"], job["deliver"], job["prompt"], job["model"]) == (True, True, "local", "", None)
    assert (engine_home / "scripts" / OURS).read_bytes() == (ADDON_DIR / "tidy_night.py").read_bytes()


def test_placing_twice_leaves_one_job(install, engine_home):
    install.place_night(engine_home)
    [first] = nightly(install)

    assert install.place_night(engine_home) == "already placed"

    assert [job["id"] for job in nightly(install)] == [first["id"]]


def test_a_job_placed_by_an_older_version_is_replaced_and_a_second_copy_goes(install, engine_home):
    (engine_home / "scripts").mkdir()
    (engine_home / "scripts" / OURS).write_text("print('an older night')\n", encoding="utf-8")
    jobs = install.part("dashboard.loops_api").EngineJobs()
    for hour in (4, 4):
        jobs.create("default", {"name": "Joyfillia nightly tidy-up", "schedule": f"0 {hour} * * *", "script": OURS,
                                "no_agent": True, "deliver": "local"})

    assert install.place_night(engine_home) == "replaced"

    [job] = nightly(install)
    assert (job["schedule"]["expr"], job["catch_up"]) == ("0 3 * * *", True)
    assert (engine_home / "scripts" / OURS).read_bytes() == (ADDON_DIR / "tidy_night.py").read_bytes()


def pause_as_an_agent_can(install, job_id: str) -> None:
    """What an Agent's `cronjob_manage` pause does to the job (`loops.py` lets a pause through with no card)."""
    install.part("dashboard.loops_api").EngineJobs().pause("default", job_id)


def test_a_paused_job_is_brought_back_by_the_next_placing(install, engine_home):
    install.place_night(engine_home)
    [job] = nightly(install)
    pause_as_an_agent_can(install, job["id"])

    assert install.place_night(engine_home) == "replaced"

    [job] = nightly(install)
    assert job["enabled"] is True and job["state"] == "scheduled" and not job.get("paused_at")


def test_every_start_checks_the_job_even_when_the_add_on_is_up_to_date_and_copies_nothing(install, engine_home, capsys):
    install.install_if_needed(engine_home)
    [job] = nightly(install)
    pause_as_an_agent_can(install, job["id"])
    (engine_home / "scripts" / OURS).unlink()
    addon = stamps(installed(engine_home))
    capsys.readouterr()

    assert install.install_if_needed(engine_home) == 0

    out = capsys.readouterr().out
    assert "add-on: already up to date" in out and "tidy-up: replaced" in out
    [job] = nightly(install)
    assert job["enabled"] is True
    assert (engine_home / "scripts" / OURS).read_bytes() == (ADDON_DIR / "tidy_night.py").read_bytes()
    assert stamps(installed(engine_home)) == addon


def test_removing_the_night_leaves_no_job_and_no_script(install, engine_home):
    install.place_night(engine_home)

    assert install.remove_night(engine_home) == "removed"

    assert nightly(install) == [] and not (engine_home / "scripts" / OURS).exists()
    assert install.remove_night(engine_home) == "not there"


def test_an_install_into_a_folder_that_is_not_the_engines_home_places_no_job(install, root, tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "the-engines-own"))

    assert install.place_night(root) == install.NIGHT_ELSEWHERE

    assert not (tmp_path / "the-engines-own" / "cron" / "jobs.json").exists()


def test_a_missing_or_changed_engine_part_is_said_in_one_sentence_and_the_install_goes_on(install, engine_home, capsys,
                                                                                         monkeypatch):
    class Changed:
        def list(self):
            raise AttributeError("module 'hermes_cli.web_routers.cron' has no attribute '_list_cron_jobs_sync'")

    monkeypatch.setattr(install, "engine_jobs", lambda: Changed())

    assert install.install_if_needed(engine_home) == 0

    out = capsys.readouterr().out
    assert f"tidy-up: {install.NIGHT_NOT_PLACED}" in out and "_list_cron_jobs_sync" not in out
    assert "add-on: installed" in out


def test_the_night_run_by_hand_merges_two_copies_made_on_purpose_and_a_second_run_does_nothing(install, engine_home,
                                                                                               tmp_path, monkeypatch):
    install.install_if_needed(engine_home)
    local = tmp_path / "local"
    monkeypatch.setattr(part("witness"), "folder", lambda: local / "Joyfillia" / "witness")
    store_part = part("store")
    store = store_part.BrainStore(engine_home / "joybot")
    try:
        bakery = store.create_workspace("Bakery")
        for text in ("Flour comes on Mondays.", "flour comes on Mondays"):
            store.record(text=text, layer="workspace", workspace_id=bakery.id, recorded_by="frank",
                         stated_by_owner=False, source_kind="conversation")
    finally:
        store.close()

    def by_hand() -> str:
        return subprocess.run(
            [sys.executable, str(engine_home / "scripts" / OURS)], capture_output=True, text=True, timeout=120,
            env=dict(os.environ, PYTHONPATH=str(REPO), LOCALAPPDATA=str(local)), check=True,
        ).stdout

    first, second = by_hand(), by_hand()

    assert (first, second) == ("Merged 1 copy\n", "")
    store = store_part.BrainStore(engine_home / "joybot")
    try:
        assert store.memory_count() == 1
        assert len(store.read("SELECT night FROM tidy_nights")) == 1
    finally:
        store.close()


def test_the_installers_remove_night_flag_takes_the_job_away(install, engine_home):
    install.place_night(engine_home)

    done = subprocess.run([sys.executable, str(INSTALL), "--remove-night"], capture_output=True, text=True, timeout=120,
                          env=dict(os.environ, HERMES_HOME=str(engine_home)), check=True)

    assert done.stdout.strip().endswith("tidy-up: removed")
    assert nightly(install) == []


def test_a_start_with_a_newer_add_on_leaves_its_job_to_that_add_ons_app(install, engine_home, capsys):
    install.install_if_needed(engine_home)
    [job] = nightly(install)
    pause_as_an_agent_can(install, job["id"])
    (installed(engine_home) / "VERSION").write_text(f"{PACKAGED_VERSION + 1}\n", encoding="utf-8")
    capsys.readouterr()

    assert install.install_if_needed(engine_home) == 0

    assert "tidy-up:" not in capsys.readouterr().out
    [job] = nightly(install)
    assert job["enabled"] is False
