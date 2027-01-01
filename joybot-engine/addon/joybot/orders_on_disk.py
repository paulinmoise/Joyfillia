"""Which instruction files and skills a folder on the disk holds (`held_below`, `any_held`), and which of them a line
brings into the Workspace by copying or moving a folder whole (`brought`, brief 368). The guard's rule
(`instructions.orders`) asks it wherever a line names no such file and may still change one."""

from __future__ import annotations

import glob
import os
import re
from collections.abc import Iterable, Iterator

from . import bash_reaches, bash_writes
from . import folder as folder_rules
from . import handed
from .order_names import PATTERN, follows, in_settings_folder, named, plain_part

Order = tuple[str, bool]
"""A file or folder Agents follow, and whether it is a skill."""


def whole_path(word: str, here: str | None) -> str | None:
    word = os.path.expanduser(word)
    if os.path.isabs(word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None


_MOST_LOOKED = 20_000
_NOT_LOOKED_IN = frozenset({".git", "node_modules"})


def held_below(folder: str) -> Iterator[Order]:
    """The first instruction file or settings folder in `folder` at any depth (not in `.git` or `node_modules`), and the
    first folder of skills with anything in it; the folder itself when it is too large to look through
    (`_MOST_LOOKED` entries); none when it holds none."""
    seen, told = 0, set()
    for here, folders, files in os.walk(folder):
        seen += len(folders) + len(files)
        if seen > _MOST_LOOKED:
            yield folder, False
            return
        for name in folders + files:
            skills = os.path.join(here, name, "skills")
            if True not in told and plain_part(name) in folder_rules.SKILLS and os.path.isdir(skills) and os.listdir(skills):
                told.add(True)
                yield skills, True
            if False not in told and (named(name) or in_settings_folder(name)):
                told.add(False)
                yield os.path.join(here, name), False
        if len(told) == 2:
            return
        folders[:] = [one for one in folders if one not in _NOT_LOOKED_IN]


def any_held(folders: Iterable[str]) -> list[Order]:
    """What a change nobody can place may reach in `folders`: their first instruction file, else their first skill; none
    when they hold neither. One is enough to ask, so the look ends at the first instruction file."""
    first: list[Order] = []
    for folder in folders:
        for path, skill in held_below(folder):
            if not skill:
                return [(path, skill)]
            first = first or [(path, skill)]
    return first


# ── a folder copied or moved in whole (brief 368, slice 5) ──────────────────

_BRINGS = frozenset({"cp", "mv", "rsync", "scp", "copy", "copy-item", "cpi", "move", "move-item", "mi", "xcopy", "robocopy"})
_INTO = re.compile(r"-[a-zA-Z]*t|--target-directory|(?i:-dest(?:ination)?)")


def brought(read: Iterable[list[str]], done: Iterable[bash_writes.Done], here: str | None) -> list[tuple[str | None, str]]:
    """What the folders a line copies or moves hold (`cp -r fake/. .`, `mv fake/* .`): the names stand on the disk, not
    in the line. `read`: the words of each command; `done`: the same line as bash fills it in. Each instruction file or
    skill found there is given where it would land: in the Workspace, as `here` is."""
    filled = [[(word.told() or (word.word,))[-1] for word in one.words[:len(one.command.words)]] for one in done]
    found: list[str] = []
    for commands in (read, filled):
        stand = here
        for words in filter(None, commands):
            program = handed.program(words[0])
            if program in bash_reaches.MOVES:
                stand = whole_path(folder_rules.cd_word(words) or "~", stand)
            elif program in _BRINGS:
                found += [held for source in _sources(program, words[1:]) for held in _held_in(whole_path(source, stand))]
    return [(os.path.join(here or "", os.path.basename(one)), one) for one in dict.fromkeys(found)]


def _sources(program: str, given: list[str]) -> list[str]:
    """The words of a copy or a move that may name what it brings: all but the switches and the place it writes to."""
    into = next((at for at, word in enumerate(given) if _INTO.fullmatch(word)), None)
    if into is not None:
        given = given[:into] + given[into + 2:]
    plain = [word for word in given if not word.startswith("-")]
    if program == "robocopy":
        return plain[:1]
    return plain if into is not None or any(word.startswith("--target-directory=") for word in given) else plain[:-1]


def _held_in(source: str | None) -> Iterator[str]:
    """The instruction files and skills a copied word brings from inside a folder, a pattern read on the disk."""
    if source is None:
        return
    for whole in glob.iglob(source) if PATTERN & set(source) else [source]:
        if os.path.isdir(whole) and os.path.basename(whole) not in _NOT_LOOKED_IN:
            yield from (os.path.dirname(held) if skill else held for held, skill in held_below(whole))
        elif whole != source and follows(whole):
            yield whole  # a file only the pattern named
