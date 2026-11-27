"""The switch that turns Low off is a regular file the Owner's side wrote (brief 262).

A driven window can make a folder or a link in the data folder through the app's bridge in one step; neither
may switch Low off. Asked on every computer through `off_file_there`, which `is_on` reads on Windows."""

from __future__ import annotations

import os

import pytest
from conftest import part

low = part("low")

WINDOWS = os.name == "nt"


def test_a_regular_file_switches_low_off(root):
    assert low.off_file_there(root) is False
    (root / low.OFF_FILE).write_text("")
    assert low.off_file_there(root) is True
    assert low.is_on(root) is False


def test_a_folder_of_that_name_leaves_low_on(root):
    (root / low.OFF_FILE).mkdir()
    assert low.off_file_there(root) is False
    assert low.is_on(root) is WINDOWS


def test_a_link_of_that_name_leaves_low_on_even_to_a_regular_file(root, tmp_path):
    target = tmp_path / "elsewhere.txt"
    target.write_text("")
    try:
        (root / low.OFF_FILE).symlink_to(target)
    except OSError:
        pytest.skip("this computer does not let the tests make a link")
    assert low.off_file_there(root) is False
    assert low.is_on(root) is WINDOWS


def test_a_link_to_a_folder_leaves_low_on(root, tmp_path):
    folder = tmp_path / "a-folder"
    folder.mkdir()
    try:
        (root / low.OFF_FILE).symlink_to(folder, target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let the tests make a link")
    assert low.off_file_there(root) is False


def test_a_reparse_point_leaves_low_on(root, monkeypatch):
    """A junction is a reparse point that is not a link to Python: the attribute alone decides."""
    import stat

    (root / low.OFF_FILE).write_text("")
    real_lstat = os.lstat

    class Seen:
        def __init__(self, found):
            self.st_mode = found.st_mode
            self.st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT

    monkeypatch.setattr(low.os, "lstat", lambda path: Seen(real_lstat(path)))
    assert low.off_file_there(root) is False


def test_an_error_in_asking_leaves_low_on(root, monkeypatch):
    (root / low.OFF_FILE).write_text("")

    def refused(_path):
        raise PermissionError("access is denied")

    monkeypatch.setattr(low.os, "lstat", refused)
    assert low.off_file_there(root) is False

