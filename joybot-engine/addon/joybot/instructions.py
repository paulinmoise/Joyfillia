"""The guard's rule that an Agent's change to a file Agents read as instructions, in the Workspace its work stands in, asks
the Owner (`check`, brief 318). Which names those are is `order_names.py`'s; what a folder on the disk holds,
`orders_on_disk.py`'s.

Such a file tells every later Agent in its folder what to do, so one poisoned turn outlives its conversation (review
067). The Library (`library.an_agent_follows`: what an item adds is shown whole), the notes' page names (`notes.py`)
and the hold on other Workspaces (`own_places`, through the Library) read that list. The guard calls `check` as
one entry of its `RULES`.

The rule judges the Workspace the work stands in (a copy of its folder included); the other Workspaces are
`own_places.workspace_verdict`'s, which asks a Member and refuses anyone else. It reads a call as the file tools name
their paths (`folder.named_paths`), each as written and where it leads; a command word by word through the one
command reader (`handed`): a word that can name an instruction file asks unless its command only reads
(`folder.only_reads`, brief 329) and no arrow points at it; and `execute_code`'s code piece by piece. Words are
matched whole and in their parts, so a name inside a one-liner (`python -c "open('AGENTS.md','w')"`) asks too. A name made when the
command runs (`$`, a backtick, `{`, `'A'+'B'`) asks where its folder holds an instruction file, as a pattern does,
unless every command of the line, the inner ones too, only reads and no arrow is written (`echo $HOME` goes). A
patch applied (`git apply`, `git am`, `patch`) asks when the patch names one, or when the Workspace holds one. It
fails closed: a matching name whose place cannot be told (no known folder, Workspaces that cannot be read) asks. Some
calls that only read ask as well (`cp AGENTS.md b.md`, `git diff AGENTS.md`, `` echo `date` `` beside an AGENTS.md:
a program not known to only read): the card says "use or change".

A git command that puts back what git tracks over the work tree (`_GIT_PUTS_BACK`: `git checkout .`, `git reset
--hard`, `git stash`) asks when git tracks an instruction file under the paths it names, as read from `.git` by hand
(`git_index`, brief 351); where that cannot be told, a stash takes untracked files too, or git writes from a commit
that may hold one the index does not (send-back 1), it asks where the Workspace holds one.

A skill of the folder (`folder.in_skills`) is read by later Agents in the same way, so the same reader finds it (`orders`,
brief 368) and asks with the skills' own card. Two things are not taken over: a made name counts only when the rest of
the word says it is a skill (`$D/skills/x`, `$D/SKILL.md`), and reading a skill, running a script it brings, copying it
away and `git add` ask nothing (`_only_used`). `folder.outside` holds the skills too, by another reading: its card still
names the place where another question heads the card. `actions.as_send` makes the two one card.

What it does not see (review 324, kept for known issues): a script the Agent writes and then runs, an archive
unpacked, git writing a file from elsewhere (another branch, a merge, a stash popped back), a folder deleted whole that
holds an instruction file, and a name built in code some other way than `+`. The Owner's own
edits (the Files screen, an editor) never reach a tool hook.
"""

from __future__ import annotations

import fnmatch
import os
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import replace
from typing import Any

from . import bash_reaches, bash_runs, bash_writes, git_index
from . import folder as folder_rules
from . import handed
from . import outside as sends
from . import written
from .actions import Ask, Call, also_asks
from .order_names import INSTRUCTIONS, JOINED, MADE, PATTERN, follows, in_settings_folder, named, plain_part
from .orders_on_disk import Order, any_held, brought, held_below, whole_path
from .shown import visible

__all__ = ["INSTRUCTIONS", "changed", "check", "follows", "named", "orders"]  # `INSTRUCTIONS`: for `notes.py`

# ── the guard's rule (brief 318) ─────────────────────────────────────────────

HEADLINE = sends.INSTRUCTIONS_HEADLINE  # its card has a first line of its own (`outside.INSTRUCTIONS_MARK`)
EXPLAINED = "Agents that work in this folder follow what it says, so a change here stays after this conversation."
SETTINGS_EXPLAINED = ("Coding tools read the settings in this folder, and a hook there can run a program, so a change "
                      "here stays after this conversation.")
"""The card's first line and words. Where nobody can answer, the Agent is told `actions.refusal("folder")`."""

_ARROW = re.compile(r"^(?:\d*|&|\*)(?:>>?|<>)[|&]?$")  # `*>`: PowerShell's every stream; `<>` opens to read and write
_PARTS = re.compile(r"[\s'\"(),;=`<>|&{}]+")


def _words(text: str, here: str | None) -> list[tuple[list[str], bool]]:
    """Each command of a line, past what only runs it, with whether it only reads (`folder.reading`, asked of the
    whole line); the lines it hands on (`bash -c`, `cmd /c`) are read as lines of their own, to the reader's depth."""
    found = list(_commands(text, here))
    return list(zip(found, bash_writes.reading(found, text)))


def _commands(text: str, here: str | None, depth: int = 0) -> Iterable[list[str]]:
    for words in handed.commands(text):
        if not words:
            continue
        read = handed.read(words, here, files=False)
        yield read.words or words
        if depth < handed.MAX_DEPTH:
            for inner in read.lines:
                yield from _commands(inner, here, depth + 1)


def _changed_words(words: list[str], reads: bool) -> list[str]:
    """The words of one command that may name what it changes: what follows an arrow always; the rest, whole and in
    their parts, unless the program only reads."""
    found: list[str] = []
    pointed = False
    if ">" in words[0]:  # `ls>AGENTS.md`: the arrow is stuck to the program's own word
        found.append(words[0].rpartition(">")[2].lstrip("|&"))
    for word in words[1:]:
        if _ARROW.match(word):
            pointed = True
            continue
        if ">" in word and not word.startswith(("'", '"')):
            before, _, after = word.rpartition(">")
            found.append(after.lstrip("|&"))
            word = before.rstrip("0123456789&")
        if pointed or not reads:
            found += [word, *[part for part in _PARTS.split(word) if part and part != word]]
            if word.startswith("-") and not word.startswith("--") and len(word) > 2:
                found.append(word[2:])  # `sort -oAGENTS.md`: a short switch with its value joined
            if "\\" in word:
                found.append(word.replace("\\", ""))  # bash takes `AGE\NTS.md` as `AGENTS.md`
        pointed = False
    return found


def _instruction(whole: str | None, written: str) -> str | None:
    """The instruction file a path names, as written or where its links lead; None when it names none."""
    last = re.split(r"[\\/]", written.rstrip("\\/"))[-1]
    if named(last, folder=os.path.dirname(whole) if whole else None) or in_settings_folder(written):
        return whole or written
    if whole and os.path.lexists(whole):
        real = os.path.realpath(whole)
        if follows(real):
            return real
    return None


def changed(tool_name: Any, args: Any, *, base: str | None, resolve: Callable[[str], str],
            workspaces: Iterable[tuple[str, str]] | None) -> str | None:
    """The first instruction file in the Workspace the work stands in that the call may change, as a path; None when
    there is none (`orders`)."""
    found = orders(tool_name, args, base=base, resolve=resolve, workspaces=workspaces)
    return next((path for path, skill in found if not skill), None)


def orders(tool_name: Any, args: Any, *, base: str | None, resolve: Callable[[str], str],
           workspaces: Iterable[tuple[str, str]] | None) -> Iterator[Order]:
    """The instruction files and skills in the Workspace the work stands in that the call may change, each as a path
    and whether it is a skill. `base`: the folder the work runs in (None: not known); `resolve`: a path as a file tool
    reads it; `workspaces`: (name, folder) of every Workspace, None when they cannot be read. Where a matching name's
    place cannot be told, it is taken as inside."""
    if tool_name == "process_manage":  # typed into a running program: a shell there runs it as a command
        typed = args.get("data") if isinstance(args, Mapping) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (None, None)
    holders = _holders(base, workspaces)
    places: list[tuple[str | None, str]] = []
    applies = False  # a patch is applied: the Workspace is looked through (`_patched`)
    skills_too = False  # and for its skills too: what is unpacked or patched cannot be told
    unsure = False
    used: list[tuple[str | None, str]] = []  # places a command only uses, if they are skills (`_only_used`)
    trees: list[tuple[str | None, str, bool]] = []  # what a `find` that writes starts from, and if skills count there
    if tool_name in folder_rules.WRITERS:
        for path in folder_rules.named_paths(tool_name, args):
            places.append((whole_path(path, base), path))
            try:
                places.append((resolve(path), path))
            except Exception:
                places.append((None, path))  # where the tool would read it cannot be told
    elif tool_name == "execute_code" and isinstance(args, Mapping) and isinstance(args.get("code"), str):
        places += _code_places(args["code"], base)
    elif tool_name == "terminal" and isinstance(args, Mapping) and isinstance(args.get("command"), str):
        here = handed.working_folder(dict(args), base)
        carried, folders = [], []
        patches: set[tuple[str, ...]] = set()  # those the reader saw, so that bash's reading does not judge them again
        writes = moved = False  # a command may write, an inner one too (brief 329); `moved`: a `cd` came first (351)
        cut = False  # the command before ended in an arrow: `>|` is cut in two by the reader, its file comes first here
        told = bash_writes.writes(args["command"], here)
        bashed = None if told.untold else [done.command for done in told.done]
        # bash's reading cannot be made, or the line sets where programs are found (`PATH=.:$PATH; ls`): asked
        # where the Workspace holds an instruction file (brief 335, review 339)
        unsure = bashed is None or bash_writes.sets_path(bashed)
        # Bash's reading beside the reader's (`bash_writes.writes`): where it writes, filled in as bash fills it, and
        # the words of each command that does not only read, names set in front of it included (`LESS=-oAGENTS.md
        # less x`). A name set alone names a place only by a value written out (`null=AGENTS.md`).
        found_by_bash = [(["", ">", value], False, True) for done in told.done for target in done.written
                         for value in target.told()]
        found_by_bash += [([one.words[0] if one.words else "",
                            *(value for name in one.assigned for value in [name.split("=", 1)[1]]
                              if one.words or not MADE.search(value)),
                            *one.words[1:]], False, not one.assigned) for one in bashed or () if not one.reads]
        read = [(*one, True) for one in _words(args["command"], here)]
        for at, (words, reads, unnamed) in enumerate(read + found_by_bash):  # `unnamed`: no name is set in front of it
            if not any(words):
                continue
            wrote, writes = writes, writes or not reads
            put_back, cannot = _put_back(words, None if moved else here, args["command"])
            unsure, moved = unsure or cannot, moved or handed.program(words[0]) in bash_reaches.MOVES
            if not reads and handed.program(words[0]) == "find":
                trees += [(*tree, not _reads_itself(words, args["command"])) for tree in _find_trees(words, here)]
            patched, told_whole = _patched(words, here, holders)
            unpacks = bash_reaches.unpacks(words)  # an archive: brief 343
            applies = applies or unpacks or patched is not None
            alone = tuple(words[:words.index("<")] if "<" in words else words)  # bash's reading leaves `< p.diff` out
            untold = alone not in patches if at >= len(read) else not told_whole or wrote
            skills_too = skills_too or unpacks or (patched is not None and untold)
            if patched is not None:
                patches.add(alone)
            places += [(path, path) for path in [*put_back, *(patched or ())]]
            first = _changed_words(["", ">", words[0]], False) if cut else []  # in every spelling a word has
            cut = words[-1].endswith(">")
            kept = bash_writes.without_sinks(words)
            spared = _only_used(kept, args["command"]) if kept and unnamed else set()
            for word in first + (_changed_words(kept, reads) if kept else []):
                whole = whole_path(word, here)
                (used if word in spared else places).append((whole, word))
                last = re.split(r"[\\/]", word.rstrip("\\/"))[-1]
                if follows(last) or plain_part(last) in folder_rules.SKILLS:
                    carried.append(word)
                elif whole and (os.path.isdir(whole) or word.endswith(("/", "\\"))):
                    folders.append(whole)
        if writes and _SPLIT_MADE.search(args["command"]):
            places.append((whole_path("`", here), "`"))  # split apart by the reader: `named` takes it where `here` holds one
        places += brought(_commands(args["command"], here), told.done, here)
        # A file, a settings folder or `.agents` carried into a folder by its own name (`mv /tmp/AGENTS.md site/`).
        places += [(os.path.join(into, os.path.basename(one.rstrip("\\/"))), one) for one in carried for into in folders]
    for whole, written, skills in trees:
        if whole is None or MADE.search(written):
            yield written, False  # a folder `find` deletes or writes in that cannot be told (brief 335)
        elif os.path.isdir(whole):
            places += [(held, held) for held, skill in held_below(whole) if skills or not skill]
    if unsure or applies:
        if holders is None:
            yield args["command"], False
        yield from (one for one in any_held(holders or []) if unsure or skills_too or not one[1])
    judged = dict.fromkeys(places, False)  # each place once: a long line repeats them
    for one in used:
        judged.setdefault(one, True)
    for (whole, written), only_used in judged.items():
        skill = _skill(whole, written, holders)
        if skill is not None:
            if not only_used:
                yield skill, True
            continue
        found = _instruction(whole, written)
        if found is None:
            continue
        if holders is None or whole is None:
            yield found, False  # where it is cannot be told: taken as inside
        elif any(folder_rules.inside(one, held) for one in {found, os.path.realpath(found)} for held in holders):
            yield found, False


_GIT_TAKES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path"})
_GIT_ELSEWHERE = frozenset({"-c", "--git-dir", "--work-tree", "--config-env"})  # git pointed at another place
_GIT_NAMES = re.compile(r"\bGIT_(?:DIR|WORK_TREE|INDEX_FILE|COMMON_DIR|CONFIG\w*)\b")
_GIT_ALIAS = re.compile(r"(?i)(?:-c|--config-env)[\s=]*['\"]?alias\.")  # `git -c alias.x=checkout x .`
_WHOLE_TREE = ":/"  # git's own spelling of "the whole work tree"
Back = tuple[list[str], bool]  # the paths git writes under (`:/`: all), and whether from a commit


def _given(given: list[str], takes: frozenset[str]) -> tuple[list[str], list[str] | None]:
    """A git verb's plain words before `--` (a switch that `takes` a value skips it), and the words after `--`."""
    plain, after, skip = [], None, False
    for at, word in enumerate(given):
        if word == "--":
            after = given[at + 1:]
            break
        if skip or word.startswith("-"):
            skip = not skip and word in takes
            continue
        plain.append(word)
    return plain, after


def _has(given: list[str], *names: str, takes: str = "bBcCms") -> bool:
    """Whether a git verb is given one of `names`, as git takes a switch: a long one cut short (`--forc`), a short one
    among others (`-qf`), up to a letter whose value follows in the same word (`-bfix`; `takes`: those letters)."""
    for word in given[:given.index("--")] if "--" in given else given:
        cut = word.split("=")[0]
        short = re.split(f"(?<=[{takes}])", word[1:], maxsplit=1)[0] if takes else word[1:]
        if word[:1] == "-" and any(one.startswith(cut) if cut[:2] == "--" else one[1] in short
                                   for one in names if (one[:2] == "--") == (cut[:2] == "--")):
            return True
    return False


def _checkout(given: list[str], here: str) -> Back | None:
    plain, after = _given(given, frozenset({"-b", "-B", "--orphan", "--conflict"}))
    on_disk = [word for word in plain
               if word == "." or word[:1] == ":" or PATTERN & set(word) or os.path.lexists(os.path.join(here, word))]
    force = _has(given, "-f", "--force")
    paths = after or on_disk or ([_WHOLE_TREE] if force or _has(given, "--pathspec-from-file") else None)
    # a word before the paths that is none of them is the commit they come from (`git checkout HEAD -- .`)
    return None if paths is None else (paths, force or any(word not in on_disk for word in plain))


def _restore(given: list[str], here: str) -> Back | None:
    if {"-S", "--staged"} & set(given) and not _has(given, "-W", "--worktree"):
        return None  # only what is staged: the work tree is not written
    plain, after = _given(given, frozenset({"-s", "--source"}))
    paths = [_WHOLE_TREE] if _has(given, "--pathspec-from-file") else (after or plain or None)
    return None if paths is None else (paths, _has(given, "-s", "--source"))


def _stash(given: list[str], here: str) -> Back | None:
    plain, after = _given(given, frozenset({"-m", "--message", "--pathspec-from-file"}))
    verb = plain[0] if plain else "push"
    # `push` puts `HEAD` back; `pop` and `apply` write no file git does not track, and stop (seen with real git)
    return ((after or [_WHOLE_TREE]), verb != "pop" and verb != "apply") if verb in _STASH_WRITES else None


def _checkout_index(given: list[str], here: str) -> Back | None:
    if _has(given, "--temp"):
        return None  # into files of its own
    if _has(given, "--prefix"):
        return [":prefix"], False  # into another folder: cannot be told (a `:` path)
    paths = [_WHOLE_TREE] if _has(given, "-a", "--all") else _given(given, frozenset())[0]
    return (paths, False) if paths else None


_STASH_WRITES = ("push", "save", "pop", "apply", "branch")
_GIT_PUTS_BACK: dict[str, Callable[[list[str], str], Back | None]] = {
    "checkout": _checkout,
    "restore": _restore,
    "reset": lambda given, _: ([_WHOLE_TREE], True) if _has(given, "--hard", "--merge", "--keep") else None,
    "stash": _stash,
    "switch": lambda given, _: ([_WHOLE_TREE], True) if _has(given, "-f", "--force", "--discard-changes") else None,
    "checkout-index": _checkout_index,
    "read-tree": lambda given, _: ([_WHOLE_TREE], True) if _has(given, "-u", takes="") else None,
    "sparse-checkout": lambda given, _: ([_WHOLE_TREE], False) if given[:1] in (["disable"], ["reapply"], ["set"],
                                                                                 ["add"], ["init"]) else None,
}
"""git's verbs that put back what git tracks over the work tree: the paths each does it under and whether it takes
what it writes from a commit; None when that use of it does not write the work tree (`git checkout main`, `git restore
--staged .`). From the index: `checkout` and `restore` with no commit, `checkout-index`, `stash pop`: the index says
all they can write. From a commit (`reset --hard`, `checkout HEAD -- .`, `restore -s`, `switch -f`, `stash`,
`read-tree -u`): it may hold a file the index does not (`git rm --cached`), and the commit is not read here."""
_TRACKED_SKILL = re.compile(r"(?i)(?:^|/)\.(?:agents|hermes)/skills/")  # as git writes a path, one of many: `_skill` is slower
_TAKES_UNTRACKED = ("-u", "--include-untracked", "-a", "--all")  # `git stash -u`: untracked files go too


def _put_back(words: list[str], here: str | None, line: str) -> tuple[list[str], bool]:
    """For a git command of `_GIT_PUTS_BACK`: the instruction files and skills git tracks under the paths it names, as whole
    paths, and whether that cannot be told (git pointed elsewhere, the folder or the index not told, untracked files
    taken too, a commit that may hold one the index does not): the rule then asks where the Workspace holds one.
    ([], False) for any other command."""
    if handed.program(words[0]) != "git":
        return [], False
    at, folder, elsewhere = 1, here, False
    while at < len(words) and words[at].startswith("-"):
        name = words[at].split("=")[0]
        elsewhere = elsewhere or name in _GIT_ELSEWHERE
        if name == "-C" and at + 1 < len(words):
            folder = whole_path(words[at + 1], folder) if folder else None
        at += 2 if words[at] in _GIT_TAKES else 1
    rule = _GIT_PUTS_BACK.get(words[at]) if at < len(words) else None
    back = rule(words[at + 1:], folder or "") if rule else None
    if back is None:
        return [], rule is None and bool(_GIT_ALIAS.search(" ".join(words[1:at])))  # a verb an alias may name
    (paths, from_a_commit), given = back, words[at + 1:]
    untracked = words[at] == "stash" and _has(given, *_TAKES_UNTRACKED)
    found = None if elsewhere or untracked or folder is None or _GIT_NAMES.search(line) else (
        git_index.tracked(folder, os.environ))
    if found is None or any(path.startswith(":") and path != _WHOLE_TREE for path in paths):
        return [], True
    put = [whole for one in found.paths for whole in [os.path.join(found.root, *one.split("/"))]
           if (follows(one) or _TRACKED_SKILL.search(one)) and any(_under(whole, path, folder, found.root) for path in paths)]
    if words[at] == "checkout-index" and not _has(given, "-f", "--force"):
        put = [one for one in put if not os.path.lexists(one)]  # without `-f` it writes only a file that is not there
    return put, from_a_commit and not put and any(_could_hold(path, folder) for path in paths)


def _could_hold(path: str, folder: str) -> bool:
    """Whether a path git is given may hold an instruction file: all, a pattern, a folder, a name it cannot see."""
    return path == _WHOLE_TREE or bool(PATTERN & set(path)) or follows(path) or not os.path.isfile(
        os.path.join(folder, path))


def _under(whole: str, path: str, folder: str, root: str) -> bool:
    """Whether a tracked file is under a path git is given, from `folder` (`:/`: the whole work tree)."""
    if path == _WHOLE_TREE:
        return True
    if PATTERN & set(path):
        relative = os.path.relpath(whole, folder).replace("\\", "/")
        return fnmatch.fnmatch(relative.casefold(), path.replace("\\", "/").casefold())
    given = os.path.normcase(os.path.normpath(os.path.join(folder, path)))
    return os.path.normcase(whole) == given or os.path.normcase(whole).startswith(given.rstrip("\\/") + os.sep)


# ── the folder's skills, found by the same reading (brief 368) ───────────────

_SKILL_FILE = "skill.md"
_SAFE_COPY = re.compile(r"-[rRapfvnu]+|--recursive")
_FILLED_FIND = re.compile(r"\bfind\b[^;|&()`]*[$`]")
_RUNS_A_SCRIPT = re.compile(r"python[\d.]*|py|node|ruby|perl|php|bash|sh")


def _skill(whole: str | None, written: str, holders: list[str] | None) -> str | None:
    """The skill a place names, as written or where its links lead (`folder.in_skills`); None when it names none. Where
    the Workspace or the place cannot be told, the words of the path decide. A made name (`MADE`) is one only when the
    rest of its word says so and the Workspace holds a skill."""
    if holders is None or whole is None:
        root = os.path.join(os.path.splitdrive(whole or written)[0], os.sep)
        path = whole or os.path.normpath(os.path.join(root, written))
        return whole or written if folder_rules.in_skills(path, root) else None
    spelled = [whole, *([os.path.realpath(whole)] if holders and os.path.lexists(whole) else [])]
    if written.startswith(".."):  # from a folder a `cd` before it went to (`cd site && sort -o ../.agents/…`)
        spelled += [os.path.join(one, re.sub(r"^(?:\.\.[\\/]+)+", "", written)) for one in holders]
    for path in spelled:
        if any(folder_rules.in_skills(path, held) for held in holders):
            return path
    parts = [plain_part(part) for part in re.split(r"[\\/]", written) if part] if MADE.search(written) else []
    if "skills" in parts[:-1] or parts[1:] and parts[-1] == _SKILL_FILE:
        return next((path for held in holders for path, skill in held_below(held) if skill), None)
    return None


def _reads_itself(words: list[str], line: str) -> bool:
    """Whether one command only reads by its own words, whatever the rest of its line does (`cat x && echo y > b`): not
    where the line makes a name run another program, nor for a `find` whose words are filled in when it runs."""
    if handed.program(words[0]) == "find":
        return not _FILLED_FIND.search(line) and bash_writes.only_reads(words)
    return bash_writes.only_reads(words, line=line.replace(">", " "))


def _only_used(words: list[str], line: str) -> set[str]:
    """The words of one command that it only uses, whatever they name: what a program that only reads is given, what
    `cp` copies, the script an interpreter runs, what `git add` notes. A form not known by heart (a switch that may name the place written) uses none. An instruction
    file named there still asks, as before brief 368."""
    program, given = handed.program(words[0]), words[1:]
    if _reads_itself(words, line):
        return set(_changed_words(words, False)) - set(_changed_words(words, True))  # but not where an arrow writes
    if not given or any(">" in one or MADE.search(one) for one in given):
        return set()
    using, rest = [], given
    if program == "cp" and all(_SAFE_COPY.fullmatch(one) for one in given if one[:1] == "-"):
        named_skills = [one for one in given[:-1] if plain_part(os.path.basename(one.rstrip("\\/"))) in folder_rules.SKILLS]
        using, rest = given[:-1], [*named_skills, given[-1]]  # `cp -r fake/.agents site` makes one there
    elif program == "git" and given[0] == "add":
        using, rest = given[1:], []
    elif _RUNS_A_SCRIPT.fullmatch(program) and given[0][:1] != "-":
        using, rest = given[:1], given[1:]
    return set(_changed_words(["", *using], False)) - set(_changed_words(["", *rest], False))


_FIND_EXPRESSION = re.compile(r"^[-(!),]")


def _find_trees(words: list[str], here: str | None) -> list[tuple[str | None, str]]:
    """The folders a `find` starts from (`.` when it names none), each as a whole path (None when it cannot be told)
    and as written: a `find` that deletes or writes changes what is below them (brief 335)."""
    starts = []
    for word in words[1:]:
        if _FIND_EXPRESSION.match(word):
            break
        starts.append(word)
    return [(whole_path(start, here), start) for start in starts or ["."]]


_SPLIT_MADE = re.compile(r"`|" + JOINED.pattern)
"""Names made when a command runs that the reader splits into other words (a backtick, `('AGEN'+'TS.md')`)."""


def _code_places(code: str, base: str | None) -> list[tuple[str | None, str]]:
    """`execute_code`'s code, read as a command is: each piece of it a place it may change, from where the work runs;
    a name it joins from quoted pieces (`'AGEN' + 'TS.md'`) is taken where that folder holds an instruction file."""
    places: list[tuple[str | None, str]] = [(whole_path(piece, base), piece) for piece in _PARTS.split(code) if piece]
    if JOINED.search(code):
        places.append((whole_path("'+'", base), "'+'"))  # `named` takes it where the folder holds one
    return places


_APPLIERS = frozenset({"patch"})
_MOST_DIFF = 1024 * 1024
_DIFF_NAMES = re.compile(r"^(?:\+\+\+|---|\*\*\*)\s+(\S+)|^diff --git \S+ (\S+)|^(?:rename|copy) to (.+)$", re.MULTILINE)


def _patched(words: list[str], here: str | None, holders: list[str] | None) -> tuple[list[str] | None, bool]:
    """For `git apply`, `git am` or `patch`, which change files named inside another file: the instruction files and
    skills the patches it is given name, as whole paths ([] for none: `orders` then looks through the Workspace), and
    whether every file they change could be told. None for any other command. A patch file that cannot be read is not
    followed."""
    program = handed.program(words[0])
    given = [word for word in words[1:] if not word.startswith("-") and word != "<"]
    if program == "git":
        if not given or given[0] not in ("apply", "am"):
            return None, False
        given = given[1:]
    elif program not in _APPLIERS:
        return None, False
    named_in: list[str] = []
    told = bool(given)
    for word in given:
        whole = whole_path(word, here)
        try:
            if whole is None or os.path.getsize(whole) > _MOST_DIFF:
                told = False
                continue
            with open(whole, encoding="utf-8", errors="replace") as diff:
                text = diff.read()
        except OSError:
            told = False
            continue  # not a patch file that can be read: the Workspace is looked through instead
        names = _DIFF_NAMES.findall(text)
        told = told and bool(names) and not any('"' in one for found in names for one in found)  # git quotes odd names
        for found in names:
            path = next(one for one in found if one).strip()
            path = path[2:] if path[:2] in ("a/", "b/") else path
            whole = os.path.normpath(os.path.join(here or "", path))
            if path != "/dev/null" and (follows(path) or _skill(whole, path, holders)):
                named_in.append(whole)
    return named_in, told


def _holders(base: str | None, workspaces: Iterable[tuple[str, str]] | None) -> list[str] | None:
    """The folder of the Workspace the work stands in, as written and where it leads; every Workspace's when where the
    work stands is not known; None when the Workspaces cannot be read."""
    if workspaces is None:
        return None
    listed = [(name, folder) for name, folder in workspaces if folder]
    if base is None:
        return [one for _, folder in listed for one in (folder, os.path.realpath(folder))]
    found = folder_rules.workspace_of(os.path.realpath(base), [(name, os.path.realpath(folder)) for name, folder in listed])
    found = found or folder_rules.workspace_of(base, listed)
    return [] if found is None else [found[1], os.path.realpath(found[1])]


def check(call: Call) -> Ask | None:
    """The guard's rule: a card when the call may change an instruction file or a skill in the Workspace its work stands
    in; one card for both kinds, headed by the instruction file."""
    base, resolve, workspaces = bash_runs.where(call)
    first: dict[bool, str] = {}
    for path, skill in orders(call.tool, call.args, base=base, resolve=resolve, workspaces=workspaces):
        first.setdefault(skill, path)
        if len(first) == 2:
            break
    if not first:
        return None
    command = call.args.get("command") if call.tool == "terminal" else None
    asked = {"command": command if isinstance(command, str) else call.tool, "words": written.of(call.tool, call.args)}
    skills = _skill_card(first[True], base, workspaces, asked) if True in first else None
    if False not in first:
        return skills
    shown = visible(first[False])
    why = SETTINGS_EXPLAINED if in_settings_folder(first[False]) else EXPLAINED
    card = Ask(kind="folder", headline=HEADLINE, to=shown, body=f"{shown}\n{why}", **asked)
    return card if skills is None else replace(card, body=f"{also_asks(skills.headline, skills.to)}\n{card.body}")


def _skill_card(path: str, base: str | None, workspaces: Iterable[tuple[str, str]] | None, asked: dict[str, Any]) -> Ask:
    """The card of a changed skill: the words and the refusal of the hold's own (`folder.Outside`), so both read alike."""
    spaces = [(name, folder) for name, folder in workspaces or () if folder]
    name, folder = next((one for one in spaces if folder_rules.in_skills(path, one[1])
                         or folder_rules.in_skills(path, os.path.realpath(one[1]))), ("", ""))
    held = folder_rules.Outside(workspace=name, path=visible(path), skills=True,
                                folder=folder_rules.held_to(base, folder) if base and folder else folder)
    return Ask(kind="folder", headline=held.headline(), to=held.path, body=held.explained(), refused=held.refusal(), **asked)
