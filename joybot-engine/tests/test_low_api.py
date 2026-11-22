"""A Workspace's folder is labelled so that an Agent's commands at Low can work there (brief 031)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_api import load_api

api = load_api()
low = api._part("low")  # the API loads the add-on under its own name
windows_only = pytest.mark.skipif(os.name != "nt", reason="Windows integrity levels")


def _label(path: Path) -> str:
    out = subprocess.run(["icacls", str(path)], check=False, capture_output=True, text=True).stdout
    return next((line.split("Mandatory Label\\", 1)[1].strip() for line in out.splitlines() if "Mandatory Label" in line), "")


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@windows_only
def test_a_new_workspaces_folder_is_labelled_low(client, tmp_path):
    folder = tmp_path / "bakery"
    folder.mkdir()
    made = client.post("/workspaces", json={"name": "Bakery", "folder": str(folder)})
    assert made.status_code == 200
    assert _label(folder).startswith("Low Mandatory Level")


@windows_only
def test_a_workspace_given_another_folder_labels_the_new_one_and_puts_the_old_one_back(client, tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    workspace = client.post("/workspaces", json={"name": "Bakery", "folder": str(first)}).json()["workspace"]
    assert client.patch(f"/workspaces/{workspace['id']}", json={"folder": str(second)}).status_code == 200
    assert _label(second).startswith("Low Mandatory Level")
    assert _label(first).startswith("Medium Mandatory Level")


@windows_only
def test_choosing_the_same_folder_again_labels_a_workspace_made_before(client, tmp_path):
    """The step the Owner presses for a Workspace made before this change: choose its folder again."""
    folder = tmp_path / "old"
    folder.mkdir()
    workspace = client.post("/workspaces", json={"name": "Old", "folder": str(folder)}).json()["workspace"]
    low.label_medium(folder)  # as it was before this change
    assert client.patch(f"/workspaces/{workspace['id']}", json={"folder": str(folder)}).status_code == 200
    assert _label(folder).startswith("Low Mandatory Level")


def test_a_folder_that_cannot_be_labelled_still_makes_the_workspace(client, tmp_path, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("a drive without permissions")

    monkeypatch.setattr(low, "label_low", broken)
    folder = tmp_path / "usb"
    folder.mkdir()
    assert client.post("/workspaces", json={"name": "USB", "folder": str(folder)}).status_code == 200
