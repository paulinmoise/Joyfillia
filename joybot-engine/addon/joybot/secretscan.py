"""The key check.

THE RULE: a file the check cannot read to its end, with nothing left unexplained, is refused.
Refusing is always allowed; passing must be earned.

"Refused" is a normal answer, not an error. Every caller (phase 5's report, phase 10's publish,
phase 14's store and sync) must show each refusal to the Owner in plain words, by its sentence in
SENTENCES, and send nothing. What refuses, by kind (none of these can be waved through):
  `vault`        the bytes hold a value kept in the Vault;
  `vault-error`  the Vault could not be asked;
  `link`         a link, junction or hard link, or a folder swapped while packing;
  `special`      not a plain file (a pipe, a device);
  `unreadable`   not read to its end, or larger in a part than any real file: a binary of a kind
                 not opened here; a file whose name and first
                 bytes disagree; a picture with a segment, chunk or block outside the known list or
                 bytes after its end; a PDF with a filter outside the few opened, a name written
                 with `#` in a stream's dictionary, a dictionary or stream that does not read to its
                 end, or encryption; an archive locked, too deep, too full, or holding bytes its list
                 does not name; compressed data with anything after its end; a name that is not text;
  `too-large`    more than a pack may hold;
  `many`         more findings than are listed;
  `too-slow`     not finished within MOST_SECONDS.
What only looks like a secret (a key's shape, a JWT, a plan's sign-in, a password in an address, a
secret's name with a value, a long random value, a .env file) blocks too, and the Owner may let
each through, one at a time.

What a file is, is decided by its first bytes and its name together: PDF, PNG, GIF, JPEG, WebP and
zip (docx, xlsx, pptx and the like) are read by their own readers; anything else must be text
(UTF-8, or UTF-16 with its mark). The PDF filters opened are FlateDecode, ASCIIHexDecode and
ASCII85Decode, and DCTDecode last in a chain (walked as a JPEG). Pictures are walked by their
lengths, never searched by a pattern.

What leaves this computer is packed once, the packed bytes are checked, and the caller sends exactly
those bytes (`publish.py`, `sync.py`, a store submission). Packing takes nothing from outside the
folder. Every byte of every file is searched for secrets, whatever the file is. A value held in the
Vault is found through the Vault's match call, handed in, which says where a value stands without
giving it. Every rule runs in time that grows with the bytes and no faster, and every loop over
input checks the deadline.

A finding is a file, a line and a kind. It never holds the value, and neither does any log line.

Not found, by design (keys hidden by hand): a key written as a PDF hex string or in a font's
code, a base64 data address in a page, deflated bytes in a picture's metadata, a key split by an
invisible character.
"""

from __future__ import annotations

import base64
import binascii
import bisect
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
import time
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
MOST_OPENED = 100 * 1024 * 1024
"""The most all archives and streams of one pack may unpack to, together."""
MOST_DEPTH = 3
"""Archives inside archives are opened this deep, and refused deeper."""
MOST_MEMBERS = 10_000
"""The most files all the archives of one pack may hold, together."""
MOST_PARTS = 100_000
"""The most parts one file's structure may have: a picture's chunks, blocks or segments, a PDF's
words outside its streams. A real file has far fewer; more is refused."""
MOST_DICTIONARY = 64 * 1024
"""The longest a PDF stream's dictionary may be. A real one is a few hundred bytes; longer refuses."""
MOST_FINDINGS = 1000
"""Findings are listed up to here; past it one more says there are more."""
MOST_SECONDS = 30.0
"""The backstop: a check that has not finished by then refuses the pack."""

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
    "many": "More findings than Joyfillia lists. Remove these first.",
    "too-slow": "Joyfillia could not finish checking this in time.",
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
# A shape is found wherever it stands, whatever comes before it: after an escaped newline, a
# percent-escape or a letter. A false finding costs the Owner one press; a key that leaves cannot
# be called back.

_T = rb"[A-Za-z0-9_\-]"
_SHAPES: tuple[tuple[str, re.Pattern[bytes]], ...] = tuple(
    # Each starts with its own letters, so each is one fast search; the first kind named wins a span.
    (kind, re.compile(pattern)) for kind, pattern in (
        ("sign-in", rb"sk-ant-o[ar]t\d\d-" + _T + rb"{20,}"),
        ("sign-in", rb"ya29\." + _T + rb"{20,}"),
        ("sign-in", rb"1//0" + _T + rb"{30,}"),
        *(("sign-in", rb'"' + name + rb'"[ \t]{0,16}+:[ \t]{0,16}+"[^"\s]{16,4096}+"')
          for name in (b"refresh_token", b"access_token", b"id_token")),
        ("key", rb"sk-" + _T + rb"{20,}"),
        ("key", rb"AIza" + _T + rb"{35}"),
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
        ("key", rb"glpat-" + _T + rb"{20,}"),
        ("key", rb"npm_[A-Za-z0-9]{36}"),
        ("key", rb"pypi-AgEIcHlwaS5vcmc" + _T + rb"{50,}"),
        ("key", rb"SG\." + _T + rb"{22}\." + _T + rb"{43}"),
        ("key", rb"GOCSPX-" + _T + rb"{28}"),
        ("key", rb":AA" + _T + rb"{33}"),  # a messaging bot's token, after its digits (checked below)
        ("key", rb"-----BEGIN (?:[A-Z0-9]{1,12} ){0,3}PRIVATE KEY"),
        ("password", rb"://[^\s:/@\"'<>]{1,64}+:[^\s/@\"'<>]{3,128}+@"),
        # the same address written with escaped slashes, as JSON may write it: read as plain slashes
        ("password", rb":\\/\\/[^\s:/@\"'<>\\]{1,64}+:[^\s/@\"'<>\\]{3,128}+@"),
    )
)
_RANK = {"sign-in": 0, "jwt": 1, "key": 2, "password": 3}
_DOT_JWT = re.compile(rb"\.eyJ[A-Za-z0-9_\-]{8}")  # starts with its own letters: one fast search
_ELEVEN = re.compile(rb"[A-Za-z0-9_\-]{11}")
_JWT_HEAD = re.compile(rb"[A-Za-z0-9_\-]{0,4096}+")
_JWT_REST = re.compile(rb"eyJ" + _T + rb"{8,}+\." + _T + rb"{8,}+")
_BOT_DIGITS = re.compile(rb"\d{8,10}\Z")
_A_DIGIT = re.compile(rb"\d")


def _jwts(data: bytes, room: int) -> Iterable[tuple[int, int]]:
    """Every JWT: found at the dot before its middle part, so a long run of letters is read once."""
    for dot in _DOT_JWT.finditer(data):
        if room <= 0:
            return
        start = dot.start()
        if start < 11 or not _ELEVEN.fullmatch(data, start - 11, start):
            continue  # too few letters before the dot for a JWT's first part
        window = 32
        while True:  # the run of letters before the dot, read backwards; the window grows only with the run
            head = _JWT_HEAD.match(data[max(0, start - window):start][::-1])
            if head.end() < window or window >= 4096 or head.end() >= start:
                break
            window *= 4
        run = data[start - head.end():start]
        at = run.find(b"eyJ")
        if at < 0 or len(run) - at < 11:
            continue
        rest = _JWT_REST.match(data, start + 1)
        if rest:
            room -= 1
            yield start - head.end() + at, rest.end()


def _shapes(data: bytes) -> tuple[list[tuple[int, int, str]], bool]:
    """Every span of a key's, a token's or a sign-in's shape, and whether there were too many to list.
    Where two overlap, the first kind's."""
    found: list[tuple[int, int, str]] = []
    many = False
    for kind, pattern in _SHAPES:
        room = MOST_FINDINGS + 1
        for match in pattern.finditer(data):
            start, end = match.span()
            if kind == "key" and data[start:start + 3] == b"sk-" and not _A_DIGIT.search(data, start, end):
                continue  # a word with hyphens, such as a style's name
            if kind == "key" and data[start:start + 3] == b":AA":
                digits = _BOT_DIGITS.search(data[max(0, start - 10):start])
                if not digits:
                    continue
                start -= len(digits.group())
            found.append((start, end, kind))
            room -= 1
            if room <= 0:
                many = True
                break
    jwt = list(_jwts(data, MOST_FINDINGS + 1))
    many = many or len(jwt) > MOST_FINDINGS
    found.extend((start, end, "jwt") for start, end in jwt)
    found.sort(key=lambda span: (span[0], _RANK[span[2]]))
    kept: list[tuple[int, int, str]] = []
    for span in found:  # kept spans do not overlap, so their ends rise: only the last can overlap
        if not kept or span[0] >= kept[-1][1]:
            kept.append(span)
    return kept, many


_WORD = rb"(?:pass(?:word|wd|phrase)?|pwd|secret|token|api[_\-]?key|private[_\-]?key|access[_\-]?key|auth|credentials?)"
_NAMED = re.compile(
    # a secret's name, found by its word in the lowered bytes, then what it is given: "quoted" or bare
    _WORD + rb"[a-z0-9_\-.]{0,32}+(?P<close>[\"']?)(?P<sep>[ \t]{0,16}+(?:=>|=|:)[ \t]{0,16}+)"
    rb"(?:[\"'`](?P<quoted>[^\"'`\s]{6,200}+)[\"'`]|(?P<bare>[^\s#;\"'`][^\s#;]{3,}+))"
)
_LINE_START = re.compile(rb"[ \t]{0,32}(?:export[ \t]+|set[ \t]+|\$env:)?[\"']?[A-Za-z0-9_\-.]{0,64}")
_LINE_REST = re.compile(rb"[ \t]{0,64}(?:\r?\n|\Z)")
_RANDOM = re.compile(rb"[=:][ \t]{0,16}+[\"'`]?(?P<random>[A-Za-z0-9+/_\-]{32,256}+={0,2}+)(?![A-Za-z0-9+/_\-=])")

_NOT_SECRET = frozenset(
    {b"true", b"false", b"null", b"none", b"yes", b"no", b"required", b"optional", b"undefined", b"changeme",
     b"password", b"xxxxxx", b"secret", b"string"}
)
_REFERENCE = re.compile(
    # Only these whole forms stand for a value kept elsewhere:
    rb"\$\{[^}]*\}"            # ${NAME}, ${NAME:-x}
    rb"|\$[A-Za-z_][A-Za-z0-9_]*"  # $NAME
    rb"|\$\(.*\)?"             # $(a command), cut short where a bare value meets a space
    rb"|%[A-Za-z_][A-Za-z0-9_]*%"  # %NAME%
    rb"|\{\{.*\}\}"            # {{ a template's name }}
    rb"|<[A-Za-z0-9 _\-.]+>"   # <a placeholder>
)
_NAME_OF_SOMETHING = re.compile(rb"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+[,;]?$|[,;]$")


def _a_value(value: bytes, bare: bool = False) -> bool:
    """Whether what follows a secret's name is a value. Not when it is exactly a reference by a form
    named in _REFERENCE, a word that means no value, or, bare, the name of something else in code
    (`passwordInput.value`)."""
    if value.lower() in _NOT_SECRET or len(set(value)) <= 2 or _REFERENCE.fullmatch(value):
        return False
    return not (bare and _NAME_OF_SOMETHING.search(value))


def _random(value: bytes) -> bool:
    if re.match(rb"sha\d+-", value):
        return False  # a file's fingerprint, as package locks write it
    text = value.decode()
    if not (any(c.isupper() for c in text) and any(c.islower() for c in text) and any(c.isdigit() for c in text)):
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
        line_start = data.rfind(b"\n", max(0, match.start() - 128), match.start()) + 1
        if line_start == 0 and match.start() > 128:
            continue  # too far from a line's start
        if not _LINE_START.fullmatch(data, line_start, match.start()):
            continue  # a bare value counts only at the start of a line, as in .env or YAML
        if sep == b"=" and not match.group("close") and _a_value(value):  # NAME=value
            yield *match.span("bare"), "named"
        elif (sep.strip() == b":" and sep != b":" and _LINE_REST.match(data, match.end()) and len(value) >= 6
              and _a_value(value, bare=True)):
            yield *match.span("bare"), "named"  # name: value, the whole of the line
    for match in _RANDOM.finditer(data):
        if _random(match.group("random")):
            yield *match.span("random"), "random"


# --- Finding in one run of bytes ----------------------------------------------------------------


class _TooSlow(Exception):
    """The deadline passed."""


class _Unreadable(Exception):
    """This file cannot be checked to its end."""


class _Run:
    """One pack's findings, what has been unpacked so far, and its deadline."""

    def __init__(self, vault_match: VaultMatch | None):
        self.vault_match = vault_match
        self.findings: list[Finding] = []
        self.many = False
        self.opened = 0
        self.members = 0
        self.deadline = time.monotonic() + MOST_SECONDS

    def on_time(self) -> None:
        if time.monotonic() > self.deadline:
            raise _TooSlow

    def add(self, path: str, inside: str, line: int, kind: str, matched: bytes = b"") -> None:
        if len(self.findings) >= MOST_FINDINGS:
            self.many = True
            return
        place = f"{path}\0{inside}\0{line}\0{kind}\0".encode("utf-8", "surrogatepass")
        mark = hmac.new(_KEY, place + matched, hashlib.sha256)
        self.findings.append(Finding(path, inside, line, kind, kind in WAIVABLE, mark.hexdigest()[:32]))

    def spans(self, data: bytes, text: str | None = None) -> list[tuple[int, int, str, bool]]:
        """Every span in `data` that holds a secret: (start, end, kind, in text offsets)."""
        shapes, many = _shapes(data)
        self.many = self.many or many
        found = [(start, end, kind, False) for start, end, kind in shapes]
        starts = [start for start, _, _ in shapes]
        listed = 0
        for start, end, kind in _contexts(data):
            before = bisect.bisect_left(starts, end) - 1  # the last shape that starts before this ends
            if before >= 0 and shapes[before][1] > start:
                continue  # found already by its shape
            found.append((start, end, kind, False))
            listed += 1
            if listed > MOST_FINDINGS:
                self.many = True
                break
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
        self.on_time()
        spans = sorted(self.spans(data, text), key=lambda span: (span[3], span[0]))
        source = None
        at = {False: 0, True: 0}
        line = {False: 1, True: 1}
        for start, end, kind, in_text in spans:
            if kind == "vault-error":
                self.add(path, inside, 0, kind)
                continue
            if in_text:
                if source is None:
                    source = text if text is not None else data.decode("utf-8", "surrogateescape")
                line[True] += source.count("\n", at[True], start)
                matched = source[start:end].encode("utf-8", "surrogatepass")
            else:
                line[False] += data.count(b"\n", at[False], start)
                matched = data[start:end]
            at[in_text] = start
            self.add(path, inside, line[in_text], kind, matched)
        self.on_time()

    def name(self, name: str, path: str | None = None, inside: str = "", note: bool = True) -> str:
        """`name` with any secret in it hidden. A name is sent too, so what it holds is noted as found
        in `path` (the name itself when None), unless `note` is off."""
        raw = name.encode("utf-8", "surrogatepass")
        hidden: list[tuple[int, int, str]] = []
        for start, end, kind, in_text in self.spans(raw, name):
            if in_text:  # offsets in the text: to the bytes'
                start, end = len(name[:start].encode("utf-8", "surrogatepass")), len(name[:end].encode("utf-8", "surrogatepass"))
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
        """One file. Every byte is searched for secrets; then the file must be read to its end as what
        its first bytes and its name say it is, or it is refused."""
        self.on_time()
        text = _text(data)
        plain = text.encode("utf-8", "surrogatepass") if text is not None and data.startswith((b"\xff\xfe", b"\xfe\xff")) else data
        self.scan(path, inside, plain, text)
        name = (inside or path).rsplit("/", 1)[-1].lower()
        by_bytes, by_name = _kind_by_bytes(data), _KIND_BY_NAME.get(os.path.splitext(name)[1])
        kind = by_bytes or by_name
        try:
            if by_bytes and by_name and by_bytes != by_name:
                raise _Unreadable  # named one thing, made as another
            if kind is None:
                if text is None:
                    raise _Unreadable
                return
            if kind == "zip":
                self._archive(path, inside, data, depth)
            elif kind == "pdf":
                self._pdf(path, inside, data)
            elif kind == "png":
                self._png(path, inside, data)
            elif kind == "gif":
                self._gif(path, inside, data)
            elif kind == "jpeg":
                _jpeg(data, self.on_time)
            else:
                _webp(data, self.on_time)
        except (_Unreadable, zipfile.BadZipFile, zlib.error, struct.error, EOFError, ValueError,
                NotImplementedError, IndexError, binascii.Error, RuntimeError, OSError, KeyError):
            self.add(path, inside, 0, "unreadable")

    def _unpacked(self, compressed: bytes, space_after: bool = False) -> bytes:
        """`compressed` inflated to its end, within the limits, or refused. Anything after the end
        refuses it too (`space_after`: but white space, as a PDF stream may end), so a second
        compressed stream cannot hide behind the first."""
        room = min(MOST_INSIDE, MOST_OPENED - self.opened)
        inflater = zlib.decompressobj()
        out = inflater.decompress(compressed, room + 1)
        if len(out) > room or not inflater.eof:
            raise _Unreadable
        rest = inflater.unused_data
        if rest and not (space_after and not rest.strip()):
            raise _Unreadable
        self.opened += len(out)
        return out

    def _archive(self, path: str, inside: str, data: bytes, depth: int) -> None:
        if depth >= MOST_DEPTH or not data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
            raise _Unreadable
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            self.members += len(members)
            if self.members > MOST_MEMBERS:
                raise _Unreadable
            _every_byte_listed(data, archive, self.on_time)
            for member in members:  # a folder's entry is read too: it may hold bytes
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
        """Walks the PDF once, outside its strings and comments, and opens every stream by the
        dictionary that stands right before it."""
        if not data.startswith(b"%PDF-") or b"/Encrypt" in data:
            raise _Unreadable
        end = data.rfind(b"%%EOF")
        if end < 0 or data[end + 5:].strip():
            raise _Unreadable
        at, n = 0, 0
        opened: list[int] = []
        last: tuple[int, int] | None = None
        for _ in range(MOST_PARTS):
            self.on_time()
            word = _PDF_NEXT.search(data, at)
            if not word:
                break
            token, at = word.group(), word.end()
            if token == b"(":
                at = _pdf_string_end(data, at, self.on_time)
            elif token == b"<<":
                opened.append(word.start())
                if len(opened) > 64:
                    raise _Unreadable
            elif token == b">>":
                if not opened:
                    raise _Unreadable
                start = opened.pop()
                if not opened:
                    last = (start, word.end())
            elif token == b"<":
                close = data.find(b">", at)
                if close < 0:
                    raise _Unreadable
                at = close + 1
            elif token == b"%":
                line_end = _PDF_LINE_END.search(data, at)
                at = line_end.end() if line_end else len(data)
            elif token == b"endstream":
                raise _Unreadable  # a stream's end with no stream before it
            else:  # the word "stream": its dictionary must stand right before it
                if opened or last is None or data[last[1]:word.start()].strip():
                    raise _Unreadable
                n += 1
                body, at = self._pdf_stream(data, data[last[0] + 2:last[1] - 2], at)
                last = None
                self.scan(path, _where(inside, f"stream {n}"), body)
        else:
            raise _Unreadable

    def _pdf_stream(self, data: bytes, dictionary: bytes, start: int) -> tuple[bytes, int]:
        """One stream's bytes, opened, and where reading goes on after it. Refused when its
        dictionary, its end, its length or its filters cannot be read."""
        entries = _pdf_dictionary(dictionary, self.on_time)
        length = entries.get(b"/Length")
        if length is not None and len(length) == 1:
            if not _PDF_INT.fullmatch(length[0]):
                raise _Unreadable
            size = int(length[0])
            body = data[start:start + size]
            close = _PDF_STREAM_END.match(data, start + size)
            if len(body) != size or not close:
                raise _Unreadable
            after = close.end()
        elif length is None or (len(length) == 3 and length[2] == b"R"):
            close_at = data.find(b"endstream", start)
            if close_at < 0:
                raise _Unreadable
            # the line's end before "endstream" is left on: compressed data may itself end in \r, and
            # each filter below allows white space after its own end
            body, after = data[start:close_at], close_at + len(b"endstream")
        else:
            raise _Unreadable
        given = entries.get(b"/Filter")
        if given is None:
            return body, after
        if len(given) == 1:
            names = given
        elif given[0] == b"[" and given[-1] == b"]":
            names = given[1:-1]
        else:
            raise _Unreadable  # a filter given another way, such as "5 0 R", cannot be read here
        for number, name in enumerate(names):
            if name in (b"/FlateDecode", b"/Fl"):
                body = self._unpacked(body, space_after=True)
            elif name in (b"/ASCIIHexDecode", b"/AHx"):
                hexed, _, rest = body.partition(b">")
                if rest.strip():
                    raise _Unreadable
                hexed = re.sub(rb"\s", b"", hexed)
                body = binascii.unhexlify(hexed + b"0" * (len(hexed) % 2))
            elif name in (b"/ASCII85Decode", b"/A85"):
                coded, _, rest = body.partition(b"~>")
                if rest.strip():
                    raise _Unreadable
                body = base64.a85decode(re.sub(rb"\s", b"", coded))
            elif name in (b"/DCTDecode", b"/DCT") and number == len(names) - 1:
                _jpeg(body.rstrip(b"\r\n \t"), self.on_time)  # a picture, which ends in FF D9: walked to its end
            else:
                raise _Unreadable  # not one of the filters Joyfillia opens
        return body, after

    def _png(self, path: str, inside: str, data: bytes) -> None:
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise _Unreadable
        at, pixels, frames, n = 8, [], [], 0
        first = True
        for _ in range(MOST_PARTS):
            self.on_time()
            (length,) = struct.unpack(">I", data[at:at + 4])
            kind, body = data[at + 4:at + 8], data[at + 8:at + 8 + length]
            (crc,) = struct.unpack(">I", data[at + 8 + length:at + 12 + length])
            if len(body) != length or zlib.crc32(kind + body) != crc or (first and kind != b"IHDR"):
                raise _Unreadable
            if kind not in _PNG_CHUNKS:
                raise _Unreadable  # a chunk Joyfillia does not know may hold anything
            first, at = False, at + 12 + length
            if kind == b"IDAT":
                pixels.append(body)
            elif kind == b"fcTL":
                frames.append([])
            elif kind == b"fdAT":
                if not frames:
                    raise _Unreadable
                frames[-1].append(body[4:])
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
        else:
            raise _Unreadable
        if at != len(data) or not pixels:
            raise _Unreadable
        self.scan(path, _where(inside, "pixels"), self._unpacked(b"".join(pixels)))
        for number, frame in enumerate(frames, 1):
            if frame:
                self.scan(path, _where(inside, f"frame {number}"), self._unpacked(b"".join(frame)))

    def _gif(self, path: str, inside: str, data: bytes) -> None:
        if not data.startswith((b"GIF87a", b"GIF89a")):
            raise _Unreadable
        flags = data[10]
        at = 13 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0)
        said = []
        parts = [0]
        for _ in range(MOST_PARTS):
            self.on_time()
            block = data[at]
            if block == 0x3B:
                at += 1
                break
            if block == 0x21:
                if data[at + 1] not in _GIF_EXTENSIONS:
                    raise _Unreadable  # an extension Joyfillia does not know may hold anything
                at, words = _sub_blocks(data, at + 2, parts, self.on_time)
                said.append(words)
            elif block == 0x2C:
                local = data[at + 9]
                at += 10 + (3 * 2 ** ((local & 7) + 1) if local & 0x80 else 0) + 1
                at, _ = _sub_blocks(data, at, parts, self.on_time)
            else:
                raise _Unreadable
        else:
            raise _Unreadable
        if at != len(data):
            raise _Unreadable
        if said:
            self.scan(path, _where(inside, "words"), b"\n".join(said))


_SIGNATURES = (
    (b"%PDF-", "pdf"), (b"\x89PNG\r\n\x1a\n", "png"), (b"GIF87a", "gif"), (b"GIF89a", "gif"),
    (b"\xff\xd8", "jpeg"), (b"PK\x03\x04", "zip"), (b"PK\x05\x06", "zip"),
)
_KIND_BY_NAME = {
    ".pdf": "pdf", ".png": "png", ".apng": "png", ".gif": "gif", ".jpg": "jpeg", ".jpeg": "jpeg", ".jpe": "jpeg",
    ".jfif": "jpeg", ".webp": "webp", ".zip": "zip", ".docx": "zip", ".xlsx": "zip", ".pptx": "zip", ".odt": "zip",
    ".ods": "zip", ".odp": "zip", ".epub": "zip",
}


def _kind_by_bytes(data: bytes) -> str | None:
    for head, kind in _SIGNATURES:
        if data.startswith(head):
            return kind
    return "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None


_PDF_NEXT = re.compile(rb"\(|<<|>>|<|%|(?<![A-Za-z0-9])endstream(?![A-Za-z0-9])|(?<![A-Za-z0-9])stream(?:\r\n|\n|\r)")
_PDF_STRING = re.compile(rb"[()\\]")
_PDF_INNER = re.compile(rb"\(|<<|>>|<")
_PDF_LINE_END = re.compile(rb"[\r\n]")
_PDF_STREAM_END = re.compile(rb"[\r\n \t]{0,4}endstream")
_PDF_INT = re.compile(rb"\d{1,12}")
_PDF_PLAIN = re.compile(rb"(?:\s|/[^\s/<>\[\]()%{}]{0,127}|\[|\]|[^\s/<>\[\]()%{}]{1,127})*+")
"""What may stand in a dictionary between its strings and inner dictionaries: names, words,
brackets and white space. Anything else (a comment, a brace, a stray bracket) refuses it."""
_PDF_WORD = re.compile(rb"/[^\s/<>\[\]()%{}]{0,127}|\[|\]|[^\s/<>\[\]()%{}]{1,127}")
_PNG_CHUNKS = frozenset(
    {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"cHRM", b"gAMA", b"iCCP", b"sBIT", b"sRGB", b"cICP", b"mDCV",
     b"cLLI", b"tEXt", b"zTXt", b"iTXt", b"bKGD", b"hIST", b"pHYs", b"sPLT", b"eXIf", b"tIME", b"acTL", b"fcTL",
     b"fdAT"}
)
"""The PNG chunks Joyfillia reads: each is either plain bytes, searched with the rest, or opened here."""
_GIF_EXTENSIONS = frozenset({0xF9, 0xFE, 0x01, 0xFF})
"""Graphic control, comment, plain text, application."""
_WEBP_CHUNKS = frozenset({b"VP8 ", b"VP8L", b"VP8X", b"ALPH", b"ANIM", b"ANMF", b"ICCP", b"EXIF", b"XMP "})
_JPEG_SEGMENTS = frozenset(set(range(0xC0, 0xD0)) - {0xC8} | {0xDA, 0xDB, 0xDC, 0xDD, 0xFE} | set(range(0xE0, 0xF0)))
"""Frame, table, restart-interval, scan, comment and application segments. Anything else refuses."""
_JPEG_MOST_FILL = 64


def _pdf_string_end(data: bytes, at: int, tick: Callable[[], None]) -> int:
    """Where a PDF string that opened just before `at` closes: brackets nest, a backslash escapes."""
    depth = 1
    for _ in range(MOST_PARTS):
        tick()
        sign = _PDF_STRING.search(data, at)
        if not sign:
            raise _Unreadable
        if data[sign.start()] == 0x5C:
            at = sign.start() + 2
            continue
        depth += 1 if data[sign.start()] == 0x28 else -1
        at = sign.end()
        if depth == 0:
            return at
    raise _Unreadable


def _pdf_dictionary(dictionary: bytes, tick: Callable[[], None]) -> dict[bytes, list[bytes]]:
    """A stream's dictionary, read to its end: each key and its value as words. Strings stand as
    "(", hex strings as "<", inner dictionaries as "<<". Refused when a name holds `#` anywhere in it
    (a reader would decode it, and so could hide a filter), or when any part cannot be read."""
    if len(dictionary) > MOST_DICTIONARY:
        raise _Unreadable
    words: list[bytes] = []
    at, depth = 0, 0
    while True:
        tick()
        sign = _PDF_INNER.search(dictionary, at)
        segment = dictionary[at:sign.start() if sign else len(dictionary)]
        if b"#" in segment or not _PDF_PLAIN.fullmatch(segment):
            raise _Unreadable
        if depth == 0:
            words.extend(_PDF_WORD.findall(segment))
        if not sign:
            break
        token, at = sign.group(), sign.end()
        if token == b"(":
            at = _pdf_string_end(dictionary, at, tick)
        elif token == b"<<":
            depth += 1
        elif token == b">>":
            depth -= 1
        else:
            close = dictionary.find(b">", at)
            if close < 0:
                raise _Unreadable
            at = close + 1
        if depth < 0:
            raise _Unreadable
        if depth == 0 or (depth == 1 and token == b"<<"):
            words.append(token)
    if depth:
        raise _Unreadable
    words = [w for w in words if w != b">>"]
    entries: dict[bytes, list[bytes]] = {}
    i = 0
    while i < len(words):
        key = words[i]
        if not key.startswith(b"/") or i + 1 >= len(words):
            raise _Unreadable
        i += 1
        if words[i] == b"[":
            j, level = i + 1, 1
            while j < len(words) and level:
                level += 1 if words[j] == b"[" else -1 if words[j] == b"]" else 0
                j += 1
            if level:
                raise _Unreadable
            value, i = words[i:j], j
            if key == b"/Filter" and not all(w.startswith(b"/") for w in value[1:-1]):
                raise _Unreadable
        elif words[i] == b"]":
            raise _Unreadable
        elif (i + 2 < len(words) and _PDF_INT.fullmatch(words[i]) and _PDF_INT.fullmatch(words[i + 1])
              and words[i + 2] == b"R"):
            value, i = words[i:i + 3], i + 3
        else:
            value, i = [words[i]], i + 1
        entries[key] = value
    return entries


def _every_byte_listed(data: bytes, archive: zipfile.ZipFile, tick: Callable[[], None]) -> None:
    """Refuses a zip that holds bytes its own list does not name: anything could hide there."""
    at = 0
    for member in sorted(archive.infolist(), key=lambda m: m.header_offset):
        tick()
        if member.header_offset != at or data[at:at + 4] != b"PK\x03\x04":
            raise _Unreadable
        name_length, extra_length = struct.unpack("<HH", data[at + 26:at + 30])
        at += 30 + name_length + extra_length + member.compress_size
        if member.flag_bits & 0x8:  # the sizes follow the data
            at += 16 if data[at:at + 4] == b"PK\x07\x08" else 12
    if at != archive.start_dir:
        raise _Unreadable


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


def _sub_blocks(data: bytes, at: int, parts: list[int], tick: Callable[[], None]) -> tuple[int, bytes]:
    words = []
    while True:
        tick()
        parts[0] += 1
        if parts[0] > MOST_PARTS:
            raise _Unreadable
        size = data[at]
        if size == 0:
            return at + 1, b"".join(words)
        words.append(data[at + 1:at + 1 + size])
        at += 1 + size


def _jpeg(data: bytes, tick: Callable[[], None]) -> None:
    """Walks a JPEG's segments by their lengths to its end mark, in one pass; refuses a segment of a
    kind not in _JPEG_SEGMENTS, and anything after the end. A scan's coded data has no length: its
    end is the first 0xFF that is not a stuffed byte or a restart, found in a copy where those are
    blanked, made once."""
    if not data.startswith(b"\xff\xd8"):
        raise _Unreadable
    coded: bytes | None = None
    at = 2
    for _ in range(MOST_PARTS):
        tick()
        fill = 0
        while data[at] == 0xFF:
            at += 1
            fill += 1
            if fill > _JPEG_MOST_FILL:
                raise _Unreadable
        if fill == 0:
            raise _Unreadable
        marker = data[at]
        at += 1
        if marker == 0xD9:
            break
        if marker not in _JPEG_SEGMENTS:
            raise _Unreadable
        (length,) = struct.unpack(">H", data[at:at + 2])
        at += length
        if length < 2 or at > len(data):
            raise _Unreadable
        if marker == 0xDA:
            if coded is None:
                coded = data.replace(b"\xff\x00", b"\x00\x00")
                for restart in range(0xD0, 0xD8):
                    coded = coded.replace(bytes((0xFF, restart)), bytes((0x00, restart)))
            at = coded.find(b"\xff", at)
            if at < 0:
                raise _Unreadable
    else:
        raise _Unreadable
    if at != len(data):
        raise _Unreadable


def _webp(data: bytes, tick: Callable[[], None]) -> None:
    if not (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        raise _Unreadable
    (size,) = struct.unpack("<I", data[4:8])
    if size + 8 != len(data):
        raise _Unreadable
    at = 12
    for _ in range(MOST_PARTS):
        tick()
        if at >= len(data):
            break
        if data[at:at + 4] not in _WEBP_CHUNKS:
            raise _Unreadable  # a chunk Joyfillia does not know may hold anything
        (length,) = struct.unpack("<I", data[at + 4:at + 8])
        at += 8 + length + (length & 1)
    else:
        raise _Unreadable
    if at != len(data):
        raise _Unreadable


# --- Packing ------------------------------------------------------------------------------------


def _linked(path: str, about: os.stat_result) -> bool:
    """Whether `path` leads elsewhere: a link, a junction, or any reparse point on Windows."""
    if stat.S_ISLNK(about.st_mode):
        return True
    junction = getattr(os.path, "isjunction", None)  # Python 3.12 on; before, the attribute below says it
    if junction is not None and junction(path):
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
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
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
    chosen: str | Iterable[str] | None = None,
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
    if isinstance(chosen, str):
        chosen = [chosen]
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
        try:
            for member in archive.infolist():
                shown = run.name(member.filename)
                if _env_file(member.filename):
                    run.add(shown, "", 0, "env-file")
                run.check(shown, "", archive.read(member))
        except _TooSlow:
            run.findings.append(Finding("", "", 0, "too-slow", False, "too-slow"))

    let_through = set(waived)
    findings = [f for f in run.findings if not (f.waivable and f.id in let_through)]
    if run.many:
        findings.append(Finding("", "", 0, "many", False, "many"))
    logger.info(
        "key check: %d files, %d bytes, %d findings %s, %d let through",
        len(files), size, len(findings), dict(sorted(Counter(f.kind for f in findings).items())),
        len(run.findings) - len(findings) + (1 if run.many else 0),
    )
    return Packed(tuple(findings), None if findings else data, len(files), size)


class _Full(Exception):
    """The pack holds as much as it may."""


def unpacked(data: bytes) -> dict[str, bytes]:
    """The files of a pack, by their paths: what was checked, and what is sent."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {member.filename: archive.read(member) for member in archive.infolist()}


def check_text(name: str, text: str, vault_match: VaultMatch | None = None) -> tuple[Finding, ...]:
    """The findings in a text that is not a file, such as log lines before they are shown and copied.
    A text too slow to check gives one finding that says so."""
    run = _Run(vault_match)
    try:
        run.scan(name, "", text.encode("utf-8", "surrogatepass"), text)
    except _TooSlow:
        return (*run.findings, Finding(name, "", 0, "too-slow", False, "too-slow"))
    if run.many:
        return (*run.findings, Finding(name, "", 0, "many", False, "many"))
    return tuple(run.findings)
