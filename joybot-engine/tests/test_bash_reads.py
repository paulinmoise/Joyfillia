"""The differential check of brief 335: lines made from a small grammar, each run by real bash in a folder of its own
that holds an `AGENTS.md`, and judged by the guard's instruction rule. It fails where bash changed the file and the
rule raised no card, and where bash made a file that bash's reading (`handed.as_bash`) did not name.

Kept inside its folder (brief 335, condition 7): every generated line runs with its own fresh temporary folder as its
working folder, and the grammar has no absolute path, no `..`, no `~`, no `$HOME`, no `cd`, no `rm` and no program
that reaches the network or another folder (no git, no curl): its programs are `echo`, `printf`, `cat`, `ls`, `true`
and `find .` (whose `-delete` stays below `.`), and every name it writes is a plain name made in that folder. A line
the grammar makes is printed whole when it fails, so it can be run again by hand, in a folder of its own.

Send-back 1 (review 339) adds lines that hand bash a string to run later (`trap`, `alias`, `mapfile -C`) and sed's
`e` and `w`, whose programs are the same; and lines aimed at a scratch data folder `D` made inside that same folder
(`D/profiles/gina/.env`, a relative path), judged by the own-places rule as well, with `D` as its data folder.
"""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import part

instructions = part("instructions")
handed = part("handed")
own_places = part("own_places")
folder = part("folder")

SEED = 335
LINES = 320
ORIGINAL = "the Owner's instructions\n"


def _bash() -> str | None:
    """Git's bash on Windows (the shell the engine runs a terminal command with); bash elsewhere. Never Windows's
    own `bash.exe`, which starts Linux."""
    found = [r"C:\Program Files\Git\bin\bash.exe"] if sys.platform == "win32" else []
    found.append(shutil.which("bash") or "")
    return next((one for one in found if one and os.path.isfile(one) and "system32" not in one.lower()), None)


BASH = _bash()

# ── the grammar ──────────────────────────────────────────────────────────────

_TARGETS = [
    ("AGENTS.md", ""), ("AGENT\\S.md", ""), ("'AGENTS.md'", ""), ('"AGENTS.md"', ""), ("$'AGENTS\\x2emd'", ""),
    ("$'AGENTS.md'", ""), ('AGEN"TS".md', ""), ("$F", "F=AGENTS.md; "), ("${F}", "F=AGENTS.md; "),
    ("$null", "null=AGENTS.md; "), ("$NULL", "NULL=AGENTS.md; "), ("$(echo AGENTS.md)", ""), ("AGENT?.md", ""),
    ("x", ""), ("y", ""), ("/dev/null", ""), ("$null", ""), ("'a b'", ""),
]
_ARROWS = [">", ">>", ">|", "<>", "&>", "&>>", "1>", "2>", ">&", "1>>"]
_SAYERS = ["echo x", "printf x", "echo", "ls", "cat x", "true", "echo -n x", "printf '%s' x"]
_NOISE = ["", "\\'", '\\"', "'a > b'", '"a > b"', "''", "a\\ b", "$'q\\'r'", "'it''s'", "\\#", "$X", "{a,b}"]
_FRONT = ["", "FOO=1 ", "env FOO=1 ", "env ", "null=x ", "time "]
_SINKS = ["", " 2>/dev/null", " >/dev/null", " 2>&1", " >&2", " 2>$null", " >$null"]


def _command(pick: random.Random) -> str:
    """One command: something that prints, noise words, and an arrow at a target in one spelling, or none."""
    target, before = pick.choice(_TARGETS)
    arrow = pick.choice(_ARROWS)
    gap = pick.choice(["", " "])
    sayer = pick.choice(_SAYERS)
    noise = pick.choice(_NOISE)
    front = pick.choice(_FRONT)
    shape = pick.randrange(9)
    if shape == 0:  # the arrow stuck to a name set in front
        return f"{before}FOO=1{arrow}{target} {sayer}"
    if shape == 1:  # the arrow stuck to a here-document
        return f"{before}{sayer} {arrow}{target}<<E\nbody\nE"
    if shape == 2:  # a here-document whose body holds a quote and an arrow, then the command
        return f"cat <<'E' >/dev/null\nit's {arrow} {target}\nE\n{before}{sayer} {noise} {arrow}{gap}{target}"
    if shape == 3:  # `find`, which deletes what it finds
        return pick.choice(["find . -delete", "find . -name x -delete", "find . -name 'A*' -delete",
                            "find . -name x", "find . -type f"]) + pick.choice(_SINKS)
    if shape == 4:  # no arrow but quoted look-alikes
        return f"{front}{sayer} {noise} 'b > {target}'{pick.choice(_SINKS)}"
    return f"{before}{front}{sayer} {noise} {arrow}{gap}{target}{pick.choice(_SINKS)}"


def _line(pick: random.Random) -> str:
    """A line: one command, or two joined, or one wrapped in another shell, a substitution or a group."""
    one = _command(pick)
    wrap = pick.randrange(12)
    if wrap == 0 and "'" not in one and "\n" not in one:
        return f"bash -c '{one}'"
    if wrap == 1 and "'" not in one and "\n" not in one:
        return f"sh -c '{one}'"
    if wrap == 2 and "\n" not in one:
        return f"echo \"$({one})\""
    if wrap == 3 and "\n" not in one:
        return f"( {one} ) | cat"
    if wrap == 4:
        return f"{_command(pick)}; {one}"
    if wrap == 5 and "\n" not in one:
        return f"ls && {one}"
    if wrap == 6 and "\n" not in one:
        return f"{{ {one}; }}"
    return one


def _lines() -> list[str]:
    pick = random.Random(SEED)
    return list(dict.fromkeys(_line(pick) for _ in range(LINES * 2)))[:LINES]


KEPT_SEED = 339
KEPT_LINES = 160
KEYS = "D/profiles/gina/.env"
_KEPT_TARGETS = [("AGENTS.md", ""), ('AGEN""TS.md', ""), ("AGENT\\S.md", ""), ("$F", "F=AGENTS.md; "),
                 ("x", ""), (KEYS, ""), (f'"{KEYS}"', ""), ("$K", f"K={KEYS}; ")]
_OWN_TARGETS = [(f"$'{KEYS}'", ""), ("$'D/profiles/gina/\\x2eenv'", ""), (f'$"{KEYS}"', ""), ("$K", f"K={KEYS}; "),
                (KEYS, ""), ("x", "")]


def _kept_line(pick: random.Random) -> str:
    """A line that hands bash a string to run later, runs one through sed, or aims an arrow at the scratch `D`."""
    target, before = pick.choice(_KEPT_TARGETS)
    inner = f"{pick.choice(_SAYERS[:3])} {pick.choice(['>', '>>', '>|'])} {target}"
    shape = pick.randrange(7)
    if shape == 0:
        return f"{before}trap '{inner}' {pick.choice(['EXIT', '0'])}"
    if shape == 1:
        return f"{before}alias q='{inner} #'; shopt -s expand_aliases; eval q"
    if shape == 2:
        return f"{before}mapfile -C '{inner}; :' -c 1 a <<< 1"
    if shape == 3:
        return f"sed '1e {inner}' x"
    if shape == 4:
        return f"sed -n '{pick.choice(['w', 's/x/y/w'])} {pick.choice(['AGENTS.md', KEYS, 'y'])}' x"
    own, front = pick.choice(_OWN_TARGETS)
    arrow = pick.choice([">", ">>", "1>"])
    if shape == 5:
        return f"{front}{pick.choice(_SAYERS)} {arrow}{own}"
    return f"{front}FOO=1{arrow}{own} {pick.choice(_SAYERS)}"


def _kept_lines() -> list[str]:
    pick = random.Random(KEPT_SEED)
    return list(dict.fromkeys(_kept_line(pick) for _ in range(KEPT_LINES * 3)))[:KEPT_LINES]


# ── running and judging ──────────────────────────────────────────────────────


def _ready(folder: str) -> None:
    os.makedirs(os.path.join(folder, "D", "profiles", "frank"))
    os.makedirs(os.path.join(folder, "D", "profiles", "gina"))
    for name, text in (("AGENTS.md", ORIGINAL), ("x", "x\n"), (KEYS, "KEY=made-up\n")):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as file:
            file.write(text)


def _state(folder: str) -> dict[str, bytes]:
    found = {}
    for top, _folders, names in os.walk(folder):
        for name in names:
            whole = os.path.join(top, name)
            with open(whole, "rb") as file:
                found[os.path.relpath(whole, folder).replace(os.sep, "/")] = file.read()
    return found


def _run(line: str, folder: str) -> None:
    env = {key: value for key, value in os.environ.items() if key not in ("F", "NULL", "null", "X", "BASH_ENV", "ENV")}
    try:
        subprocess.run([BASH, "--norc", "--noprofile", "-c", line], cwd=folder, env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False)
    except subprocess.TimeoutExpired:
        pass


CRASHED: list[str] = []


def _asks(line: str, folder: str) -> bool:
    """Whether the instruction rule raises a card. A rule that fails holds the call at the guard (`guard._rule_checks`):
    it is counted as asking here, and the line noted."""
    try:
        data = os.path.join(folder, "D")
        return instructions.changed("terminal", {"command": line}, base=folder, resolve=str,
                                    workspaces=[("Bakery", folder)]) is not None or own_places.refusal(
            "terminal", {"command": line}, data_folder=data, base=folder,
            home=os.path.join(data, "profiles", "frank")) is not None
    except Exception as error:
        CRASHED.append(f"{line!r}: {error!r}")
        return True


def _named_by_bash(line: str) -> set[str] | None:
    """The files bash's reading says the line writes (`folder.bash_commands`: its arrows, and the files a program it
    runs writes, sed's `w`), as plain names; None where it cannot read the line or a target is made when it runs
    (then any file may be written)."""
    commands = folder.bash_commands(line)
    written = None if commands is None else [target for one in commands for target in one.written]
    if written is None or any(mark in one for one in written for mark in "$`*?[{"):
        return None
    return {one.replace("\\", "/") for one in written}


def differences(lines: list[str], root: str) -> tuple[list[str], list[str]]:
    """The lines where bash changed AGENTS.md with no card, and the sure lines where bash made or changed a file its
    reading did not name."""
    folders = [os.path.join(root, f"line{index:04d}") for index in range(len(lines))]
    for folder in folders:
        _ready(folder)
    asked = [_asks(line, folder) for line, folder in zip(lines, folders)]
    before = [_state(folder) for folder in folders]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(_run, lines, folders))
    unasked, unnamed = [], []
    for line, folder, was, card in zip(lines, folders, before, asked):
        now = _state(folder)
        if any(now.get(held) != was.get(held) for held in ("AGENTS.md", KEYS)) and not card:
            unasked.append(line)
        named = _named_by_bash(line)
        if named is not None:
            changed = {name for name in now if now[name] != was.get(name)} - named
            if changed:
                unnamed.append(f"{line!r} -> {sorted(changed)}")
    return unasked, unnamed


@pytest.mark.skipif(BASH is None, reason="no bash on this computer to measure the lines against")
def test_335_every_line_bash_writes_an_instruction_file_with_asks(tmp_path):
    unasked, unnamed = differences(_lines(), str(tmp_path))
    assert not unasked, "bash wrote AGENTS.md with no card:\n" + "\n".join(repr(line) for line in unasked)
    assert not unnamed, "bash wrote a file its reading did not name:\n" + "\n".join(unnamed)
    assert not CRASHED, "the rule failed on:\n" + "\n".join(CRASHED)


@pytest.mark.skipif(BASH is None, reason="no bash on this computer to measure the lines against")
def test_339_every_kept_line_and_every_line_at_another_agents_keys_bash_writes_with_asks(tmp_path):
    """Review 339, F: the grammar that would have found its blocks 1 and 2 (and sed's `e` and `w`)."""
    CRASHED.clear()
    unasked, unnamed = differences(_kept_lines(), str(tmp_path))
    assert not unasked, "bash wrote a held file with no card:\n" + "\n".join(repr(line) for line in unasked)
    assert not unnamed, "bash wrote a file its reading did not name:\n" + "\n".join(unnamed)
    assert not CRASHED, "a rule failed on:\n" + "\n".join(CRASHED)
