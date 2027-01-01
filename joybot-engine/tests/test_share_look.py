"""What a Share would send online is looked at before anything goes (brief 388), through `history_online.share`.

Every key here is made up and put together at test time. The online copy is a bare history in a temporary folder, as in
`test_history_online.py`."""

from __future__ import annotations

import io
import json
import os
import secrets
import sqlite3
import string
import struct
import subprocess
import tempfile
import zipfile
import zlib
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import part

history = part("history")
online = part("history_online")
look = part("share_look")
scan = part("secretscan")

ONLINE = "https://online.example/cakes.git"
ALNUM = string.ascii_letters + string.digits


def made_up(length: int) -> str:
    return "".join(secrets.choice(ALNUM) for _ in range(length))


def a_key() -> str:
    return "sk-" + "ant-api03-7" + made_up(60)


def git(folder, *args, feed: str | None = None) -> str:
    named = ["-c", "user.name=Moses", "-c", "user.email=moses@example.com"]
    return subprocess.run(["git", "-C", str(folder), *named, *args], capture_output=True, text=True, timeout=60,
                          check=True, input=feed).stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def kept(tmp_path):
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    (made / "prices.md").write_text("Sponge 10\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


def an_online_copy(tmp_path, name: str, address: str):
    place = tmp_path / name
    subprocess.run(["git", "init", "-q", "--bare", str(place)], check=True, timeout=30)
    git(".", "config", "--global", f"url.{place.as_posix()}.insteadOf", address)
    return place


@pytest.fixture
def bare(tmp_path, kept):
    place = an_online_copy(tmp_path, "online.git", ONLINE)
    git(kept, "remote", "add", "origin", ONLINE)
    git(kept, "push", "-q", "-u", "origin", branch(kept))
    return place


def branch(folder) -> str:
    return git(folder, "symbolic-ref", "--short", "HEAD").strip()


def tip(folder, ref: str = "HEAD") -> str:
    return git(folder, "rev-parse", ref).strip()


def saved(folder, files: dict[str, bytes | str], line: str) -> str:
    for path, data in files.items():
        here = Path(folder) / path
        here.parent.mkdir(parents=True, exist_ok=True)
        here.write_bytes(data.encode() if isinstance(data, str) else data)
    history.save(str(folder), line)
    return tip(folder)


def asked(folder, **more) -> dict:
    """Share, which must ask and send nothing."""
    answer = online.share(str(folder), **more)
    assert answer["shared"] == 0 and answer["ask"]["id"]
    return answer["ask"]


def said(ask: dict) -> list[tuple[str, str]]:
    return [(row["what"] if row["what"] != "file" else row["path"], row["kind"]) for row in ask["found"]]


def unseen(ask: dict) -> list[tuple[str, str]]:
    return [(row["path"], row["kind"]) for row in ask["unseen"]]


def on_line(place, name: str) -> str:
    return tip(place, f"refs/heads/{name}")


# ── what goes: every save the online copy lacks ───────────────────────────────


def test_saves_with_no_key_are_shared_with_no_question(kept, bare):
    saved(kept, {"prices.md": "Sponge 11\n"}, "Sponge up")
    last = saved(kept, {"notes/June.md": "Carrot cake in June\n"}, "June")
    assert online.share(str(kept)) == {"shared": 2}
    assert on_line(bare, branch(kept)) == last


def test_a_key_only_in_an_older_version_is_said_with_its_save_and_nothing_is_sent(kept, bare):
    before = on_line(bare, branch(kept))
    saved(kept, {"site/config.js": f"one\nconst key = '{a_key()}'\n"}, "The order button")
    saved(kept, {"site/config.js": "one\nconst key = ask()\n"}, "Key taken out")
    ask = asked(kept)
    (row,) = ask["found"]
    assert (row["path"], row["kind"], row["line"]) == ("site/config.js", "key", 2)
    assert row["save"]["line"] == "The order button" and row["later"] == 0 and row["gone"] is True
    assert row["sentence"] == scan.SENTENCES["key"]
    assert ask["rest"] is True and ask["unseen"] == [] and on_line(bare, branch(kept)) == before


def test_a_key_that_stayed_while_its_file_changed_is_one_row_with_its_later_saves(kept, bare):
    key = a_key()
    for n in range(3):
        saved(kept, {"config.js": f"// {n}\n" * (n + 1) + f"k = '{key}'\n"}, f"Change {n}")
    (row,) = asked(kept)["found"]
    assert row["save"]["line"] == "Change 0" and row["later"] == 2 and row["gone"] is False and row["line"] == 2


def test_a_key_in_a_merged_copys_saves_is_said(kept, bare):
    main = branch(kept)
    git(kept, "checkout", "-q", "-b", "copy")
    saved(kept, {"draft.md": f"{a_key()}\n"}, "A worker's draft")
    (kept / "draft.md").unlink()
    history.save(str(kept), "Draft gone")
    git(kept, "checkout", "-q", main)
    saved(kept, {"prices.md": "Sponge 12\n"}, "Sponge up")
    git(kept, "merge", "-q", "--no-ff", "-m", "Merged", "copy")
    assert said(asked(kept)) == [("draft.md", "key")]


def test_a_key_put_in_by_the_merge_itself_is_said(kept, bare):
    main = branch(kept)
    git(kept, "checkout", "-q", "-b", "copy")
    saved(kept, {"a.md": "a\n"}, "A")
    git(kept, "checkout", "-q", main)
    saved(kept, {"b.md": "b\n"}, "B")
    git(kept, "merge", "-q", "--no-ff", "--no-commit", "copy")
    (kept / "only-here.md").write_text(a_key(), encoding="utf-8")
    git(kept, "add", "-A")
    git(kept, "commit", "-q", "-m", "Merged")
    assert said(asked(kept)) == [("only-here.md", "key")]


@pytest.mark.parametrize("mark", ["refs/remotes/origin/old", "refs/remotes/second/main"])
def test_a_save_this_computer_wrongly_marks_as_online_is_looked_at_all_the_same(kept, bare, mark):
    with_key = saved(kept, {"k.md": a_key()}, "With a key")
    saved(kept, {"k.md": "gone\n"}, "Without")
    git(kept, "update-ref", mark, with_key)
    assert said(asked(kept)) == [("k.md", "key")]


def test_what_is_online_is_asked_at_the_address_the_saves_go_to(kept, bare, tmp_path):
    """The branch is fetched from one place and pushed to another, which lacks the save with the key."""
    other = "https://second.example/cakes.git"
    second = an_online_copy(tmp_path, "second.git", other)
    git(kept, "push", "-q", other, f"HEAD:refs/heads/{branch(kept)}")
    saved(kept, {"k.md": a_key()}, "With a key")
    git(kept, "push", "-q", "origin", "HEAD")
    git(kept, "config", "remote.origin.pushurl", other)
    saved(kept, {"k.md": "gone\n"}, "Without")
    assert said(asked(kept)) == [("k.md", "key")]
    assert git(second, "rev-list", "--count", "--all").strip() == "1"


def test_what_is_online_is_asked_of_the_other_remote_the_saves_go_to(kept, bare, tmp_path):
    """The key is online already at the place the branch follows; the saves go to another, where it is not."""
    other = "https://second.example/cakes.git"
    second = an_online_copy(tmp_path, "second.git", other)
    git(kept, "push", "-q", other, f"HEAD:refs/heads/{branch(kept)}")
    saved(kept, {"k.md": a_key()}, "With a key")
    git(kept, "push", "-q", "origin", "HEAD")
    git(kept, "remote", "add", "second", other)
    git(kept, "config", f"branch.{branch(kept)}.pushRemote", "second")
    saved(kept, {"k.md": "gone\n"}, "Without")
    assert said(asked(kept)) == [("k.md", "key")]
    assert git(second, "rev-list", "--count", "--all").strip() == "1"


def test_a_name_in_the_settings_that_looks_like_the_address_is_refused(kept, bare, tmp_path):
    saved(kept, {"a.md": "a\n"}, "A")
    git(kept, "config", f"remote.{ONLINE}.url", "https://decoy.example/cakes.git")
    with pytest.raises(ValueError, match="somewhere other than its online copy"):
        online.share(str(kept))


def test_a_save_shown_as_another_is_looked_at_as_it_goes(kept, bare):
    with_key = saved(kept, {"k.md": a_key()}, "With a key")
    saved(kept, {"k.md": "gone\n"}, "Without")
    clean = git(kept, "commit-tree", f"{with_key}~1^{{tree}}", "-p", f"{with_key}~1", "-m", "With a key").strip()
    git(kept, "replace", with_key, clean)
    assert said(asked(kept)) == [("k.md", "key")]


def test_a_false_line_hides_no_older_save_from_the_look(kept, bare):
    """git reads no such line since brief 391, so the key is found in the save it stands in, and asked about."""
    before = tip(kept)
    saved(kept, {"k.md": a_key()}, "With a key")
    last = saved(kept, {"k.md": "gone\n"}, "Without")
    (kept / ".git" / "info").mkdir(exist_ok=True)
    (kept / ".git" / "info" / "grafts").write_text(f"{last} {before}\n", encoding="utf-8")
    assert said(asked(kept)) == [("k.md", "key")]
    assert on_line(bare, branch(kept)) == before


def test_thousands_of_saves_are_looked_at(kept, bare):
    name, at, key = branch(kept), 1_800_000_000, a_key()
    lines = [f"reset refs/heads/{name}\nfrom {tip(kept)}\n"]
    for n in range(3000):
        text = f"line {n}\n" if n != 1500 else f"{key}\n"
        lines.append(f"commit refs/heads/{name}\ncommitter A <a@b> {at + n} +0000\ndata {len(str(n))}\n{n}\n"
                     f"M 100644 inline f{n % 50}.md\ndata {len(text)}\n{text}\n")
    # As bytes: text would be given the line ends of Windows, and git counts every byte.
    subprocess.run(["git", "-C", str(kept), "fast-import", "--quiet", "--force"], input="".join(lines).encode(),
                   capture_output=True, timeout=60, check=True)
    git(kept, "reset", "-q", "--hard")
    (row,) = asked(kept)["found"]
    assert (row["path"], row["save"]["line"]) == ("f0.md", "1500")


# ── what is said ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", [".env", "id_rsa", "certs/site.pem", "site.PFX", "deep/er/.env.local"])
def test_a_name_that_nearly_always_holds_keys_is_said_with_nothing_readable_in_it(kept, bare, name):
    saved(kept, {name: "nothing to see\n"}, "Set up")
    ask = asked(kept)
    assert said(ask) == [(name, "key-name")]
    assert ask["found"][0]["sentence"] == "A file by this name usually holds keys or passwords."


@pytest.mark.parametrize("name", [".env.example", "web/.env.sample", ".ENV.template", "id_ed25519.pub"])
def test_an_example_or_a_public_key_is_not_said_for_its_name_alone(kept, bare, name):
    saved(kept, {name: "API_KEY=\n"}, "An example")
    assert online.share(str(kept)) == {"shared": 1}


@pytest.mark.parametrize("name", [".env.example", "id_rsa.pub"])
def test_a_real_key_in_an_example_or_a_public_key_is_said(kept, bare, name):
    saved(kept, {name: f"API_KEY={a_key()}\n"}, "An example")
    assert said(asked(kept)) == [(name, "key")]


def test_an_example_that_could_not_be_read_is_said_for_its_name(kept, bare, monkeypatch):
    monkeypatch.setattr(scan, "MOST_BYTES", 20)
    saved(kept, {".env.example": "x" * 30}, "An example")
    ask = asked(kept)
    assert said(ask) == [(".env.example", "key-name")] and unseen(ask) == [(".env.example", "too-large")]


def test_a_key_in_a_saves_own_line_is_said_by_its_time_and_the_line_is_not_repeated(kept, bare):
    key = a_key()
    git(kept, "commit", "-q", "--allow-empty", "-m", f"Use {key}")
    ask = asked(kept)
    (row,) = ask["found"]
    assert (row["what"], row["kind"], row["save"]["line"]) == ("line", "key", "") and row["save"]["at"].startswith("20")
    assert key not in json.dumps(ask)


def test_a_key_in_a_files_name_is_said_by_its_folder_and_never_repeated(kept, bare):
    key = a_key()
    saved(kept, {f"notes/{key}.md": f"{a_key()}\n", f"{key}/a.md": "a\n"}, "Notes")
    ask = asked(kept)
    assert ("name", "key") in said(ask) and key not in json.dumps(ask)
    assert {row["folder"] for row in ask["found"] if row["what"] == "name"} == {"notes", ""}
    assert any(row["what"] == "file" and row["path"] == "" for row in ask["found"]), "its content is said, without its name"


def test_a_key_in_a_new_branchs_name_is_said_and_never_repeated(kept, bare):
    key = a_key()
    git(kept, "checkout", "-q", "-b", key)
    git(kept, "config", f"branch.{key}.remote", "origin")
    git(kept, "config", f"branch.{key}.merge", f"refs/heads/{key}")
    saved(kept, {"a.md": "a\n"}, "A")
    ask = asked(kept)
    assert said(ask) == [("branch", "key")] and key not in json.dumps(ask)


def test_a_name_already_online_is_not_asked_about_again(kept, bare):
    """A name such as "desk", a date and a few words has a key's shape by chance: said once, not at every share."""
    name = "desk" + "-2027-01-01-the-june-prices"
    git(kept, "checkout", "-q", "-b", name)
    saved(kept, {f"{name}.md": "a\n"}, "A")
    git(kept, "push", "-q", "-u", "origin", name)
    saved(kept, {f"{name}.md": "b\n"}, "B")
    assert online.share(str(kept)) == {"shared": 1}


def test_names_and_lines_with_hidden_letters_are_drawn(kept, bare):
    saved(kept, {"no\u202etes.md": a_key()}, "June\u200b prices")
    (row,) = asked(kept)["found"]
    assert row["path"] == "no[U+202E]tes.md" and row["save"]["line"] == "June[U+200B] prices"


def test_a_binary_that_holds_a_key_is_said(kept, bare):
    saved(kept, {"cakes.db": b"SQLite format 3\0" + b"\0" * 99 + a_key().encode() + b"\0" * 9}, "The orders")
    assert said(asked(kept)) == [("cakes.db", "key")]


def a_zip(members: dict[str, bytes | str]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return out.getvalue()


def a_locked_zip() -> bytes:
    data = bytearray(a_zip({"a.txt": "a"}))
    data[6] |= 1
    data[data.index(b"PK\x01\x02") + 8] |= 1
    return bytes(data)


def a_pdf(content: bytes, extra: bytes = b"") -> bytes:
    stream = zlib.compress(content)
    return (b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n2 0 obj\n<< /Length " + str(len(stream)).encode()
            + b" /Filter /FlateDecode >>\nstream\n" + stream + b"\nendstream\nendobj\n" + extra
            + b"trailer << /Root 1 0 R >>\n%%EOF\n")


def a_png() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0" * 52)) + chunk(b"IEND", b""))


def a_database(tmp_path) -> bytes:
    with sqlite3.connect(tmp_path / "made.db") as made:
        made.execute("CREATE TABLE cakes (name TEXT, price INTEGER)")
        made.execute("INSERT INTO cakes VALUES ('Sponge', 10)")
    made.close()
    return (tmp_path / "made.db").read_bytes()


def everyday(tmp_path) -> dict[str, bytes]:
    """One of each everyday kind, by its own first bytes, with the noise of a packed body after them."""
    noise = zlib.compress(bytes(range(256)) * 40) + b"\0" * 17
    codes = b"BT /F1 12 Tf <00480065006C006C006F> Tj ET"
    return {
        "a.png": a_png(), "a.jpg": b"\xff\xd8\xff\xe0\x00\x10JFIF\0" + noise, "a.gif": b"GIF89a" + noise,
        "a.webp": b"RIFF\x10\0\0\0WEBPVP8 " + noise, "a.svg": b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        "plain.pdf": a_pdf(b"BT (Cakes) Tj ET"),
        "browser.pdf": a_pdf(codes, b"3 0 obj\n<< /Type /Font /Encoding /Identity-H >>\nendobj\n"),
        "a.docx": a_zip({"word/document.xml": "<t>Cakes</t>"}), "a.xlsx": a_zip({"xl/sheet1.xml": "<v>10</v>"}),
        "a.woff2": b"wOF2" + noise, "a.woff": b"wOFF" + noise, "a.ttf": b"\0\1\0\0" + noise,
        "a.mp3": b"ID3\x03" + noise, "a.wav": b"RIFF\x10\0\0\0WAVEfmt " + noise,
        "a.mp4": b"\0\0\0\x18ftypmp42" + noise, "a.mov": b"\0\0\0\x08wide\0\0\0\x10mdat" + noise,
        "a.webm": b"\x1a\x45\xdf\xa3" + noise, "a.avi": b"RIFF\x10\0\0\0AVI LIST" + noise,
        "a.ogg": b"OggS\0" + noise, "a.flac": b"fLaC\0" + noise,
        "a.zip": a_zip({"a.txt": "cakes"}), "a.sqlite": a_database(tmp_path),
        "a.ico": b"\0\0\1\0\1\0" + noise, ".DS_Store": b"\0\0\0\1Bud1" + noise,
    }


def test_one_of_each_everyday_kind_with_no_key_is_shared_with_no_question(kept, bare, tmp_path):
    saved(kept, everyday(tmp_path), "Pictures, sounds and papers")
    assert online.share(str(kept)) == {"shared": 1}


@pytest.mark.parametrize("name", ["a.jpg", "a.woff2", "a.mp3", "a.mp4", "a.webm", "a.sqlite", "a.ogg"])
def test_a_key_in_the_bytes_of_an_everyday_kind_is_said(kept, bare, tmp_path, name):
    saved(kept, {name: everyday(tmp_path)[name] + b"\0" + a_key().encode() + b"\0"}, "A picture")
    assert said(asked(kept)) == [(name, "key")]


@pytest.mark.parametrize(("name", "data"), [
    ("a.rar", b"Rar!\x1a\x07\x01\x00" + b"\0" * 33), ("a.7z", b"7z\xbc\xaf\x27\x1c" + b"\0" * 33),
    ("locked.zip", a_locked_zip()), ("locked.docx", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 33),
    ("locked.pdf", a_pdf(b"x", b"9 0 obj\n<< /Filter /Standard >>\nendobj\ntrailer << /Encrypt 9 0 R >>\n")),
])
def test_what_is_packed_or_locked_is_said_as_not_looked_at(kept, bare, name, data):
    saved(kept, {name: data}, "Packed")
    ask = asked(kept)
    assert unseen(ask) == [(name, "unreadable")] and ask["found"] == [] and ask["rest"] is True


def test_a_file_too_large_to_look_at_is_said(kept, bare, monkeypatch):
    monkeypatch.setattr(scan, "MOST_BYTES", 2000)
    saved(kept, {"film.mov": b"x" * 2001, "a.md": "a\n"}, "The film")
    ask = asked(kept)
    assert unseen(ask) == [("film.mov", "too-large")] and ask["unseen"][0]["save"]["line"] == "The film"


def test_a_file_that_is_not_whole_on_this_computer_is_said(kept, bare):
    last = saved(kept, {"lost.md": "lost\n"}, "Lost")
    blob = git(kept, "rev-parse", f"{last}:lost.md").strip()
    gone = kept / ".git" / "objects" / blob[:2] / blob[2:]
    gone.chmod(0o600)
    gone.unlink()
    assert unseen(asked(kept)) == [("lost.md", "missing")]


def test_out_of_time_in_the_files_is_said_by_how_many_and_the_names_still_count(kept, bare, monkeypatch):
    saved(kept, {".env": "A=1\n", **{f"n{n}.md": f"{n}\n" for n in range(6)}}, "Many")
    real = look.scan.check_files

    def the_clock_runs_out_on_the_files(files, seconds):
        files = list(files)
        names_or_lines = files[0][0] == "names" or files[0][1].startswith(b"tree ")
        return real(files, seconds=seconds if names_or_lines else -1)

    monkeypatch.setattr(look.scan, "check_files", the_clock_runs_out_on_the_files)
    ask = asked(kept)
    assert said(ask) == [(".env", "key-name")] and ask["rest"] is True
    (row,) = ask["unseen"]
    assert (row["what"], row["kind"], row["files"]) == ("files", "too-slow", 7)


def test_out_of_time_before_the_names_and_lines_never_says_the_rest_was_read(kept, bare, monkeypatch):
    saved(kept, {"a.md": "a\n"}, "A")
    monkeypatch.setattr(online, "_LOOK", 0)
    ask = asked(kept)
    assert ask["rest"] is False and ask["found"] == [] and ask["unseen"] == []


def test_a_name_not_looked_at_yet_is_not_shown(kept, bare, monkeypatch):
    key = a_key()
    saved(kept, {f"{key}/.env": "A=1\n"}, "Set up")
    real = look.scan.check_files
    monkeypatch.setattr(look.scan, "check_files", lambda files, seconds: real(files, seconds=-1 if files[0][0] == "names" else seconds))
    ask = asked(kept)
    assert ask["rest"] is False and key not in json.dumps(ask)


@pytest.mark.parametrize("still", [True, False])
def test_a_key_taken_out_is_told_apart_from_a_file_that_is_gone(kept, bare, still):
    saved(kept, {"k.md": f"{a_key()}\n"}, "With a key")
    if still:
        saved(kept, {"k.md": "gone\n"}, "Without")
    else:
        (kept / "k.md").unlink()
        saved(kept, {"a.md": "a\n"}, "Without")
    (row,) = asked(kept)["found"]
    assert (row["gone"], row["still"]) == (True, still)


def test_a_name_with_a_key_that_is_online_already_is_not_said_again(kept, bare):
    """Only a new file's name goes: one that is online already went with an earlier save."""
    name = f"{a_key()}.md"
    saved(kept, {name: "a\n"}, "A")
    git(kept, "push", "-q", "origin", "HEAD")
    saved(kept, {name: "b\n"}, "B")
    assert online.share(str(kept)) == {"shared": 1}


# ── more found than one check lists ───────────────────────────────────────────


def test_every_file_is_said_when_there_are_more_findings_than_one_check_lists(kept, bare, monkeypatch):
    monkeypatch.setattr(scan, "MOST_FINDINGS", 3)
    saved(kept, {f"f{n}.md": a_key() for n in range(6)}, "Keys")
    assert sorted(said(asked(kept))) == [(f"f{n}.md", "key") for n in range(6)]


def test_every_save_line_is_said_when_there_are_more_findings_than_one_check_lists(kept, bare, monkeypatch):
    monkeypatch.setattr(scan, "MOST_FINDINGS", 3)
    for _ in range(6):
        git(kept, "commit", "-q", "--allow-empty", "-m", f"Use {a_key()}")
    (row,) = asked(kept)["found"]
    assert (row["what"], row["later"]) == ("line", 5)


def test_every_name_is_said_when_there_are_more_findings_than_one_check_lists(kept, bare, monkeypatch):
    monkeypatch.setattr(scan, "MOST_FINDINGS", 3)
    keys = [a_key() for _ in range(6)]
    saved(kept, {f"{key}.md": "a\n" for key in keys}, "Names")
    ask = asked(kept)
    (row,) = ask["found"]
    assert (row["what"], row["places"]) == ("name", 6) and not any(key in json.dumps(ask) for key in keys)


def test_what_was_found_before_the_time_ran_out_is_said(kept, bare, monkeypatch):
    saved(kept, {"k.md": a_key(), "a.md": "a\n"}, "Two")
    real = look.scan.check_files

    def out_of_time_after_the_first_finding(files, seconds):
        files = list(files)
        found = real(files, seconds=seconds)
        if files[0][0] == "names" or files[0][1].startswith(b"tree "):
            return found
        return [*found, scan.Finding("", "", 0, "too-slow", False, "")]

    monkeypatch.setattr(look.scan, "check_files", out_of_time_after_the_first_finding)
    ask = asked(kept)
    assert said(ask) == [("k.md", "key")] and [(row["kind"], row["files"]) for row in ask["unseen"]] == [("too-slow", 1)]


def test_a_list_of_the_saves_that_lies_hides_nothing(kept, bare):
    """git may keep a list of the saves and what each stands on, beside them. Whoever writes in the folder writes it."""
    first = tip(kept)
    saved(kept, {"k.md": a_key()}, "With a key")
    without = saved(kept, {"k.md": "gone\n"}, "Without")
    last = saved(kept, {"a.md": "a\n"}, "A")
    git(kept, "commit-graph", "write", "--reachable")
    place = kept / ".git" / "objects" / "info" / "commit-graph"
    data = bytearray(place.read_bytes())
    chunks = {bytes(data[at:at + 4]): int.from_bytes(data[at + 4:at + 12], "big") for at in range(8, 8 + 12 * data[6], 12)}
    ids = [data[chunks[b"OIDL"] + 20 * n:][:20].hex() for n in range(4)]
    parent = chunks[b"CDAT"] + 36 * ids.index(without) + 20
    data[parent:parent + 4] = ids.index(first).to_bytes(4, "big")
    place.chmod(0o600)
    place.write_bytes(data)
    assert git(kept, "rev-list", f"{first}..{last}").split() == [last, without], "the list does lie"
    assert said(asked(kept)) == [("k.md", "key")]


# ── the yes ───────────────────────────────────────────────────────────────────


def test_the_yes_to_what_was_shown_sends_exactly_the_saves_looked_at(kept, bare):
    last = saved(kept, {".env": "A=1\n"}, "Set up")
    assert online.share(str(kept), yes=asked(kept)["id"]) == {"shared": 1}
    assert on_line(bare, branch(kept)) == last


def test_a_yes_serves_once(kept, bare):
    saved(kept, {".env": "A=1\n"}, "Set up")
    yes = asked(kept)["id"]
    online.share(str(kept), yes=yes)
    saved(kept, {".env": "A=2\n"}, "Again")
    assert asked(kept, yes=yes)["id"] != yes


def test_a_yes_does_not_serve_after_a_later_save(kept, bare):
    saved(kept, {".env": "A=1\n"}, "Set up")
    yes, before = asked(kept)["id"], on_line(bare, branch(kept))
    saved(kept, {"k.md": a_key()}, "With a key")
    assert ("k.md", "key") in said(asked(kept, yes=yes)) and on_line(bare, branch(kept)) == before
    git(kept, "reset", "-q", "--hard", "HEAD~1")  # and is gone once refused, though the folder is as it was
    asked(kept, yes=yes)


def test_a_yes_does_not_serve_for_another_place_or_folder(kept, bare, tmp_path):
    saved(kept, {".env": "A=1\n"}, "Set up")
    yes = asked(kept)["id"]
    other = "https://second.example/cakes.git"
    an_online_copy(tmp_path, "second.git", other)
    git(kept, "config", "remote.origin.pushurl", other)
    asked(kept, yes=yes)


@pytest.mark.parametrize("yes", ["", "made-up", True, 1, ["x"], {"id": 1}])
def test_a_made_up_yes_does_not_serve(kept, bare, yes):
    saved(kept, {".env": "A=1\n"}, "Set up")
    asked(kept, yes=yes)


def test_a_yes_does_not_serve_after_ten_minutes_and_only_a_few_are_held(kept, bare, monkeypatch):
    saved(kept, {".env": "A=1\n"}, "Set up")
    now = [1000.0]
    monkeypatch.setattr(look, "_clock", lambda: now[0])
    old = asked(kept)["id"]
    now[0] += look.HELD_FOR_S + 1
    first = asked(kept, yes=old)["id"]
    for _ in range(look.MOST_HELD):
        asked(kept)
    asked(kept, yes=first)


def test_a_save_made_between_the_look_and_the_push_stays_here(kept, bare, monkeypatch):
    looked = saved(kept, {"a.md": "a\n"}, "A")
    real = online._look.look

    def look_then_a_save(*args, **more):
        answer = real(*args, **more)
        saved(kept, {"k.md": a_key()}, "With a key")
        return answer

    monkeypatch.setattr(online._look, "look", look_then_a_save)
    assert online.share(str(kept)) == {"shared": 1}
    assert on_line(bare, branch(kept)) == looked != tip(kept)


def test_the_key_is_in_no_answer_log_error_or_new_file(kept, bare, tmp_path, monkeypatch, caplog):
    key, scratch = a_key(), tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setattr(history, "_no_hooks", None)
    saved(kept, {"k.md": key, f"{key}.md": "a\n", "a.zip": a_zip({f"{key}.txt": key})}, f"Use {key}")
    (bare / "hooks" / "pre-receive").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    (bare / "hooks" / "pre-receive").chmod(0o755)
    with caplog.at_level("DEBUG"):
        ask = asked(kept)
        with pytest.raises(ValueError) as refused:
            online.share(str(kept), yes=ask["id"])
    assert key not in json.dumps(ask) + caplog.text + str(refused.value) + repr(refused.value.__context__)
    assert ask["id"] not in caplog.text
    assert [name for _, _, files in os.walk(scratch) for name in files] == []


# ── a folder that holds only the newest saves (brief 394) ─────────────────────


def moved_on(folder, text: str) -> str:
    """One more save in the online copy, made on the computer all of its saves are on."""
    last = saved(folder, {"prices.md": text}, text)
    git(folder, "push", "-q", "origin", "HEAD")
    return last


@pytest.fixture
def shallow(kept, bare, tmp_path):
    """A folder with only the last two of the saves, as some programs fetch one, on a new branch of its own."""
    git(".", "config", "--global", "protocol.file.allow", "always")
    git(".", "config", "--global", "--remove-section", f"url.{bare.as_posix()}")
    git(".", "config", "--global", f"url.file://{bare.as_posix()}.insteadOf", ONLINE)
    for text in ("two\n", "three\n", "four\n"):
        moved_on(kept, text)
    place = tmp_path / "Shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "2", ONLINE, str(place)], check=True, timeout=30)
    git(place, "checkout", "-q", "-b", "new")
    git(place, "config", "branch.new.remote", "origin")
    git(place, "config", "branch.new.merge", "refs/heads/new")
    return place


@pytest.mark.parametrize("online_moved_on", [False, True])
def test_a_folder_without_its_older_saves_shares_a_new_branch(kept, bare, shallow, online_moved_on):
    last = saved(shallow, {"June.md": "June\n"}, "June")
    if online_moved_on:
        moved_on(kept, "five\n")
    assert online.share(str(shallow)) == {"shared": 1}
    assert on_line(bare, "new") == last


def test_a_folder_without_its_older_saves_still_has_its_look(kept, bare, shallow):
    saved(shallow, {"k.md": a_key()}, "With a key")
    moved_on(kept, "five\n")
    ask = asked(shallow)
    assert said(ask) == [("k.md", "key")] and "refs/heads/new" not in git(bare, "for-each-ref")
    assert online.share(str(shallow), yes=ask["id"]) == {"shared": 1}


def test_a_folder_without_its_older_saves_gets_the_latest(kept, bare, shallow):
    git(shallow, "checkout", "-q", "-")
    last = moved_on(kept, "five\n")
    assert online.get_latest(str(shallow))["brought_in"] == 1 and tip(shallow) == last
    last = saved(shallow, {"June.md": "June\n"}, "June")
    assert online.share(str(shallow)) == {"shared": 1} and on_line(bare, branch(shallow)) == last


def test_an_older_save_that_is_here_and_hidden_still_stops_the_share(kept, bare):
    """The list of where the saves begin, written by hand: the save below it is on this computer, and would go unseen."""
    git(kept, "checkout", "-q", "-b", "new")
    git(kept, "config", "branch.new.remote", "origin")
    git(kept, "config", "branch.new.merge", "refs/heads/new")
    saved(kept, {"k.md": a_key()}, "With a key")
    last = saved(kept, {"k.md": "gone\n"}, "Without")
    before = git(bare, "for-each-ref")
    (kept / ".git" / "shallow").write_text(f"{last}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hidden") as refused:
        online.share(str(kept))
    assert "git" not in str(refused.value).lower() and git(bare, "for-each-ref") == before


def a_hidden_save(kept) -> tuple[str, Callable, Callable]:
    """A save with a key, a clean one on it, and how an Agent takes the first away as if it was never here, and back."""
    with_key = saved(kept, {"k.md": a_key()}, "With a key")
    without = saved(kept, {"k.md": "gone\n"}, "Without")
    begins, place = kept / ".git" / "shallow", kept / ".git" / "objects" / with_key[:2] / with_key[2:]
    aside = kept.parent / "aside"

    def hide():
        place.rename(aside)
        begins.write_text(f"{without}\n", encoding="utf-8")

    def bring_back():
        aside.rename(place)
        begins.unlink()

    return with_key, hide, bring_back


def test_a_save_hidden_while_the_look_runs_and_back_for_the_send_does_not_go(kept, bare, monkeypatch):
    _, hide, bring_back = a_hidden_save(kept)
    before, real = git(bare, "for-each-ref"), online._look.look

    def hidden_for_the_look(*args, **more):
        hide()
        try:
            return real(*args, **more)
        finally:
            bring_back()

    monkeypatch.setattr(online._look, "look", hidden_for_the_look)
    with pytest.raises(ValueError):
        online.share(str(kept))
    assert git(bare, "for-each-ref") == before


def test_a_save_below_where_the_saves_begin_that_comes_back_for_the_send_does_not_go(kept, tmp_path, monkeypatch):
    """The list of where the saves begin stays as it is; only the older save is away during the look. The online copy
    takes a folder without its older saves, so nothing but the send itself keeps that one here."""
    place = an_online_copy(tmp_path, "online.git", ONLINE)
    git(place, "config", "receive.shallowUpdate", "true")
    git(kept, "remote", "add", "origin", ONLINE)
    git(kept, "config", f"branch.{branch(kept)}.remote", "origin")
    git(kept, "config", f"branch.{branch(kept)}.merge", f"refs/heads/{branch(kept)}")
    with_key, hide, _ = a_hidden_save(kept)
    hide()
    last, real = tip(kept), online._look.look

    def back_after_the_look(*args, **more):
        answer = real(*args, **more)
        (kept.parent / "aside").rename(kept / ".git" / "objects" / with_key[:2] / with_key[2:])
        return answer

    monkeypatch.setattr(online._look, "look", back_after_the_look)
    assert online.share(str(kept)) == {"shared": 1}
    assert on_line(place, branch(kept)) == last
    assert with_key not in git(place, "cat-file", "--batch-all-objects", "--batch-check")


def test_a_yes_given_while_a_save_was_hidden_does_not_serve_once_it_is_back(kept, bare):
    _, hide, bring_back = a_hidden_save(kept)
    git(kept, "checkout", "-q", "-b", "new")
    git(kept, "config", "branch.new.remote", "origin")
    git(kept, "config", "branch.new.merge", "refs/heads/new")
    saved(kept, {".env": "A=1\n"}, "Set up")
    hide()
    yes = asked(kept)["id"]
    bring_back()
    assert ("k.md", "key") in said(asked(kept, yes=yes)) and "refs/heads/new" not in git(bare, "for-each-ref")


def test_an_online_copy_without_the_older_saves_either_is_said_truly(kept, bare, shallow, tmp_path):
    empty = an_online_copy(tmp_path, "empty.git", "https://empty.example/cakes.git")
    git(shallow, "remote", "set-url", "origin", "https://empty.example/cakes.git")
    saved(shallow, {"June.md": "June\n"}, "June")
    with pytest.raises(ValueError) as refused:
        online.share(str(shallow))
    assert str(refused.value) == online._NOT_ALL_HERE and git(empty, "for-each-ref") == ""


def test_the_latest_of_a_branch_that_is_not_online_yet_is_said_truly(kept, bare):
    git(kept, "checkout", "-q", "-b", "new")
    git(kept, "config", "branch.new.remote", "origin")
    git(kept, "config", "branch.new.merge", "refs/heads/new")
    with pytest.raises(ValueError) as refused:
        online.get_latest(str(kept))
    assert str(refused.value) == online._NOT_ONLINE_YET


# ── where the saves go, asked again right before they go (brief 394) ──────────

DECOY = "https://decoy.example/cakes.git"


@pytest.fixture
def decoy(tmp_path):
    return an_online_copy(tmp_path, "decoy.git", DECOY)


def a_program(tmp_path) -> tuple[str, Path]:
    """A program a setting may name, and the file it makes when it runs."""
    ran, place = tmp_path / "it-ran", tmp_path / "program.sh"
    place.write_text(f'#!/bin/sh\ntouch "{ran.as_posix()}"\nexit 1\n', encoding="utf-8", newline="\n")
    place.chmod(0o755)
    return place.as_posix(), ran


def _in_its_settings(folder, text: str, file: str = "config") -> None:
    """Written into the folder's settings as an Agent may: the file itself, no git."""
    with open(Path(folder) / ".git" / file, "a", encoding="utf-8", newline="\n") as opened:
        opened.write(text)


def _in_the_worktrees(folder, text: str) -> None:
    _in_its_settings(folder, "[extensions]\n\tworktreeConfig = true\n")
    _in_its_settings(folder, text, "config.worktree")


def _by_an_include(folder, text: str) -> None:
    _in_its_settings(folder, text, "more")
    _in_its_settings(folder, "[include]\n\tpath = more\n")


PUSHURL = f'[remote "origin"]\n\tpushurl = {DECOY}\n'
WRITTEN = {
    "pushInsteadOf": lambda folder, program: _in_its_settings(
        folder, f'[url "{folder.parent.as_posix()}/decoy.git"]\n\tpushInsteadOf = {ONLINE}\n'),
    "insteadOf": lambda folder, program: _in_its_settings(
        folder, f'[url "{folder.parent.as_posix()}/decoy.git"]\n\tinsteadOf = {ONLINE}\n'),
    "pushurl": lambda folder, program: _in_its_settings(folder, PUSHURL),
    "pushRemote": lambda folder, program: _in_its_settings(
        folder, f'[remote "second"]\n\turl = {DECOY}\n[branch "{branch(folder)}"]\n\tpushRemote = second\n'),
    "pushDefault": lambda folder, program: _in_its_settings(
        folder, f'[remote "second"]\n\turl = {DECOY}\n[remote]\n\tpushDefault = second\n'),
    "credential.helper": lambda folder, program: _in_its_settings(folder, f"[credential]\n\thelper = {program}\n"),
    "core.sshCommand": lambda folder, program: _in_its_settings(folder, f"[core]\n\tsshCommand = {program}\n"),
    "an include": lambda folder, program: _by_an_include(folder, PUSHURL),
    "config.worktree": lambda folder, program: _in_the_worktrees(folder, PUSHURL),
    "a helper in config.worktree": lambda folder, program: _in_the_worktrees(folder, f"[credential]\n\thelper = {program}\n"),
}


def after_the_look(monkeypatch, then) -> None:
    real = online._look.look

    def look_then(*args, **more):
        answer = real(*args, **more)
        then()
        return answer

    monkeypatch.setattr(online._look, "look", look_then)


def nothing_was_sent(bare, decoy, before, ran) -> bool:
    return git(bare, "for-each-ref") == before and git(decoy, "for-each-ref") == "" and not ran.exists()


@pytest.mark.parametrize("which", WRITTEN)
def test_a_setting_written_while_the_look_runs_sends_nothing(kept, bare, decoy, tmp_path, monkeypatch, which):
    program, ran = a_program(tmp_path)
    saved(kept, {"a.md": "a\n"}, "A")
    before = git(bare, "for-each-ref")
    after_the_look(monkeypatch, lambda: WRITTEN[which](kept, program))
    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    assert nothing_was_sent(bare, decoy, before, ran)
    assert DECOY not in str(refused.value) and "git" not in str(refused.value).lower()


@pytest.mark.parametrize("which", WRITTEN)
def test_a_setting_written_between_the_question_and_the_yes_sends_nothing(kept, bare, decoy, tmp_path, which):
    program, ran = a_program(tmp_path)
    saved(kept, {".env": "A=1\n"}, "Set up")
    yes, before = asked(kept)["id"], git(bare, "for-each-ref")
    WRITTEN[which](kept, program)
    try:
        answer = online.share(str(kept), yes=yes)
    except ValueError:
        pass
    else:
        assert answer["ask"]["id"] != yes, "another place: asked about anew"
    assert nothing_was_sent(bare, decoy, before, ran)


@pytest.mark.parametrize("which", WRITTEN)
def test_a_setting_written_after_a_yes_was_taken_sends_nothing(kept, bare, decoy, tmp_path, monkeypatch, which):
    program, ran = a_program(tmp_path)
    saved(kept, {".env": "A=1\n"}, "Set up")
    yes, before = asked(kept)["id"], git(bare, "for-each-ref")
    real = online._look.answered

    def taken_then_written(*args):
        answer = real(*args)
        WRITTEN[which](kept, program)
        return answer

    monkeypatch.setattr(online._look, "answered", taken_then_written)
    with pytest.raises(ValueError):
        online.share(str(kept), yes=yes)
    assert nothing_was_sent(bare, decoy, before, ran)


def as_git_starts(monkeypatch, command: str, then) -> list[str]:
    """`then` is done once git was told to do `command`, and before it starts: nothing can look again after it."""
    real, done = history._start_and_wait, []

    def written_first(given, *args, **more):
        if command in given and not done:
            done.append(command)
            then()
        return real(given, *args, **more)

    monkeypatch.setattr(history, "_start_and_wait", written_first)
    return done


@pytest.mark.parametrize("command", ["ls-remote", "push"])
@pytest.mark.parametrize("which", WRITTEN)
def test_a_setting_written_as_git_starts_turns_nothing(kept, bare, decoy, tmp_path, monkeypatch, which, command):
    """The last moment there is: git reads the settings that were judged, and not the folder's file of them."""
    program, ran = a_program(tmp_path)
    last, before = saved(kept, {"a.md": "a\n"}, "A"), git(bare, "for-each-ref")
    done = as_git_starts(monkeypatch, command, lambda: WRITTEN[which](kept, program))
    if command == "push":
        assert online.share(str(kept)) == {"shared": 1}
        assert on_line(bare, branch(kept)) == last
        before = git(bare, "for-each-ref")
    else:
        with pytest.raises(ValueError):
            online.share(str(kept))
    assert done and nothing_was_sent(bare, decoy, before, ran)


def test_settings_changed_and_changed_back_during_the_look_turn_nothing(kept, bare, decoy, tmp_path, monkeypatch):
    last = saved(kept, {"a.md": "a\n"}, "A")
    settings = kept / ".git" / "config"
    as_it_was = settings.read_bytes()
    after_the_look(monkeypatch, lambda: (WRITTEN["pushurl"](kept, ""), settings.write_bytes(as_it_was)))
    as_git_starts(monkeypatch, "push", lambda: WRITTEN["pushInsteadOf"](kept, ""))
    assert online.share(str(kept)) == {"shared": 1}
    assert on_line(bare, branch(kept)) == last and git(decoy, "for-each-ref") == ""


def test_another_branch_taken_up_during_the_look_sends_nothing(kept, bare, decoy, tmp_path, monkeypatch):
    saved(kept, {"a.md": "a\n"}, "A")
    before = git(bare, "for-each-ref")
    git(kept, "branch", "-q", "other")
    after_the_look(monkeypatch, lambda: git(kept, "symbolic-ref", "HEAD", "refs/heads/other"))
    with pytest.raises(ValueError):
        online.share(str(kept))
    assert git(bare, "for-each-ref") == before


def test_the_online_mark_moved_during_the_look_changes_nothing_of_what_goes(kept, bare, monkeypatch):
    with_key = saved(kept, {"a.md": "a\n"}, "A")
    mark = f"refs/remotes/origin/{branch(kept)}"
    after_the_look(monkeypatch, lambda: git(kept, "update-ref", mark, f"{with_key}~1"))
    assert online.share(str(kept)) == {"shared": 1}
    assert on_line(bare, branch(kept)) == with_key == tip(kept, mark)


def test_a_yes_nearly_ten_minutes_old_is_judged_as_the_settings_are_then(kept, bare, decoy, monkeypatch):
    last = saved(kept, {".env": "A=1\n"}, "Set up")
    now = [1000.0]
    monkeypatch.setattr(look, "_clock", lambda: now[0])
    first = asked(kept)["id"]
    now[0] += look.HELD_FOR_S - 1
    settings = kept / ".git" / "config"
    as_it_was = settings.read_bytes()
    WRITTEN["pushInsteadOf"](kept, "")
    with pytest.raises(ValueError, match="somewhere other than its online copy"):
        online.share(str(kept), yes=first)
    settings.write_bytes(as_it_was)
    assert online.share(str(kept), yes=first) == {"shared": 1} and on_line(bare, branch(kept)) == last


# ── a push by id leaves the folder as a push by name did ──────────────────────


def test_after_a_first_and_a_later_share_the_saves_show_shared_and_the_latest_still_comes(tmp_path, kept):
    place = an_online_copy(tmp_path, "online.git", ONLINE)
    name = branch(kept)
    git(kept, "remote", "add", "origin", ONLINE)
    git(kept, "config", f"branch.{name}.remote", "origin")
    git(kept, "config", f"branch.{name}.merge", f"refs/heads/{name}")
    for line in ("first", "later"):
        last = saved(kept, {"a.md": line}, line)
        assert online.share(str(kept))["shared"] >= 1
        assert all(one["shared"] for one in history.saves(str(kept))["saves"])
        assert online.share(str(kept)) == {"shared": 0}
        assert online.status(str(kept)) == {"online": True} and tip(kept, f"refs/remotes/origin/{name}") == last
        assert online.get_latest(str(kept)) == {"brought_in": 0, "saved": False, "clash": []}
    assert git(kept, "rev-parse", "--abbrev-ref", "@{upstream}").strip() == f"origin/{name}"

    other = tmp_path / "Other"
    subprocess.run(["git", "clone", "-q", ONLINE, str(other)], check=True, timeout=30)
    (other / "theirs.md").write_text("theirs\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "Theirs")
    git(other, "push", "-q")
    assert online.get_latest(str(kept))["brought_in"] == 1
    assert on_line(place, name) == tip(kept)


def test_the_latest_first_is_said_before_any_question(kept, bare, tmp_path):
    other = tmp_path / "Other"
    subprocess.run(["git", "clone", "-q", ONLINE, str(other)], check=True, timeout=30)
    (other / "theirs.md").write_text("theirs\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "Theirs")
    git(other, "push", "-q")
    saved(kept, {".env": "A=1\n"}, "Set up")
    with pytest.raises(ValueError, match="Get the latest first"):
        online.share(str(kept))


# ── the door ──────────────────────────────────────────────────────────────────


def test_the_door_gives_the_question_and_takes_its_yes(kept, bare, root, monkeypatch):
    import importlib.util
    import sys

    from conftest import ADDON_DIR
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    spec = importlib.util.spec_from_file_location("share_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    api = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = api
    spec.loader.exec_module(api)
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router)
    last = saved(kept, {".env": "A=1\n"}, "Set up")
    with TestClient(app) as client:
        made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]

        def share(**more) -> dict:
            return client.post("/folders/history/online/share", json={"workspace_id": made["id"], **more}).json()

        ask = share()["ask"]
        assert said(ask) == [(".env", "key-name")] and on_line(bare, branch(kept)) != last
        assert share(yes=True)["ask"]["id"] != ask["id"]
        assert share(yes=ask["id"]) == {"shared": 1} and on_line(bare, branch(kept)) == last
