"""The way back from a pack: `secretscan.unpack` (stage 7, phase 14a, brief 131; the orchestrator's ruling).

`secretscan.pack` writes a pack; the one way back is beside it. It takes only the exact shape `pack`
writes, checks every name before anything is written, caps entries, sizes and the total as read, writes
into a new folder it makes itself, and leaves nothing behind when it refuses.
"""

from __future__ import annotations

import io
import os
import sys
import zipfile
from pathlib import Path

import pytest
from conftest import part

secretscan = part("secretscan")


def packed(tmp_path: Path, files: dict[str, bytes]) -> bytes:
    source = tmp_path / "source"
    for name, data in files.items():
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_bytes(data)
    result = secretscan.pack(source)
    assert result.ok, result.findings
    return result.data


def zipped(entries: list[tuple], *, comment: bytes = b"") -> bytes:
    """A zip in pack's own shape, unless an entry says otherwise: (name, data, {ZipInfo field: value})."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data, *more in entries:
            member = zipfile.ZipInfo("placeholder", date_time=(1980, 1, 1, 0, 0, 0))
            member.filename = member.orig_filename = name  # as given: ZipInfo would cut a NUL or turn a backslash
            member.external_attr = 0o644 << 16
            for field, value in (more[0] if more else {}).items():
                setattr(member, field, value)
            archive.writestr(member, data)
        archive.comment = comment
    return buffer.getvalue()


def refused(data: bytes, into: Path, **caps) -> str:
    with pytest.raises(ValueError) as caught:
        secretscan.unpack(data, into, **caps)
    assert not os.path.lexists(into), "a refusal left something behind"
    return str(caught.value)


@pytest.fixture
def into(tmp_path) -> Path:
    return tmp_path / "unpacked"


def test_what_pack_wrote_comes_back_as_it_was(tmp_path, into):
    files = {"plugin.json": b"{}", "index.html": b"<p>hi</p>", "img/a.png": b"\x89PNG", "deep/er/x.js": b"1"}
    written = secretscan.unpack(packed(tmp_path, files), into)

    assert sorted(written) == sorted(files)
    assert {p.relative_to(into).as_posix(): p.read_bytes() for p in into.rglob("*") if p.is_file()} == files


def test_a_folder_that_exists_is_refused_and_kept(tmp_path, into):
    into.mkdir()
    (into / "mine.txt").write_bytes(b"mine")
    with pytest.raises(ValueError):
        secretscan.unpack(zipped([("a.txt", b"a")]), into)
    assert (into / "mine.txt").read_bytes() == b"mine"


def test_a_folder_whose_parent_is_not_there_is_refused(tmp_path):
    with pytest.raises(ValueError):
        secretscan.unpack(zipped([("a.txt", b"a")]), tmp_path / "no" / "such")
    assert not (tmp_path / "no").exists()


@pytest.mark.parametrize("name", [
    "/abs.txt", "../out.txt", "a/../../out.txt", "a/./b.txt", "a\\b.txt", "C:/x.txt", "c:x.txt", "a/b:stream",
    "CON", "nul.txt", "a/com1.js", "LPT9.html", "conin$", "trail.", "trail ", "a /b.txt", "AGENTS~1/x.txt",
    "a\x00b", "a\nb", "a|b", "a?b", "a*b", "a<b", "", "a//b.txt",
], ids=lambda n: repr(n)[:24])
def test_a_name_pack_never_writes_is_refused_before_anything_is_written(into, name):
    refused(zipped([("a.txt", b"first"), (name, b"x")]), into)


def test_two_names_that_differ_only_by_case_are_refused(into):
    refused(zipped([("Index.html", b"1"), ("index.html", b"2")]), into)
    refused(zipped([("Img/a.png", b"1"), ("img/b.png", b"2")]), into)


def test_a_file_and_a_folder_of_one_name_are_refused(into):
    refused(zipped([("a", b"1"), ("a/b.txt", b"2")]), into)


def test_a_folder_entry_is_refused(into):
    refused(zipped([("a/", b"")]), into)


def test_a_link_or_special_entry_is_refused(into):
    refused(zipped([("link", b"/etc/passwd", {"external_attr": 0o120777 << 16})]), into)
    refused(zipped([("run.sh", b"x", {"external_attr": 0o100755 << 16})]), into)
    refused(zipped([("dev", b"", {"external_attr": 0o020644 << 16})]), into)


def test_a_compressed_entry_is_refused_unread(into):
    bomb = b"\0" * (4 * 1024 * 1024)
    refused(zipped([("bomb.txt", bomb, {"compress_type": zipfile.ZIP_DEFLATED})]), into)


def test_a_name_twice_is_refused(into):
    with pytest.warns(UserWarning):
        data = zipped([("a.txt", b"1"), ("a.txt", b"2")])
    refused(data, into)


def test_names_out_of_pack_order_are_refused(into):
    refused(zipped([("b.txt", b"1"), ("a.txt", b"2")]), into)


def test_more_entries_than_the_cap_are_refused(into):
    refused(zipped([(f"f{n:02}.txt", b"x") for n in range(6)]), into, most_entries=5)


def test_an_entry_larger_than_the_cap_is_refused_while_reading(into):
    refused(zipped([("a.txt", b"x" * 100)]), into, most_entry=50)


def test_a_total_larger_than_the_cap_is_refused_while_reading(into):
    refused(zipped([("a.txt", b"x" * 40), ("b.txt", b"x" * 40)]), into, most_bytes=60)


def test_a_size_the_zip_lies_about_is_refused(into):
    data = bytearray(zipped([("a.txt", b"x" * 10)]))
    central = data.rindex(b"PK\x01\x02")
    data[central + 24:central + 28] = (5).to_bytes(4, "little")  # the central directory says 5 bytes, not 10
    refused(bytes(data), into)


def test_a_changed_byte_inside_is_refused_and_nothing_is_left(into):
    data = bytearray(zipped([("a.txt", b"first file"), ("b.txt", b"second file")]))
    data[data.index(b"second file")] ^= 1
    refused(bytes(data), into)


def test_bytes_before_or_after_the_archive_or_a_comment_are_refused(into):
    good = zipped([("a.txt", b"a")])
    refused(b"#!/bin/sh\n" + good, into)
    refused(zipped([("a.txt", b"a")], comment=b"hello"), into)
    refused(b"not a zip at all", into)
    refused(b"", into)


def test_an_entry_with_a_time_or_extra_field_pack_never_writes_is_refused(into):
    refused(zipped([("a.txt", b"a", {"date_time": (2020, 1, 1, 0, 0, 0)})]), into)
    refused(zipped([("a.txt", b"a", {"extra": b"\x55\x54\x05\x00\x01\x00\x00\x00\x00"})]), into)
    refused(zipped([("a.txt", b"a", {"comment": b"note"})]), into)


@pytest.mark.skipif(sys.platform == "win32", reason="a link made with os.symlink; Windows needs a junction")
def test_a_parent_that_is_a_link_is_refused(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError):
        secretscan.unpack(zipped([("a.txt", b"a")]), tmp_path / "link" / "into")
    assert list(real.iterdir()) == []


# ── the second wall: the bytes are counted as read, even if the shape check let something through ──


@pytest.fixture
def shape_let_through(monkeypatch):
    monkeypatch.setattr(secretscan, "_pack_shape", lambda data, archive, *caps: archive.infolist())


def test_with_the_shape_check_gone_a_compressed_bomb_is_still_stopped_while_reading(into, shape_let_through):
    bomb = b"\0" * (4 * 1024 * 1024)
    refused(zipped([("bomb.txt", bomb, {"compress_type": zipfile.ZIP_DEFLATED})]), into)


def test_with_the_shape_check_gone_an_entry_past_its_cap_is_stopped_while_reading(into, shape_let_through):
    refused(zipped([("a.txt", b"x" * 100)]), into, most_entry=50)


def test_with_the_shape_check_gone_a_total_past_its_cap_is_stopped_while_reading(into, shape_let_through):
    refused(zipped([("a.txt", b"x" * 40), ("b.txt", b"x" * 40)]), into, most_bytes=60)


# ── send back 1 (review 133): one name rule, ASCII from an allow-list, every Windows name refused ──

@pytest.mark.parametrize("name", [
    "café.html", "COM¹", "lpt³.js", "com².tar.gz", "a‮b.js", "a\u200bb.js", "x\u0085y.js",
    "a$b.js", "a#b.js", "a%b.js", "a&b.js", "a'b.js", "a;b.js", "a[b].js", "a!b.js", "a`b.js", "a^b.js",
    "CON.tar.gz", "Com1.anything", "lpt9 .txt", "nul.", "AUX", "prn.html", "conout$", "LpT0.x",
], ids=lambda n: n.encode("ascii", "backslashreplace").decode()[:24])
def test_a_name_outside_the_allow_list_or_a_windows_name_in_any_form_is_refused(into, name):
    refused(zipped([(name, b"x")]), into)


def test_every_character_of_the_allow_list_is_taken(into):
    names = sorted(["a b.txt", "a(1).txt", "a@b.txt", "a+b.txt", "a,b.txt", "a=b.txt", "a~b.txt", "A-Z_0.9.txt"])
    assert sorted(secretscan.unpack(zipped([(name, b"x") for name in names]), into)) == names


def test_the_name_rule_is_one_rule(into):
    for good in ("site/index.html", "a b/c(1).md"):
        assert secretscan.plain_path(good) == good.split("/")
    for bad in ("COM¹.md", "café.md", "a$b.md", "../x", "x."):
        with pytest.raises(ValueError):
            secretscan.plain_path(bad)


def test_a_very_long_nested_name_is_refused_and_leaves_nothing(into):
    deep = "/".join(["d" * 100] * 4) + "/x.txt"
    refused(zipped([(deep, b"x")]), into)


def test_a_windows_name_is_known_in_every_form():
    for name in ("CON", "con.txt", "Con .txt", "aux.tar.gz", "NUL", "prn.", "COM1", "com¹", "LPT³.js",
                 "lpt9.x", "Com0", "conin$", "CONOUT$.log"):
        assert secretscan.windows_name(name), name
    for name in ("console", "comma", "lpt10", "com", "auxiliary.md", "nul-file"):
        assert not secretscan.windows_name(name), name
