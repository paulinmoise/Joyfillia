"""The key check: finds keys and passwords left by accident in what is about to leave this computer.

What it is for: a key pasted into a page, a .env file left in a folder, a token copied into a log, a
password in a document, a spreadsheet or an archive, saved in whatever form a program saves text.
What it is not: a wall against a key hidden on purpose. A key reversed, re-encoded, or tucked into a
picture's metadata gets through. The wall against a key sent on purpose stands elsewhere: an Agent's
publish waits for the Owner's yes, and a value held in the Vault is matched exactly (ledger, 23
November 2026, the last ruling on the key check).

How. What leaves is packed once (`pack`), the packed bytes are checked, and the caller sends exactly
those bytes (`publish.py`, `sync.py`, a store submission). Packing takes nothing from outside the
folder and leaves out LEFT_OUT, naming each in `Packed.left_out` for the caller to show. Then, for
every file:
  1. its raw bytes are searched, read as plain bytes and as UTF-16 little- and big-endian at both
     byte alignments, whatever its name or its first bytes say;
  2. the places a key lands by accident are opened with the standard library and searched the same
     way: a zip's members (docx, xlsx, pptx and the like) at any depth within the budget, a PDF's
     streams (Flate with its predictors, ASCII hex and 85; a key written twice in a dictionary is
     read each way) and the words its pages show, a PNG's compressed text and its pixels. What is
     opened and is itself a zip, a PDF or a PNG is opened in turn. A PDF stream or PNG chunk that
     cannot be opened, or would open past the budget, has been searched raw in 1 and is left so;
  3. a file of a kind in NAMED_KINDS passes once 1 and 2 found nothing; any other binary file is
     refused.
Every pattern search runs on pieces of PIECE bytes that overlap by OVERLAP, and every loop over
input checks the deadline.

"Refused" is a normal answer, not an error. Every caller (phase 5's report, phase 10's publish,
phase 14's store and sync) must show each refusal to the Owner in plain words, by its sentence in
SENTENCES, and send nothing. What refuses, by kind (none of these can be waved through):
  `vault`        the bytes hold a value kept in the Vault;
  `vault-error`  the Vault could not be asked;
  `link`         a link, junction or hard link, or a folder swapped while packing;
  `special`      not a plain file (a pipe, a device);
  `unreadable`   a binary file of no kind in NAMED_KINDS; a zip that cannot be opened (locked,
                 broken, or a member past the budget); things inside things deeper than MOST_DEPTH;
                 a name that is not text;
  `too-large`    more than a pack may hold;
  `many`         more findings than are listed;
  `too-slow`     not finished within MOST_SECONDS.
What only looks like a secret (a key's shape, a JWT, a plan's sign-in, a password in an address, a
secret's name with a value, a long random value, a .env file) blocks too, and the Owner may let
each through, one at a time. So do `pdf-words`, a PDF whose pages show most of their words in a
font's own codes (as a page printed from a browser does), which are not guessed at, and `pdf-part`, a
PDF with a part other than a picture that opens past the budget; letting either through covers that
file as it is. Pictures' pixels have their own budget, MOST_PICTURES, and past it are left unopened.

A finding is a file, a line and a kind. It never holds the value, and neither does any log line.

Written debt: not found, by this design (a key hidden, or off the path of an accident):
  - a key written by hand in another form: reversed, split over lines, HTML, percent or backslash
    escapes, base64 with no name before it, an invisible mark inside;
  - a key in a PDF's words written in a font's codes (asked about, `pdf-words`, not read), in a
    string that is not shown (a title in UTF-16 hex), behind a filter not opened here (LZW,
    RunLength, CCITT, JBIG2, JPX, DCT, Crypt), or in an encrypted PDF;
  - a key in quoted-printable or base64 text (a saved web page, a mail), or split over two runs of
    a Word document;
  - deflated bytes in a picture's metadata or in a PNG chunk other than zTXt, iCCP, iTXt, IDAT and
    fdAT; a GIF comment longer than 255 bytes is searched in its pieces;
  - a compressed file of another kind (gz, 7z, rar) inside an archive is searched as it is, not
    opened (at the top of a pack it is refused);
  - a Vault value is matched on each reading's whole text (and in cp1252 when the text is not
    ASCII), by the Vault's own call; the clock is read before it and as it yields each place, so a
    match call that stalls inside one step is the Vault's to bound.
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
import shutil
import stat
import struct
import time
import zipfile
import zlib
from collections import Counter, deque
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from itertools import accumulate

logger = logging.getLogger("joyfillia.secretscan")

VaultMatch = Callable[[str], Iterable[tuple[int, int]]]
"""The Vault's match call (stage 5): where in a text a value held in the Vault stands, as
(start, end) pairs, never the value itself."""

MOST_BYTES = 25 * 1024 * 1024
"""The most one pack holds: the contract's limit for a published copy."""
MOST_INSIDE = 64 * 1024 * 1024
"""The budget: the most one archive member or one compressed stream may unpack to. More is refused."""
MOST_OPENED = 100 * 1024 * 1024
"""The budget: the most all archives and streams of one pack may unpack to, together, pictures apart."""
MOST_PICTURES = 100 * 1024 * 1024
"""The budget for pictures' pixels (a PDF's image streams, a PNG's pixels), apart from MOST_OPENED, so
pictures cannot use up what a page of text after them needs. Pixels past it are left unopened."""
MOST_MEMBERS = 10_000
"""The budget: the most files all the archives of one pack may hold, together."""
MOST_DEPTH = 32
"""The budget: things inside things are opened this deep, and refused deeper (a zip may hold itself)."""
MOST_FINDINGS = 1000
"""Findings are listed up to here; past it one more says there are more."""
MOST_SECONDS = 30.0
"""The backstop: a check that has not finished by then refuses the pack."""
PIECE = 256 * 1024
"""One pattern search reads at most this many bytes, plus OVERLAP on each side."""
OVERLAP = 8 * 1024
"""Longer than the longest key shape: a key across the edge of a piece is found whole in one piece."""
MOST_DICTIONARY_WORDS = 10_000
"""A PDF stream's dictionary is read up to this many words, spaces and comments; a real one has a
few dozen."""

LEFT_OUT = frozenset({".ds_store", "thumbs.db", "desktop.ini", ".git"})
"""Left out of every pack, never sent, and named to the Owner in `Packed.left_out`: what a computer
leaves in folders by itself, and a folder's history (`.git`, a folder or a worktree's file).
Compared without case."""

SENTENCES = {
    "key": "Looks like a key.",
    "sign-in": "Looks like the sign-in of a plan.",
    "jwt": "Looks like a sign-in token.",
    "password": "Looks like a password in an address.",
    "named": "A secret's name with a value.",
    "random": "A long random value.",
    "env-file": "A file of keys and passwords (.env).",
    "pdf-words": "The words of this PDF were not read: they are written in a font's own codes.",
    "pdf-part": "Part of this PDF was not read: it opens larger than Joyfillia checks.",
    "vault": "A value held in the Vault. It must be removed.",
    "vault-error": "The Vault could not be asked, so this file was not checked.",
    "link": "A link, junction or hard link. Joyfillia takes nothing from outside the folder.",
    "special": "Not a plain file.",
    "unreadable": "Joyfillia cannot check this kind of file.",
    "too-large": "More than Joyfillia sends at once.",
    "many": "More findings than Joyfillia lists. Remove these first.",
    "too-slow": "Joyfillia could not finish checking this in time.",
}
WAIVABLE = frozenset({"key", "sign-in", "jwt", "password", "named", "random", "env-file", "pdf-words", "pdf-part"})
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
    left_out: tuple[str, ...] = ()
    """What was left out of the pack by LEFT_OUT, from the folder, in forward slashes: show it."""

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
_WORDS = re.compile(rb"(?:[a-z]++|[A-Z][a-z]++|[A-Z]++)(?:-(?:[a-z]++|[A-Z][a-z]++|[A-Z]++))*+")
_WORDS_AND_NUMBERS = re.compile(rb"(?:[a-z]++|\d{1,4}+)(?:-(?:[a-z]++|\d{1,4}+))*+")


def _a_name(body: bytes) -> bool:
    """Whether what follows `sk-` is the rest of a name made of words, such as a file's or a branch's that begins with
    "desk-" or "task-", and not a key. What stands before is not asked: a letter there may be the end of an escape. The
    body is a name in two cases, by its parts between hyphens. With no digit: each part is written as a word is, in
    small letters, with one capital before small letters, or all in capitals (brief 394: a made-up key may hold no digit,
    and its capitals then stand anywhere). With one: each part is small letters only or a number of at most four digits.
    Any other part, an empty one too, makes it a key. A name taken for a key at every share teaches people to press the
    question away (brief 388)."""
    return _WORDS.fullmatch(body) is not None or _WORDS_AND_NUMBERS.fullmatch(body) is not None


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
            if kind == "key" and data[start:start + 3] == b"sk-" and _a_name(data[start + 3:end]):
                continue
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



# --- Searching --------------------------------------------------------------------------------


class _TooSlow(Exception):
    """The deadline passed."""


class _Unreadable(Exception):
    """This file cannot be checked."""


_TWO_BYTE_READINGS = (("utf-16-le", 0), ("utf-16-le", 1), ("utf-16-be", 0), ("utf-16-be", 1))
"""Four, none redundant. Text in one byte order, read in the other from the next byte, comes out the
same but for its last letter, which pairs with whatever follows: at the end of a file, or before a
letter past Latin-1, that letter is lost, and a shape of fixed length (AKIA and sixteen) or a Vault
value then goes unfound. Each order at each alignment has its own reading; a test keeps the fourth."""


def _two_byte_reading(data: bytes, encoding: str, offset: int) -> tuple[bytes, str]:
    """`data` read two bytes to a character from `offset`: the text, and the same text one byte to a
    character, where a character past Latin-1 stands as `?`. So every key shape is found in it at the
    same place as in the text, and a file that is not two-byte text reads as `?` only."""
    text = data[offset:offset + (len(data) - offset) // 2 * 2].decode(encoding, "replace")
    return text.encode("latin-1", "replace"), text


class _Run:
    """One pack's findings, what has been unpacked so far, what waits to be searched, and its deadline."""

    def __init__(self, vault_match: VaultMatch | None, seconds: float | None = None):
        self.vault_match = vault_match
        self.findings: list[Finding] = []
        self.ids: set[str] = set()
        self.many = False
        self.opened = 0
        self.pictures = 0
        self.members = 0
        self.deadline = time.monotonic() + (MOST_SECONDS if seconds is None else seconds)
        self.waiting: list[tuple[str, str, bytes]] = []
        self.waiting_bytes = 0

    def on_time(self) -> None:
        if time.monotonic() > self.deadline:
            raise _TooSlow

    def add(self, path: str, inside: str, line: int, kind: str, matched: bytes = b"") -> None:
        if len(self.findings) >= MOST_FINDINGS:
            self.many = True
            return
        place = f"{path}\0{inside}\0{line}\0{kind}\0".encode("utf-8", "surrogatepass")
        mark = hmac.new(_KEY, place + matched, hashlib.sha256).hexdigest()[:32]
        if mark not in self.ids:  # the same value in the same place, found in two readings, is one finding
            self.ids.add(mark)
            self.findings.append(Finding(path, inside, line, kind, kind in WAIVABLE, mark))

    def spans(self, data: bytes, text: str | None = None, patterns: bool = True) -> list[tuple[int, int, str, bool]]:
        """Every span in `data` that holds a secret: (start, end, kind, in text offsets). The patterns
        (unless `patterns` is off) run piece by piece, so one search reads at most PIECE + 2 * OVERLAP
        bytes; a span is kept by the piece it starts in. The Vault is asked about the whole text
        (`data` read as UTF-8 when `text` is not given), and the clock is read as it answers."""
        found: list[tuple[int, int, str, bool]] = []
        for at in range(0, max(len(data), 1) if patterns else 0, PIECE):
            self.on_time()
            low = max(0, at - OVERLAP)
            for start, end, kind in self._in_piece(data[low:at + PIECE + OVERLAP]):
                if at <= low + start < at + PIECE:
                    found.append((low + start, low + end, kind, False))
        if self.vault_match is not None:
            if text is None:
                text = data.decode("utf-8", "surrogateescape")
            self.on_time()
            try:
                for start, end in self.vault_match(text):
                    self.on_time()
                    if not (isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(text)):
                        raise ValueError
                    found.append((start, end, "vault", True))
            except _TooSlow:
                raise
            except Exception:  # what failed is not said: it may hold the value
                found = [span for span in found if span[2] != "vault"]
                found.append((0, 0, "vault-error", False))
        return found

    def _in_piece(self, data: bytes) -> list[tuple[int, int, str]]:
        shapes, many = _shapes(data)
        self.many = self.many or many
        found = list(shapes)
        starts = [start for start, _, _ in shapes]
        listed = 0
        for start, end, kind in _contexts(data):
            before = bisect.bisect_left(starts, end) - 1  # the last shape that starts before this ends
            if before >= 0 and shapes[before][1] > start:
                continue  # found already by its shape
            found.append((start, end, kind))
            listed += 1
            if listed > MOST_FINDINGS:
                self.many = True
                break
        return found

    def search(self, path: str, inside: str, data: bytes) -> None:
        """Searches `data` in every reading. Small things wait and are searched together (`flush`),
        each still found in its own place: a PDF of many streams costs one search, not many."""
        self.waiting.append((path, inside, data))
        self.waiting_bytes += len(data) + 1
        if self.waiting_bytes >= PIECE:
            self.flush()

    def flush(self) -> None:
        """Searches what waits: joined by a line's end, which ends every shape, in each reading."""
        waiting, self.waiting, self.waiting_bytes = self.waiting, [], 0
        if not waiting or self.many:
            return
        datas = [data for _, _, data in waiting]
        self._search_joined(waiting, datas, None)
        if self.vault_match is not None and not all(data.isascii() for data in datas):
            # a Vault value with a letter past ASCII, in text saved in a one-byte code page
            self._search_joined(waiting, datas, [data.decode("cp1252", "replace") for data in datas], patterns=False)
        for encoding, offset in _TWO_BYTE_READINGS:
            readings = [_two_byte_reading(data, encoding, offset) for data in datas]
            self._search_joined(waiting, [r for r, _ in readings], [t for _, t in readings])

    def _search_joined(self, waiting: list[tuple[str, str, bytes]], datas: list[bytes], texts: list[str] | None,
                       patterns: bool = True) -> None:
        """Searches `datas` joined. `texts`, when given, holds one character for each byte of `datas`."""
        joined = b"\n".join(datas)
        text = "\n".join(texts) if texts is not None else None
        spans = self.spans(joined, text, patterns)
        if any(kind == "vault-error" for _, _, kind, _ in spans):
            for path, inside, _ in waiting:
                self.add(path, inside, 0, "vault-error")
            spans = [span for span in spans if span[2] != "vault-error"]
        starts = list(accumulate((len(d) + 1 for d in datas[:-1]), initial=0))
        for in_text in (False, True):
            chosen = sorted((s, e, k) for s, e, k, t in spans if t == in_text)
            if not chosen:
                continue
            if in_text:
                if text is None:
                    text = joined.decode("utf-8", "surrogateescape")
                    lengths = (len(d.decode("utf-8", "surrogateescape")) + 1 for d in datas[:-1])
                    starts = list(accumulate(lengths, initial=0))
                source, newline = text, "\n"
            else:
                source, newline = joined, b"\n"
            part, at, line = -1, 0, 1
            for start, end, kind in chosen:
                here = bisect.bisect_right(starts, start) - 1
                if here != part:
                    part, at, line = here, starts[here], 1
                line += source.count(newline, at, start)
                at = start
                end = min(end, starts[part + 1] - 1) if part + 1 < len(starts) else end
                matched = source[start:end]
                path, inside, _ = waiting[part]
                self.add(path, inside, line, kind,
                         matched.encode("utf-8", "surrogatepass") if in_text else matched)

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
        shown, at = [], 0
        for start, end, _ in sorted(hidden):
            shown.append(raw[at:max(at, start)] + (b"\xe2\x80\xa6" if end > at else b""))
            at = max(at, end)
        shown_name = (b"".join(shown) + raw[at:]).decode("utf-8", "replace")
        if note:
            for start, end, kind in hidden:
                if path is None:
                    self.add(shown_name, "", 0, kind, raw[start:end])
                else:
                    self.add(path, _where(inside, shown_name), 0, kind, raw[start:end])
        return shown_name

    # --- One file, and what is inside it --------------------------------------------------------

    def files(self, files: Iterable[tuple[str, bytes]]) -> None:
        """Every file by its name and its bytes: the one search `pack` and `check_files` share."""
        for name, data in files:
            shown = self.name(name)
            if _env_file(name):
                self.add(shown, "", 0, "env-file")
            self.check(shown, data)
        self.flush()

    def check(self, path: str, data: bytes) -> None:
        """One file of the pack: searched, opened where a key lands by accident, and refused when it
        is a binary of no named kind."""
        if self.open(path, "", data, 0) is None:
            self.add(path, "", 0, "unreadable")

    def open(self, path: str, inside: str, data: bytes, depth: int, searched: bool = False) -> str | None:
        """Searches `data` (unless `searched`), opens it when it is a zip, a PDF or a PNG, and says
        which named kind it is, or None."""
        if not searched:
            self.search(path, inside, data)
        kind = _kind(data)
        opener = {"zip": self._zip, "pdf": self._pdf, "png": self._png}.get(kind)
        if opener is not None:
            try:
                if depth >= MOST_DEPTH:
                    raise _Unreadable
                opener(path, inside, data, depth)
            except (_Unreadable, zipfile.BadZipFile, zlib.error, struct.error, EOFError, ValueError,
                    NotImplementedError, IndexError, RuntimeError, OSError, KeyError):
                self.add(path, inside, 0, "unreadable")
        return kind

    def _room(self, picture: bool = False) -> int:
        return min(MOST_INSIDE, MOST_PICTURES - self.pictures if picture else MOST_OPENED - self.opened)

    def _inflate(self, data: bytes, past_budget_refuses: bool = True, picture: bool = False) -> bytes | None:
        """Every zlib stream at the start of `data`, one after another, unpacked within the budget
        (a picture's pixels within their own). Past it: refused, or, when `past_budget_refuses` is
        off, None (not opened: its raw bytes were searched). A stream cut short gives what it holds
        up to the cut."""
        room, out, size = self._room(picture), [], 0
        inflater, at, pending = zlib.decompressobj(), 0, b""
        while True:
            self.on_time()
            if not pending:
                if at >= len(data):
                    break
                pending, at = data[at:at + PIECE], min(at + PIECE, len(data))
            try:
                piece = inflater.decompress(pending, room + 1 - size)
            except zlib.error:
                break
            pending = inflater.unconsumed_tail
            out.append(piece)
            size += len(piece)
            if size > room:
                if past_budget_refuses:
                    raise _Unreadable
                return None
            if inflater.eof:
                at -= len(inflater.unused_data) + len(pending)
                if not _zlib_head(data[at:at + 2]):
                    break
                inflater, pending = zlib.decompressobj(), b""
        if picture:
            self.pictures += size
        else:
            self.opened += size
        return b"".join(out)

    def _zip(self, path: str, inside: str, data: bytes, depth: int) -> None:
        """Every member opened and searched like a file. A member that cannot be read refuses the zip."""
        end = data.rfind(b"PK\x05\x06", max(0, len(data) - 65_557))
        if end >= 0 and len(data) >= end + 12:
            (count,) = struct.unpack_from("<H", data, end + 10)
            if count != 0xFFFF and self.members + count > MOST_MEMBERS:
                raise _Unreadable  # refused before the list is read: it may be long
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            self.members += len(members)
            if self.members > MOST_MEMBERS:
                raise _Unreadable
            for member in members:  # a folder's entry is read too: it may hold bytes
                self.on_time()
                if member.flag_bits & 0x1:
                    raise _Unreadable  # locked with a password: cannot be read
                room, parts, size = self._room(), [], 0
                with archive.open(member) as opened:
                    while size <= room:
                        self.on_time()
                        piece = opened.read(min(PIECE, room + 1 - size))
                        if not piece:
                            break
                        parts.append(piece)
                        size += len(piece)
                if size > room:
                    raise _Unreadable
                self.opened += size
                where = _where(inside, self.name(member.filename, path, inside))
                if _env_file(member.filename):
                    self.add(path, where, 0, "env-file")
                self.open(path, where, b"".join(parts), depth + 1)

    def _png(self, path: str, inside: str, data: bytes, depth: int) -> None:
        """Opens a PNG's compressed text and its pixels. Its chunks are walked by their lengths up to
        the end mark or the first that does not fit; every byte was searched raw before."""
        at, n, pixels, frames = 8, 0, [], []
        while at + 8 <= len(data):
            self.on_time()
            (length,) = struct.unpack_from(">I", data, at)
            kind, body = data[at + 4:at + 8], data[at + 8:at + 8 + length]
            at += 12 + length
            if kind == b"IDAT":
                pixels.append(body)
            elif kind == b"fcTL":
                frames.append([])
            elif kind == b"fdAT":
                if not frames:
                    frames.append([])
                frames[-1].append(body[4:])
            elif kind in (b"zTXt", b"iCCP", b"iTXt"):
                keyword_end = body.find(b"\0")
                if keyword_end < 0:
                    continue
                rest = body[keyword_end + 2:]  # after the keyword, its end, and the method
                if kind == b"iTXt":
                    if body[keyword_end + 1:keyword_end + 2] != b"\x01":
                        continue  # not compressed: searched raw already
                    rest = body[keyword_end + 3:]
                    rest = rest[rest.find(b"\0") + 1:]  # past the language
                    rest = rest[rest.find(b"\0") + 1:]  # past the translated keyword
                n += 1
                self._open_inflated(path, _where(inside, f"{kind.decode()} {n}"), rest, depth)
            elif kind == b"IEND":
                break
        if pixels:
            self._open_inflated(path, _where(inside, "pixels"), b"".join(pixels), depth, picture=True)
        for number, frame in enumerate(frames, 1):
            if frame:
                self._open_inflated(path, _where(inside, f"frame {number}"), b"".join(frame), depth, picture=True)

    def _open_inflated(self, path: str, where: str, compressed: bytes, depth: int, picture: bool = False) -> None:
        """A picture's compressed part, opened; past the budget left unopened, its raw bytes searched."""
        opened = self._inflate(compressed, past_budget_refuses=False, picture=picture)
        if opened is not None:
            self.open(path, where, opened, depth + 1)

    def _pdf(self, path: str, inside: str, data: bytes, depth: int) -> None:
        """Walks the PDF once, outside its strings and comments, and opens every stream by the
        dictionary that stands right before it. Nothing here refuses: what cannot be read was
        searched raw. Runs of the same sign are read at once, so a file of nothing but signs is walked
        in time that grows with its bytes."""
        opened: deque[int] = deque(maxlen=64)
        last: tuple[int, int] | None = None
        strings = hexes = True
        at, n = 0, 0
        ends = _Next(data, b"endstream")
        words: list[bytes] = []
        # fonts that show words by their own codes, and a part left unopened past the budget
        flags = {"codes": b"/Identity-H" in data or b"/Identity-V" in data, "unopened": False}
        while True:
            self.on_time()
            token = _PDF_WALK[strings, hexes].search(data, at)
            if token is None:
                break
            sign, at = token.group(), token.end()
            if sign == b"(":
                close = _pdf_string_end(data, at, self.on_time)
                if close < 0:
                    strings = False  # no string closes after this one either: walk on without strings
                else:
                    at = close
            elif sign == b"%":
                at = _PDF_COMMENTS.match(data, token.start()).end()
            elif sign == b"<":
                close = data.find(b">", at)
                if close < 0:
                    hexes = False
                else:
                    at = close + 1
            elif sign in (b"<<", b">>"):
                at = _pdf_angles_end(data, token.start())
                run_start = token.start()
                if data.find(b">>", run_start, at) < 0:  # only <<: the last ones are all that count
                    run_start = max(run_start, at - 2 * opened.maxlen)
                for i in range(run_start, at, 2):  # a run of << and >>, read at once
                    if data[i] == 0x3C:
                        opened.append(i)
                    elif opened:
                        start = opened.pop()
                        if not opened:
                            last = (start, i + 2)
            elif token.start() and data[token.start() - 1:token.start()].isalnum():
                at = token.start() + len(b"stream")  # part of a longer word, such as "endstream"
            else:  # the word "stream": its dictionary is the one right before it, if any
                if sign.endswith(b"\r") and data[at:at + 1] == b"\n":
                    at += 1
                own = last is not None and not opened and not data[last[1]:token.start()].strip()
                dictionary = data[last[0]:last[1]] if own else b""
                last = None
                n += 1
                at = self._pdf_stream(path, _where(inside, f"stream {n}"), data, dictionary, at, ends, depth,
                                      words, flags)
        self._pdf_words(path, inside, data, words, flags)

    def _pdf_words(self, path: str, inside: str, data: bytes, words: list[tuple[bytes, bool]], flags: dict) -> None:
        """The words the pages show, searched together. When most of them are shown in a font's own
        codes, which only the font's map turns into letters, they are not guessed at: the file gets
        one finding the Owner may let through, for this file as it is. Most: some shown through an
        Identity font, or more than half of the strings shown; a few odd bytes among readable words
        (a typesetter's ligatures) are not. A part left unopened past the budget gets its own."""
        shown = b"\n".join(text for text, _ in words if text)
        if shown:
            self.search(path, _where(inside, "words"), shown)
        unread = sum(1 for _, odd in words if odd)
        if unread and (flags["codes"] or unread * 2 > len(words)):
            self.add(path, inside, 0, "pdf-words", hashlib.sha256(data).digest())
        if flags["unopened"]:
            self.add(path, inside, 0, "pdf-part", hashlib.sha256(data).digest())

    def _pdf_stream(self, path: str, where: str, data: bytes, dictionary: bytes, start: int, ends: _Next,
                    depth: int, words: list[tuple[bytes, bool]], flags: dict) -> int:
        """Opens one stream under each reading of its dictionary, adds the words a page's stream shows
        to `words`, and says where the walk goes on."""
        entries = _pdf_dictionary(dictionary, self.on_time)
        page = _pdf_page_like(entries)
        picture = b"/Image" in entries.get(b"/Subtype", [])
        bodies: list[tuple[int, int]] = []
        for length in _distinct(entries.get(b"/Length", [])):
            if isinstance(length, int) and 0 <= length <= len(data) - start:
                close = _PDF_STREAM_END.match(data, start + length)
                if close:
                    bodies.append((start + length, close.end()))
        if not bodies:
            end = ends.find(start)
            bodies.append((end, end + len(b"endstream")) if end >= 0 else (len(data), len(data)))
        chains = [_pdf_filters(value) for value in _distinct(entries.get(b"/Filter", []))]
        parms = _distinct(entries.get(b"/DecodeParms", [])) or [None]
        seen: set[bytes] = set()
        for body_end, _ in bodies[:4]:
            body = data[start:body_end]
            readings = [chain for chain in chains if chain][:4] or [[]]
            if _zlib_head(body[:2]) and not any(name in _FLATE for chain in readings for name in chain):
                readings.append([b"/FlateDecode"])  # Flate by its bytes, when the dictionary did not say
            for chain in readings:
                for parm in parms[:4]:
                    decoded, unopened = self._pdf_decode(body, chain, _pdf_parms(parm, len(chain)), picture)
                    flags["unopened"] = flags["unopened"] or (unopened and not picture)
                    mark = hashlib.blake2b(decoded if decoded is not None else body, digest_size=16).digest()
                    if mark in seen:
                        continue
                    seen.add(mark)
                    opened = body if decoded is None else decoded
                    if decoded is None:  # nothing undone: the body is as it stands, searched raw already
                        self.open(path, where, body, depth + 1, searched=True)
                    else:
                        self.open(path, where, decoded, depth + 1)
                        flags["codes"] = flags["codes"] or b"/Identity-H" in decoded or b"/Identity-V" in decoded
                    if page:
                        words.extend(_pdf_shown(opened, self.on_time))
        return bodies[0][1]

    def _pdf_decode(self, body: bytes, chain: list[bytes], parms: list[object],
                    picture: bool) -> tuple[bytes | None, bool]:
        """`body` with each filter of `chain` undone in turn, up to the first not opened here, or None
        when not even the first was; and whether a filter was left undone because it opens past the
        budget (a picture's own)."""
        undone = False
        for name, parm in zip(chain, parms):
            try:
                if name in _FLATE:
                    opened = self._inflate(body, past_budget_refuses=False, picture=picture)
                    if opened is None:
                        return (body if undone else None), True  # not opened: its raw bytes were searched
                    body = _undo_predictor(opened, parm, self.on_time)
                elif name in (b"/ASCIIHexDecode", b"/AHx"):
                    hexed = re.sub(rb"[^0-9A-Fa-f]", b"", body.split(b">", 1)[0])
                    body = binascii.unhexlify(hexed + b"0" * (len(hexed) % 2))
                elif name in (b"/ASCII85Decode", b"/A85"):
                    coded = re.sub(rb"\s", b"", body.split(b"~>", 1)[0])
                    body = base64.a85decode(coded[2:] if coded.startswith(b"<~") else coded)
                else:
                    break
            except (ValueError, binascii.Error):
                break
            undone = True
        return (body if undone else None), False


# --- What a file is -----------------------------------------------------------------------------


def _text(data: bytes) -> bool:
    """Text of any code page: no NUL byte; or two-byte text (UTF-16, with its mark or without), whose
    NUL bytes belong to its characters."""
    if b"\0" not in data:
        return True
    body, encodings = data, ("utf-16-le", "utf-16-be")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        body, encodings = data[2:], ("utf-16-le" if data[:2] == b"\xff\xfe" else "utf-16-be",)
    if len(body) % 2:
        return False
    for encoding in encodings:
        try:
            if not _CONTROL.search(body.decode(encoding)):
                return True
        except UnicodeDecodeError:
            continue
    return False


def _mp3(data: bytes) -> bool:
    if data[:3] == b"ID3":
        return True
    if len(data) < 4 or data[0] != 0xFF or data[1] & 0xE0 != 0xE0:
        return False
    return (data[1] >> 3) & 3 != 1 and (data[1] >> 1) & 3 != 0 and data[2] >> 4 not in (0, 15) and (data[2] >> 2) & 3 != 3


_DIB_SIZES = frozenset(struct.pack("<I", size) for size in (12, 40, 52, 56, 64, 108, 124))
_HEIC_BRANDS = frozenset({b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1", b"avif"})

NAMED_KINDS: tuple[tuple[str, Callable[[bytes], bool]], ...] = (
    ("zip", lambda d: d[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")),  # docx, xlsx, pptx and the like
    ("png", lambda d: d[:8] == b"\x89PNG\r\n\x1a\n"),
    ("pdf", lambda d: b"%PDF-" in d[:1024]),
    ("jpeg", lambda d: d[:3] == b"\xff\xd8\xff"),
    ("gif", lambda d: d[:6] in (b"GIF87a", b"GIF89a")),
    ("webp", lambda d: d[:4] == b"RIFF" and d[8:12] == b"WEBP"),
    ("wav", lambda d: d[:4] in (b"RIFF", b"RIFX") and d[8:12] == b"WAVE"),
    ("bmp", lambda d: d[:2] == b"BM" and d[14:18] in _DIB_SIZES),
    ("ico", lambda d: d[:4] in (b"\0\0\1\0", b"\0\0\2\0") and d[4:6] != b"\0\0"),
    ("tiff", lambda d: d[:4] in (b"II*\0", b"MM\0*")),
    ("heic", lambda d: d[4:8] == b"ftyp" and d[8:12] in _HEIC_BRANDS),
    ("mp4", lambda d: d[4:8] == b"ftyp"),  # and what is built like it: m4a, mov
    ("woff", lambda d: d[:4] == b"wOFF"),
    ("woff2", lambda d: d[:4] == b"wOF2"),
    ("ttf", lambda d: d[:4] in (b"\0\1\0\0", b"true", b"ttcf")),
    ("otf", lambda d: d[:4] == b"OTTO"),
    ("mp3", _mp3),
    ("svg", lambda d: b"<svg" in d[:4096] and _text(d)),
    ("text", _text),
)
"""THE LIST: the kinds of file that pass once their bytes were searched and opened and nothing was
found, each told by its first bytes, never by its name. A binary file of no kind here is refused."""


def _kind(data: bytes) -> str | None:
    for kind, test in NAMED_KINDS:
        if test(data):
            return kind
    return None


_CONTROL = re.compile("[\x00-\x08\x0e-\x1f]")


def _zlib_head(two: bytes) -> bool:
    return len(two) == 2 and two[0] & 0x0F == 8 and two[0] >> 4 <= 7 and (two[0] << 8 | two[1]) % 31 == 0


# --- PDF ------------------------------------------------------------------------------------------


def _pdf_walk(strings: bool, hexes: bool) -> re.Pattern[bytes]:
    """The signs the walk stops at: << and >>, a comment, the word "stream"; a string's "(" and a hex
    string's "<" until one is found that does not close. Plain words only, so the search is fast."""
    signs = [rb"<<", rb">>", rb"%", rb"stream[\r\n]"]
    if strings:
        signs.insert(0, rb"\(")
    if hexes:
        signs.append(rb"<")
    return re.compile(b"|".join(signs))


_PDF_WALK = {(s, h): _pdf_walk(s, h) for s in (True, False) for h in (True, False)}
_PDF_ANGLE_RUN = re.compile(rb"[<>]+")


def _pdf_angles_end(data: bytes, at: int) -> int:
    """Where the run of `<<` and `>>` that starts at `at` ends. The same answer as matching
    `(?:<<|>>)+`, which takes seconds on 25 MB of them: here the two halves of each pair are compared
    all at once, and the first pair whose halves differ (`<>`, `><`) ends the run."""
    pairs = (_PDF_ANGLE_RUN.match(data, at).end() - at) // 2
    first, second = data[at:at + 2 * pairs:2], data[at + 1:at + 2 * pairs:2]
    if first != second:
        differ = int.from_bytes(first, "big") ^ int.from_bytes(second, "big")
        pairs -= (differ.bit_length() + 7) // 8
    return at + 2 * pairs
_PDF_COMMENTS = re.compile(rb"(?:%[^\r\n]*[\r\n\t\f ]*)+")
_PDF_STRING = re.compile(rb"\\.|\(+|\)+", re.DOTALL)
_PDF_STREAM_END = re.compile(rb"[\r\n \t]{0,4}endstream")
_PDF_INT = re.compile(rb"[+-]?\d{1,12}")
_PDF_DELIMITERS = rb"\x00\t\n\x0c\r /<>\[\]()%{}"
_PDF_LEX = re.compile(
    rb"(?P<space>[\x00\t\n\x0c\r ]+)|(?P<comment>%[^\r\n]*)|(?P<name>/[^" + _PDF_DELIMITERS + rb"]*)"
    rb"|(?P<open><<)|(?P<close>>>)|(?P<lb>\[)|(?P<rb>\])|(?P<string>\()"
    rb"|(?P<hex><[0-9A-Fa-f\x00\t\n\x0c\r ]*>)|(?P<word>[^" + _PDF_DELIMITERS + rb"]+)|(?P<other>.)",
    re.DOTALL,
)
_PDF_HASH = re.compile(rb"#([0-9A-Fa-f]{2})")
_FLATE = frozenset({b"/FlateDecode", b"/Fl"})


class _Next:
    """Where the next `needle` stands from a place, found once: a walk that asks again and again
    reads the bytes once."""

    def __init__(self, data: bytes, needle: bytes):
        self.data, self.needle, self.found = data, needle, -2

    def find(self, start: int) -> int:
        if self.found == -1 or self.found >= start:
            return self.found
        self.found = self.data.find(self.needle, start)
        return self.found


def _pdf_string_end(data: bytes, at: int, tick: Callable[[], None]) -> int:
    """Where a PDF string that opened just before `at` closes, or -1: brackets nest, a backslash
    escapes. A run of the same bracket is read at once."""
    depth = 1
    while True:
        tick()
        sign = _PDF_STRING.search(data, at)
        if not sign:
            return -1
        run = sign.end() - sign.start()
        if data[sign.start()] == 0x5C:
            at = sign.end()
        elif data[sign.start()] == 0x28:
            depth += run
            at = sign.end()
        elif run >= depth:
            return sign.start() + depth
        else:
            depth -= run
            at = sign.end()


def _pdf_dictionary(dictionary: bytes, tick: Callable[[], None]) -> dict[bytes, list[object]]:
    """A stream's dictionary as each key's values, every time it is written: a name (`#` escapes read
    as a reader reads them) as bytes, a number as int, an array as a list, a dictionary as a dict,
    anything else as None. Read as far as it reads, up to MOST_DICTIONARY_WORDS words."""
    words: list[tuple[str, bytes]] = []
    at = 0
    for _ in range(MOST_DICTIONARY_WORDS):
        if at >= len(dictionary):
            break
        tick()
        match = _PDF_LEX.match(dictionary, at)
        kind, at = match.lastgroup, match.end()
        if kind == "string":
            close = _pdf_string_end(dictionary, at, tick)
            if close < 0:
                break
            at = close
        elif kind == "name":
            words.append((kind, _PDF_HASH.sub(lambda m: bytes([int(m[1], 16)]), match.group())))
        elif kind not in ("space", "comment"):
            words.append((kind, match.group()))
    try:
        first = next(i for i, (kind, _) in enumerate(words) if kind == "open")
    except StopIteration:
        return {}
    value, _ = _pdf_value(words, first, 0)
    return value if isinstance(value, dict) else {}


def _pdf_value(words: list[tuple[str, bytes]], i: int, depth: int) -> tuple[object, int]:
    kind, word = words[i]
    if depth > 32:
        return None, i + 1
    if kind == "open":
        entries: dict[bytes, list[object]] = {}
        i += 1
        while i < len(words) and words[i][0] != "close":
            if words[i][0] != "name":
                i += 1  # a word where a key should be: read past it
                continue
            key = words[i][1]
            i += 1
            if i >= len(words) or words[i][0] == "close":
                break
            value, i = _pdf_value(words, i, depth + 1)
            entries.setdefault(key, []).append(value)
        return entries, i + 1
    if kind == "lb":
        items: list[object] = []
        i += 1
        while i < len(words) and words[i][0] not in ("rb", "close"):
            value, i = _pdf_value(words, i, depth + 1)
            items.append(value)
        return items, i + 1 if i < len(words) and words[i][0] == "rb" else i
    if kind == "name":
        return word, i + 1
    if kind == "word" and _PDF_INT.fullmatch(word):
        if i + 2 < len(words) and _PDF_INT.fullmatch(words[i + 1][1]) and words[i + 2][1] == b"R":
            return None, i + 3  # a reference to another object: not read here
        return int(word), i + 1
    return None, i + 1


_PDF_SHOW = {
    strings: re.compile(rb"|".join(([rb"\("] if strings else []) + [rb"<", rb"TJ", rb"Tj", rb"'", rb'"']))
    for strings in (True, False)
}
"""What the word reader stops at: a string, a hex string, the operators that show them. Plain words
only, so the search is fast; "(" until a string is found that does not close."""
_PDF_HEX_REST = re.compile(rb"[0-9A-Fa-f\x00\t\n\x0c\r ]*>")
_PDF_ESCAPE = re.compile(rb"\\([nrtbf()\\]|[0-7]{1,3}|\r\n|\r|\n)?")
_PDF_ESCAPED = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}
_UNREAD_BYTE = re.compile(rb"[\x00-\x08\x0b\x0e-\x1f]")


def _pdf_page_like(entries: dict[bytes, list[object]]) -> bool:
    """Whether a stream's dictionary is a page's or a form's, whose bytes draw words: not a picture,
    a font, a profile, a function or one of the PDF's own tables."""
    kinds = entries.get(b"/Subtype", []) + entries.get(b"/Type", [])
    return bool(entries) and all(kind in (b"/Form", b"/XObject") for kind in kinds) and not any(
        key in entries for key in (b"/Length1", b"/Length2", b"/Length3", b"/N", b"/FunctionType", b"/BitsPerComponent"))


def _pdf_unescaped(match: re.Match[bytes]) -> bytes:
    sign = match.group(1)
    if sign is None or sign in (b"\r\n", b"\r", b"\n"):
        return b""  # a lone backslash is dropped; one at a line's end joins the lines
    if sign[:1].isdigit():
        return bytes([int(sign, 8) & 0xFF])
    return _PDF_ESCAPED[sign]


def _pdf_word_at(content: bytes, word: bytes, at: int, tick: Callable[[], None]) -> int:
    """Where `word` next stands alone (no letter or digit on either side) from `at`, or -1. Each find
    starts after the last, so all the finds of one stream read it once."""
    while True:
        tick()
        at = content.find(word, at)
        if at < 0:
            return -1
        end = at + len(word)
        if not content[at - 1:at].isalnum() and not content[end:end + 1].isalnum():
            return at
        at += 1


def _without_inline_pictures(content: bytes, tick: Callable[[], None]) -> bytes:
    """`content` without its small pictures (`BI` ... `ID` bytes `EI`), found by plain finds that only
    go forward. A picture with no `EI` runs to the end."""
    kept, at = [], 0
    while True:
        begin = _pdf_word_at(content, b"BI", at, tick)
        data = _pdf_word_at(content, b"ID", begin + 2, tick) if begin >= 0 else -1
        if data < 0:
            break
        kept.append(content[at:begin])
        end = _pdf_word_at(content, b"EI", data + 2, tick)
        if end < 0:
            return b" ".join(kept)
        at = end + 2
    kept.append(content[at:])
    return b" ".join(kept)


def _pdf_shown(content: bytes, tick: Callable[[], None]) -> list[tuple[bytes, bool]]:
    """The words a page's stream shows: the strings of each `TJ` array joined (the numbers between
    them only move the pen), and each `Tj`, `'` and `"` string; each with whether it holds bytes that
    are no letter in any code page (a font's own codes). A lone plain string stands in the stream as
    it is, searched already, so its words are left empty: one key is one finding."""
    if b"BI" in content:
        content = _without_inline_pictures(content, tick)  # a small picture's bytes, not words
    shown: list[tuple[bytes, bool]] = []
    strings: list[bytes] = []
    as_written, read_strings, at = True, True, 0
    while True:  # forward only: each string is read once, and one that does not close ends strings
        tick()
        sign = _PDF_SHOW[read_strings].search(content, at)
        if sign is None:
            break
        token, at = sign.group(), sign.end()
        if token == b"(":
            close = _pdf_string_end(content, at, tick)
            if close < 0:
                read_strings = False
                continue
            raw, at = content[at:close - 1], close
            strings.append(_PDF_ESCAPE.sub(_pdf_unescaped, raw))
            as_written = as_written and b"\\" not in raw
        elif token == b"<":
            rest = _PDF_HEX_REST.match(content, at)  # stops at the first byte that is not hex: "<<" is not one
            if rest is None:
                continue
            hexed = re.sub(rb"[^0-9A-Fa-f]", b"", rest.group())
            strings.append(binascii.unhexlify(hexed + b"0" * (len(hexed) % 2)))
            as_written, at = False, rest.end()
        elif token[:1] == b"T" and (content[sign.start() - 1:sign.start()].isalnum() or content[at:at + 1].isalnum()):
            continue  # part of a longer word
        elif strings:
            text = b"".join(strings)
            unread = bool(_UNREAD_BYTE.search(text))
            shown.append((b"" if as_written and len(strings) == 1 else text, unread))
            strings, as_written = [], True
    return shown


def _distinct(values: list[object], most: int = 4) -> list[object]:
    """The first `most` different values: only so many readings are tried, and the list is read once."""
    out: list[object] = []
    for value in values:
        if value not in out:
            out.append(value)
            if len(out) == most:
                break
    return out


def _pdf_filters(value: object) -> list[bytes]:
    if isinstance(value, bytes):
        return [value]
    if isinstance(value, list):
        return [name for name in value if isinstance(name, bytes)]
    return []


def _pdf_parms(value: object, count: int) -> list[object]:
    items = value if isinstance(value, list) else [value]
    return (items + [None] * count)[:max(count, len(items))]


def _first_int(parms: dict, key: bytes, default: int) -> int:
    values = parms.get(key) or [default]
    return values[0] if isinstance(values[0], int) else default


def _undo_predictor(data: bytes, parms: object, tick: Callable[[], None]) -> bytes:
    """`data` with a PDF predictor undone: 2 (the TIFF one, 8 bits a component) or 10 to 15 (PNG's
    row filters). Anything else, or parameters out of range, gives `data` as it is."""
    if not isinstance(parms, dict):
        return data
    predictor = _first_int(parms, b"/Predictor", 1)
    colors, bits, columns = (_first_int(parms, b"/Colors", 1), _first_int(parms, b"/BitsPerComponent", 8),
                             _first_int(parms, b"/Columns", 1))
    if not (1 <= colors <= 32 and bits in (1, 2, 4, 8, 16) and 1 <= columns <= 1 << 20):
        return data
    width, step = (colors * bits * columns + 7) // 8, max(1, colors * bits // 8)
    if width >= len(data):
        return data  # not one whole row: nothing to undo
    if predictor == 2 and bits == 8:
        add, rows = _Bytewise(width), []
        for at in range(0, len(data), width):
            tick()
            rows.append(add.prefix(data[at:at + width], colors))
        return b"".join(rows)
    if 10 <= predictor <= 15:
        return _png_rows(data, width, step, tick)
    return data


class _Bytewise:
    """Byte by byte sums, 256 wrapping to 0, on whole rows at once as integers."""

    def __init__(self, width: int):
        self.width = width
        self.low = int.from_bytes(b"\x7f" * width, "big")
        self.high = int.from_bytes(b"\x80" * width, "big")

    def add(self, a: int, b: int) -> int:
        return ((a & self.low) + (b & self.low)) ^ ((a ^ b) & self.high)

    def prefix(self, row: bytes, step: int) -> bytes:
        """Each byte plus the one `step` before it, as undone in turn from the left."""
        if len(row) != self.width:
            return row
        x, shift = int.from_bytes(row, "big"), step
        while shift < self.width:
            x = self.add(x, x >> 8 * shift)
            shift *= 2
        return x.to_bytes(self.width, "big")

    def up(self, row: bytes, prior: bytes) -> bytes:
        if len(row) != self.width:
            return row
        return self.add(int.from_bytes(row, "big"), int.from_bytes(prior, "big")).to_bytes(self.width, "big")


def _png_rows(data: bytes, width: int, step: int, tick: Callable[[], None]) -> bytes:
    """PNG's five row filters undone: none, sub and up on whole rows; average and paeth byte by byte."""
    add, out, prior = _Bytewise(width), [], bytes(width)
    for at in range(0, len(data), width + 1):
        tick()
        kind, row = data[at], data[at + 1:at + 1 + width]
        if len(row) < width:
            out.append(row)
            break
        if kind == 1:
            row = add.prefix(row, step)
        elif kind == 2:
            row = add.up(row, prior)
        elif kind in (3, 4):
            done = bytearray(row)
            for i in range(width):
                if not i & 0xFFFFF:
                    tick()  # a row may be long: the clock is read every MB
                left = done[i - step] if i >= step else 0
                if kind == 3:
                    done[i] = (done[i] + ((left + prior[i]) >> 1)) & 0xFF
                else:
                    corner = prior[i - step] if i >= step else 0
                    guess = left + prior[i] - corner
                    near_left, near_up, near_corner = abs(guess - left), abs(guess - prior[i]), abs(guess - corner)
                    if near_left <= near_up and near_left <= near_corner:
                        done[i] = (done[i] + left) & 0xFF
                    elif near_up <= near_corner:
                        done[i] = (done[i] + prior[i]) & 0xFF
                    else:
                        done[i] = (done[i] + corner) & 0xFF
            row = bytes(done)
        out.append(row)
        prior = row
    return b"".join(out)


def _where(inside: str, part: str) -> str:
    return f"{inside}/{part}" if inside else part


def _env_file(name: str) -> bool:
    base = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return base == ".env" or base.startswith(".env.") or base.endswith(".env")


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
        return read_at_most(opened, room)


READ_PIECE = 1024 * 1024
"""The most one read asks for. One read of `most + 1` makes a buffer of that size for a file of any size: 122 ms
for a 17-byte file under a 500 MB limit (brief 340)."""


def read_at_most(opened, most: int) -> bytes:
    """What `opened.read(most + 1)` hands back, read in pieces of READ_PIECE: the whole file when it holds at most
    `most` bytes, else its first `most + 1`, so the caller sees it is past the limit and refuses it whole. The one
    read of a file for a check, here and in `cloud_pack`."""
    pieces, left = [], most + 1
    while left > 0:
        piece = opened.read(min(READ_PIECE, left))
        if not piece:
            break
        pieces.append(piece)
        left -= len(piece)
    return b"".join(pieces)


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




def _left_out(name: str) -> bool:
    """Whether any part of `name` is in LEFT_OUT, in any case, with any dots or spaces after it (which
    Windows drops from a name)."""
    return any(part.rstrip(". ").casefold() in LEFT_OUT for part in name.split("/"))


def pack(
    folder: str | os.PathLike,
    chosen: str | Iterable[str] | None = None,
    *,
    vault_match: VaultMatch | None = None,
    waived: Iterable[str] = (),
    most_bytes: int = MOST_BYTES,
) -> Packed:
    """Packs the chosen files and folders of `folder` (all of it when none are chosen) and checks the
    packed bytes. `Packed.data` is what may be sent, and is there only when nothing stands in the way;
    `Packed.left_out` names what LEFT_OUT kept out. `waived` holds the ids of findings the Owner let
    through; a Vault value is never let through. A chosen name out of the folder, through a link, or
    naming a stream is refused with ValueError."""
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
    left_out: list[str] = []
    size = 0

    def refuse(name: str, kind: str) -> None:
        run.add(run.name(name, note=False), "", 0, kind)

    def take(name: str, parent: tuple[int, int] | None) -> None:
        nonlocal size
        run.on_time()
        if name and _left_out(name):
            left_out.append(run.name(name, note=False))
            return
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

    data = b""
    try:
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
            run.files((member.filename, archive.read(member)) for member in archive.infolist())
    except _TooSlow:
        run.findings.append(Finding("", "", 0, "too-slow", False, "too-slow"))

    let_through = set(waived)
    findings = [f for f in run.findings if not (f.waivable and f.id in let_through)]
    if run.many:
        findings.append(Finding("", "", 0, "many", False, "many"))
    logger.info(
        "key check: %d files, %d bytes, %d left out, %d findings %s, %d let through",
        len(files), size, len(left_out), len(findings), dict(sorted(Counter(f.kind for f in findings).items())),
        len(run.findings) - len(findings) + (1 if run.many else 0),
    )
    return Packed(tuple(findings), None if findings else data, len(files), size, tuple(sorted(left_out)))


class _Full(Exception):
    """The pack holds as much as it may."""


def unpacked(data: bytes) -> dict[str, bytes]:
    """The files of a pack, by their paths: what was checked, and what is sent."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {member.filename: archive.read(member) for member in archive.infolist()}


# --- The way back: unpacking a pack (stage 7, phase 14a, brief 131; the orchestrator's ruling) -----

MOST_UNPACKED_ENTRIES = 2000
"""The most files `unpack` takes from one pack: the contract's most files in one pack."""
MOST_RATIO = 1
"""The most bytes an entry may unpack to for each byte stored. `pack` stores and never compresses, so 1."""
_UNPACK_TIME = (1980, 1, 1, 0, 0, 0)
_UNPACK_MODE = 0o644 << 16
_NAME_CHARACTERS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 ._-()@+,=~")
"""The only characters a name may hold: ASCII letters and digits and these few marks (review 133)."""
MOST_NAME = 160
"""The longest path one name may be, so the data folder, the store's folder and the name stay within
what Windows writes."""
MOST_NAME_PART = 100
_WINDOWS_NAMES = frozenset({"con", "prn", "aux", "nul", "conin$", "conout$", "clock$"}
                           | {f"{kind}{n}" for kind in ("com", "lpt") for n in range(10)})
_SUPERSCRIPT_DIGITS = str.maketrans("\u00b9\u00b2\u00b3\u2070\u2074\u2075\u2076\u2077\u2078\u2079", "1230456789")
_SHORT = re.compile(r"~\d")
_LOCAL_HEADER = 30
_END_RECORD = 22


def windows_name(part: str) -> bool:
    """Whether Windows keeps `part` for a device, in any form: any case, a superscript digit, spaces before
    the dot, any ending (`COM\u00b9`, `con .txt`, `Lpt9.tar.gz`)."""
    stem = part.split(".")[0].rstrip(" ").translate(_SUPERSCRIPT_DIGITS).casefold()
    return stem in _WINDOWS_NAMES


def plain_path(path: object) -> list[str]:
    """The parts of a relative path, when Windows and Linux both write it plainly inside a folder: the one
    name rule of the add-on for what it opens or adds (`unpack`, the Library's paths). ASCII from
    `_NAME_CHARACTERS` only; no part empty, `.` or `..`, with a space at either end or a dot at the end,
    a name Windows keeps, or what Windows can read as a short name. Raises ValueError, saying why."""
    if not isinstance(path, str) or not 0 < len(path) <= MOST_NAME:
        raise ValueError(f"a name is empty or longer than {MOST_NAME} characters")
    if not set(path) <= _NAME_CHARACTERS | {"/"}:
        raise ValueError("a name holds a character other than letters, digits and . _ - ( ) @ + , = ~ and space")
    parts = path.split("/")
    for part_ in parts:
        if part_ in ("", ".", "..") or len(part_) > MOST_NAME_PART or part_ != part_.strip() or part_.endswith("."):
            raise ValueError("a name leads outside, or cannot be written plainly on Windows")
        if windows_name(part_):
            raise ValueError("a name is one Windows keeps for itself")
        if _SHORT.search(part_):
            raise ValueError("a name holds what Windows can read as a short name")
    return parts


def _refuse_unpack(why: str) -> ValueError:
    return ValueError(f"This package cannot be opened safely: {why}. Nothing was taken from it.")


def _unpack_parts(name: object) -> list[str]:
    """The parts of an entry's name by `plain_path`; refused as an unpack otherwise."""
    try:
        return plain_path(name)
    except ValueError as why:
        raise _refuse_unpack(str(why)) from None


def _pack_shape(data: bytes, archive: zipfile.ZipFile, most_entries: int, most_entry: int, most_bytes: int) -> list:
    """The entries of `archive`, when it is exactly what `pack` writes: stored files only, in order, each
    once, no folder, link or special entry, nothing before, between or after them; refused otherwise."""
    members = archive.infolist()
    if not members or len(members) > most_entries:
        raise _refuse_unpack(f"it holds no files, or more than {most_entries}")
    if archive.comment or data[-_END_RECORD:-_END_RECORD + 4] != b"PK\x05\x06":
        raise _refuse_unpack("it has something after its files")
    expected, claimed, names, folders = 0, 0, [], set()
    for member in members:
        if (member.compress_type != zipfile.ZIP_STORED or member.flag_bits not in (0, 0x800) or member.extra
                or member.comment or member.date_time != _UNPACK_TIME or member.external_attr != _UNPACK_MODE
                or member.internal_attr or member.volume or member.orig_filename != member.filename
                or member.file_size != member.compress_size or member.header_offset != expected):
            raise _refuse_unpack("it is not in the shape Joyfillia packs (a link, a folder, compression or an extra)")
        parts = _unpack_parts(member.filename)
        expected += _LOCAL_HEADER + len(member.filename.encode("utf-8")) + member.compress_size
        claimed += member.file_size
        if member.file_size > most_entry or claimed > most_bytes:
            raise _refuse_unpack("it is larger than Joyfillia opens")
        if names and member.filename <= names[-1]:
            raise _refuse_unpack("its files are out of order or named twice")
        names.append(member.filename)
        folders.update("/".join(parts[:depth]) for depth in range(1, len(parts)))
    if expected != archive.start_dir:
        raise _refuse_unpack("it has something between its files")
    seen: dict[str, str] = {}
    if set(names) & folders or any(seen.setdefault(one.casefold(), one) != one for one in (*names, *sorted(folders))):
        raise _refuse_unpack("two of its names differ only by case, or a file and a folder share a name")
    return members


def unpack(
    data: bytes,
    into: str | os.PathLike,
    *,
    most_entries: int = MOST_UNPACKED_ENTRIES,
    most_entry: int = MOST_BYTES,
    most_bytes: int = MOST_BYTES,
) -> list[str]:
    """The files of a pack written into `into`, a new folder this makes itself, and their paths. Takes only
    the exact shape `pack` writes, checks every name before anything is written, and counts the bytes as
    they are read, not as the zip claims. Refused with ValueError, leaving nothing behind, otherwise: a
    folder that exists, a parent that is not a plain folder, any entry `pack` would not write."""
    into = os.path.abspath(os.fspath(into))
    parent = os.path.dirname(into)
    if os.path.lexists(into):
        raise _refuse_unpack("the folder to open it into is already there")
    try:
        about = os.lstat(parent)
    except OSError:
        raise _refuse_unpack("the folder to open it into has no parent") from None
    if _linked(parent, about) or not stat.S_ISDIR(about.st_mode):
        raise _refuse_unpack("the folder to open it into is not in a plain folder")
    if not isinstance(data, bytes) or not data.startswith(b"PK\x03\x04"):
        raise _refuse_unpack("it is not a pack")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, EOFError, OSError):
        raise _refuse_unpack("it is not a pack") from None
    with archive:
        members = _pack_shape(data, archive, most_entries, most_entry, most_bytes)
        os.mkdir(into, 0o700)
        try:
            total = 0
            for member in members:
                *folders, name = member.filename.split("/")
                here = into
                for folder in folders:
                    here = os.path.join(here, folder)
                    if not os.path.lexists(here):
                        os.mkdir(here, 0o700)
                    elif _linked(here, os.lstat(here)) or not os.path.isdir(here):
                        raise _refuse_unpack("a folder in it changed while it was opened")
                target = os.path.join(here, name)
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
                read = 0
                with archive.open(member) as source, os.fdopen(os.open(target, flags, 0o600), "wb") as out:
                    while True:
                        piece = source.read(_PIECE_READ)
                        if not piece:
                            break
                        read += len(piece)
                        total += len(piece)
                        if (read > member.file_size or read > most_entry or total > most_bytes
                                or read > member.compress_size * MOST_RATIO):
                            raise _refuse_unpack("it is larger than it says, or than Joyfillia opens")
                        out.write(piece)
                if read != member.file_size:
                    raise _refuse_unpack("a file in it is shorter than it says")
        except ValueError:
            _remove_unpacked(into)
            raise
        except (zipfile.BadZipFile, OSError, EOFError, RuntimeError, NotImplementedError):
            _remove_unpacked(into)
            raise _refuse_unpack("a file in it is damaged") from None
        except BaseException:
            _remove_unpacked(into)
            raise
    return [member.filename for member in members]


_PIECE_READ = 64 * 1024


def _remove_unpacked(into: str) -> None:
    """Takes away a folder `unpack` made; links in it are removed, never followed."""
    shutil.rmtree(into, ignore_errors=True)


def check_text(name: str, text: str, vault_match: VaultMatch | None = None) -> tuple[Finding, ...]:
    """The findings in a text that is not a file, such as log lines before they are shown and copied.
    A text too slow to check gives one finding that says so."""
    run = _Run(vault_match)
    try:
        run.search(name, "", text.encode("utf-8", "surrogatepass"))
        run.flush()
    except _TooSlow:
        return (*run.findings, Finding(name, "", 0, "too-slow", False, "too-slow"))
    if run.many:
        return (*run.findings, Finding(name, "", 0, "many", False, "many"))
    return tuple(run.findings)


def check_files(
    files: Iterable[tuple[str, bytes]], *, vault_match: VaultMatch | None = None, seconds: float | None = None,
) -> tuple[Finding, ...]:
    """The findings in files held in memory, each by a name and its bytes, by the same search as `pack`: nothing is
    written or packed, and nothing is logged. For the saves that are about to go online (`share_look.py`). A check
    that has not finished within `seconds` (MOST_SECONDS when not given) says so in one more finding, and so does
    one with more findings than are listed: then not every file was looked at."""
    run = _Run(vault_match, seconds)
    try:
        run.files(files)
    except _TooSlow:
        return (*run.findings, Finding("", "", 0, "too-slow", False, "too-slow"))
    if run.many:
        return (*run.findings, Finding("", "", 0, "many", False, "many"))
    return tuple(run.findings)
