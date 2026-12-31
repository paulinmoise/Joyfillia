"""What a command line does as bash runs it (brief 343): the places it writes and reads, and why one cannot be told.

Owned by the command reader (`handed`, the one reader of a command line; `bash_reading` is its reading as bash
reads it). Its one door is `writes(line, here)`; the guard's rules that ask where a command writes or what it reads
(`instructions.changed`, `folder.settings_change`, the hold's `_changed_places`, `own_places`, `bash_runs`) call it.

Keep the stricter, said once here: every rule judges this answer beside its own reading of the line (cmd's and
PowerShell's too) and keeps the stricter one. A place either reading names is judged; a value bash may fill in is
judged as the place it will be; where this says the line, or the start of a place, cannot be told, the rule asks.

Also here, because `writes` is made of them: which commands only read (`only_reads`, the one question every rule
asks, brief 329), the programs whose words hand them a line to run or a file to write (`runs_lines`), and the
backstop of review 339 (`kept_written`). A word bash fills in when it runs is filled here as bash would
(`bash_names`), or named as one whose place cannot be told.
"""

from __future__ import annotations

import fnmatch
import functools
import itertools
import os
import re
from collections.abc import Iterable
from typing import NamedTuple

from . import bash_names, handed, system

_program = handed.program
_MAX_DEPTH = handed.MAX_DEPTH

# Programs that only read the files they are given: a settings file or key named to them is not a change.
ONLY_READ = frozenset({
    "cat", "type", "get-content", "gc", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "findstr",
    "select-string", "sls", "wc", "diff", "fc", "compare-object", "test-path", "ls", "dir", "get-item", "gi",
    "get-childitem", "gci", "stat", "md5sum", "sha256sum", "get-filehash",
})
# Programs that only print the words they are given (brief 329): an arrow after them is judged as any arrow.
_ONLY_SAY = frozenset({"echo", "printf"})
# Programs that only read unless a switch makes them write a log (`less -o x`): read only with no switch at all.
_LOGGERS = frozenset({"less"})
# `find`'s words that delete, write a file, or run a program (`handed` reads the program `-exec` runs).
_FIND_WRITES = frozenset({"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"})
# Programs whose words hand them a line to run or a file to write (review 339): read by `runs_lines`.
_RUNS_LINES = frozenset({"sed", "gsed", "tar", "gtar", "bsdtar"})
_TAR_LINES = ("--checkpoint-action", "--to-command", "--use-compress-program", "--info-script", "--new-volume-script",
              "--rsh-command")
"""tar's long options whose value is a line it runs (`--checkpoint-action=exec=…`, `--to-command=…`)."""
_TAR_SHORT_LINES = frozenset({"I", "F"})
"""tar's short options whose value is a program it runs (`-I prog`, `-F script`)."""
# `rg`'s words that run a program on every file it reads.
_RG_RUNS = frozenset({"--pre", "--pre-glob"})
# git's listing words; `branch` and `worktree list` list only with these switches.
_GIT_LISTS = frozenset({"status", "log", "ls-files", "rev-parse"})
_GIT_BRANCH_LISTS = frozenset({"-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--show-current"})
# Programs read by their words: a word the shell fills in when it runs (`${D:--delete}`, `-$(…)`, `{a,b}`) may be one
# that writes (send-back 1, review 332). A program that only prints or lists is never turned by its words.
_BY_WORDS = frozenset({"find", "git", "rg"})
_FILLED_IN = frozenset("$`{")
_SPLIT_OFF = re.compile(r"`|\$\(")
"""A part of a line the reader splits off as a command of its own (`$(…)`, a backtick): the word it leaves behind
(`-` of `find . -$(echo delete)`) is not marked, so the whole line is."""
_PATTERN_MARKS = frozenset("*?[")
# Spellings that make a name on the line run another program: bash's `hash -p` and `enable`, an alias, a function of
# that name (bash's `name() …`, PowerShell's `function`, `filter`, the `alias:` and `function:` drives), the search
# path, and rg's settings file (it may hold `--pre`). Each was run in bash or PowerShell 7 (brief 329):
# `hash -p /usr/bin/rm find; find x` deletes x.
_REDEFINES = re.compile(
    r"(?<![\w$.-])(?:alias|unalias|hash|enable|set-alias|sal|new-alias|nal|import-alias|ipal|function|filter)(?![\w.-])"
    r"|\b(?:alias|function):|[\w.-]+\s*\(\s*\)|\bpath\s*\+?=|\$env:path\b|\bripgrep_config_path\b",
    re.IGNORECASE,
)


# Where output is thrown away: the only words with a `>` a line that reads may hold (send-back 2, review 333). A
# `> NUL` is not among them: Git's bash makes a file named NUL (measured, 15 December 2026). Nor is PowerShell's
# `>$null`: bash runs the command, and there `$null` is a name like any other (`null=AGENTS.md; echo x >$null`
# writes the file; review 334).
_SINK_ARROWS = frozenset({"2>", ">", "1>", "&>"})  # a sink when the word they point at is `handed.nowhere`
_SINK_WORD = re.compile(r"^(?:[12]|&)?>(.+)$")
_WORD_GAPS = re.compile(r"&&|[\s;|()`]+")
# Programs a line hands quoted text to, as a line of its own: what is quoted there runs, arrows included.
_HANDS_ON = handed.SHELLS | {"eval", "iex", "invoke-expression", "invoke-command", "icm", "source", "."}


def _sink(word: str) -> bool:
    """A whole word that throws output away: `2>&1`, or an arrow stuck to where `handed.nowhere` says nothing is
    written (`2>/dev/null`). One list of where that is, in `handed` (brief 335)."""
    found = _SINK_WORD.match(word)
    return word == "2>&1" or (found is not None and handed.nowhere(found.group(1)))


def without_sinks(words: list[str]) -> list[str]:
    """The words of a command without those that only throw its output away (`2>/dev/null`, `> /dev/null`)."""
    kept: list[str] = []
    skip = False
    for at, word in enumerate(words):
        if skip:
            skip = False
        elif _sink(word):
            continue
        elif word in _SINK_ARROWS and at + 1 < len(words) and handed.nowhere(words[at + 1]):
            skip = True
        else:
            kept.append(word)
    return kept


_PLAIN_QUOTED = re.compile(r"(?<![\w$\\'\"`])'[^'\n\\]*'(?![\w'\"`$])")
"""A word in single quotes that every shell reads alike: opened where a word starts, on one line, with no backslash
in it, and not `$'…'`."""


def _outside_single_quotes(line: str) -> str:
    """A line with what plain single quotes hold blanked out, or the line as it is. A shell's quoting is not read
    here as a shell reads it (`$'a\\'b'`, a quote in a comment, a quote inside double quotes), and a `>` taken for
    quoted that is not would write with no card (the orchestrator's step-in on brief 329). So a line counts as plainly
    quoted only when it holds no double quote and no backtick, and every single quote in it belongs to a word of
    `_PLAIN_QUOTED`; otherwise nothing is blanked and every `>` in it is an arrow. A card too many, never one too
    few: `rg '=>' "my folder"` asks beside an instruction file."""
    if '"' in line or "`" in line:
        return line
    blanked = _PLAIN_QUOTED.sub(lambda found: "_" * len(found.group()), line)
    return line if "'" in blanked else blanked


def _arrowed(line: str) -> bool:
    """Whether a line holds a `>` (`<>`, `>|`, `x>`, `*>` among them) anywhere outside single quotes, other than a
    whole sink word (`_sink`, `2> /dev/null`). The spellings of an arrow are not listed: every `>` is one."""
    words = [word for word in _WORD_GAPS.split(_outside_single_quotes(line)) if word]
    skip = False
    for at, word in enumerate(words):
        if skip:
            skip = False
        elif ">" not in word or _sink(word):
            continue
        elif word in _SINK_ARROWS and at + 1 < len(words) and handed.nowhere(words[at + 1]):
            skip = True
        else:
            return True
    return False


@functools.lru_cache(maxsize=256)
def _line_turns(line: str) -> tuple[bool, bool, bool]:
    """Of a whole command line: whether the reader split a made part off it, whether it makes a name run another
    program (`_REDEFINES`), and whether it holds an arrow that is not a sink (`_arrowed`)."""
    return bool(_SPLIT_OFF.search(line)), bool(_REDEFINES.search(line)), _arrowed(line)


def only_reads(words: list[str], *, line: str = "") -> bool:
    """Whether one command, from its program on (`handed.read(...).words`), only reads: the one place every rule asks
    (brief 329). `line`: the whole command line it stands in. A program of `ONLY_READ`, or one of `_ONLY_SAY`,
    whatever it is given; `find` without a word that deletes, writes or runs; git with a listing word straight after
    it and nothing before it (`-c`, `-C`, `--exec-path` and an alias make it write); `rg` without `--pre`. `find`, git
    and `rg` are read by their words, so a word the shell fills in (a variable, `$(…)`, a backtick, `{a,b}`, or a
    pattern that may become a writing word) makes them write. Nothing only reads on a line that makes a name run
    another program, or on one with a `>` anywhere that is not a sink (`_arrowed`). An unknown program writes."""
    if not words:
        return False
    split_off, redefined, arrowed = _line_turns(line)
    if redefined or arrowed:
        return False
    if handed.of_the_folder(words[0]):
        return False  # `./ls`, `bin/cat`: a program of the folder, not the reader of that name (review 339)
    program, given = _program(words[0]), without_sinks(words[1:])
    if program in _BY_WORDS:
        if split_off or any(_FILLED_IN & set(word) for word in given):
            return False
        given = [word.replace("\\", "") for word in given]  # bash takes `-de\lete` as `-delete`
        if program == "find":
            return not any(word.lower() in _FIND_WRITES or _may_become(word.lower(), _FIND_WRITES) for word in given)
        if program == "rg":
            return not any(word.split("=", 1)[0] in _RG_RUNS or _may_become(word, (*_RG_RUNS, "--pre=x"))
                           for word in given)
        return _git_lists(given)
    if program in _LOGGERS and any(word.startswith(("-", "+")) for word in given):
        return False  # `less -o x`, `--log-file=x`: it writes a log where a terminal shows it (brief 335)
    return program in ONLY_READ or program in _ONLY_SAY


class BashCommand(NamedTuple):
    """One command as bash reads it (`bash_commands`)."""

    words: list[str]  # from its program on, past what only runs it (`handed.read`)
    assigned: tuple[str, ...]  # names set in front of it (`LESS=-ox`)
    reads: bool  # it only reads (`only_reads`); a command with a name set in front of it never does
    written: tuple[str, ...]  # what its arrows write to, `handed.nowhere` left out
    taken: tuple[str, ...] = ()  # what its `<` reads
    whole: tuple[str, ...] = ()  # as written, names set in front first, where `words` leaves some of it out


def bash_commands(line: str, here: str | None = None, depth: int = 0) -> list[BashCommand] | None:
    """The line as bash reads it (`handed.as_bash`, brief 335), command by command in the order they are written,
    nested ones included, and after a program that runs a line (`runs_lines`), the commands of that line. None when
    bash's reading of the line, or of a line a program of it runs, cannot be made."""
    bashed = handed.as_bash(line)
    if bashed.why:
        return None
    found = []
    for command in bashed.commands:
        words = list(command.words)
        whole = (*command.assigned, *words) if words != ["cd"] else ("cd", "~")  # as bash reads a bare `cd`
        if words:
            words = handed.read(words, here, files=False).words or words
        if words:
            reads = not command.assigned and only_reads(words, line=line)
        else:  # names set alone write nothing; one a program reads from its surroundings may turn what follows
            reads = bool(command.assigned) and not any(_turns_programs(one) for one in command.assigned)
        written = tuple(target for _arrow, target in command.arrows if not handed.nowhere(target))
        ran = runs_lines(words)
        if ran is None or (ran[0] and depth >= _MAX_DEPTH):
            return None
        lines, files = ran
        found.append(BashCommand(words, command.assigned, reads and not lines and not files, written + files,
                                 command.taken, whole if list(whole) != words else ()))
        for inner in lines:
            more = bash_commands(inner, here, depth + 1)
            if more is None:
                return None
            found += more
    return found


_LINE_LIKE = re.compile(r"[\s;|&<>`]|\$\(")
"""A word that may be a line a program keeps to run (review 339): a blank, an operator, an arrow, a substitution."""


def kept_written(command: BashCommand, here: str | None = None) -> tuple[str, ...]:
    """The backstop of review 339: what each single word of a command (a name's value included) writes when bash
    reads it as a line of its own, as a program that keeps the word to run later would (`trap`'s and `alias`'s are
    read by `bash_reading`; this is for the next one). Only what such a line writes counts (its arrows, and the
    files the programs it runs write: `bash_commands`), so a search for text (`rg 'a > b'`, `grep 'find . -delete'`)
    is held only where that text writes a held place. A word bash cannot read whole names nothing."""
    words = [*command.words[1:], *(one.split("=", 1)[1] for one in command.assigned)]
    found: list[str] = []
    for word in words:
        if _LINE_LIKE.search(word):
            inner = bash_commands(word, here, depth=_MAX_DEPTH - 1)
            found += [target for one in inner or () for target in one.written]
    return tuple(found)


class Filled(NamedTuple):
    """A word as written, and every value bash may fill it in to (`bash_names.Scope.values`), `bash_names.UNTOLD`
    standing where a part cannot be told: the word itself when bash fills nothing in it."""

    word: str
    values: tuple[str, ...]

    def told(self) -> list[str]:
        """As written, and each value bash fills it in to that can be told."""
        return [value for value in self.values if value and bash_names.UNTOLD not in value]


    def made(self) -> list[str]:
        """What bash may hand a program for the word: its values, or the word itself where bash fills nothing in it."""
        return list(self.values[1:] or self.values)


MOST_READINGS = 32


def readings(words: tuple[Filled, ...]) -> list[list[str]]:
    """The words of a command as bash may hand them to its program (brief 367), each reading once: every value beside
    every other (past `MOST_READINGS`, each value once at least); the same with a word filled to nothing left out, as
    bash leaves an unquoted one; and each word's values one after another, as a list or a value with a blank opens."""
    each = [one.made() for one in words]
    rows = list(itertools.islice(itertools.product(*each), MOST_READINGS))
    rows += [[one[min(at, len(one) - 1)] for one in each] for at in range(max(map(len, each), default=0))]
    rows += [[value for value, one in zip(row, words) if value or len(one.values) == 1] for row in rows]
    rows.append([value for one in each for value in one])
    return [list(row) for row in dict.fromkeys(map(tuple, rows)) if row]


class Done(NamedTuple):
    """One command as bash runs it (`bash_commands`), with its places filled in (`Filled`)."""

    command: BashCommand
    written: tuple[Filled, ...]  # its arrows, the files its words make a program write, the backstop (`kept_written`)
    taken: tuple[Filled, ...]  # what its `<` reads
    words: tuple[Filled, ...]  # its words, and the values of the names set in front of it
    whole: tuple[Filled, ...] = ()  # the command as written, where that says more (`BashCommand.whole`)

    def filled(self) -> bool:
        """Whether bash fills in a word of it, or the place an arrow of it writes."""
        return any(len(one.values) > 1 for one in (*self.words, *self.whole, *self.written))


class Writes(NamedTuple):
    """A line as bash runs it (`writes`): why its reading cannot be made ('' when it can), and each command."""

    untold: str
    done: tuple[Done, ...] = ()


UNREAD = "a program in it is handed a line or a file of commands Joyfillia cannot read"
"""Why a line cannot be told when a program of it runs what cannot be read (`runs_lines`: `sed -f`, `s///e`)."""


def writes(line: str, here: str | None = None, *, home: str | None = None) -> Writes:
    """The one door (brief 343): what a terminal line writes and reads as bash runs it, every place filled in as bash
    fills it (`bash_names`: the names the line sets, the environment the guard knows, `home` being the Agent's own,
    `HERMES_HOME`), or why it cannot be told. `here`: the folder it runs in. Judged as this module's header says
    (keep the stricter). Read once a tool call (`handed.remembered`)."""
    return handed.remembered(("bash_writes", line, here, home), lambda: _writes(line, here, home))


def _writes(line: str, here: str | None, home: str | None) -> Writes:
    bashed = handed.as_bash(line)
    if bashed.why:
        return Writes(bashed.why)
    commands = handed.remembered(("bash_commands", line, here), lambda: bash_commands(line, here))  # one reading
    if commands is None:
        return Writes(UNREAD)
    scope = bash_names.Scope(bashed, here, bash_names.environment(here, home))

    def filled(words: Iterable[str]) -> tuple[Filled, ...]:
        return tuple(Filled(word, tuple(dict.fromkeys((word, *scope.values(word))))) for word in words)

    try:
        return Writes("", tuple(
            Done(one, filled((*one.written, *kept_written(one, here))), filled(one.taken),
                 filled((*one.words, *(name.split("=", 1)[1] for name in one.assigned))), filled(one.whole))
            for one in commands))
    except bash_names.TooMany as why:  # a word whose braces open past the bound (review 344, point 1)
        return Writes(str(why))


_INTO_LAST = frozenset({"cp", "mv", "install", "ln"})
"""Programs whose last word is where they write (`-t` names it otherwise)."""
_INTO_EVERY = frozenset({"tee", "touch"})
"""Programs that write each file they are given."""


def targets(program: str, words: tuple[Filled, ...]) -> list[Filled]:
    """The words of a command's words (its program left out) that name where it writes with no arrow: `cp`, `mv`,
    `install` and `ln` their last (or `-t`'s), `tee` and `touch` each, `sed -i` its files, `dd` its `of=`. The one
    answer (`bash_reaches.untold_writes`, `bash_made`)."""
    given = [one for one in words if not one.word.startswith("-")]
    if program == "dd":
        return [Filled(one.word[3:], tuple(value[3:] for value in one.values if value.startswith("of=")))
                for one in words if one.word.startswith("of=")]
    if program in _INTO_EVERY:
        return given
    if program == "sed" and any(one.word.startswith(("-i", "--in-place")) for one in words):
        scripted = any(one.word in ("-e", "-f") or one.word.startswith(("--expression", "--file")) for one in words)
        return given if scripted else given[1:]
    if program in _INTO_LAST:
        into = [after for before, after in itertools.pairwise(words) if before.word in ("-t", "--target-directory")]
        return into or given[-1:]
    return []


def _turns_programs(assigned: str) -> bool:
    """Whether a name set alone (`NAME=value`) may turn what a later program does: one written in capitals, as the
    names programs read from their surroundings are (`PATH`, `LESS`, `GIT_DIR`). A name with a small letter is
    the shell's own until `export` (`_SETS_NAMES`)."""
    name = assigned.split("=", 1)[0].rstrip("+").split("[", 1)[0]
    return not any(letter.islower() for letter in name)


def sets_path(commands: list[BashCommand]) -> bool:
    """Whether the line sets `PATH`, so that any program it names may be one of a folder it chose."""
    return any(one.split("=", 1)[0].rstrip("+") == "PATH"
               for command in commands for one in (*command.assigned, *command.words[1:]) if "=" in one)


def runs_lines(words: list[str]) -> tuple[list[str], tuple[str, ...]] | None:
    """For a program whose words hand it a line to run or a file to write (`_RUNS_LINES`, and a decompressor:
    `_unpacked`): the lines it runs and the files it writes; None where its words cannot be told (a sed script from a
    file, or one that runs what it reads). ([], ()) for any other program (review 339)."""
    program = _program(words[0]) if words else ""
    if program in _UNPACKERS:
        return [], _unpacked(program, words[1:])
    if program not in _RUNS_LINES:
        return [], ()
    if program in ("sed", "gsed"):
        return _sed_runs(words[1:])
    lines: list[str] = []
    at = 1
    while at < len(words):
        word = words[at]
        at += 1
        name, equals, value = word.partition("=")
        if name in _TAR_LINES:
            if not equals:
                if at >= len(words):
                    return None
                value, at = words[at], at + 1
            lines.append(value.split("=", 1)[1] if name == "--checkpoint-action" and value.startswith("exec=") else
                         "" if name == "--checkpoint-action" else value)
        elif word.startswith("-") and not word.startswith("--") and _TAR_SHORT_LINES & set(word[1:]):
            letter = next(one for one in word[1:] if one in _TAR_SHORT_LINES)
            rest = word[word.index(letter) + 1:]
            if not rest:
                if at >= len(words):
                    return None
                rest, at = words[at], at + 1
            lines.append(rest)
    return [one for one in lines if one], ()


_DECOMPRESSORS = frozenset({"gunzip", "unxz", "bunzip2", "unzstd", "unlz4", "unlzma", "uncompress"})
_UNPACKERS = _DECOMPRESSORS | {"gzip", "pigz", "xz", "bzip2", "zstd", "lz4", "lzma", "compress"}
_PACKED = re.compile(r"\.(?:gz|z|xz|bz2|zst|lz4|lzma|tgz|taz|tbz2?|txz)$", re.IGNORECASE)


def _unpacked(program: str, given: list[str]) -> tuple[str, ...]:
    """The files a decompressor writes (brief 343): each file it is given without its ending (`gunzip AGENTS.md.gz`
    writes `AGENTS.md`). None when it prints, tests or lists (`-c`, `-t`, `-l`), or a compressor not told `-d`."""
    short = {letter for word in given if word[:1] == "-" and word[1:2] != "-" for letter in word[1:]}
    long = {word.split("=", 1)[0] for word in given if word.startswith("--")}
    if short & set("ctl") or long & {"--stdout", "--to-stdout", "--test", "--list"}:
        return ()
    if program not in _DECOMPRESSORS and "d" not in short and not long & {"--decompress", "--uncompress"}:
        return ()
    return tuple(_PACKED.sub("", word) for word in given if word[:1] != "-")


_SED_TAKES = frozenset("efl")


def _sed_runs(given: list[str]) -> tuple[list[str], tuple[str, ...]] | None:
    """sed's scripts (`-e`, `--expression`, or its first word), each read for an `e` command or flag (a line it runs)
    and a `w` command or flag (a file it writes). `-f` (a script in a file) cannot be told; `--sandbox` runs and
    writes nothing."""
    scripts: list[str] = []
    at = 0
    named = False
    while at < len(given):
        word = given[at]
        at += 1
        if word == "--":
            break
        if word == "--sandbox":
            return [], ()
        if word.startswith("--"):
            name, equals, value = word.partition("=")
            if name in ("--expression", "--file"):
                if not equals:
                    if at >= len(given):
                        return None
                    value, at = given[at], at + 1
                if name == "--file":
                    return None
                scripts.append(value)
                named = True
            continue
        if word.startswith("-") and len(word) > 1:
            for place, letter in enumerate(word[1:], 1):
                if letter in _SED_TAKES:
                    value = word[place + 1:]
                    if not value:
                        if at >= len(given):
                            return None
                        value, at = given[at], at + 1
                    if letter == "f":
                        return None
                    if letter == "e":
                        scripts.append(value)
                        named = True
                    break
            continue
        if not named:
            scripts.append(word)
            named = True
    lines: list[str] = []
    files: list[str] = []
    for script in scripts:
        found = _sed_script(script)
        if found is None:
            return None
        lines += found[0]
        files += found[1]
    return lines, tuple(files)


def _sed_script(script: str) -> tuple[list[str], list[str]] | None:
    """One sed script, read command by command in one pass: the lines its `e` commands run and the files its `w`
    and `W` commands and flags write. None where it runs what it reads (`s///e`, a bare `e`) or cannot be told."""
    lines: list[str] = []
    files: list[str] = []
    at, size = 0, len(script)

    def to_end() -> str:
        nonlocal at
        end = script.find("\n", at)
        end = size if end < 0 else end
        text, at = script[at:end].strip(), end
        return text

    def past(delimiter: str) -> bool:
        nonlocal at
        while at < size:
            if script[at] == "\\":
                at += 2
                continue
            if script[at] == delimiter:
                at += 1
                return True
            at += 1
        return False

    while at < size:
        letter = script[at]
        if letter in " \t\n;{}!":
            at += 1
            continue
        if letter == "#":
            to_end()
            continue
        if letter.isdigit() or letter in "$,~+":
            at += 1
            continue
        if letter == "/" or letter == "\\":
            delimiter = "/" if letter == "/" else script[at + 1:at + 2]
            at += 1 if letter == "/" else 2
            if not delimiter or not past(delimiter):
                return None
            while at < size and script[at] in "IM":
                at += 1
            continue
        at += 1
        if letter in "aic":
            to_end()
        elif letter in ":btT":
            while at < size and script[at] not in ";\n}":
                at += 1
        elif letter in "rRwW":
            name = to_end()
            if letter in "wW":
                if not name:
                    return None
                files.append(name)
        elif letter == "e":
            text = to_end()
            if not text:
                return None  # a bare `e` runs the line it reads
            lines.append(text)
        elif letter in "sy":
            delimiter = script[at:at + 1]
            at += 1
            if not delimiter or not past(delimiter) or not past(delimiter):
                return None
            if letter == "s":
                while at < size and script[at] not in ";\n}":
                    if script[at] == "e":
                        return None  # `s///e` runs what the line became
                    if script[at] in "wW":
                        at += 1
                        name = to_end()
                        if not name:
                            return None
                        files.append(name)
                        break
                    at += 1
        elif letter in "qQlL":
            while at < size and script[at] in " 0123456789":
                at += 1
        elif letter in "=dDgGhHnNpPxzFv":
            continue
        else:
            return None
    return lines, files


_SETS_NAMES = frozenset({"export", "declare", "typeset", "local", "readonly", "set", "unset", "shopt", "enable",
                         "alias", "source", "."})
"""bash's own commands that set a name, a switch of the shell, or what a name runs, for the rest of the line."""


def _bash_turns(line: str) -> bool:
    """Whether bash's reading of a line finds what the reader may not: an arrow that writes, a name set, a command
    that does not only read, or that it cannot be made at all."""
    commands = bash_commands(line)
    return commands is None or any(one.written or not one.reads for one in commands)


def reading(commands: list[list[str]], line: str) -> list[bool]:
    """For each command of a line (`only_reads`): whether it only reads. Where what one command prints becomes words
    of another (`$(…)`, a backtick) and some command of the line writes, none only reads: `git log $(echo
    --output=x)` hands git the words `echo` prints (send-back 1 of brief 329). Nothing reads on a line that hands
    quoted text to a shell or `eval` (`_HANDS_ON`): an arrow inside the quotes runs there (send-back 2). Nor where
    every command reads as the reader reads them but bash's reading of the line finds an arrow, a name set, a command
    that does not only read, or cannot be made (`bash_commands`, brief 335)."""
    if any(words and _program(words[0]) in _HANDS_ON for words in commands):
        return [False] * len(commands)
    reads = [only_reads(words, line=line) for words in commands]
    bashed = bash_commands(line)
    if bashed is None or any((one.assigned and not one.reads) or (one.words and _program(one.words[0]) in _SETS_NAMES)
                             for one in bashed):
        return [False] * len(reads)  # a name set on the line may turn what reads (`LESS=-ox less y`, `export …`)
    if all(reads) and _bash_turns(line):
        return [False] * len(reads)  # bash reads it otherwise: what the reader takes for a read may not be one
    if _SPLIT_OFF.search(line) and not all(reads):
        return [False] * len(reads)
    return reads


def _may_become(word: str, spellings: Iterable[str]) -> bool:
    """Whether a pattern the shell fills in from the folder's file names may become one of these spellings
    (`-del*` is `-delete` where a file of that name is)."""
    return bool(_PATTERN_MARKS & set(word)) and any(fnmatch.fnmatchcase(one, word) for one in spellings)


def _git_lists(given: list[str]) -> bool:
    """Whether git's words only list: a listing verb first, and no `--output` (git takes `--out` for it)."""
    if not given or any(word.startswith("--ou") or _may_become(word, ("--output", "--output=x")) for word in given):
        return False
    verb, rest = given[0], given[1:]
    if verb in _GIT_LISTS:
        return True
    if verb == "branch":
        return all(word in _GIT_BRANCH_LISTS for word in rest)
    if verb == "worktree":
        return bool(rest) and rest[0] == "list" and all(word.startswith("-") for word in rest[1:])
    return False
