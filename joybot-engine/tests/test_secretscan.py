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


def test_a_whole_png_passes_and_one_with_anything_after_its_end_is_refused(tmp_path):
    write(tmp_path, "good.png", a_png())
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "bad.png", a_png() + b"more")
    assert {(f.path, f.kind) for f in scan.pack(tmp_path).findings} == {("bad.png", "unreadable")}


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


def test_a_jpeg_with_anything_after_its_end_is_refused(tmp_path):
    write(tmp_path, "a.jpg", a_jpeg() + b"PK\x03\x04hidden")
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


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
    write(tmp_path, "tool.exe", b"MZ\x90\x00" + os.urandom(200))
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
    "pdf",
    [
        a_pdf_with(b"/Filter /FlateDecode", zlib.compress(b"hello"), end=b"\nendobj\n"),  # no end to the stream
        a_pdf_with(b"/Filter 5 0 R", zlib.compress(b"hello")),  # a filter that cannot be read here
        a_pdf_with(b"/Filter /LZWDecode", b"\x80\x0b"),  # a filter Joyfillia does not open
        a_pdf_with(b"/Length 999 /Filter /FlateDecode", zlib.compress(b"hello")),  # a length that is not the stream's
    ],
)
def test_a_pdf_stream_that_cannot_be_read_to_its_end_is_refused(tmp_path, pdf):
    write(tmp_path, "a.pdf", pdf)
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"unreadable"} and packed.data is None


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


def test_a_png_with_a_chunk_joyfillia_does_not_know_is_refused(tmp_path):
    key = a_key()
    write(tmp_path, "a.png", a_png([chunk(b"prVt", zlib.compress(key.encode()))]))
    packed = scan.pack(tmp_path)
    assert {f.kind for f in packed.findings} == {"unreadable"}


def test_a_key_in_an_animated_pngs_frame_is_found(tmp_path):
    key = a_key()
    frame = chunk(b"fcTL", b"\0" * 26) + chunk(b"fdAT", b"\0\0\0\1" + zlib.compress(key.encode()))
    write(tmp_path, "a.png", a_png([chunk(b"acTL", b"\0\0\0\1\0\0\0\0")])[:-12] + frame + chunk(b"IEND", b""))
    packed = scan.pack(tmp_path)
    assert "key" in kinds(packed) and key not in everything_said(packed)


def test_a_zip_with_bytes_its_list_does_not_name_is_refused(tmp_path):
    archive = a_zip({"a.txt": "hi"})
    start = archive.index(b"PK\x01\x02")
    hidden = zlib.compress(a_key().encode())
    patched = archive[:start] + hidden + archive[start:]
    # move the list's place on by the bytes put in, so the zip still opens
    end = patched.rindex(b"PK\x05\x06")
    offset = struct.unpack("<I", patched[end + 16:end + 20])[0] + len(hidden)
    patched = patched[:end + 16] + struct.pack("<I", offset) + patched[end + 20:]
    write(tmp_path, "a.zip", patched)
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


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


def test_a_file_named_like_a_pdf_or_a_picture_that_is_not_one_is_refused(tmp_path):
    write(tmp_path, "a.pdf", "just words\n")
    write(tmp_path, "b.png", "just words\n")
    write(tmp_path, "c.jpg", a_png())
    packed = scan.pack(tmp_path)
    assert {(f.path, f.kind) for f in packed.findings} == {("a.pdf", "unreadable"), ("b.png", "unreadable"), ("c.jpg", "unreadable")}


@pytest.mark.parametrize(
    "dictionary",
    [
        b"/Fi#6Cter /FlateDecode",  # a name written with #, which a reader decodes
        b"/Filter /FlateDecode /DecodeParms << /Pre#64ictor 12 >>",  # # in an inner dictionary
        b"/Filter /RunLengthDecode",  # a filter Joyfillia does not open
        b"/Filter /JPXDecode",
        b"/Filter /Crypt",
        b"/Filter [ /FlateDecode",  # a dictionary that does not read to its end
        b"/Filter",
        b"5 /Filter /FlateDecode",
        b"/Filter [ /FlateDecode 5 ]",
    ],
)
def test_a_pdf_stream_dictionary_that_is_not_read_to_its_end_refuses_the_file(tmp_path, dictionary):
    write(tmp_path, "a.pdf", a_pdf_with(dictionary, zlib.compress(a_key().encode())))
    packed = scan.pack(tmp_path)
    assert "unreadable" in kinds(packed) and packed.data is None


def test_a_pdf_picture_stream_is_walked_to_its_end(tmp_path):
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /DCTDecode", a_jpeg()))
    assert scan.pack(tmp_path).findings == ()
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /DCTDecode", a_jpeg() + b"more"))
    assert "unreadable" in kinds(scan.pack(tmp_path))


def test_a_picture_segment_joyfillia_does_not_know_refuses_it(tmp_path):
    jpeg = a_jpeg()
    write(tmp_path, "a.jpg", jpeg[:2] + b"\xff\xc8\x00\x04ab" + jpeg[2:])  # a segment kind kept for later use
    gif = a_gif()
    write(tmp_path, "b.gif", gif[:19] + b"\x21\x77\x03abc\x00" + gif[19:])  # an extension of an unknown kind
    webp = b"WEBP" + b"ZZZZ" + struct.pack("<I", 4) + b"abcd"
    write(tmp_path, "c.webp", b"RIFF" + struct.pack("<I", len(webp)) + webp)
    packed = scan.pack(tmp_path)
    assert {(f.path, f.kind) for f in packed.findings} == {("a.jpg", "unreadable"), ("b.gif", "unreadable"), ("c.webp", "unreadable")}


def test_a_second_compressed_stream_after_a_pngs_pixels_refuses_it(tmp_path):
    rows = b"".join(b"\x00" + b"\x10\x20\x30" * 4 for _ in range(4))
    png = a_png()
    idat = png.index(b"IDAT") - 4
    end = png.index(b"IEND") - 4
    two = chunk(b"IDAT", zlib.compress(rows) + zlib.compress(a_key().encode()))
    write(tmp_path, "a.png", png[:idat] + two + png[end:])
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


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


def test_a_pdf_stream_dictionary_longer_than_any_real_one_refuses_the_file(tmp_path):
    write(tmp_path, "a.pdf", a_pdf_with(b"/Filter /FlateDecode " + b"/A 1 " * (scan.MOST_DICTIONARY // 5 + 1), zlib.compress(b"hi")))
    assert {f.kind for f in scan.pack(tmp_path).findings} == {"unreadable"}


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
