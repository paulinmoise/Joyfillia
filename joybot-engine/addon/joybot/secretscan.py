"""The key check: what leaves this computer is packed once, the packed bytes are checked for keys
and passwords, and the caller sends exactly those bytes (`publish.py`, `sync.py`, a store
submission). So a file an Agent changes after the check is not what goes out.

Packing takes nothing from outside the folder: a link, a junction, a hard link, a name that points
at an alternate data stream, and anything that is not a plain file are refused. The check reads
every byte of every file and skips nothing by its name or its first bytes. Archives (zip, and what
is built on it: docx, xlsx, pptx) are opened and their files checked; compressed streams in PDF and
PNG are opened and checked; a picture passes only when its structure reads to its end mark with
nothing after it; any other binary file is refused. A value held in the Vault is found through the
Vault's match call, handed in, which says where a value stands without giving it.

A finding is a file, a line and a kind. It never holds the value, and neither does any log line.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import io
import logging
import math
import os
import re
import secrets
import stat
import struct
import zipfile
import zlib
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass

logger = logging.getLogger("joyfillia.secretscan")

VaultMatch = Callable[[str], Iterable[tuple[int, int]]]
"""The Vault's match call (stage 5): where in a text a value held in the Vault stands, as
(start, end) pairs, never the value itself."""

MOST_BYTES = 25 * 1024 * 1024
"""The most one pack holds: the contract's limit for a published copy."""
MOST_INSIDE = 64 * 1024 * 1024
"""The most one archive member or one compressed stream may unpack to. More is refused, not read."""
MOST_OPENED = 256 * 1024 * 1024
"""The most all archives and streams of one pack may unpack to, together."""
MOST_DEPTH = 3
MOST_MEMBERS = 10_000
"""The most files one archive may hold to be checked."""
"""Archives inside archives are opened this deep, and refused deeper."""

SENTENCES = {
    "key": "Looks like a key.",
    "sign-in": "Looks like the sign-in of a plan.",
    "jwt": "Looks like a sign-in token.",
    "password": "Looks like a password in an address.",
    "named": "A secret's name with a value.",
    "random": "A long random value.",
    "env-file": "A file of keys and passwords (.env).",
    "vault": "A value held in the Vault. It must be removed.",
    "vault-error": "The Vault could not be asked, so this file was not checked.",
    "link": "A link, junction or hard link. Joyfillia takes nothing from outside the folder.",
    "special": "Not a plain file.",
    "unreadable": "Joyfillia cannot check this kind of file.",
    "too-large": "More than Joyfillia sends at once.",
}
WAIVABLE = frozenset({"key", "sign-in", "jwt", "password", "named", "random", "env-file"})
"""What only looks like a secret, and the Owner may let through one at a time. Never a Vault value."""

_KEY = secrets.token_bytes(32)
"""Keys each finding's id for this run of the add-on, so an id says nothing about the value."""


@dataclass(frozen=True)
class Finding:
    path: str
    """The file, from the packed folder, in forward slashes."""
    inside: str
    """Where in that file: an archive's member or a compressed stream. Empty for the file itself."""
    line: int
    """1 for the first line; 0 when the finding is about the whole file."""
    kind: str
    """One of SENTENCES."""
    waivable: bool
    id: str
    """Names this finding, this value, in this place, for this run; holds nothing of the value."""

    @property
    def sentence(self) -> str:
        return SENTENCES[self.kind]

    def as_dict(self) -> dict:
        return {**asdict(self), "sentence": self.sentence}


@dataclass(frozen=True)
class Packed:
    findings: tuple[Finding, ...]
    """What stands in the way, after what the Owner let through."""
    data: bytes | None
    """The packed files, a zip, exactly as checked. None while any finding stands."""
    files: int
    size: int
    """The files' own bytes, added up."""

    @property
    def ok(self) -> bool:
        return self.data is not None


# --- The shapes ---------------------------------------------------------------------------------

_TOKEN = rb"[A-Za-z0-9_\-]"
_SHAPES: tuple[tuple[str, re.Pattern[bytes]], ...] = tuple(
    # Each starts with its own letters, so each is one fast search; the first kind named wins a span.
    (kind, re.compile(pattern)) for kind, pattern in (
        ("sign-in", rb"sk-ant-o[ar]t\d\d-[A-Za-z0-9_\-]{20,}"),
        ("sign-in", rb"ya29\.[A-Za-z0-9_\-]{20,}"),
        ("sign-in", rb"1//0[A-Za-z0-9_\-]{30,}"),
        *(("sign-in", rb'"' + name + rb'"[ \t]*:[ \t]*"[^"\s]{16,}"') for name in (b"refresh_token", b"access_token", b"id_token")),
        ("jwt", rb"eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
        ("key", rb"sk-[A-Za-z0-9_\-]{20,}"),
        ("key", rb"AIza[0-9A-Za-z_\-]{35}"),
        *(("key", b"gh" + c + rb"_[A-Za-z0-9]{36,}") for c in (b"p", b"o", b"u", b"s", b"r")),
        ("key", rb"github_pat_[A-Za-z0-9_]{22,}"),
        ("key", rb"AKIA[0-9A-Z]{16}"),
        ("key", rb"ASIA[0-9A-Z]{16}"),
        ("key", rb"xox[abposr]-[A-Za-z0-9\-]{10,}"),
        *(("key", head + rb"[A-Za-z0-9]{16,}") for head in (b"sk_live_", b"sk_test_", b"rk_live_", b"rk_test_")),
        ("key", rb"whsec_[A-Za-z0-9]{20,}"),
        ("key", rb"hf_[A-Za-z0-9]{30,}"),
        ("key", rb"gsk_[A-Za-z0-9]{40,}"),
        ("key", rb"xai-[A-Za-z0-9]{40,}"),
        ("key", rb"glpat-[A-Za-z0-9_\-]{20,}"),
        ("key", rb"-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----"),
        ("password", rb"://[^\s:/@\"'<>]{1,64}:[^\s/@\"'<>]{3,128}@"),
    )
)
_RANK = {"sign-in": 0, "jwt": 1, "key": 2, "password": 3}


def _shapes(data: bytes) -> list[tuple[int, int, str]]:
    """Every span of a key's, a token's or a sign-in's shape; where two overlap, the first kind's."""
    found = []
    for kind, pattern in _SHAPES:
        for match in pattern.finditer(data):
            start = match.start()
            if kind == "key" and start and re.match(_TOKEN, data[start - 1:start]):
                continue  # inside a longer word: not the start of a key
            if kind == "key" and data[start:start + 3] == b"sk-" and not re.search(rb"\d", match.group()):
                continue  # a word with hyphens, such as a style's name
            found.append((start, match.end(), kind))
    found.sort(key=lambda span: (span[0], _RANK[span[2]]))
    kept: list[tuple[int, int, str]] = []
    for span in found:
        if not any(s < span[1] and span[0] < e for s, e, _ in kept):
            kept.append(span)
    return kept


_WORD = rb"(?:pass(?:word|wd|phrase)?|pwd|secret|token|api[_\-]?key|private[_\-]?key|access[_\-]?key|auth|credentials?)"
_NAMED = re.compile(
    # a secret's name, found by its word in the lowered bytes, then what it is given: "quoted" or bare
    _WORD + rb"[a-z0-9_\-.]*(?P<close>[\"']?)(?P<sep>[ \t]*(?:=>|=|:)[ \t]*)"
    rb"(?:[\"'`](?P<quoted>[^\"'`\s]{6,200})[\"'`]|(?P<bare>[^\s#;\"'`][^\s#;]{3,}))"
)
_LINE_START = re.compile(rb"[ \t]*(?:export[ \t]+|set[ \t]+|\$env:)?[\"']?[A-Za-z0-9_\-.]*")
_RANDOM = re.compile(rb"[=:][ \t]*[\"'`]?(?P<random>[A-Za-z0-9+/_\-]{32,256}={0,2})(?![A-Za-z0-9+/_\-=])")

_NOT_SECRET = frozenset(
    {b"true", b"false", b"null", b"none", b"yes", b"no", b"required", b"optional", b"undefined", b"changeme",
     b"password", b"xxxxxx", b"secret", b"string"}
)
_REFERENCE = re.compile(rb"[$%{}()<>\[\]]")
_NAME_OF_SOMETHING = re.compile(rb"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+[,;]?$|[,;]$")


def _a_value(value: bytes, bare: bool = False) -> bool:
    """Whether what follows a secret's name is a value, not a reference or a word of the page. A bare
    one that reads as the name of something else in code (`passwordInput.value`) is not."""
    if value.lower() in _NOT_SECRET or len(set(value)) <= 2 or _REFERENCE.search(value):
        return False
    return not (bare and _NAME_OF_SOMETHING.search(value))


def _random(value: bytes) -> bool:
    if re.match(rb"sha\d+-", value):
        return False  # a file's fingerprint, as package locks write it
    has = (any(c.isupper() for c in value.decode()), any(c.islower() for c in value.decode()),
           any(c.isdigit() for c in value.decode()))
    if not all(has):
        return False
    counts = Counter(value)
    entropy = -sum(n / len(value) * math.log2(n / len(value)) for n in counts.values())
    return entropy >= 4.0


def _contexts(data: bytes) -> Iterable[tuple[int, int, str]]:
    """Values given to a secret's name, and long random values given to anything."""
    for match in _NAMED.finditer(data.lower()):  # the same length: only ASCII letters change
        if match.group("quoted") is not None:
            if _a_value(data[match.start("quoted"):match.end("quoted")]):
                yield *match.span("quoted"), "named"
            continue
        value, sep = data[match.start("bare"):match.end("bare")], match.group("sep")
        line_start = data.rfind(b"\n", 0, match.start()) + 1
        if not _LINE_START.fullmatch(data, line_start, match.start()):
            continue  # a bare value counts only at the start of a line, as in .env or YAML
        line_end = data.find(b"\n", match.end())
        rest = data[match.end():len(data) if line_end < 0 else line_end]
        if sep == b"=" and not match.group("close") and _a_value(value):  # NAME=value
            yield *match.span("bare"), "named"
        elif sep.strip() == b":" and sep != b":" and not rest.strip() and len(value) >= 6 and _a_value(value, bare=True):
            yield *match.span("bare"), "named"  # name: value, the whole of the line
    for match in _RANDOM.finditer(data):
        if _random(match.group("random")):
            yield *match.span("random"), "random"


# --- Finding in one run of bytes ----------------------------------------------------------------


class _Run:
    """One pack's findings, and what has been unpacked so far."""

    def __init__(self, vault_match: VaultMatch | None):
        self.vault_match = vault_match
        self.findings: list[Finding] = []
        self.opened = 0

    def add(self, path: str, inside: str, line: int, kind: str, matched: bytes = b"") -> None:
        mark = hmac.new(_KEY, f"{path}\0{inside}\0{line}\0{kind}\0".encode("utf-8", "surrogateescape") + matched, hashlib.sha256)
        self.findings.append(Finding(path, inside, line, kind, kind in WAIVABLE, mark.hexdigest()[:32]))

    def spans(self, data: bytes, text: str | None = None) -> list[tuple[int, int, str, bool]]:
        """Every span in `data` that holds a secret: (start, end, kind, in text offsets)."""
        found: list[tuple[int, int, str, bool]] = []
        found.extend((start, end, kind, False) for start, end, kind in _shapes(data))
        for start, end, kind in _contexts(data):
            if not any(s < end and start < e for s, e, _, _ in found):  # not found already by its shape
                found.append((start, end, kind, False))
        if self.vault_match is not None:
            if text is None:
                text = data.decode("utf-8", "surrogateescape")
            try:
                for start, end in self.vault_match(text):
                    if not (isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(text)):
                        raise ValueError
                    found.append((start, end, "vault", True))
            except Exception:  # what failed is not said: it may hold the value
                found = [span for span in found if span[2] != "vault"]
                found.append((0, 0, "vault-error", False))
        return found

    def scan(self, path: str, inside: str, data: bytes, text: str | None = None) -> None:
        for start, end, kind, in_text in self.spans(data, text):
            if kind == "vault-error":
                self.add(path, inside, 0, kind)
                continue
            if in_text:
                source = text if text is not None else data.decode("utf-8", "surrogateescape")
                line = source.count("\n", 0, start) + 1
                matched = source[start:end].encode("utf-8", "surrogateescape")
            else:
                line = data.count(b"\n", 0, start) + 1
                matched = data[start:end]
            self.add(path, inside, line, kind, matched)

    def name(self, name: str, path: str | None = None, inside: str = "", note: bool = True) -> str:
        """`name` with any secret in it hidden. A name is sent too, so what it holds is noted as found
        in `path` (the name itself when None), unless `note` is off."""
        raw = name.encode("utf-8", "surrogateescape")
        hidden: list[tuple[int, int, str]] = []
        for start, end, kind, in_text in self.spans(raw, name):
            if in_text:  # offsets in the text: to the bytes'
                start, end = len(name[:start].encode("utf-8", "surrogateescape")), len(name[:end].encode("utf-8", "surrogateescape"))
            hidden.append((start, end, kind))
        if not hidden:
            return raw.decode("utf-8", "replace")
        shown, at = b"", 0
        for start, end, _ in sorted(hidden):
            shown += raw[at:max(at, start)] + (b"\xe2\x80\xa6" if end > at else b"")
            at = max(at, end)
        shown_name = (shown + raw[at:]).decode("utf-8", "replace")
        if note:
            for start, end, kind in hidden:
                if path is None:
                    self.add(shown_name, "", 0, kind, raw[start:end])
                else:
                    self.add(path, _where(inside, shown_name), 0, kind, raw[start:end])
        return shown_name

    # --- One file, whatever it is ---------------------------------------------------------------

    def check(self, path: str, inside: str, data: bytes, depth: int = 0) -> None:
        text = _text(data)
        if text is not None:
            plain = data if not data.startswith((b"\xff\xfe", b"\xfe\xff")) else text.encode("utf-8", "surrogateescape")
            self.scan(path, inside, plain, text)
            return
        self.scan(path, inside, data)  # every byte, whatever it turns out to be
        try:
            if data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
                self._archive(path, inside, data, depth)
            elif data.startswith(b"%PDF-"):
                self._pdf(path, inside, data)
            elif data.startswith(b"\x89PNG\r\n\x1a\n"):
                self._png(path, inside, data)
            elif data.startswith((b"GIF87a", b"GIF89a")):
                self._gif(path, inside, data)
            elif data.startswith(b"\xff\xd8"):
                _jpeg(data)
            elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                _webp(data)
            else:
                raise _Unreadable
        except (_Unreadable, zipfile.BadZipFile, zlib.error, struct.error, EOFError, ValueError,
                NotImplementedError, IndexError, binascii.Error, RuntimeError, OSError):
            self.add(path, inside, 0, "unreadable")

    def _unpacked(self, compressed: bytes) -> bytes:
        """`compressed` inflated, within the limits, or refused."""
        room = min(MOST_INSIDE, MOST_OPENED - self.opened)
        inflater = zlib.decompressobj()
        out = inflater.decompress(compressed, room + 1)
        if len(out) > room or (inflater.unconsumed_tail and not inflater.eof):
            raise _Unreadable
        self.opened += len(out)
        return out

    def _archive(self, path: str, inside: str, data: bytes, depth: int) -> None:
        if depth >= MOST_DEPTH:
            raise _Unreadable
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            if len(members) > MOST_MEMBERS:
                raise _Unreadable
            for member in members:
                if member.is_dir():
                    continue
                if member.flag_bits & 0x1:
                    raise _Unreadable  # locked with a password: cannot be read
                room = min(MOST_INSIDE, MOST_OPENED - self.opened)
                with archive.open(member) as opened:
                    content = opened.read(room + 1)
                if len(content) > room:
                    raise _Unreadable
                self.opened += len(content)
                where = _where(inside, self.name(member.filename, path, inside))
                if _env_file(member.filename):
                    self.add(path, where, 0, "env-file")
                self.check(path, where, content, depth + 1)

    def _pdf(self, path: str, inside: str, data: bytes) -> None:
        if b"/Encrypt" in data:
            raise _Unreadable
        end = data.rfind(b"%%EOF")
        if end < 0 or data[end + 5:].strip():
            raise _Unreadable
        for n, match in enumerate(re.finditer(rb">>\s*stream(?:\r\n|\n|\r)", data), 1):
            head = data[max(0, match.start() - 4096):match.start()]
            head = head[head.rfind(b"obj") + 3:] if b"obj" in head else head
            named = re.search(rb"/Filter\s*(\[[^\]]*\]|/[A-Za-z0-9]+)", head)
            if not named:
                continue
            body_end = data.find(b"endstream", match.end())
            if body_end < 0:
                raise _Unreadable
            body = data[match.end():body_end]
            for name in re.findall(rb"/([A-Za-z0-9]+)", named.group(1)):
                if name in (b"FlateDecode", b"Fl"):
                    body = self._unpacked(body)
                elif name in (b"ASCIIHexDecode", b"AHx"):
                    hexed = re.sub(rb"\s", b"", body).split(b">")[0]
                    body = binascii.unhexlify(hexed + b"0" * (len(hexed) % 2))
                elif name in (b"ASCII85Decode", b"A85"):
                    body = base64.a85decode(re.sub(rb"\s", b"", body).split(b"~>")[0])
                elif name in (b"DCTDecode", b"DCT", b"JPXDecode", b"CCITTFaxDecode", b"CCF", b"JBIG2Decode"):
                    break  # a picture's own code: its bytes were read with the rest
                else:
                    raise _Unreadable
            self.scan(path, _where(inside, f"stream {n}"), body)

    def _png(self, path: str, inside: str, data: bytes) -> None:
        at, pixels, n = 8, [], 0
        first = True
        while True:
            (length,) = struct.unpack(">I", data[at:at + 4])
            kind, body = data[at + 4:at + 8], data[at + 8:at + 8 + length]
            (crc,) = struct.unpack(">I", data[at + 8 + length:at + 12 + length])
            if len(body) != length or zlib.crc32(kind + body) != crc or (first and kind != b"IHDR"):
                raise _Unreadable
            first, at = False, at + 12 + length
            if kind == b"IDAT":
                pixels.append(body)
            elif kind in (b"zTXt", b"iCCP"):
                n += 1
                self.scan(path, _where(inside, f"{kind.decode()} {n}"), self._unpacked(body[body.index(b"\0") + 2:]))
            elif kind == b"iTXt":
                keyword_end = body.index(b"\0")
                if body[keyword_end + 1] == 1:
                    rest = body[keyword_end + 3:]
                    rest = rest[rest.index(b"\0") + 1:]
                    n += 1
                    self.scan(path, _where(inside, f"iTXt {n}"), self._unpacked(rest[rest.index(b"\0") + 1:]))
            elif kind == b"IEND":
                break
        if at != len(data) or not pixels:
            raise _Unreadable
        self.scan(path, _where(inside, "pixels"), self._unpacked(b"".join(pixels)))

    def _gif(self, path: str, inside: str, data: bytes) -> None:
        flags = data[10]
        at = 13 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0)
        said = []
        while True:
            block = data[at]
            if block == 0x3B:
                at += 1
                break
            if block == 0x21:
                at, words = _sub_blocks(data, at + 2)
                said.append(words)
            elif block == 0x2C:
                local = data[at + 9]
                at += 10 + (3 * 2 ** ((local & 7) + 1) if local & 0x80 else 0) + 1
                at, _ = _sub_blocks(data, at)
            else:
                raise _Unreadable
        if at != len(data):
            raise _Unreadable
        if said:
            self.scan(path, _where(inside, "words"), b"\n".join(said))


class _Unreadable(Exception):
    """This file cannot be checked to its end."""


def _where(inside: str, part: str) -> str:
    return f"{inside}/{part}" if inside else part


def _env_file(name: str) -> bool:
    base = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return base == ".env" or base.startswith(".env.") or base.endswith(".env")


_CONTROL = re.compile(rb"[\x00-\x08\x0e-\x1a\x1c-\x1f\x7f]")


def _text(data: bytes) -> str | None:
    """The file as text, when it is text: UTF-8, or UTF-16 with its mark, and no control bytes."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError:
            return None
        return None if _CONTROL.search(text.encode("utf-8", "surrogatepass")) else text
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    if _CONTROL.search(data):
        return None
    return text if not data.startswith(b"\xef\xbb\xbf") else data.decode("utf-8")


def _sub_blocks(data: bytes, at: int) -> tuple[int, bytes]:
    words = []
    while True:
        size = data[at]
        if size == 0:
            return at + 1, b"".join(words)
        words.append(data[at + 1:at + 1 + size])
        at += 1 + size


def _jpeg(data: bytes) -> None:
    """Reads a JPEG's segments to its end mark; refuses it when anything follows."""
    at = 2
    while True:
        if data[at] != 0xFF:
            raise _Unreadable
        while data[at] == 0xFF:
            at += 1
        marker = data[at]
        at += 1
        if marker == 0xD9:
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            continue
        (length,) = struct.unpack(">H", data[at:at + 2])
        if length < 2:
            raise _Unreadable
        at += length
        if marker == 0xDA:  # the picture's coded data runs to the next marker that is not a restart
            while True:
                at = data.index(b"\xff", at)
                following = data[at + 1]
                if following == 0x00 or 0xD0 <= following <= 0xD7 or following == 0xFF:
                    at += 1 if following == 0xFF else 2
                    continue
                break
    if at != len(data):
        raise _Unreadable


def _webp(data: bytes) -> None:
    (size,) = struct.unpack("<I", data[4:8])
    if size + 8 != len(data):
        raise _Unreadable
    at = 12
    while at < len(data):
        (length,) = struct.unpack("<I", data[at + 4:at + 8])
        at += 8 + length + (length & 1)
    if at != len(data):
        raise _Unreadable


# --- Packing ------------------------------------------------------------------------------------


def _linked(path: str, about: os.stat_result) -> bool:
    """Whether `path` leads elsewhere: a link, a junction, or any reparse point on Windows."""
    if stat.S_ISLNK(about.st_mode) or os.path.isjunction(path):
        return True
    return bool(getattr(about, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _chosen(base: str, name: object) -> str:
    """`name`, a file or folder chosen from the folder, as its path; refused in words otherwise."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Say which file.")
    parts = name.replace("\\", "/").strip().split("/")
    if name.startswith(("/", "\\")) or any(p in ("", ".", "..") for p in parts) or any(":" in p for p in parts):
        raise ValueError("Name the file from the folder, without '..', a drive or a stream.")
    here = base
    for part_ in parts:
        here = os.path.join(here, part_)
        try:
            about = os.lstat(here)
        except OSError:
            raise ValueError("That file is not in the folder.") from None
        if _linked(here, about):
            raise ValueError("That path goes through a link or junction. Joyfillia takes nothing from outside the folder.")
    return "/".join(parts)


def _read(path: str, about: os.stat_result, room: int) -> bytes | None:
    """The file's bytes, read once, or None when it is not the plain file it was a moment ago."""
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        handle = os.open(path, flags)
    except OSError:
        return None
    with os.fdopen(handle, "rb") as opened:
        now = os.fstat(opened.fileno())
        if (now.st_dev, now.st_ino) != (about.st_dev, about.st_ino) or not stat.S_ISREG(now.st_mode) or now.st_nlink > 1:
            return None
        return opened.read(room + 1)


def _identity(path: str) -> tuple[int, int] | None:
    try:
        about = os.lstat(path)
    except OSError:
        return None
    return None if _linked(path, about) else (about.st_dev, about.st_ino)


def _same_folder(path: str, parent: tuple[int, int] | None) -> bool:
    """Whether the folder `path` was read through is still the folder that was listed, and not a link
    put in its place while packing."""
    if parent is None:
        return True
    folder = os.path.dirname(path)
    try:
        now, here = os.stat(folder), os.lstat(folder)
    except OSError:
        return False
    return (now.st_dev, now.st_ino) == parent and not _linked(folder, here)


def pack(
    folder: str | os.PathLike,
    chosen: Iterable[str] | None = None,
    *,
    vault_match: VaultMatch | None = None,
    waived: Iterable[str] = (),
    most_bytes: int = MOST_BYTES,
) -> Packed:
    """Packs the chosen files and folders of `folder` (all of it when none are chosen) and checks the
    packed bytes. `Packed.data` is what may be sent, and is there only when nothing stands in the way.
    `waived` holds the ids of findings the Owner let through; a Vault value is never let through.
    A chosen name out of the folder, through a link, or naming a stream is refused with ValueError."""
    base = os.fspath(folder)
    try:
        about = os.lstat(base)
    except OSError:
        raise ValueError("That folder is not there.") from None
    if _linked(base, about) or not stat.S_ISDIR(about.st_mode):
        raise ValueError("Say which folder.")
    names = sorted({_chosen(base, name) for name in chosen}) if chosen is not None else [""]

    run = _Run(vault_match)
    files: dict[str, bytes] = {}
    size = 0

    def refuse(name: str, kind: str) -> None:
        run.add(run.name(name, note=False), "", 0, kind)

    def take(name: str, parent: tuple[int, int] | None) -> None:
        nonlocal size
        path = os.path.join(base, name) if name else base
        try:
            name.encode("utf-8")
            about = os.lstat(path)
        except (OSError, UnicodeEncodeError):
            refuse(name, "unreadable")
            return
        if name and _linked(path, about):
            refuse(name, "link")
        elif stat.S_ISDIR(about.st_mode):
            try:
                entries = sorted(os.listdir(path))
            except OSError:
                refuse(name, "unreadable")
                return
            for entry in entries:
                take(f"{name}/{entry}" if name else entry, (about.st_dev, about.st_ino))
        elif not stat.S_ISREG(about.st_mode):
            refuse(name, "special")
        elif about.st_nlink > 1:
            refuse(name, "link")
        elif name not in files:
            data = _read(path, about, most_bytes - size)
            if data is None or not _same_folder(path, parent):
                refuse(name, "link")
            elif size + len(data) > most_bytes:
                refuse(name, "too-large")
                raise _Full
            else:
                files[name] = data
                size += len(data)

    try:
        for name in names:
            folder_of = os.path.dirname(os.path.join(base, name)) if name else None
            take(name, _identity(folder_of) if folder_of else None)
    except _Full:
        pass

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name in sorted(files):
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.external_attr = 0o644 << 16
            archive.writestr(member, files[name])
    data = buffer.getvalue()

    # The check reads the packed bytes back: what it checks is what is sent.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for member in archive.infolist():
            shown = run.name(member.filename)
            if _env_file(member.filename):
                run.add(shown, "", 0, "env-file")
            run.check(shown, "", archive.read(member))

    let_through = set(waived)
    findings = tuple(f for f in run.findings if not (f.waivable and f.id in let_through))
    logger.info(
        "key check: %d files, %d bytes, %d findings %s, %d let through",
        len(files), size, len(findings), dict(sorted(Counter(f.kind for f in findings).items())),
        len(run.findings) - len(findings),
    )
    return Packed(findings, None if findings else data, len(files), size)


class _Full(Exception):
    """The pack holds as much as it may."""


def unpacked(data: bytes) -> dict[str, bytes]:
    """The files of a pack, by their paths: what was checked, and what is sent."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {member.filename: archive.read(member) for member in archive.infolist()}


def check_text(name: str, text: str, vault_match: VaultMatch | None = None) -> tuple[Finding, ...]:
    """The findings in a text that is not a file, such as log lines before they are shown and copied."""
    run = _Run(vault_match)
    run.scan(name, "", text.encode("utf-8", "surrogateescape"), text)
    return tuple(run.findings)

