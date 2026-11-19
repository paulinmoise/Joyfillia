"""Earlier versions of a Workspace's files, and stars."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from conftest import part

versions = part("versions")
T0 = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("one", encoding="utf-8")
    return made


@pytest.fixture
def root(tmp_path):
    return tmp_path / "data" / "joybot"


def keep(root, cakes, minutes=0, name="site/index.html"):
    return versions.keep(root, 4, str(cakes), str(cakes / name), now=T0 + timedelta(minutes=minutes))


def test_what_a_file_held_is_kept_before_it_changes_and_listed_newest_first(root, cakes):
    assert keep(root, cakes) is True
    (cakes / "site" / "index.html").write_text("two", encoding="utf-8")
    assert keep(root, cakes, 5) is True

    listed = versions.listed(root, 4, "site/index.html")

    assert [found["at"] for found in listed] == ["2026-11-20T09:05:00Z", "2026-11-20T09:00:00Z"]
    assert versions.read(root, 4, "site/index.html", listed[1]["id"])["text"] == "one"
    assert versions.read(root, 4, "site/index.html", listed[0]["id"])["text"] == "two"


def test_the_same_content_is_not_kept_twice_and_versions_are_not_in_the_workspaces_folder(root, cakes):
    keep(root, cakes)

    assert keep(root, cakes, 1) is False
    assert len(versions.listed(root, 4, "site/index.html")) == 1
    assert sorted(path.name for path in cakes.rglob("*")) == ["index.html", "site"]


def test_only_the_last_few_versions_are_kept(root, cakes, monkeypatch):
    monkeypatch.setattr(versions, "MOST_VERSIONS", 3)
    for minute in range(5):
        (cakes / "site" / "index.html").write_text(f"v{minute}", encoding="utf-8")
        keep(root, cakes, minute)

    listed = versions.listed(root, 4, "site/index.html")

    assert len(listed) == 3
    assert versions.read(root, 4, "site/index.html", listed[-1]["id"])["text"] == "v2"


def test_nothing_is_kept_for_a_new_file_a_file_outside_a_large_one_or_one_that_is_not_text(root, cakes, tmp_path, monkeypatch):
    (tmp_path / "outside.txt").write_text("x", encoding="utf-8")
    (cakes / "logo.png").write_bytes(b"\xff\xfe\x00\x80")

    assert keep(root, cakes, name="site/new.html") is False
    assert versions.keep(root, 4, str(cakes), str(tmp_path / "outside.txt")) is False
    assert keep(root, cakes, name="logo.png") is False
    monkeypatch.setattr(versions, "MOST_BYTES", 2)
    assert keep(root, cakes) is False


def test_each_workspace_and_each_file_has_versions_of_its_own(root, cakes):
    (cakes / "notes.md").write_text("n", encoding="utf-8")
    keep(root, cakes)
    keep(root, cakes, name="notes.md")

    assert len(versions.listed(root, 4, "site/index.html")) == 1
    assert versions.listed(root, 5, "site/index.html") == []
    assert versions.listed(root, 4, "other.txt") == []


@pytest.mark.parametrize("version", ["../../brain", "20261120T090000000000Z/../x", "", None, 7])
def test_a_version_is_asked_for_by_its_own_id_and_nothing_else(root, cakes, version):
    keep(root, cakes)

    with pytest.raises(ValueError):
        versions.read(root, 4, "site/index.html", version)


def test_a_version_that_is_gone_says_so(root, cakes):
    with pytest.raises(LookupError):
        versions.read(root, 4, "site/index.html", "20261120T090000000000Z")


def test_stars_are_added_and_taken_away_and_read_back_from_what_the_store_keeps():
    now = versions.starred([], "notes/Price list.md", True)
    now = versions.starred(now, "site\\index.html", True)

    assert now == ["notes/Price list.md", "site/index.html"]
    assert versions.starred(now, "site/index.html", False) == ["notes/Price list.md"]
    assert versions.starred(now, "site/index.html", True) == now
    assert versions.stars('["a.txt", 7]') == ["a.txt"]
    assert versions.stars(None) == [] and versions.stars("not a list") == [] and versions.stars('{"a": 1}') == []


@pytest.mark.parametrize(("path", "on"), [("../x.txt", True), ("/etc/x", True), ("", True), (None, True), ("a.txt", "yes")])
def test_a_star_is_for_a_file_of_the_folder_and_is_on_or_off(path, on):
    with pytest.raises(ValueError):
        versions.starred([], path, on)
