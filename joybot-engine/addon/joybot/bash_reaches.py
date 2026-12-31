"""What a terminal line's words reach, read on bash's reading of the line (`bash_writes.writes`; brief 350): the
network its own arrows open and the words bash fills in (`network`, brief 351, judged by `outside.py`), the
folders a command reaches below (`below`: a walk, a recursive search, a copy or an archive of a folder), whether a
line only reads (`reads_only`), the places a line writes that are made when it runs (`untold_writes`), and
whether a command unpacks an archive (`unpacks`), and where a link it makes leads (`leads_to`). `bash_writes` answers what a line writes; this module answers what
it reaches. What lies below a reached folder, and what that costs, is `own_places`' (`_reached_below`); the card of
an untold write is `bash_runs.untold`'s, and the hold leaves such a place to it (`folder._outside_now`).
"""

from __future__ import annotations

import itertools
import os
import re
from typing import NamedTuple

from . import bash_names, bash_reading, bash_writes, handed
from .bash_writes import Filled

MOVES = frozenset({"cd", "pushd", "popd"})
_LOOKERS = frozenset({"ls", "dir", "stat", "test", "[", "[[", "realpath", "readlink", "dirname", "basename", "pwd",
                      "echo", "printf", "get-item", "gi", "test-path"})
"""Programs that look at a name or a folder they are given and print, never at what is below it, and write nothing."""
LOOKS_ONLY = _LOOKERS | MOVES | {"mkdir", "md", "file"}  # `file -C` writes: not a looker
"""The only exceptions to "a folder named to a command is reached below" (brief 350). A program missing here costs a
card, never a hole. `ls` and `dir` walk with a recursive switch (`_RECURSIVE`)."""
NAMERS = frozenset({"find", "ls", "dir", "du", "tree"})
"""Programs that walk a folder and print the names below it, never a file's text: alone on a line they reach names
only (brief 329: `find <data folder> -name config.yaml` goes); beside another command their names may be read
(`| xargs cat`, `$(find …)`), and they reach what is below."""
_RECURSIVE = re.compile(r"^(?:-[A-Za-z]*R[A-Za-z]*|--recursive|/s)$", re.IGNORECASE)
_SEPARATOR = re.compile(r"[\\/]")


def below(program: str, words: tuple[Filled, ...], *, alone: bool) -> list[Filled]:
    """The words of a command (its program left out) whose folder it reaches below. Every word but a switch, where it
    writes (`bash_writes.targets`), and those of a program that only looks (`LOOKS_ONLY`); none of an unpack, which
    reads only its archive (`unpacks`), nor of a walk that prints names (`NAMERS`) when it is `alone` on its line."""
    looks = program in LOOKS_ONLY and not (program in ("ls", "dir") and any(_RECURSIVE.match(one.word) for one in words))
    named = [program, *(one.word for one in words)]
    names = alone and program in NAMERS and (program != "find" or bash_writes.only_reads(named))
    if looks or names or unpacks(named):
        return []
    written = {one.word for one in bash_writes.targets(program, words)}
    return [one for one in words if not one.word.startswith("-") and one.word not in written]


def leads_to(target: str, name: str) -> list[str]:
    """The places a link `name` made to `target` may lead to (brief 367): `target` as it is read from where the work
    stands (`ln -r`, Windows's own makers), and a relative one from the folder the link is in, or from the link's own
    name where that is a folder it is put in (`ln -s ../x sub` makes `sub/x`)."""
    if target[:1] in "/\\~$%!" or target[1:2] == ":":
        return [target]
    return list(dict.fromkeys([target, os.path.join(os.path.dirname(name), target), os.path.join(name, target)]))


_WALKERS = frozenset({"rg", "ag", "ack", "fd", "find", "du", "tree", "compress-archive"})
"""Programs that always walk every folder below the ones they are given."""
_SWITCHED = {
    # GNU takes a long switch cut short (`--rec`, brief 351)
    **dict.fromkeys(("grep", "egrep", "fgrep", "ugrep", "ug"), r"-[A-Za-z]*[rR][A-Za-z]*|--(?:dereference-)?rec\w*|"
                                                              r"--dir\w*=recurse|recurse"),
    **dict.fromkeys(("cp", "scp", "rsync"), r"-[A-Za-z]*[rRa][A-Za-z]*|--recursive|--archive"),
    "zip": r"-[A-Za-z]*r[A-Za-z]*|--recurse-paths",
    **dict.fromkeys(("ls", "dir"), _RECURSIVE.pattern),
    **dict.fromkeys(("get-childitem", "gci"), r"-rec\w*"),
    **dict.fromkeys(("robocopy", "xcopy"), r"/(?:s|e|mir)"),
}
"""Programs that walk below a folder only with one of these switches (matched whole, any case)."""
_FIRST_ONLY = frozenset({"robocopy", "xcopy"})  # the source comes first, the destination after it
_LAST_WRITTEN = frozenset({"cp", "scp", "rsync"})  # every word but the last is a source
_WIN_SWITCH = re.compile(r"^/[A-Za-z]+(?::.*)?$")


def walked(program: str, words: tuple[Filled, ...], *, alone: bool) -> list[Filled]:
    """The words of `below` that a program surely walks below: what a folder that holds Joyfillia's data folder (a
    home, a drive) costs is a walk through it, never a command that only lists or reads what it is handed (`copy a.txt
    ~` goes). A walker missing here walks such a folder unseen (known issues, brief 350)."""
    named = [program, *(one.word for one in words)]
    switch = _SWITCHED.get(program)
    walks = program in _WALKERS or (switch is not None and any(re.fullmatch(switch, one.word, re.IGNORECASE)
                                                               for one in words))
    walks = walks or (program in _TARS and _creates(named[1:])) or (program in _SEVENS and named[1:2] in (["a"], ["u"]))
    if not walks:
        return []
    found = [one for one in below(program, words, alone=alone) if not _WIN_SWITCH.match(one.word)]
    if program in _FIRST_ONLY:
        return found[:1]
    return found[:-1] if program in _LAST_WRITTEN else found


def _creates(given: list[str]) -> bool:
    """Whether `tar` makes an archive (`c` in its first word or a short switch, or `--create`)."""
    first = given[0] if given else ""
    short = {letter for word in given if word[:1] == "-" and word[1:2] != "-" for letter in word[1:]}
    return "c" in short or bool(re.fullmatch(r"[A-Za-z]*c[A-Za-z]*", first)) or "--create" in given


_FILTERS = frozenset({"head", "tail", "sort", "uniq", "wc", "cut", "tr", "nl", "column", "cat", "less", "more"})


def names_stay(line: str) -> bool:
    """Whether what a walk that prints names prints (`NAMERS`) stays names on this line: every other command, as
    written (before `xargs` hands it on), only filters text it is handed, with no word but a switch or a count
    (`find ~ -name '*.pdf' | head`). One that may open what it is handed (`xargs cat`, `cat $(find …)`, `while
    read`) makes the line reach the text."""
    commands = [command.words for command in bash_reading.reading(line).commands]
    rest = [words for words in commands if not words or handed.program(words[0]) not in NAMERS]
    return len(commands) - len(rest) <= 1 and all(_filters(words) for words in rest)


def _filters(words) -> bool:
    """Whether a command only filters the text it is handed (`head -1`, `sort`): a switch or a count, no file."""
    return bool(words) and handed.program(words[0]) in _FILTERS and all(word.startswith("-") or word.isdigit()
                                                                       for word in words[1:])


_FEEDERS = frozenset({"xargs", "parallel"})


_EXECS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})


def fed(line: str, done: tuple[bash_writes.Done, ...], here: str | None = None) -> tuple[Filled, ...]:
    """The words a program handed on may be given (review 352): by `xargs`, what the line prints, so every word of
    every command on it but a switch (`echo <D>/profiles | xargs grep -r KEY`); by `find -exec`, what is below the
    folders `find` starts from, which bash's reading leaves out (`find "$X"/profiles -exec cat {} +`). () if none."""
    commands = [command.words for command in bash_reading.reading(line).commands]
    found: list[Filled] = []
    if any(words and handed.program(words[0]) in _FEEDERS for words in commands):
        found += [one for each in done for one in each.words[1:len(each.command.words)] if not one.word.startswith("-")]
    starts = [word for words in commands if words and handed.program(words[0]) == "find" and _EXECS & set(words)
              for word in itertools.takewhile(lambda word: word[:1] not in "-(!", words[1:])]
    if starts:  # filled as bash fills them, each kept whole
        read = bash_writes.writes("ls " + " ".join(f'"{word}"' for word in starts), here).done
        found += list(read[0].words[1:]) if read else []
    return tuple(found)


def walks_here(program: str) -> bool:
    """Whether a command may walk the folder it stands in when it names none (`rg KEY`, `find`, `grep -r KEY`)."""
    return bool(program) and program not in LOOKS_ONLY


def reads_only(line: str, here: str | None) -> bool:
    """Whether bash's reading of a line can be made and shows a line that writes nothing (no arrow, no place a program
    writes) and whose every program moves or only reads (`bash_writes.only_reads`), each word as bash fills it in: a
    word whose start is made when it runs and that goes on into a folder is a path, never a switch of `find` or
    `rg`. Brief 350: where the guard's own reader cannot place such a line, it asks rather than refuses."""
    told = bash_writes.writes(line, here)
    if told.untold or not told.done or not bash_writes.only_reads(["cat"], line=line):
        return False  # a line that makes a name run another program, or holds an arrow (`only_reads`' line rules)
    for done in told.done:
        words = done.command.words
        if done.written:
            return False
        if not words:
            continue  # `DIR=…` alone: it sets a name and writes nothing
        program, given = handed.program(words[0]), done.words[1:len(words)]
        if program in MOVES or program in _LOOKERS or _filters(words):
            continue
        if bash_writes.targets(program, given) or not bash_writes.only_reads([words[0], *map(_as_read, given)]):
            return False
    return True


def _as_read(one: Filled) -> str:
    """A word as a program reads it: its one value; a path where only its start is made when it runs; else as written
    (a word that may become anything, which `only_reads` judges)."""
    values = [value for value in one.values if value != one.word] or [one.word]
    if len(values) != 1:
        return one.word
    value = values[0]
    if bash_names.UNTOLD not in value:
        return value
    rest = value[value.rfind(bash_names.UNTOLD) + 1:]
    return "x" + rest if not rest or _SEPARATOR.match(rest) else one.word  # `"$DIR"`: a folder (review 352)


def untold_writes(line: str, here: str | None = None) -> list[str]:
    """Each place a line writes, as written, made whole when it runs (`bash_names.UNTOLD`: from what a
    program prints, a name the line reads, a value not followed), or that a program's output starts and a written tail
    ends (`"$(cat where.txt)"/y`, brief 351; not `cd x && touch $PWD/a`): an arrow's target, and where `tee`, `cp`,
    `mv`, `touch`, `sed -i`, `install`, `ln` and `dd of=` write. [] when there is none, or when bash's reading cannot
    be made (the guard's own card asks then: `handed.reading`)."""
    found: list[str] = []
    for done in bash_writes.writes(line, here).done:
        program = handed.program(done.command.words[0]) if done.command.words else ""
        for one in (*done.written, *bash_writes.targets(program, done.words[1:len(done.command.words)])):
            printed = one.word.startswith(("$(", "`"))  # a tail counts only after what a program prints (351)
            if any(value.startswith(bash_names.UNTOLD) and (printed or not value[value.rfind(bash_names.UNTOLD) + 1:]
                                                            .strip("/\\")) for value in one.values):
                found.append(one.word)
    return list(dict.fromkeys(found))


SOCKET = re.compile(r"/dev/(?:tcp|udp)/([^/\s'\"]*)")
"""bash's own arrow to the network (`> /dev/tcp/host/port`): bash opens the connection, no program does."""


class Network(NamedTuple):
    sockets: tuple[str, ...]  # the host each arrow to `/dev/tcp` or `/dev/udp` opens; '' where it cannot be told
    commands: tuple[tuple[str, ...], ...]  # each command's words, a part bash fills in kept as written (`$(…)`)


def network(line: str, here: str | None = None) -> Network:
    """What a line reaches of the network as bash reads it (brief 351), every place filled in as bash fills it: the
    host each arrow to `/dev/tcp` or `/dev/udp` opens (a part of `/dev/` that cannot be told counts as one), and
    each command's words. Where bash's reading cannot be made, the line as written and the command reader's words."""
    told = bash_writes.writes(line, here)
    if told.untold:
        return Network(tuple(found.group(1) for found in SOCKET.finditer(line)),
                       tuple(tuple(read.words) for words in handed.commands(line)
                             if (read := handed.read(words, here)).words))
    sockets: list[str] = []
    for done in told.done:
        for value in (value.replace("\\", "/") for one in (*done.written, *done.taken) for value in one.values):
            found = SOCKET.match(value)
            if found or (value.startswith("/dev/") and bash_names.UNTOLD in value):
                host = found.group(1) if found else ""
                sockets.append("" if bash_names.UNTOLD in host else host)
    return Network(tuple(sockets), tuple(tuple(done.command.words) for done in told.done))


_TARS = frozenset({"tar", "gtar", "bsdtar"})
_SEVENS = frozenset({"7z", "7za", "7zr"})
_GZIPS = frozenset({"gzip", "gunzip", "pigz", "unpigz"})


def unpacks(words: list[str]) -> bool:
    """Whether a command unpacks an archive, wherever it puts what it holds: `tar -x` (or `x` as its first word),
    `unzip` that does not only list, test or print, `7z x` and `e`, `Expand-Archive`, `cpio -i`, gzip's `-N` (the
    name stored in the file) and `-r` (a whole folder, packed or unpacked). What an archive
    holds is not read, so in a folder that holds an instruction file every unpack asks (`instructions.changed`)."""
    if not words:
        return False
    program, given = handed.program(words[0]), words[1:]
    short = {letter for word in given if word[:1] == "-" and word[1:2] != "-" for letter in word[1:]}
    if program in _TARS:
        first = given[0] if given else ""
        return "x" in short or bool(re.fullmatch(r"[A-Za-z]*x[A-Za-z]*", first)) or bool(
            {"--extract", "--get"} & {word.split("=", 1)[0] for word in given})
    if program == "unzip":
        return not short & set("ltvzpcZ")
    if program in _SEVENS:
        return bool(given) and given[0].lower() in ("x", "e")
    if program == "cpio":
        return "i" in short or "--extract" in given
    if program in _GZIPS:  # the name stored in the file, or a whole folder (review 344, point 6)
        return bool(short & {"N", "r"} or {"--name", "--recursive"} & set(given))
    return program == "expand-archive"


GIT_OWN = frozenset("""
add am annotate apply archimport archive backfill bisect blame branch bugreport bundle cat-file check-attr
check-ignore check-mailmap check-ref-format checkout checkout-index cherry cherry-pick citool clean clone column commit
commit-graph commit-tree config count-objects credential credential-cache credential-store cvsexportcommit cvsimport
cvsserver daemon describe diagnose diff diff-files diff-index diff-pairs diff-tree difftool fast-export fast-import
fetch fetch-pack filter-branch fmt-merge-msg for-each-ref for-each-repo format-patch fsck fsck-objects gc
get-tar-commit-id grep gui hash-object help history hook http-backend http-fetch http-push imap-send index-pack init
init-db instaweb interpret-trailers last-modified log ls-files ls-remote ls-tree mailinfo mailsplit maintenance merge
merge-base merge-file merge-index merge-one-file merge-tree mergetool mktag mktree multi-pack-index mv name-rev notes
p4 pack-objects pack-redundant pack-refs patch-id prune prune-packed pull push quiltimport range-diff read-tree rebase
receive-pack reflog refs remote repack replace replay repo request-pull rerere reset restore rev-list rev-parse revert
rm send-email send-pack shell shortlog show show-branch show-index show-ref sparse-checkout stage stash status
stripspace submodule subtree svn switch symbolic-ref tag unpack-file unpack-objects update-index update-ref
update-server-info upload-archive upload-pack var verify-commit verify-pack verify-tag version whatchanged worktree
write-tree
""".split())
"""git's own commands (`git --list-cmds=main`, git 2.56): any other name runs an alias or a program `git-<name>`
that git finds in its settings or on the path, which may be written in an earlier call (`_git_unseen`)."""

_CD_DEFINED = re.compile(r"(?:^|[\s;&|(){}])(?:function\s+cd\b|cd\s*\(\s*\))|\b(?:alias|unalias|enable|shopt)\b")
"""A line that may make `cd` other than the shell's own: a function or an alias named so, `enable -n cd`, `shopt`."""
_MOST_STARTUP = 64_000
"""Characters of a shell's start-up file (`BASH_ENV`) read for a `cd` it defines."""


def cd_searched(text: str) -> bool:
    """Whether a `cd` of this line may look its word up elsewhere: `CDPATH` named on the line or set in the
    environment the guard is handed (the engine's own: what an earlier call exported stays open), `cdable_vars`."""
    return "CDPATH" in text or "cdable_vars" in text or bool(os.environ.get("CDPATH"))


def cd_as_written(text: str) -> bool:
    """Whether `cd` on this line is the shell's own: none defined on the line (`_CD_DEFINED`), and none in the
    environment the guard is handed (the engine's): no function `cd` exported (`BASH_FUNC_cd%%`; on Windows every
    name comes in capitals), and none defined in the file a shell reads first (`BASH_ENV`, `ENV`; one that cannot be
    read whole counts as one that defines it). What the engine's own session keeps between calls
    (`tools/environments`) is not handed to the guard."""
    if _CD_DEFINED.search(text) or any(name.upper().startswith("BASH_FUNC_CD") for name in os.environ):
        return False
    for name in ("BASH_ENV", "ENV"):
        path = os.environ.get(name)
        if not path:
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                first = file.read(_MOST_STARTUP + 1)
        except OSError:
            return False
        if len(first) > _MOST_STARTUP or _CD_DEFINED.search(first) or re.search(r"(?:^|\s)(?:\.|source)\s", first):
            return False  # it defines `cd`, reads another file, or is too long to read here
    return True
