"""A Workspace's files, for the Owner's own screens."""

from __future__ import annotations

import os

import pytest
from conftest import part

files = part("files")


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("<h1>Cakes</h1>", encoding="utf-8")
    (made / "notes.md").write_text("Prices for June", encoding="utf-8")
    (made / "logo.png").write_bytes(b"\x89PNG\r\n")
    (made / ".git").mkdir()
    (made / ".git" / "config").write_text("x", encoding="utf-8")
    (made / "node_modules" / "lib").mkdir(parents=True)
    (made / "node_modules" / "lib" / "a.js").write_text("x", encoding="utf-8")
    return made


def test_the_list_holds_every_file_by_its_path_from_the_folder_and_skips_what_tools_keep(cakes):
    listed = files.list_files(str(cakes))

    assert sorted(found["path"] for found in listed["files"]) == ["logo.png", "notes.md", "site/index.html"]
    assert listed["more"] is False
    [page] = [found for found in listed["files"] if found["path"] == "site/index.html"]
    assert page["size"] == len("<h1>Cakes</h1>") and page["changed_at"].endswith("Z")


def test_joyfillias_mark_of_a_notes_folder_is_not_listed_and_nothing_else_is_hidden(cakes):
    for at in ("brain", "Brain notes", "site", "site/brain"):
        (cakes / at).mkdir(exist_ok=True)
        (cakes / at / ".joyfillia-notes").write_text("", encoding="utf-8")
    (cakes / ".joyfillia-notes").write_text("", encoding="utf-8")
    (cakes / "brain" / ".other").write_text("", encoding="utf-8")

    listed = [found["path"] for found in files.list_files(str(cakes))["files"]]

    assert "brain/.joyfillia-notes" not in listed and "Brain notes/.joyfillia-notes" not in listed
    assert {".joyfillia-notes", "brain/.other", "site/.joyfillia-notes", "site/brain/.joyfillia-notes"} <= set(listed)


def test_a_list_too_long_is_cut_and_says_so(cakes, monkeypatch):
    monkeypatch.setattr(files, "MOST_FILES", 2)

    listed = files.list_files(str(cakes))

    assert len(listed["files"]) == 2 and listed["more"] is True


def test_a_text_file_is_read_as_text(cakes):
    read = files.read_file(str(cakes), "site/index.html")

    assert (read["kind"], read["text"], read["path"]) == ("text", "<h1>Cakes</h1>", "site/index.html")


def test_a_picture_a_large_file_and_a_file_that_is_not_text_are_named_and_not_sent(cakes, monkeypatch):
    (cakes / "data.bin").write_bytes(b"\xff\xfe\x00\x80")
    assert files.read_file(str(cakes), "logo.png")["kind"] == "picture"
    assert files.read_file(str(cakes), "data.bin") == {**files.read_file(str(cakes), "data.bin"), "kind": "other", "text": None}

    monkeypatch.setattr(files, "MOST_TEXT", 5)
    assert files.read_file(str(cakes), "notes.md")["kind"] == "large"


@pytest.mark.parametrize("path", ["../outside.txt", "site/../../outside.txt", "", None, 7, "."])
def test_a_path_that_leads_out_of_the_folder_is_refused(cakes, path):
    with pytest.raises(ValueError):
        files.read_file(str(cakes), path)
    with pytest.raises(ValueError):
        files.write_file(str(cakes), path, "x")


def test_a_whole_path_is_refused_even_when_it_is_inside(cakes):
    with pytest.raises(ValueError, match="not from the drive"):
        files.read_file(str(cakes), str(cakes / "notes.md"))


def test_a_file_that_is_gone_says_so(cakes):
    with pytest.raises(LookupError):
        files.read_file(str(cakes), "site/gone.html")


def test_the_owner_changes_a_file_and_makes_a_new_one_in_a_new_folder(cakes):
    assert files.write_file(str(cakes), "notes.md", "Prices for July")["text"] == "Prices for July"
    made = files.write_file(str(cakes), "plans/week 1.md", "Monday", new=True)

    assert made["path"] == "plans/week 1.md"
    assert (cakes / "plans" / "week 1.md").read_text(encoding="utf-8") == "Monday"


def test_a_new_file_never_replaces_one_that_is_there(cakes):
    with pytest.raises(ValueError, match="already a file"):
        files.write_file(str(cakes), "notes.md", "gone", new=True)

    assert (cakes / "notes.md").read_text(encoding="utf-8") == "Prices for June"


def test_what_is_written_is_text_of_a_size_the_screen_can_show(cakes, monkeypatch):
    with pytest.raises(ValueError):
        files.write_file(str(cakes), "a.txt", 7)
    with pytest.raises(ValueError, match="folder by that name"):
        files.write_file(str(cakes), "site", "x")
    monkeypatch.setattr(files, "MOST_TEXT", 3)
    with pytest.raises(ValueError, match="too long"):
        files.write_file(str(cakes), "a.txt", "four")
    assert not os.path.exists(cakes / "a.txt")
