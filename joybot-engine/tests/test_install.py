"""install.py's "only if needed" mode: what the packaged app runs at every start, before the engine.

It installs the add-on into a data folder that lacks it or holds an older one, and otherwise changes nothing.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

from conftest import ADDON_DIR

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
