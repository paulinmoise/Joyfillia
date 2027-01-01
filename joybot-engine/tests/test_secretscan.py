"""The key check: what leaves the computer is packed once, checked on those packed bytes, and sent as
they are. Every key here is made up at test time; none is real, and no test prints one."""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import secrets
import string
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

import pytest

from conftest import part

scan = part("secretscan")

ALNUM = string.ascii_letters + string.digits


def made_up(length: int, alphabet: str = ALNUM) -> str:
    return "".join(secrets.choice(alphabet) for _ in range(length))


def a_key() -> str:
    """A made-up key of a model provider's shape."""
    return "sk-ant-api03-" + made_up(90, ALNUM + "-_")


def a_jwt() -> str:
    def part_(data: dict) -> str:
        import base64

        return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()

    return f"{part_({'alg': 'HS256', 'typ': 'JWT'})}.{part_({'sub': made_up(12), 'n': made_up(20)})}.{made_up(43, ALNUM + '-_')}"


def a_sign_in() -> str:
    """The shape of a plan's sign-in token, as its program keeps it."""
    return "sk-ant-oat01-" + made_up(95, ALNUM + "-_")


def write(folder: Path, name: str, data: bytes | str) -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)
    return path


def kinds(packed) -> set[str]:
    return {finding.kind for finding in packed.findings}


def everything_said(packed) -> str:
    """Every word the check gives back about what it found."""
    return json.dumps([f.as_dict() for f in packed.findings]) + repr(packed.findings) + "".join(
        f.sentence for f in packed.findings
    )


def cpu_seconds(work, limit: float) -> float:
    """The CPU time this process spends on `work`, which other programs on the computer do not
    change. Over `limit`, it is measured once more and the smaller time counts: a single slow
    measure is not taken for a slow rule."""
    started = time.process_time()
    work()
    took = time.process_time() - started
    if took >= limit:
        started = time.process_time()
        work()
        took = min(took, time.process_time() - started)
    return took


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def a_png(extra: list[bytes] = ()) -> bytes:
    rows = b"".join(b"\x00" + b"\x10\x20\x30" * 4 for _ in range(4))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
        + b"".join(extra)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def a_jpeg() -> bytes:
    comment = b"a picture"
    sos = b"\x01\x01\x00\x00\x3f\x00"
    return (
        b"\xff\xd8"
        + b"\xff\xfe" + struct.pack(">H", len(comment) + 2) + comment
        + b"\xff\xda" + struct.pack(">H", len(sos) + 2) + sos
        + b"\x12\x34\xff\x00\x56\xff\xd0\x78"
        + b"\xff\xd9"
    )


def a_gif() -> bytes:
    return (
        b"GIF89a" + struct.pack("<HHBBB", 1, 1, 0x80, 0, 0) + b"\x00\x00\x00\xff\xff\xff"
        + b"\x2c" + struct.pack("<HHHHB", 0, 0, 1, 1, 0) + b"\x02\x02\x44\x01\x00"
        + b"\x3b"
    )


def a_zip(members: dict[str, bytes | str]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return out.getvalue()


def a_pdf(content: bytes) -> bytes:
    stream = zlib.compress(content)
    return (
        b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(stream)).encode() + b" /Filter /FlateDecode >>\nstream\n"
        + stream + b"\nendstream\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"
    )


# --- What it finds ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "template"),
    [
        ("index.html", '<html>\n<body>\n<script>const k = "{key}";</script>\n</body></html>\n'),
        ("app.js", "// settings\nfetch(url, {{ headers: {{ 'x-api-key': '{key}' }} }});\n"),
        ("config.json", '{{\n  "name": "site",\n  "anthropic": "{key}"\n}}\n'),
        ("notes.md", "# Notes\n\nThe key is {key} for now.\n"),
    ],
)
def test_a_key_shape_is_found_in_every_kind_of_text(tmp_path, name, template):
    key = a_key()
    write(tmp_path, name, template.format(key=key))
    packed = scan.pack(tmp_path)
    assert packed.data is None
    found = [f for f in packed.findings if f.kind == "key"]
    assert found and found[0].path == name
    assert found[0].line == next(i for i, line in enumerate(template.splitlines(), 1) if "{key}" in line)
    assert key not in everything_said(packed)


@pytest.mark.parametrize(
    "line",
    [
        "AIza" + made_up(35, ALNUM + "-_"),
        "ghp_" + made_up(36),
        "AKIA" + made_up(16, string.ascii_uppercase + string.digits),
        "xoxb-" + made_up(30, ALNUM + "-"),
        "-----BEGIN OPENSSH PRIVATE KEY-----",
        "sk-proj-" + made_up(60, ALNUM + "-_"),
    ],
)
def test_other_key_shapes_are_found(tmp_path, line):
    write(tmp_path, "a.txt", f"before\n{line}\nafter\n")
    packed = scan.pack(tmp_path)
    assert ("a.txt", 2, "key") in {(f.path, f.line, f.kind) for f in packed.findings}


def test_a_jwt_and_a_plan_sign_in_token_are_found(tmp_path):
    write(tmp_path, "token.txt", f"session\n{a_jwt()}\n")
    write(tmp_path, "auth.txt", f"{a_sign_in()}\n")
    write(tmp_path, "codex.json", '{"tokens": {"refresh_token": "' + made_up(40) + '"}}\n')
    packed = scan.pack(tmp_path)
    found = {(f.path, f.line, f.kind) for f in packed.findings}
    assert ("token.txt", 2, "jwt") in found
    assert ("auth.txt", 1, "sign-in") in found
    assert ("codex.json", 1, "sign-in") in found


def test_name_equals_value_lines_for_secret_names_are_found(tmp_path):
    write(tmp_path, "run.sh", "#!/bin/sh\nexport DB_PASSWORD=" + made_up(10) + "\necho hi\n")
    write(tmp_path, "settings.yaml", "title: My site\nmail_token: " + made_up(12) + "\n")
    write(tmp_path, "site.js", 'const password = "' + made_up(9) + '";\n')
    found = {(f.path, f.line, f.kind) for f in scan.pack(tmp_path).findings}
    assert ("run.sh", 2, "named") in found
    assert ("settings.yaml", 2, "named") in found
    assert ("site.js", 1, "named") in found


def test_a_long_random_value_in_an_assignment_is_found(tmp_path):
    write(tmp_path, "app.js", "let a = 1;\nconst x = '" + made_up(40) + "1aA';\n")
    found = {(f.path, f.line, f.kind) for f in scan.pack(tmp_path).findings}
    assert ("app.js", 2, "random") in found


def test_ordinary_code_is_not_a_finding(tmp_path):
    write(tmp_path, "app.js", (
        "const token = localStorage.getItem('token');\n"
        "const password = '';\n"
        "const apiKey = process.env.API_KEY;\n"
        'export API_KEY="${API_KEY}"\n'
        "const hash = 'd41d8cd98f00b204e9800998ecf8427e';\n"
        '"integrity": "sha512-' + made_up(86, ALNUM + "+/") + '=="\n'
    ))
    write(tmp_path, "index.html", '<p>Your password must be long.</p>\n<input type="password" name="password">\n')
    packed = scan.pack(tmp_path)
    assert packed.findings == ()
    assert packed.data is not None


def test_an_env_file_is_a_finding_whatever_it_holds(tmp_path):
    write(tmp_path, "site/.env", "# nothing yet\n")
    packed = scan.pack(tmp_path)
    assert ("site/.env", "env-file") in {(f.path, f.kind) for f in packed.findings}


# --- Inside other files ----------------------------------------------------------------------


def test_a_png_header_followed_by_a_key_is_caught(tmp_path):
    key = a_key()
    write(tmp_path, "logo.png", b"\x89PNG\r\n\x1a\n" + key.encode() + b"\n")
    packed = scan.pack(tmp_path)
    assert packed.data is None
    assert "key" in kinds(packed)
    assert key not in everything_said(packed)


def test_a_png_with_bytes_after_its_end_passes_and_those_bytes_are_searched(tmp_path):
    # ruling of 23 November 2026 (084): trailing bytes no longer refuse a picture, they are searched
    write(tmp_path, "good.png", a_png())
    write(tmp_path, "padded.png", a_png() + b"more" + b"\0" * 64)
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "bad.png", a_png() + a_key().encode())
    assert {(f.path, f.kind) for f in scan.pack(tmp_path).findings} == {("bad.png", "key")}


def test_a_key_in_a_png_compressed_chunk_is_found(tmp_path):
    key = a_key()
    hidden = chunk(b"zTXt", b"Comment\x00\x00" + zlib.compress(key.encode()))
    write(tmp_path, "logo.png", a_png([hidden]))
    packed = scan.pack(tmp_path)
    found = [f for f in packed.findings if f.kind == "key"]
    assert found and found[0].path == "logo.png" and found[0].inside
    assert key not in everything_said(packed)


def test_whole_jpeg_and_gif_pass(tmp_path):
    write(tmp_path, "a.jpg", a_jpeg())
    write(tmp_path, "b.gif", a_gif())
    assert scan.pack(tmp_path).findings == ()


def test_a_jpeg_with_bytes_after_its_end_passes_and_those_bytes_are_searched(tmp_path):
    # ruling of 23 November 2026 (084): trailing bytes no longer refuse a picture, they are searched
    write(tmp_path, "a.jpg", a_jpeg() + b"PK\x03\x04hidden")
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.jpg", a_jpeg() + b"\0\0" + a_key().encode())
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_zip_holding_an_env_file_is_caught(tmp_path):
    write(tmp_path, "site.zip", a_zip({"site/index.html": "<p>hi</p>", "site/.env": "NOTHING=1\n"}))
    packed = scan.pack(tmp_path)
    found = [f for f in packed.findings if f.kind == "env-file"]
    assert found and found[0].path == "site.zip" and found[0].inside == "site/.env"
    assert packed.data is None


def test_a_key_in_a_docx_is_found_with_its_line(tmp_path):
    key = a_key()
    write(tmp_path, "letter.docx", a_zip({"word/document.xml": f"<w:document>\n<w:t>{key}</w:t>\n</w:document>"}))
    packed = scan.pack(tmp_path)
    found = [f for f in packed.findings if f.kind == "key"]
    assert [(f.path, f.inside, f.line) for f in found] == [("letter.docx", "word/document.xml", 2)]


def test_a_key_in_a_pdf_compressed_stream_is_found(tmp_path):
    key = a_key()
    write(tmp_path, "report.pdf", a_pdf(b"BT /F1 12 Tf (" + key.encode() + b") Tj ET"))
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed)
    assert key not in everything_said(packed)


def test_a_clean_pdf_passes(tmp_path):
    write(tmp_path, "report.pdf", a_pdf(b"BT /F1 12 Tf (Hello) Tj ET"))
    assert scan.pack(tmp_path).findings == ()


def test_an_unknown_binary_file_is_refused_with_its_sentence(tmp_path):
    # fixed bytes, with 00 00 at an even place: not text in any reading (a random tail sometimes read as UTF-16)
    write(tmp_path, "tool.exe", b"MZ\x90\x00\x00\x00\x00\x00" + bytes(range(256)) * 2)
    packed = scan.pack(tmp_path)
    assert [(f.path, f.kind, f.waivable) for f in packed.findings] == [("tool.exe", "unreadable", False)]
    assert packed.findings[0].sentence == "Joyfillia cannot check this kind of file."
    assert packed.data is None


def test_an_archive_that_unpacks_to_too_much_is_refused_not_read(tmp_path):
    write(tmp_path, "big.zip", a_zip({"zeros.txt": b"0" * (scan.MOST_INSIDE + 1)}))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


# --- The Vault ---------------------------------------------------------------------------------


def vault_of(*values: str):
    def match(text: str):
        for value in values:
            start = text.find(value)
            while start >= 0:
                yield start, start + len(value)
                start = text.find(value, start + 1)

    return match


def test_a_vault_value_is_found_with_no_key_shape_and_cannot_be_waved_through(tmp_path):
    value = "plum river " + made_up(6)
    write(tmp_path, "notes.txt", f"one\ntwo {value} three\n")
    packed = scan.pack(tmp_path, vault_match=vault_of(value))
    [found] = packed.findings
    assert (found.path, found.line, found.kind, found.waivable) == ("notes.txt", 2, "vault", False)
    assert scan.pack(tmp_path, vault_match=vault_of(value), waived={found.id}).data is None
    assert value not in everything_said(packed)


def test_a_vault_value_inside_a_zip_is_found(tmp_path):
    value = made_up(14)
    write(tmp_path, "a.zip", a_zip({"x.txt": f"the {value}"}))
    assert "vault" in kinds(scan.pack(tmp_path, vault_match=vault_of(value)))


def test_a_vault_that_fails_refuses_the_pack(tmp_path):
    write(tmp_path, "a.txt", "nothing\n")

    def broken(text):
        raise RuntimeError("the vault is locked")

    packed = scan.pack(tmp_path, vault_match=broken)
    assert packed.data is None
    assert {(f.kind, f.waivable) for f in packed.findings} == {("vault-error", False)}


# --- Waving through ----------------------------------------------------------------------------


def test_a_finding_that_only_looks_like_a_key_can_be_waved_through_one_at_a_time(tmp_path):
    write(tmp_path, "a.js", 'const password = "' + made_up(10) + '";\nconst secret = "' + made_up(10) + '";\n')
    first = scan.pack(tmp_path)
    assert len(first.findings) == 2 and all(f.waivable for f in first.findings)
    one = scan.pack(tmp_path, waived={first.findings[0].id})
    assert [f.line for f in one.findings] == [2] and one.data is None
    both = scan.pack(tmp_path, waived={f.id for f in first.findings})
    assert both.findings == () and both.data is not None


def test_a_waiver_does_not_cover_a_new_value_on_the_same_line(tmp_path):
    write(tmp_path, "a.js", 'const password = "' + made_up(10) + '";\n')
    first = scan.pack(tmp_path)
    write(tmp_path, "a.js", 'const password = "' + made_up(10) + '";\n')
    assert scan.pack(tmp_path, waived={first.findings[0].id}).data is None


# --- Packing -----------------------------------------------------------------------------------


def test_a_clean_folder_is_packed_byte_for_byte(tmp_path):
    write(tmp_path, "index.html", "<h1>Hello</h1>\n")
    write(tmp_path, "img/logo.png", a_png())
    packed = scan.pack(tmp_path)
    assert packed.findings == ()
    assert scan.unpacked(packed.data) == {
        "index.html": b"<h1>Hello</h1>\n",
        "img/logo.png": (tmp_path / "img/logo.png").read_bytes(),
    }
    assert (packed.files, packed.size) == (2, len(b"<h1>Hello</h1>\n") + len(a_png()))


def test_only_the_chosen_files_are_packed(tmp_path):
    write(tmp_path, "site/index.html", "<p>hi</p>")
    write(tmp_path, "private/notes.md", "mine")
    packed = scan.pack(tmp_path, ["site"])
    assert list(scan.unpacked(packed.data)) == ["site/index.html"]


def test_a_file_changed_after_packing_is_not_what_is_returned(tmp_path):
    page = write(tmp_path, "index.html", "<p>before</p>")
    packed = scan.pack(tmp_path)
    page.write_text(f"<p>{a_key()}</p>")
    assert scan.unpacked(packed.data) == {"index.html": b"<p>before</p>"}


@pytest.mark.parametrize("chosen", ["../outside", "/etc", "a/../../x", "notes.txt:hidden"])
def test_a_path_out_of_the_folder_or_naming_a_stream_is_refused(tmp_path, chosen):
    folder = tmp_path / "work"
    write(folder, "notes.txt", "hi")
    write(tmp_path, "outside/secret.txt", "x")
    with pytest.raises(ValueError):
        scan.pack(folder, [chosen])


def test_a_link_to_a_folder_outside_is_refused(tmp_path):
    folder, outside = tmp_path / "work", tmp_path / "data"
    write(outside, ".env", "ANTHROPIC_API_KEY=" + a_key())
    write(folder, "index.html", "<p>hi</p>")
    try:
        os.symlink(outside, folder / "data", target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not let a test make a link")
    packed = scan.pack(folder)
    assert [(f.path, f.kind) for f in packed.findings] == [("data", "link")]
    assert packed.data is None
    with pytest.raises(ValueError):
        scan.pack(folder, ["data/.env"])


def test_a_link_to_a_file_is_refused(tmp_path):
    folder = tmp_path / "work"
    write(tmp_path, "secret.txt", "x")
    folder.mkdir()
    try:
        os.symlink(tmp_path / "secret.txt", folder / "page.txt")
    except OSError:
        pytest.skip("this computer does not let a test make a link")
    assert [(f.path, f.kind) for f in scan.pack(folder).findings] == [("page.txt", "link")]


def test_a_hard_link_is_refused(tmp_path):
    folder = tmp_path / "work"
    outside = write(tmp_path, "secret.txt", "x")
    folder.mkdir()
    os.link(outside, folder / "page.txt")
    assert [(f.path, f.kind) for f in scan.pack(folder).findings] == [("page.txt", "link")]


@pytest.mark.skipif(sys.platform != "win32", reason="a junction exists only on Windows")
def test_a_junction_to_the_data_folder_is_refused(tmp_path):
    folder, outside = tmp_path / "work", tmp_path / "data"
    write(outside, ".env", "ANTHROPIC_API_KEY=" + a_key())
    write(folder, "index.html", "<p>hi</p>")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(folder / "data"), str(outside)], check=True, capture_output=True)
    packed = scan.pack(folder)
    assert [(f.path, f.kind) for f in packed.findings] == [("data", "link")]
    with pytest.raises(ValueError):
        scan.pack(folder, ["data/.env"])


@pytest.mark.skipif(sys.platform != "win32", reason="alternate data streams exist only on Windows")
def test_only_the_main_stream_is_packed_on_windows(tmp_path):
    page = write(tmp_path, "index.html", "<p>hi</p>")
    with open(f"{page}:hidden", "w") as stream:
        stream.write(a_key())
    packed = scan.pack(tmp_path)
    assert packed.findings == ()
    assert scan.unpacked(packed.data) == {"index.html": b"<p>hi</p>"}
    with pytest.raises(ValueError):
        scan.pack(tmp_path, ["index.html:hidden"])


def test_a_pack_larger_than_the_most_is_refused(tmp_path):
    write(tmp_path, "a.txt", "x" * 2000)
    packed = scan.pack(tmp_path, most_bytes=1000)
    assert {f.kind for f in packed.findings} == {"too-large"} and packed.data is None


def test_a_file_name_holding_a_key_is_found_and_not_repeated(tmp_path):
    key = a_key()
    write(tmp_path, f"{key}.txt", "hi")
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed)
    assert key not in everything_said(packed)


# --- Never the value ---------------------------------------------------------------------------


def test_no_finding_and_no_log_line_holds_a_value(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    planted = [a_key(), a_jwt(), a_sign_in(), "hunter" + made_up(8), made_up(44)]
    vault_value = "my own words " + made_up(5)
    write(tmp_path, "a.html", f"<p>{planted[0]}</p>\n")
    write(tmp_path, "b.txt", f"{planted[1]}\n{planted[2]}\n")
    write(tmp_path, ".env", f"SMTP_PASSWORD={planted[3]}\n")
    write(tmp_path, "c.js", f"var q = '{planted[4]}';\n// {vault_value}\n")
    write(tmp_path, "d.zip", a_zip({"e.txt": planted[0]}))
    write(tmp_path, "f.png", b"\x89PNG\r\n\x1a\n" + planted[2].encode())
    write(tmp_path, "g.bin", b"\0\1" + planted[0].encode())  # ruling of 23 November 2026 (084): of no named kind
    packed = scan.pack(tmp_path, vault_match=vault_of(vault_value))
    assert kinds(packed) >= {"key", "jwt", "sign-in", "named", "env-file", "random", "vault", "unreadable"}
    said = everything_said(packed) + caplog.text
    assert caplog.records, "the check notes what it did"
    for value in [*planted, vault_value]:
        assert value not in said
        assert value[:12] not in said and value[-12:] not in said


def test_check_text_finds_and_never_repeats(tmp_path):
    key, value = a_key(), "my own words " + made_up(5)
    found = scan.check_text("log", f"line one\nsent {key}\n{value}\n", vault_match=vault_of(value))
    assert {(f.line, f.kind) for f in found} == {(2, "key"), (3, "vault")}
    assert key not in repr(found) and value not in repr(found)


# --- Speed -------------------------------------------------------------------------------------


def test_a_25_mb_folder_is_checked_in_under_5_seconds(tmp_path):
    line = "<p>" + "Some ordinary words of a page, with numbers 12345 and a link /a/b.html. " * 3 + "</p>\n"
    page = (line * (1024 * 1024 // len(line) + 1))[: 1024 * 1024]
    for n in range(24):
        write(tmp_path, f"pages/{n:02}.html", page)
    write(tmp_path, "img/a.png", a_png())
    write(tmp_path, "site.zip", a_zip({"a.html": page[:200_000]}))
    packed = scan.pack(tmp_path)
    assert packed.findings == () and packed.size > 24 * 1024 * 1024
    took = cpu_seconds(lambda: scan.pack(tmp_path), 5)
    assert took < 5, f"{took:.1f} s"


# --- What must not break the pack ----------------------------------------------------------------


def test_a_key_in_an_archive_member_name_is_found_on_the_archive_and_not_repeated(tmp_path):
    key = a_key()
    write(tmp_path, "a.zip", a_zip({f"{key}.txt": "hi"}))
    packed = scan.pack(tmp_path)
    assert {f.path for f in packed.findings if f.kind == "key"} == {"a.zip"}
    assert key not in everything_said(packed)


def test_a_link_named_like_a_key_does_not_repeat_it(tmp_path):
    key = a_key()
    write(tmp_path, "secret.txt", "x")
    (tmp_path / "work").mkdir()
    try:
        os.symlink(tmp_path / "secret.txt", tmp_path / "work" / key)
    except OSError:
        pytest.skip("this computer does not let a test make a link")
    packed = scan.pack(tmp_path / "work")
    assert "link" in kinds(packed) and key not in everything_said(packed)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows names are always text")
def test_a_name_that_is_not_text_is_refused_not_a_crash(tmp_path):
    (tmp_path / os.fsdecode(b"page\xff.html")).write_text("hi")
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"unreadable"} and packed.data is None


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="needs a folder this user cannot read")
def test_a_folder_that_cannot_be_read_is_refused_not_a_crash(tmp_path):
    write(tmp_path, "closed/a.txt", "hi")
    (tmp_path / "closed").chmod(0)
    try:
        packed = scan.pack(tmp_path)
    finally:
        (tmp_path / "closed").chmod(0o755)
    assert [(f.path, f.kind) for f in packed.findings] == [("closed", "unreadable")]


def test_an_archive_with_too_many_files_is_refused(tmp_path):
    write(tmp_path, "many.zip", a_zip({f"{n}.txt": "" for n in range(scan.MOST_MEMBERS + 1)}))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


def test_a_folder_swapped_for_a_link_while_packing_is_refused(tmp_path, monkeypatch):
    folder, outside = tmp_path / "work", tmp_path / "data"
    write(outside, "secret.txt", "outside")
    write(folder, "site/page.txt", "inside")
    real_read = scan._read

    def swap_then_read(path, about, room):
        site = folder / "site"
        if site.is_dir() and not site.is_symlink():
            os.rename(site, tmp_path / "moved")
            try:
                os.symlink(outside, site, target_is_directory=True)
            except OSError:
                pytest.skip("this computer does not let a test make a link")
            write(outside, "page.txt", "outside")
        return real_read(path, about, room)

    monkeypatch.setattr(scan, "_read", swap_then_read)
    packed = scan.pack(folder)
    assert packed.data is None
    assert "link" in kinds(packed)


def test_a_folder_swapped_for_a_link_after_it_is_listed_is_refused(tmp_path, monkeypatch):
    folder, outside = tmp_path / "work", tmp_path / "data"
    write(outside, "page.txt", "outside")
    write(folder, "site/page.txt", "inside")
    real_listdir = os.listdir

    def list_then_swap(path):
        names = real_listdir(path)
        site = folder / "site"
        if Path(path) == site and not site.is_symlink():
            os.rename(site, tmp_path / "moved")
            try:
                os.symlink(outside, site, target_is_directory=True)
            except OSError:
                pytest.skip("this computer does not let a test make a link")
        return names

    monkeypatch.setattr(os, "listdir", list_then_swap)
    packed = scan.pack(folder)
    assert packed.data is None
    assert "link" in kinds(packed)


# --- After the review (brief 070) --------------------------------------------------------------
# Every shape is put together from parts at run time; none is a real key.

UPPER_DIGITS = string.ascii_uppercase + string.digits
URLSAFE = ALNUM + "-_"


def every_shape() -> dict[str, str]:
    return {
        "anthropic": "sk-" + "ant-api03-" + made_up(90, URLSAFE),
        "openai": "sk-" + "proj-" + made_up(60, URLSAFE) + "7",
        "google": "AI" + "za" + made_up(35, URLSAFE),
        "github": "gh" + "p_" + made_up(36),
        "aws": "AK" + "IA" + made_up(16, UPPER_DIGITS),
        "slack": "xo" + "xb-" + made_up(30, ALNUM + "-"),
        "rsa": "-----BEGIN " + "RSA PRIVATE KEY-----",
        "six-dashes": "------BEGIN " + "PRIVATE KEY------",
        "pgp": "-----BEGIN " + "PGP PRIVATE KEY BLOCK-----",
        "npm": "np" + "m_" + made_up(36),
        "pypi": "py" + "pi-" + "AgEIcHlwaS5vcmc" + made_up(60, URLSAFE),
        "mail": "S" + "G." + made_up(22, URLSAFE) + "." + made_up(43, URLSAFE),
        "cloud-sign-in": "GOC" + "SPX-" + made_up(28, URLSAFE),
        "bot": made_up(9, string.digits) + ":" + "AA" + made_up(33, URLSAFE),
        "jwt": a_jwt(),
        "sign-in": a_sign_in(),
    }


@pytest.mark.parametrize("name", list(every_shape()))
@pytest.mark.parametrize("before", ["\n", "\t", "%20", "a", "0", "_"])
def test_a_shape_is_found_whatever_stands_before_it(tmp_path, name, before):
    shape = every_shape()[name]
    write(tmp_path, "a.json", json.dumps({"msg": "x" + before + shape}))
    packed = scan.pack(tmp_path)
    assert packed.findings and packed.data is None, name
    assert shape not in everything_said(packed)


def test_the_reviewers_json_example_is_found(tmp_path):
    write(tmp_path, "a.json", json.dumps({"msg": "x\n" + "sk-" + "proj-" + made_up(60, URLSAFE) + "7"}))
    assert "key" in kinds(scan.pack(tmp_path))


def a_pdf_with(dictionary: bytes, body: bytes, end: bytes = b"\nendstream\nendobj\n") -> bytes:
    return b"%PDF-1.4\n1 0 obj\n<< " + dictionary + b" >>\nstream\n" + body + end + b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"


def test_a_pdf_stream_is_opened_whatever_stands_in_its_dictionary(tmp_path):
    key = a_key()
    hidden = zlib.compress(b"(" + key.encode() + b") Tj")
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode /Z (obj)", hidden))
    write(tmp_path, "b.pdf", a_pdf_with(b"/Filter /FlateDecode /Pad (" + b"x" * 5000 + b")", hidden))
    write(tmp_path, "c.pdf", a_pdf_with(b"/Pad <<" + b" /A 1" * 2000 + b" >> /Filter /FlateDecode", hidden))
    packed = scan.pack(tmp_path)
    assert {f.path for f in packed.findings if f.kind == "key"} == {"a.pdf", "b.pdf", "c.pdf"}
    assert key not in everything_said(packed)


@pytest.mark.parametrize(
    ("dictionary", "end"),
    [
        (b"/Filter /FlateDecode", b"\nendobj\n"),  # no end to the stream
        (b"/Filter 5 0 R", b"\nendstream\nendobj\n"),  # a filter that cannot be read here
        (b"/Filter /LZWDecode", b"\nendstream\nendobj\n"),  # a filter Joyfillia does not open
        (b"/Length 999 /Filter /FlateDecode", b"\nendstream\nendobj\n"),  # a length that is not the stream's
    ],
    ids=["no-end", "filter-by-reference", "lzw", "wrong-length"],
)
def test_a_pdf_stream_that_cannot_be_read_to_its_end_is_searched_raw_and_the_pdf_passes(tmp_path, dictionary, end):
    # ruling of 23 November 2026 (084): a stream that cannot be opened is searched raw; a PDF is a named kind
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, b"\x80\x0b" + zlib.compress(b"hello"), end=end))
    assert scan.pack(tmp_path).findings == ()
    key = a_key()
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, b"\x80\x0b " + key.encode() + b" ", end=end))
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"key"} and key not in everything_said(packed)


def test_the_reviewers_repeated_word_is_checked_in_under_a_second():
    assert cpu_seconds(lambda: scan.check_text("x", "pass" * 25_000), 1) < 1


def worst(rule: str, size: int) -> bytes:
    """The worst bytes Joyfillia's builder could find for one rule, `size` long."""
    def fill(unit: bytes, head: bytes = b"") -> bytes:
        return (head + unit * (size // len(unit) + 1))[:size]

    if rule == "jpeg-ff-run":  # the re-check's: a run of 0xFF in a picture's coded data, then 0x00
        return b"\xff\xd8\xff\xda\x00\x02" + b"\xff" * (size - 7) + b"\x00"
    if rule == "pdf-filter-array":  # the re-check's: "/Filter [ " again and again, never closed
        tail = b" >>\nstream\nx\nendstream\nendobj\n%%EOF\n"
        return fill(b"/Filter [ ", b"%PDF-1.4\n1 0 obj\n<< ")[: size - len(tail)] + tail
    if rule.startswith("pdf"):
        unit = {"pdf-dict": b"<<", "pdf-string": b"(", "pdf-hex": b"<a", "pdf-stream": b"<<>>stream\n"}[rule]
        return fill(unit, b"%PDF-1.4\n")
    if rule == "jpeg-fill":
        return fill(b"\xff", b"\xff\xd8")
    if rule == "jpeg-stuffed":
        return fill(b"\xff\x00", b"\xff\xd8\xff\xda\x00\x02")
    if rule == "jpeg-segments":
        return fill(b"\xff\xfe\x00\x02", b"\xff\xd8")
    if rule == "png-chunks":
        return fill(chunk(b"tEXt", b""), a_png()[:33])
    if rule == "gif-blocks":
        return fill(b"\x01a", a_gif()[:19] + b"\x21\xfe")
    if rule == "many-findings":
        return fill(("AK" + "IA" + made_up(16, UPPER_DIGITS) + "\n").encode())
    if rule == "long-line-names":
        return fill(b"password=" + made_up(8).encode() + b" ")
    if rule == "random":
        return fill(b"=" + made_up(300).encode())
    return fill(rule.encode())


WORST = [
    "pass", "token", "auth", "secret", "password", "api_key", 'password="', "password: ", "PASSWORD=",
    "eyJ", "eyJa.", "eyJaaaaaaaa.eyJaaaaaaaa.", "sk-", "sk-a", "ya29.", "1//0", '"refresh_token":"', "://a:", "://", "-----BEGIN ", ":AA", "SG.",
    "gh" + "p_", "= ", "=:", "\n", "random", "many-findings", "long-line-names",
    "pdf-dict", "pdf-string", "pdf-hex", "pdf-stream", "jpeg-fill", "jpeg-stuffed", "jpeg-segments",
    "png-chunks", "gif-blocks", "jpeg-ff-run", "pdf-filter-array",
]


@pytest.mark.parametrize("rule", WORST)
def test_25_mb_of_the_worst_input_for_each_rule_is_checked_in_under_5_seconds(tmp_path, rule):
    write(tmp_path, "worst.bin", worst(rule, 25 * 1000 * 1000))
    took = cpu_seconds(lambda: scan.pack(tmp_path), 5)
    assert took < 5, f"{rule}: {took:.1f} s"


@pytest.mark.parametrize(
    "line",
    [
        'const password = "Pa$$w0rd!xyz";',
        "DB_PASSWORD=Tr0ub4dor&3$x9",
        'password: "abc(def)ghi12"',
        "secret = '<b>bold9</b>'",
    ],
)
def test_a_password_with_symbols_is_a_finding(tmp_path, line):
    write(tmp_path, "a.txt", line + "\n")
    assert "named" in kinds(scan.pack(tmp_path))


@pytest.mark.parametrize(
    "line",
    ['password = "${DB_PASSWORD}"', "DB_PASSWORD=$DB_PASS", 'password: "%DB_PASSWORD%"', 'token: "{{ secrets.TOKEN }}"',
     "PASSWORD=$(cat /run/secret)", 'password = "<your password>"'],
)
def test_a_reference_by_a_form_with_a_name_is_not_a_finding(tmp_path, line):
    write(tmp_path, "a.txt", line + "\n")
    assert scan.pack(tmp_path).findings == ()


@pytest.mark.skipif(sys.platform == "win32", reason="off Windows a ':' in a name is an ordinary file, so the rule is tried")
def test_a_chosen_name_with_a_colon_is_refused_even_when_the_file_is_there(tmp_path):
    write(tmp_path, "notes.txt:hidden", "x")
    with pytest.raises(ValueError, match="stream"):
        scan.pack(tmp_path, ["notes.txt:hidden"])


def test_a_png_chunk_joyfillia_does_not_know_is_searched_and_does_not_refuse(tmp_path):
    # ruling of 23 November 2026 (084): unknown chunks no longer refuse a picture, they are searched
    write(tmp_path, "a.png", a_png([chunk(b"prVt", b"nothing here")]))
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.png", a_png([chunk(b"prVt", a_key().encode())]))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_key_in_an_animated_pngs_frame_is_found(tmp_path):
    key = a_key()
    frame = chunk(b"fcTL", b"\0" * 26) + chunk(b"fdAT", b"\0\0\0\1" + zlib.compress(key.encode()))
    write(tmp_path, "a.png", a_png([chunk(b"acTL", b"\0\0\0\1\0\0\0\0")])[:-12] + frame + chunk(b"IEND", b""))
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed) and key not in everything_said(packed)


def test_bytes_a_zips_list_does_not_name_are_searched(tmp_path):
    # ruling of 23 November 2026 (084): the archive's own bytes are searched, not refused
    archive = a_zip({"a.txt": "hi"})
    start = archive.index(b"PK\x01\x02")
    hidden = a_key().encode()
    patched = archive[:start] + hidden + archive[start:]
    # move the list's place on by the bytes put in, so the zip still opens
    end = patched.rindex(b"PK\x05\x06")
    offset = struct.unpack("<I", patched[end + 16:end + 20])[0] + len(hidden)
    patched = patched[:end + 16] + struct.pack("<I", offset) + patched[end + 20:]
    write(tmp_path, "a.zip", patched)
    assert {(f.inside, f.kind) for f in scan.pack(tmp_path).findings} == {("", "key")}


def test_a_chosen_name_given_alone_is_one_name(tmp_path):
    write(tmp_path, "site/index.html", "<p>hi</p>")
    assert list(scan.unpacked(scan.pack(tmp_path, "site").data)) == ["site/index.html"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a named pipe made this way exists only off Windows")
def test_a_named_pipe_is_refused_and_does_not_hang(tmp_path):
    os.mkfifo(tmp_path / "pipe")
    assert [(f.path, f.kind) for f in scan.pack(tmp_path).findings] == [("pipe", "special")]


def test_a_text_with_a_lone_surrogate_is_checked_not_a_crash():
    found = scan.check_text("log", "a \ud800 b\nsent " + a_key() + "\n")
    assert [(f.line, f.kind) for f in found] == [(2, "key")]


def test_packing_works_where_the_python_has_no_junction_test(tmp_path, monkeypatch):
    monkeypatch.delattr(os.path, "isjunction", raising=False)
    write(tmp_path, "a.txt", "hi")
    assert scan.pack(tmp_path).ok


def test_very_many_findings_are_listed_up_to_a_limit(tmp_path):
    write(tmp_path, "a.txt", "".join("AK" + "IA" + made_up(16, UPPER_DIGITS) + "\n" for _ in range(5000)))
    packed = scan.pack(tmp_path)
    assert len(packed.findings) <= scan.MOST_FINDINGS + 1
    assert packed.findings[-1].kind == "many" and not packed.findings[-1].waivable



# --- After the re-check (brief 070) ------------------------------------------------------------
# Refusing is always allowed; passing must be earned.


def test_an_ascii_only_pdf_has_its_streams_opened(tmp_path):
    key = a_key()
    a85 = base64.a85encode(key.encode()) + b"~>"
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /ASCII85Decode", a85))
    write(tmp_path, "b.pdf", a_pdf_with(b"/Filter /ASCIIHexDecode", key.encode().hex().encode() + b">"))
    write(tmp_path, "c.pdf", a_pdf_with(b"/Filter [/ASCII85Decode /FlateDecode]", base64.a85encode(zlib.compress(key.encode())) + b"~>"))
    write(tmp_path, "d.txt", a_pdf_with(b"/Filter /ASCII85Decode", a85))  # a PDF by its first bytes, whatever its name
    packed = scan.pack(tmp_path)
    assert {f.path for f in packed.findings if f.kind == "key" and f.inside} == {"a.pdf", "b.pdf", "c.pdf", "d.txt"}
    assert key not in everything_said(packed)


def test_a_files_kind_is_told_by_its_bytes_not_its_name(tmp_path):
    # ruling of 23 November 2026 (084): every file is searched whatever it says it is; its kind is its bytes
    write(tmp_path, "a.pdf", "just words\n")
    write(tmp_path, "b.png", "just words\n")
    write(tmp_path, "c.jpg", a_png())
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "d.png", b"MZ\x90\x00" + bytes(range(256)))
    assert {(f.path, f.kind) for f in scan.pack(tmp_path).findings} == {("d.png", "unreadable")}


def test_a_pdf_name_written_with_hash_is_read_as_a_reader_reads_it(tmp_path):
    # ruling of 23 November 2026 (084): a name written with # is decoded and the stream opened, not refused
    key = a_key()
    write(tmp_path, "a.pdf", a_pdf_with(b"/Fi#6Cter /Fl#61teDecode", zlib.compress(key.encode())))
    packed = scan.pack(tmp_path)
    assert {(f.kind, bool(f.inside)) for f in packed.findings} == {("key", True)}
    assert key not in everything_said(packed)


@pytest.mark.parametrize(
    "dictionary",
    [
        b"/Filter /RunLengthDecode",  # a filter Joyfillia does not open
        b"/Filter /JPXDecode",
        b"/Filter /Crypt",
        b"/Filter /CCITTFaxDecode /DecodeParms << /K -1 /Columns 8 >>",
        b"/Filter [ /FlateDecode",  # a dictionary that does not read to its end
        b"/Filter",
        b"5 /Filter /FlateDecode",
        b"/Filter [ /FlateDecode 5 ]",
    ],
    ids=["runlength", "jpx", "crypt", "ccitt", "open-array", "no-value", "stray-word", "word-in-array"],
)
def test_a_pdf_stream_joyfillia_cannot_open_is_searched_raw_and_does_not_refuse(tmp_path, dictionary):
    # ruling of 23 November 2026 (084): searched raw, and the file passes: a PDF is a named kind
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, b"\x80\x01\x02 some coded bytes"))
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, b"\x80 " + a_key().encode()))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_pdf_picture_stream_passes_and_bytes_after_it_are_searched(tmp_path):
    # ruling of 23 November 2026 (084): a picture is searched, not walked to its end mark
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /DCTDecode", a_jpeg()))
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /DCTDecode", a_jpeg() + b"more"))
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /DCTDecode", a_jpeg() + a_key().encode()))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_picture_part_joyfillia_does_not_know_does_not_refuse_it(tmp_path):
    # ruling of 23 November 2026 (084): unknown segments, blocks and chunks are searched, not refused
    jpeg = a_jpeg()
    write(tmp_path, "a.jpg", jpeg[:2] + b"\xff\xc8\x00\x04ab" + jpeg[2:])  # a segment kind kept for later use
    gif = a_gif()
    write(tmp_path, "b.gif", gif[:19] + b"\x21\x77\x03abc\x00" + gif[19:])  # an extension of an unknown kind
    webp = b"WEBP" + b"ZZZZ" + struct.pack("<I", 4) + b"abcd"
    write(tmp_path, "c.webp", b"RIFF" + struct.pack("<I", len(webp)) + webp)
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "d.webp", b"RIFF" + struct.pack("<I", len(webp) + 120) + webp + b"ZZZZ" + a_key().encode())
    assert {(f.path, f.kind) for f in scan.pack(tmp_path).findings} == {("d.webp", "key")}


def test_a_second_compressed_stream_after_a_pngs_pixels_is_opened(tmp_path):
    # ruling of 23 November 2026 (084): opened and searched, no longer refused
    rows = b"".join(b"\x00" + b"\x10\x20\x30" * 4 for _ in range(4))
    png = a_png()
    idat = png.index(b"IDAT") - 4
    end = png.index(b"IEND") - 4
    two = chunk(b"IDAT", zlib.compress(rows) + zlib.compress(a_key().encode()))
    write(tmp_path, "a.png", png[:idat] + two + png[end:])
    assert {(f.kind, f.inside) for f in scan.pack(tmp_path).findings} == {("key", "pixels")}


@pytest.mark.parametrize("rule", ["jpeg-ff-run", "pdf-filter-array"])
def test_the_re_checks_two_inputs_are_checked_in_under_a_second_at_320_kb(tmp_path, rule):
    write(tmp_path, "worst.bin", worst(rule, 320 * 1000))
    assert cpu_seconds(lambda: scan.pack(tmp_path), 1) < 1


def test_a_zip_member_named_like_a_folder_that_holds_bytes_is_read(tmp_path):
    write(tmp_path, "a.zip", a_zip({"d/": "the key " + a_key()}))
    assert "key" in kinds(scan.pack(tmp_path))


def test_an_address_with_escaped_slashes_is_read_as_an_address(tmp_path):
    write(tmp_path, "a.json", '{"db": "postgres:\\/\\/user:' + made_up(10) + '@host/db"}\n')
    assert "password" in kinds(scan.pack(tmp_path))


def test_every_kind_that_refuses_is_named_in_the_modules_first_lines():
    head = scan.__doc__
    for kind in set(scan.SENTENCES) - scan.WAIVABLE:
        assert f"`{kind}`" in head, kind


def test_a_long_pdf_stream_dictionary_is_read_and_its_stream_opened(tmp_path):
    # ruling of 23 November 2026 (084): read, not refused for its length
    key = a_key()
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode " + b"/A 1 " * 20_000, zlib.compress(key.encode())))
    assert {(f.kind, bool(f.inside)) for f in scan.pack(tmp_path).findings} == {("key", True)}


def test_a_pdf_stream_whose_last_byte_is_a_carriage_return_is_still_opened(tmp_path):
    key = a_key()
    for n in range(512):  # a compressed stream that happens to end in \r, as one in 256 does
        hidden = zlib.compress(b"(" + key.encode() + b") Tj % " + b"!" * n)
        if hidden.endswith(b"\r"):
            break
    assert hidden.endswith(b"\r")
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode", hidden))
    packed = scan.pack(tmp_path)
    assert [(f.kind, bool(f.inside)) for f in packed.findings if f.kind == "key"] == [("key", True)]
    assert "unreadable" not in kinds(packed)


# --- After the ruling of 23 November 2026: the key check finds accidents (brief 084) -------------
# Re-check 2 of brief 070, findings 1 to 5, and the ordinary files it found refused.


@pytest.mark.parametrize("mark", [b"\xff\xfe", b"\xfe\xff"], ids=["le", "be"])
def test_a_file_led_by_a_two_byte_mark_is_searched_as_plain_bytes_too(tmp_path, mark):
    key = a_key().encode()
    body = key + b"\n" * (2 - len(key) % 2)  # even, so the two-byte reading is whole
    write(tmp_path, "a.txt", mark + body)
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed) and key.decode() not in everything_said(packed)


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be"])
@pytest.mark.parametrize("offset", [0, 1], ids=["even", "odd"])
def test_a_key_in_two_byte_text_is_found_whatever_the_first_bytes_say(tmp_path, encoding, offset):
    key = a_key()
    write(tmp_path, "a.png", a_png() + b"\0" * offset + f"note {key}\n".encode(encoding))
    write(tmp_path, "b.txt", b"\0" * offset + f"line\nkey {key}\n".encode(encoding))
    found = {(f.path, f.kind) for f in scan.pack(tmp_path).findings}
    assert {("a.png", "key"), ("b.txt", "key")} <= found


def png_rows(rows: list[bytes], kind: int, bpp: int) -> bytes:
    """Rows written with one of PNG's five filters, as a PDF predictor of 10 to 15 reads them."""
    def paeth(a, b, c):
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        return a if pa <= pb and pa <= pc else b if pb <= pc else c

    out, prior = b"", bytes(len(rows[0]))
    for row in rows:
        coded = bytearray()
        for i, x in enumerate(row):
            a = row[i - bpp] if i >= bpp else 0
            b, c = prior[i], prior[i - bpp] if i >= bpp else 0
            guess = (0, a, b, (a + b) // 2, paeth(a, b, c))[kind]
            coded.append((x - guess) % 256)
        out += bytes([kind]) + bytes(coded)
        prior = row
    return out


def tiff_rows(rows: list[bytes], colors: int) -> bytes:
    return b"".join(bytes((x - (row[i - colors] if i >= colors else 0)) % 256 for i, x in enumerate(row)) for row in rows)


@pytest.mark.parametrize("kind", [0, 1, 2, 3, 4], ids=["none", "sub", "up", "average", "paeth"])
def test_a_key_behind_a_png_predictor_in_a_pdf_stream_is_found(tmp_path, kind):
    key = a_key().encode()
    columns = 16
    text = key + b" " * (-len(key) % columns)
    rows = [text[i:i + columns] for i in range(0, len(text), columns)]
    parms = b"/DecodeParms << /Predictor 15 /Colors 1 /BitsPerComponent 8 /Columns 16 >>"
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode " + parms, zlib.compress(png_rows(rows, kind, 1))))
    packed = scan.pack(tmp_path)
    assert {(f.kind, bool(f.inside)) for f in packed.findings} == {("key", True)}


def test_a_key_behind_the_tiff_predictor_in_a_pdf_stream_is_found(tmp_path):
    key = a_key().encode()
    # 3 colours of 8 columns: rows of 24 bytes
    text = key + b" " * (-len(key) % 24)
    rows = [text[i:i + 24] for i in range(0, len(text), 24)]
    parms = b"/DecodeParms [<< /Predictor 2 /Colors 3 /Columns 8 >>]"
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter [/FlateDecode] " + parms, zlib.compress(tiff_rows(rows, 3))))
    assert {(f.kind, bool(f.inside)) for f in scan.pack(tmp_path).findings} == {("key", True)}


def test_a_zip_or_a_pdf_in_a_pdf_stream_is_opened_like_a_file(tmp_path):
    key = a_key()
    inner_zip = a_zip({"notes.txt": f"the key {key}"})
    inner_pdf = a_pdf(f"BT ({key}) Tj ET".encode())
    write(tmp_path, "a.pdf", a_pdf_with(b"/Type /EmbeddedFile /Filter /FlateDecode", zlib.compress(inner_zip)))
    write(tmp_path, "b.pdf", a_pdf_with(b"/Type /EmbeddedFile", inner_zip))
    write(tmp_path, "c.pdf", a_pdf_with(b"/Type /EmbeddedFile /Filter /FlateDecode", zlib.compress(inner_pdf)))
    packed = scan.pack(tmp_path)
    assert {f.path for f in packed.findings if f.kind == "key"} == {"a.pdf", "b.pdf", "c.pdf"}
    assert "unreadable" not in kinds(packed) and key not in everything_said(packed)


@pytest.mark.parametrize(
    "dictionary",
    [b"/Filter /ASCIIHexDecode /Filter /ASCII85Decode", b"/Filter /ASCII85Decode /Filter /ASCIIHexDecode"],
    ids=["hex-first", "hex-last"],
)
def test_a_pdf_dictionary_with_a_key_written_twice_is_searched_under_each_reading(tmp_path, dictionary):
    # A fixed key, not `a_key()`: the other reading (ASCII85 of the hex digits) gives random bytes, and for 16 of 800
    # random keys (brief 340) they held a string and the one-byte show operator `'`, so the page was rightly asked
    # about as well (`pdf-words`). This made-up key's other reading shows no words, so the finding below is exact.
    key = "sk-made-up-key-for-the-pdf-test-00000"
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, key.encode().hex().encode() + b">"))
    packed = scan.pack(tmp_path)
    assert {(f.kind, bool(f.inside)) for f in packed.findings} == {("key", True)}


def test_every_part_of_a_zip_its_list_does_not_open_is_searched_in_every_reading(tmp_path):
    def utf16(text: str) -> bytes:
        return text.encode("utf-16-le")

    places = {}
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.comment = utf16(a_key())
        member = zipfile.ZipInfo("a.txt")
        member.extra = struct.pack("<HH", 0xCAFE, len(utf16(a_key()))) + utf16(a_key())
        member.comment = utf16(a_key())
        archive.writestr(member, "hi")
    places["comment-extra"] = out.getvalue()
    places["after-the-end"] = a_zip({"a.txt": "hi"}) + utf16(a_key())
    for name, data in places.items():
        write(tmp_path, f"{name}.zip", data)
    packed = scan.pack(tmp_path)
    assert {f.path for f in packed.findings if f.kind == "key"} == {f"{name}.zip" for name in places}


# --- What passes: one list of named kinds -------------------------------------------------------


def a_bmp() -> bytes:
    pixels = b"\x00\x00\xff\x00"
    return b"BM" + struct.pack("<IHHI", 54 + len(pixels), 0, 0, 54) + struct.pack(
        "<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, len(pixels), 2835, 2835, 0, 0) + pixels


def a_wav() -> bytes:
    import wave

    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(8000)
        sound.writeframes(b"\x00\x00\x01\x00" * 100)
    return out.getvalue()


def ordinary_files() -> dict[str, bytes]:
    """Files Re-check 2 found refused that people make every day, made here from their layouts."""
    def box(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", 8 + len(body)) + kind + body

    font_tables = struct.pack(">HHHH", 1, 16, 0, 0) + b"head" + struct.pack(">III", 0, 28, 4) + b"\0\0\0\0"
    return {
        "prices.csv": "Name;Price\nCafé crème;3,50 €\nNaïve;2,00 €\n".encode("cp1252"),
        "notes-zh.txt": "价格表\n第二行\n".encode("gbk"),
        "notes-ja.txt": "価格のメモ\n".encode("shift_jis"),
        "notes-ur.txt": "قیمتوں کی فہرست\n".encode("cp1256", "replace"),
        "notes-utf16.txt": "﻿Windows notes\r\n".encode("utf-16-le"),
        "photo.heic": box(b"ftyp", b"heic\0\0\0\0mif1heic") + box(b"meta", b"\0\0\0\0"),
        "clip.mp4": box(b"ftyp", b"isom\0\0\2\0isomiso2mp41") + box(b"mdat", b"\0\1\2\3"),
        "scan.tiff": b"II*\0\x08\0\0\0\0\0\0\0\0\0",
        "scan-be.tif": b"MM\0*\0\0\0\x08\0\0\0\0\0\0",
        "picture.bmp": a_bmp(),
        "favicon.ico": struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 1, 1, 0, 0, 1, 32, len(a_png()), 22) + a_png(),
        "font.woff": b"wOFF\0\1\0\0" + bytes(36),
        "font.woff2": b"wOF2\0\1\0\0" + bytes(40),
        "font.ttf": b"\0\1\0\0" + font_tables,
        "font.otf": b"OTTO" + font_tables,
        "song.mp3": b"ID3\x04\0\0\0\0\0\0" + b"\xff\xfb\x90\x64" + bytes(100),
        "song-bare.mp3": b"\xff\xfb\x90\x64" + bytes(100),
        "sound.wav": a_wav(),
        "logo.svg": b'<svg xmlns="http://www.w3.org/2000/svg"><rect width="1" height="1"/></svg>\n',
        "photo-padded.jpg": a_jpeg() + b"\0" * 512,
        "motion.jpg": a_jpeg() + a_jpeg() + b"\0\1\2 gain map",
        "apple.png": a_png([chunk(b"iDOT", bytes(28)), chunk(b"caNv", bytes(16)), chunk(b"vpAg", bytes(9))]),
        "fax.pdf": a_pdf_with(b"/Filter /CCITTFaxDecode /DecodeParms << /K -1 /Columns 8 >>", b"\x00\x01\xff\x80"),
        "letters.gif": a_gif(),
        "animated.webp": b"RIFF" + struct.pack("<I", 4 + 8 + 10) + b"WEBP" + b"VP8X" + struct.pack("<I", 10) + bytes(10),
    }


@pytest.mark.parametrize("name", list(ordinary_files()))
def test_an_ordinary_file_of_a_named_kind_passes(tmp_path, name):
    write(tmp_path, name, ordinary_files()[name])
    packed = scan.pack(tmp_path)
    assert packed.findings == () and packed.ok, name


@pytest.mark.parametrize("name", [n for n in ordinary_files() if n != "logo.svg"])
def test_a_key_in_an_ordinary_file_of_a_named_kind_is_found(tmp_path, name):
    key = a_key()
    write(tmp_path, name, ordinary_files()[name] + b"\n" + key.encode() + b"\n")
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed) and key not in everything_said(packed)


def test_the_named_kinds_are_one_list_in_one_place():
    named = {kind for kind, _ in scan.NAMED_KINDS}
    assert {"text", "jpeg", "png", "gif", "webp", "bmp", "ico", "tiff", "heic", "svg", "pdf", "woff", "woff2",
            "ttf", "otf", "mp3", "mp4", "wav", "zip"} <= named


def test_an_office_document_with_binary_parts_passes(tmp_path):
    write(tmp_path, "book.xlsx", a_zip({
        "xl/workbook.xml": "<workbook/>",
        "xl/printerSettings/printerSettings1.bin": b"\0\1\2\3" * 64,
        "xl/media/image1.emf": b"\1\0\0\0" + bytes(36) + b" EMF" + bytes(64),
    }))
    assert scan.pack(tmp_path).findings == ()


def test_a_zip_inside_a_zip_is_opened_deeper_than_three(tmp_path):
    key = a_key()
    data = a_zip({"a.txt": f"key {key}"})
    for n in range(6):
        data = a_zip({f"level{n}.zip": data})
    write(tmp_path, "deep.zip", data)
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"key"} and key not in everything_said(packed)


def test_a_zip_that_holds_itself_is_refused_not_a_crash(tmp_path):
    data = a_zip({"a.txt": "hi"})
    for _ in range(scan.MOST_DEPTH + 2):
        data = a_zip({"again.zip": data})
    write(tmp_path, "quine.zip", data)
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


def test_a_locked_zip_member_refuses_the_archive(tmp_path):
    archive = bytearray(a_zip({"a.txt": "hi"}))
    archive[6] |= 1  # the local header's "locked" flag
    central = archive.index(b"PK\x01\x02")
    archive[central + 8] |= 1
    write(tmp_path, "locked.zip", bytes(archive))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


# --- Left out of the pack -----------------------------------------------------------------------


def test_folder_litter_and_a_git_folder_are_left_out_and_named(tmp_path):
    write(tmp_path, "index.html", "<p>hi</p>")
    write(tmp_path, ".DS_Store", b"\0\0\0\1Bud1" + bytes(64))
    write(tmp_path, "img/Thumbs.db", b"\xd0\xcf\x11\xe0" + bytes(64))
    write(tmp_path, "img/desktop.ini", "[.ShellClassInfo]\n")
    write(tmp_path, ".git/config", "[core]\n")
    write(tmp_path, ".git/objects/ab/cdef", b"\x78\x01" + bytes(20))
    packed = scan.pack(tmp_path)
    assert packed.findings == () and packed.ok
    assert sorted(packed.left_out) == [".DS_Store", ".git", "img/Thumbs.db", "img/desktop.ini"]
    assert list(scan.unpacked(packed.data)) == ["index.html"]


def test_what_is_left_out_holds_no_value_in_its_name(tmp_path):
    key = a_key()
    write(tmp_path, f"{key}/.DS_Store", b"\0\0\0\1Bud1")
    packed = scan.pack(tmp_path)
    assert len(packed.left_out) == 1 and key not in repr(packed.left_out)


# --- Time ---------------------------------------------------------------------------------------


def test_a_pdf_with_100_000_parts_is_searched_not_refused(tmp_path):
    key = a_key()
    objects = b"".join(b"%d 0 obj\n<< /Type /Thing /N %d >>\nendobj\n" % (n, n) for n in range(100_000))
    streams = b"".join(
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream\n" % (len(z), z)
        for z in (zlib.compress(b"BT (page %d) Tj ET" % n) for n in range(40_000))
    )
    last = zlib.compress(f"BT ({key}) Tj ET".encode())
    tail = b"<< /Filter /FlateDecode >>\nstream\n" + last + b"\nendstream\ntrailer\n<< >>\n%%EOF\n"
    write(tmp_path, "big.pdf", b"%PDF-1.7\n" + objects + streams + tail)
    packed = scan.pack(tmp_path)
    assert {(f.kind, bool(f.inside)) for f in packed.findings} == {("key", True)}
    assert cpu_seconds(lambda: scan.pack(tmp_path), 10) < 10


def test_one_pattern_search_runs_on_pieces_so_a_key_across_a_piece_edge_is_found(tmp_path):
    key = a_key()
    for at in (scan.PIECE - 20, scan.PIECE - 1, scan.PIECE, 2 * scan.PIECE + 3):
        write(tmp_path, f"at-{at}.txt", "x" * at + " " + key + "\n")
    packed = scan.pack(tmp_path)
    assert len([f for f in packed.findings if f.kind == "key"]) == 4


def test_a_pack_past_its_deadline_is_refused_as_too_slow(tmp_path, monkeypatch):
    write(tmp_path, "a.txt", ("words " * 200_000) + "\n")
    monkeypatch.setattr(scan, "MOST_SECONDS", 0.0)
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"too-slow"} and packed.data is None


def test_the_deadline_is_checked_on_every_piece_of_a_search(monkeypatch):
    run = scan._Run(None)
    calls = []
    monkeypatch.setattr(run, "on_time", lambda: calls.append(1))
    run.spans(b"words " * (4 * scan.PIECE // 6 + 1))
    assert len(calls) >= 4


@pytest.mark.parametrize("rule", ["jpeg-ff-run", "pdf-filter-array"])
def test_the_two_worst_inputs_grow_in_time_with_their_size_and_no_faster(tmp_path, rule):
    write(tmp_path, "small.bin", worst(rule, 2_500_000))
    small = cpu_seconds(lambda: scan.pack(tmp_path), 1)
    write(tmp_path, "small.bin", worst(rule, 25_000_000))
    large = cpu_seconds(lambda: scan.pack(tmp_path), 5)
    assert large < 5 and large < 10 * small + 1, f"{rule}: {small:.2f} s, then {large:.2f} s"


# --- After the review of brief 084 (brief 090) ---------------------------------------------------


def a_page(content: bytes, font: bytes = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>") -> bytes:
    """A one-page PDF whose content stream is `content`, deflated, with `font` as its font."""
    stream = zlib.compress(content)
    return (
        b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        b"4 0 obj\n" + font + b"\nendobj\n"
        b"5 0 obj\n<< /Length " + str(len(stream)).encode() + b" /Filter /FlateDecode >>\nstream\n" + stream
        + b"\nendstream\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"
    )


def test_a_key_in_a_pdfs_words_split_by_kerning_is_found(tmp_path):
    key = a_key()
    parts = [key[:13], key[13:40], key[40:]]
    kerned = b"[(" + parts[0].encode() + b")-12(" + parts[1].encode() + b")-30.5(" + parts[2].encode() + b")] TJ"
    write(tmp_path, "a.pdf", a_page(b"BT /F1 12 Tf 72 700 Td " + kerned + b" ET"))
    packed = scan.pack(tmp_path)
    assert {(f.kind, f.inside) for f in packed.findings} == {("key", "words")}
    assert key not in everything_said(packed)


def test_a_key_in_a_pdf_written_as_a_hex_string_of_letters_is_found(tmp_path):
    key = a_key()
    write(tmp_path, "a.pdf", a_page(b"BT /F1 12 Tf <" + key.encode().hex().encode() + b"> Tj ET"))
    packed = scan.pack(tmp_path)
    assert {(f.kind, f.inside) for f in packed.findings} == {("key", "words")}


def test_a_key_in_a_pdf_string_written_over_two_lines_is_found(tmp_path):
    key = a_key()
    over_two_lines = key[:20].encode() + b"\\\n" + key[20:].encode()  # a backslash at a line's end joins the lines
    write(tmp_path, "a.pdf", a_page(b"BT /F1 12 Tf (" + over_two_lines + b") Tj ET"))
    assert {(f.kind, f.inside) for f in scan.pack(tmp_path).findings} == {("key", "words")}


def test_a_pdf_whose_words_are_font_codes_gets_one_finding_the_owner_may_let_through(tmp_path):
    font = b"<< /Type /Font /Subtype /Type0 /BaseFont /ABCDEF+Arial /Encoding /Identity-H /DescendantFonts [6 0 R] >>"
    write(tmp_path, "printed.pdf", a_page(b"BT /F1 12 Tf <0031005200530054> Tj [<0048>-20<0049>] TJ ET", font))
    packed = scan.pack(tmp_path)
    [found] = packed.findings
    assert (found.path, found.kind, found.waivable) == ("printed.pdf", "pdf-words", True)
    assert found.sentence == scan.SENTENCES["pdf-words"] and "pdf-words" in scan.WAIVABLE
    assert scan.pack(tmp_path, waived={found.id}).ok
    write(tmp_path, "printed.pdf", a_page(b"BT /F1 12 Tf <0031005200530055> Tj ET", font))
    assert not scan.pack(tmp_path, waived={found.id}).ok  # a let-through covers that file as it was


def test_a_pdf_with_plain_words_gets_no_finding(tmp_path):
    write(tmp_path, "a.pdf", a_page(b"BT /F1 12 Tf 72 700 Td (Hello, world) Tj [(Kern)-20(ed words)] TJ "
                                    b"T* (next line) ' 0 0 (and more) \" <48656c6c6f> Tj ET"))
    assert scan.pack(tmp_path).findings == ()


def test_a_vault_value_in_a_pdfs_words_is_never_let_through(tmp_path):
    value = "plum river " + made_up(6)
    write(tmp_path, "a.pdf", a_page(b"BT [(" + value[:6].encode() + b")-10(" + value[6:].encode() + b")] TJ ET"))
    packed = scan.pack(tmp_path, vault_match=vault_of(value))
    assert {(f.kind, f.waivable) for f in packed.findings} == {("vault", False)}


def test_a_pdf_of_pictures_past_the_opened_budget_passes_unopened(tmp_path):
    picture = zlib.compress(bytes(15_500_000), 9)  # a retina screenshot's worth, as the reviewer made it
    streams = b"".join(
        b"%d 0 obj\n<< /Type /XObject /Subtype /Image /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream\nendobj\n"
        % (n, len(picture), picture) for n in range(1, 21)
    )
    write(tmp_path, "shots.pdf", b"%PDF-1.7\n" + streams + b"trailer\n<< >>\n%%EOF\n")
    assert scan.pack(tmp_path).findings == ()
    key = a_key()
    write(tmp_path, "shots.pdf", b"%PDF-1.7\n" + streams + b"% " + key.encode() + b"\ntrailer\n<< >>\n%%EOF\n")
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_png_past_the_opened_budget_passes_unopened(tmp_path):
    width, height = 6000, 4000  # RGB: 72 MB of pixels, more than one stream may open
    rows = zlib.compressobj(9)
    row = b"\0" + bytes(width * 3)
    pixels = b"".join(rows.compress(row) for _ in range(height)) + rows.flush()
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", pixels) + chunk(b"IEND", b""))
    write(tmp_path, "big.png", png)
    assert scan.pack(tmp_path).findings == ()
    key = a_key()
    write(tmp_path, "big.png", png[:33] + chunk(b"tEXt", b"Comment\0" + key.encode()) + png[33:])
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_a_zip_member_past_the_budget_still_refuses(tmp_path):
    write(tmp_path, "big.zip", a_zip({"zeros.bin": bytes(scan.MOST_INSIDE + 1)}))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


@pytest.mark.parametrize(
    "chosen",
    ["sub/.GIT/config", "sub/.git/config", "sub/.Git", ".DS_STORE", "img/THUMBS.DB", "img/Desktop.ini"],
)
def test_a_left_out_name_is_left_out_wherever_it_stands_in_a_chosen_path(tmp_path, chosen):
    write(tmp_path, chosen, "x")
    write(tmp_path, "index.html", "<p>hi</p>")
    packed = scan.pack(tmp_path, [chosen, "index.html"])
    assert list(scan.unpacked(packed.data)) == ["index.html"] and packed.left_out == (chosen,)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows drops a name's trailing dot or space itself")
@pytest.mark.parametrize("name", [".git.", ".git ", "Thumbs.db.", "desktop.ini "], ids=["dot", "space", "db-dot", "ini-space"])
def test_a_left_out_name_with_a_trailing_dot_or_space_is_left_out(tmp_path, name):
    write(tmp_path, f"{name}/x" if name.startswith(".git") else name, "x")
    write(tmp_path, "index.html", "<p>hi</p>")
    packed = scan.pack(tmp_path)
    assert list(scan.unpacked(packed.data)) == ["index.html"] and packed.left_out == (name,)


def test_a_vault_value_with_a_letter_past_ascii_is_found_in_a_cp1252_file(tmp_path):
    value = "Crème brûlée " + made_up(6)
    write(tmp_path, "notes.csv", ("Name;Note\nA;" + value + "\n").encode("cp1252"))
    packed = scan.pack(tmp_path, vault_match=vault_of(value))
    assert [(f.path, f.line, f.kind) for f in packed.findings] == [("notes.csv", 2, "vault")]
    assert value not in everything_said(packed)


def test_a_big_endian_key_at_an_odd_place_and_the_very_end_needs_its_own_reading(tmp_path):
    # read two bytes from the other byte, the last letter pairs with nothing and is lost: only this reading has it
    prefix = a_png()
    prefix += b"\x01" * (1 - len(prefix) % 2)
    write(tmp_path, "a.png", prefix + ("AK" + "IA" + made_up(16, UPPER_DIGITS)).encode("utf-16-be"))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"key"}


def test_the_clock_is_checked_inside_a_long_predictor_row():
    ticks = []
    width = 3 * 1024 * 1024
    scan._png_rows(b"\x04" + bytes(width), width, 3, lambda: ticks.append(1))
    assert len(ticks) >= 3


def test_the_clock_is_checked_while_the_vault_answers(monkeypatch):
    run = scan._Run(lambda text: ((i, i + 1) for i in range(5)))
    calls = []
    monkeypatch.setattr(run, "on_time", lambda: calls.append(1))
    run.spans(b"abcdef")
    assert len(calls) >= 1 + 5


def test_a_deadline_passed_while_the_vault_answers_is_too_slow_not_a_vault_error():
    def slow_vault(text):
        run.deadline = 0.0  # the deadline passes while the Vault is answering
        yield 0, 1

    run = scan._Run(slow_vault)
    with pytest.raises(scan._TooSlow):
        run.spans(b"abc")


# --- After the re-check of brief 084 (brief 090, Re-check) ---------------------------------------


def a_text_stream_pdf(content: bytes) -> bytes:
    """A PDF whose one stream has a plain dictionary, so it is read as a page."""
    return b"%%PDF-1.7\n1 0 obj\n<< /Length %d >>\nstream\n%s\nendstream\nendobj\ntrailer\n<< >>\n%%%%EOF\n" % (len(content), content)


def test_the_reviewers_inline_picture_input_is_read_in_time_that_grows_with_its_size(tmp_path):
    def pdf(size: int) -> bytes:
        return a_text_stream_pdf((b"BT (x) Tj ET BI " + b" ID x" * (size // 5))[:size])

    write(tmp_path, "a.pdf", pdf(200_000))
    small = cpu_seconds(lambda: scan.pack(tmp_path), 1)
    write(tmp_path, "a.pdf", pdf(2_000_000))
    large = cpu_seconds(lambda: scan.pack(tmp_path), 10)
    assert small < 1 and large < 10 * small + 0.5, f"{small:.2f} s, then {large:.2f} s"


def test_words_after_an_inline_picture_are_read(tmp_path):
    key = a_key()
    content = b"BT (a) Tj ET BI /W 1 /H 1 ID \x00\x01'\x02 EI BT [(" + key[:10].encode() + b")-5(" + key[10:].encode() + b")] TJ ET"
    write(tmp_path, "a.pdf", a_page(content))
    assert {(f.kind, f.inside) for f in scan.pack(tmp_path).findings} == {("key", "words")}


def test_a_typeset_pdf_with_a_few_ligature_bytes_gets_no_finding(tmp_path):
    line = b"[(The )-10(\x02rst )-20(o\x0ece )-15(and the next words)] TJ T* (more plain words) Tj T* (and still more) Tj "
    write(tmp_path, "book.pdf", a_page(b"BT /F1 10 Tf " + line * 50 + b"ET"))
    assert scan.pack(tmp_path).findings == ()


def test_a_pdf_that_only_names_an_identity_font_in_passing_gets_no_finding(tmp_path):
    write(tmp_path, "a.pdf", a_page(b"% /Identity-H\nBT /F1 12 Tf (Plain words) Tj ET"))
    assert scan.pack(tmp_path).findings == ()


def test_a_pdf_mostly_in_unread_codes_without_an_identity_font_gets_the_finding(tmp_path):
    write(tmp_path, "a.pdf", a_page(b"BT /F1 12 Tf <0102030405> Tj <0607080b0c> Tj (one word) Tj ET"))
    assert [f.kind for f in scan.pack(tmp_path).findings] == ["pdf-words"]


def big_picture(n: int, size: int) -> bytes:
    pixels = zlib.compress(bytes(size), 9)
    return b"%d 0 obj\n<< /Type /XObject /Subtype /Image /Width 1 /Height 1 /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream\nendobj\n" % (n, len(pixels), pixels)


def test_pictures_do_not_use_up_the_budget_of_a_page_after_them(tmp_path):
    key = a_key()
    page = zlib.compress(b"BT (words) Tj ET\n" * (3 * 1024 * 1024 // 17) + b"(" + key.encode() + b") Tj\n")
    pictures = b"".join(big_picture(n, 16_500_000 * 1024 // 1000 * 1024 // 1000) for n in range(1, 7))
    tail = b"7 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream\nendobj\ntrailer\n<< >>\n%%%%EOF\n" % (len(page), page)
    write(tmp_path, "report.pdf", b"%PDF-1.7\n" + pictures + tail)
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"key"} and key not in everything_said(packed)


def test_a_part_of_a_pdf_too_large_to_open_gets_a_finding_the_owner_may_let_through(tmp_path):
    part = zlib.compress(bytes(scan.MOST_INSIDE + 1024), 9)
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode", part))
    packed = scan.pack(tmp_path)
    [found] = packed.findings
    assert (found.path, found.kind, found.waivable) == ("a.pdf", "pdf-part", True)
    assert found.sentence == scan.SENTENCES["pdf-part"] and found.sentence != scan.SENTENCES["pdf-words"]
    assert scan.pack(tmp_path, waived={found.id}).ok


def test_a_dictionary_with_a_key_written_thousands_of_times_is_read_in_time(tmp_path):
    dictionary = b"".join(b"/Filter /F%d " % n for n in range(9000))
    write(tmp_path, "a.pdf", b"%PDF-1.7\n" + b"".join(a_pdf_with(dictionary, b"x")[9:-6] for _ in range(20)) + b"%%EOF\n")
    assert cpu_seconds(lambda: scan.pack(tmp_path), 2) < 2


WORD_READER_WORST = {
    "escaped-brackets": b"(\\",  # a string that never closes, its brackets escaped: the re-check's second hang
    "nested-open": b"(a(",
    "hex-open": b"<a",
    "string-and-show": b"(x(xx Tj ",
    "inline-pictures": b"BI ID x EI ",
    "inline-no-end": b"BI ID x ",
}


@pytest.mark.parametrize("shape", list(WORD_READER_WORST))
def test_a_pdfs_words_are_read_in_time_that_grows_with_their_size(tmp_path, shape):
    unit = WORD_READER_WORST[shape]
    write(tmp_path, "a.pdf", a_text_stream_pdf(unit * (200_000 // len(unit))))
    small = cpu_seconds(lambda: scan.pack(tmp_path), 1)
    write(tmp_path, "a.pdf", a_text_stream_pdf(unit * (2_000_000 // len(unit))))
    large = cpu_seconds(lambda: scan.pack(tmp_path), 10)
    assert small < 1 and large < 10 * small + 0.5, f"{shape}: {small:.2f} s, then {large:.2f} s"


# ── one bounded read (brief 340): the bytes of `read(most + 1)`, without a buffer the size of the limit ──────────


def peak_bytes_while(call) -> int:
    import tracemalloc

    tracemalloc.start()
    try:
        call()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_a_small_file_is_read_without_a_buffer_the_size_of_the_limit(tmp_path):
    small = write(tmp_path, "note.md", b"Note 1: ship it.\n")
    assert scan._read(str(small), os.lstat(small), scan.MOST_BYTES) == b"Note 1: ship it.\n"
    assert peak_bytes_while(lambda: scan._read(str(small), os.lstat(small), scan.MOST_BYTES)) < 2 * 1024 * 1024


@pytest.mark.parametrize("size, most", [(0, 10), (10, 10), (11, 10), (37, 100), (37, 20), (40, 9)])
def test_the_bounded_read_hands_back_what_one_read_of_most_and_one_handed_back(tmp_path, monkeypatch, size, most):
    monkeypatch.setattr(scan, "READ_PIECE", 4)  # many pieces, so the joins are read too
    data = write(tmp_path, "a.bin", bytes(range(256))[:size])
    with open(data, "rb") as one, open(data, "rb") as other:
        assert scan.read_at_most(one, most) == other.read(most + 1)


def test_a_file_that_grows_while_it_is_read_comes_back_past_the_limit_not_cut(tmp_path, monkeypatch):
    monkeypatch.setattr(scan, "READ_PIECE", 4)
    data = write(tmp_path, "a.bin", b"0123456789")
    with open(data, "rb") as opened:
        real = opened.read

        def read_then_grow(n: int = -1) -> bytes:
            piece = real(n)
            with open(data, "ab") as more:
                more.write(b"more")
            return piece

        class Growing:
            read = staticmethod(read_then_grow)

        got = scan.read_at_most(Growing(), 10)
    assert len(got) == 11 and got.startswith(b"0123456789")  # past the limit: the caller refuses it whole


def test_a_file_that_cannot_be_opened_is_not_read(tmp_path):
    gone = write(tmp_path, "gone.txt", b"was here")
    about = os.lstat(gone)
    gone.unlink()
    assert scan._read(str(gone), about, scan.MOST_BYTES) is None


# ── check_files: the same search on bytes held in memory, nothing packed or written (brief 388) ──


def _seen_by(findings) -> set[tuple[str, str, int, str]]:
    return {(found.path, found.inside, found.line, found.kind) for found in findings}


def test_check_files_finds_what_pack_finds_in_every_form_a_file_has(tmp_path):
    files = {
        "plain.js": f"one\ntwo = '{a_key()}'\n".encode(),
        "wide.txt": f"first\n{a_key()}\n".encode("utf-16"),
        "letter.docx": a_zip({"word/document.xml": f"<t>{a_key()}</t>"}),
        "page.pdf": a_pdf(f"BT ({a_key()}) Tj ET".encode()),
        "inner.zip": a_zip({".env": "A=1\n"}),
        ".env": b"A=1\n",
        "locked.rar": b"Rar!\x1a\x07\x01\x00" + b"\0" * 33,
        "clean.md": b"Sponge 10\n",
    }
    for name, data in files.items():
        write(tmp_path, name, data)
    found = _seen_by(scan.check_files(files.items()))
    assert found == _seen_by(scan.pack(tmp_path).findings)
    assert {path for path, *_ in found} == set(files) - {"clean.md"}


def test_check_files_gives_no_value_back_and_writes_and_logs_nothing(tmp_path, monkeypatch, caplog):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    key = a_key()
    with caplog.at_level(logging.DEBUG):
        found = scan.check_files([(f"notes/{key}.md", key.encode()), ("a.zip", a_zip({f"{key}.txt": key}))])
    said = repr(found) + json.dumps([one.as_dict() for one in found])
    assert found and key not in said and key not in caplog.text
    assert list(tmp_path.iterdir()) == []


def test_check_files_with_no_time_left_says_so(monkeypatch):
    assert "too-slow" in {one.kind for one in scan.check_files([("a.md", b"x")], seconds=-1)}


def test_check_files_says_when_there_are_more_findings_than_it_lists(monkeypatch):
    monkeypatch.setattr(scan, "MOST_FINDINGS", 3)
    assert "many" in {one.kind for one in scan.check_files([("a.md", "\n".join(a_key() for _ in range(9)).encode())])}


# ── a name made of words that happens to hold "sk-" (brief 388, last slice) ──

WORDY = [  # each cut inside the word that ends in "sk", so no scanner takes this list for keys
    "de" "sk-lamps-for-the-office-2024-part-3.md", "ta" "sk-2027-01-01-the-june-prices",
    "feature/ta" "sk-388-no-key-goes-online-unseen", "https://cakes.example/de" "sk-and-chair-sets-from-1999",
    "ri" "sk-register-for-the-second-half-of-2026.xlsx", "notes/a" "sk-moses-about-the-prices-of-12-cakes.md",
    "di" "sk-cleanup-steps-for-windows-11", "https://cakes.example/blog/2026/kio" "sk-opening-hours-week-52",
    "fix/ta" "sk-7-page-4-the-order-button", "whi" "sk-and-bowl-set-of-3-for-the-bakery.png",
]


@pytest.mark.parametrize("name", WORDY)
def test_a_name_made_of_words_and_short_numbers_is_not_a_key(name):
    assert scan.check_text("a.md", f"See {name} today\n{name}\n") == ()


@pytest.mark.parametrize("body", [
    "lamps-for-the-office-20245-part", "lamps-for-the-office-part3-white", "lamps-for-the-Office-2024-part",
    "lamps_for-the-office-2024-part-3", "lamps-for-the-office--2024-part",
])
def test_one_part_that_is_no_word_and_no_short_number_makes_it_a_key(body):
    assert [one.kind for one in scan.check_text("a.md", "de" "sk-" + body)] == ["key"]


# ── and a body with no digit (brief 394) ──


@pytest.mark.parametrize("body", [
    "lamps-and-chairs-for-the-office", "Lamps-And-Chairs-For-The-Office", "LAMPS-AND-CHAIRS-FOR-THE-OFFICE",
    "lamps-And-CHAIRS-for-A-new-Office", "internationalisationtests",
])
def test_words_with_no_digit_are_a_name(body):
    assert scan.check_text("a.md", "de" "sk-" + body) == ()


@pytest.mark.parametrize("body", [
    "lamps-and-chaIrs-for-the-office", "lamps-and-CHairs-for-the-office", "lamps_and_chairs_for_the_office",
    "lamps-and--chairs-for-the-office", "lamps-and-chairs-for-the-office-", "internationalisationTests",
])
def test_a_body_with_no_digit_that_is_not_words_is_a_key(body):
    assert [one.kind for one in scan.check_text("a.md", "de" "sk-" + body)] == ["key"]


def test_a_made_up_key_that_happens_to_hold_no_digit_is_found():
    import random

    sure, letters = random.Random(394), string.ascii_letters
    keys = ["sk-" + "".join(sure.choice(letters) for _ in range(20)) for _ in range(900)]
    found = {one.line for one in scan.check_text("a.md", "\n".join(keys)) if one.kind == "key"}
    assert found == set(range(1, len(keys) + 1))


def test_every_made_up_key_of_every_form_is_still_found_after_a_letter_and_after_an_escape():
    """2,000 keys, the same in each run. Each holds a digit: a body with none was let through before this rule too."""
    import random

    sure, hexes, urlsafe = random.Random(388), "0123456789abcdef", ALNUM + "-_"
    forms = [("", ALNUM, 20), ("", ALNUM, 48), ("", hexes, 32), ("proj-", urlsafe, 48), ("proj-", urlsafe, 156),
             ("svcacct-", urlsafe, 120), ("admin-", urlsafe, 120), ("None-", ALNUM, 48), ("or-v1-", hexes, 64),
             ("ant-api03-", urlsafe, 95), ("ant-admin01-", urlsafe, 95), ("lf-", hexes, 32)]
    keys = []
    while len(keys) < 2000:
        head, letters, length = forms[len(keys) % len(forms)]
        body = "".join(sure.choice(letters) for _ in range(length))
        if any(one.isdigit() for one in body):
            keys.append("sk-" + head + body)
    for before in ("", " ", "x", "de", "\\n", "%3D", "\\u003d"):
        found = set()
        for some in range(0, len(keys), 500):  # fewer at a time than one check lists
            text = "\n".join(before + key for key in keys[some:some + 500])
            found |= {some + one.line - 1 for one in scan.check_text("a.md", text) if one.kind in ("key", "sign-in")}
        assert found == set(range(len(keys))), before
