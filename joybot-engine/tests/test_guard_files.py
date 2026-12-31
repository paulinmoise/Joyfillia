"""Brief 356: a guard brief's check list is `guard_files.txt`, and this test keeps it true. Briefs 350, 351 and 354 ran
a list typed by hand, and six tests in three files failed unseen for two weeks (ledger, 1 January 2027).

A test file judges a line through the guard when it, or a test module it imports (followed), loads with `part()` one
of the add-on's modules that read a command line, and names the tool "terminal". Those modules are `guard`, `handed`,
`bash_reading` and every module that imports `handed` or `bash_reading` itself, read from the add-on's own imports.
Everything is read with `ast`; nothing is run."""

from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parent
ADDON = TESTS.parent / "addon" / "joybot"
LIST = TESTS / "guard_files.txt"
EXTRAS = {"test_import_cycles.py", "test_system.py"}
"""On the list though they judge no line: the add-on's import order and the whole system's start."""


def _trees(folder: Path, pattern: str) -> dict[str, ast.Module]:
    return {path.stem: ast.parse(path.read_text(encoding="utf-8")) for path in sorted(folder.glob(pattern))}


def _readers() -> set[str]:
    """The add-on's modules that read a command line."""
    found = {"guard", "handed", "bash_reading"}
    for name, tree in _trees(ADDON, "*.py").items():
        imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level == 1
                    for alias in node.names} | {node.module for node in ast.walk(tree)
                                               if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module}
        if imported & {"handed", "bash_reading"}:
            found.add(name)
    return found


def _what_it_uses(tree: ast.Module) -> tuple[set[str], set[str], bool]:
    """What a test file loads with `part()`, the test modules it imports, and whether it names "terminal"."""
    parts, tests, terminal = set(), set(), False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "part" and node.args and isinstance(
                node.args[0], ast.Constant):
            parts.add(node.args[0].value)
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("test_"):
            tests.add(node.module)
        elif isinstance(node, ast.Import):
            tests |= {alias.name for alias in node.names if alias.name.startswith("test_")}
        elif isinstance(node, ast.Constant) and node.value == "terminal":
            terminal = True
    return parts, tests, terminal


def judging_files() -> set[str]:
    """Every test file that judges a line through the guard, as the module's docstring defines it."""
    used = {name: _what_it_uses(tree) for name, tree in _trees(TESTS, "test_*.py").items()}
    readers = _readers()

    def followed(name: str) -> tuple[set[str], bool]:
        seen, parts, terminal, waiting = {name}, set(), False, [name]
        while waiting:
            own_parts, tests, named = used.get(waiting.pop(), (set(), set(), False))
            parts, terminal = parts | own_parts, terminal or named
            waiting += [test for test in tests - seen if test in used]
            seen |= tests
        return parts, terminal

    found = {name: followed(name) for name in used}
    return {f"{name}.py" for name, (parts, terminal) in found.items() if parts & readers and terminal}


def listed() -> set[str]:
    lines = LIST.read_text(encoding="utf-8").splitlines()
    return {line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")}


def test_every_test_file_that_judges_a_line_through_the_guard_is_on_the_list():
    missing = judging_files() - listed()
    assert not missing, f"add to guard_files.txt: {sorted(missing)}"


def test_the_list_names_only_files_that_exist_and_judge_a_line_or_are_named_extras():
    names = listed()
    absent = sorted(name for name in names if not (TESTS / name).is_file())
    assert not absent, absent
    assert names - judging_files() <= EXTRAS, sorted(names - judging_files() - EXTRAS)
    assert EXTRAS <= names


def test_the_files_of_this_brief_are_found_by_their_imports():
    """The three files no guard brief ran (350 to 354), and the eleven they did, are found without a hand list."""
    assert {"test_guard_fails_closed.py", "test_guard_from_outside.py", "test_handed_ordinary_review199.py",
            "test_guard_hooks.py", "test_own_places.py", "test_bash_reads.py", "test_handed.py",
            "test_handed_ordinary.py", "test_folder.py", "test_guard_actions.py", "test_guard_moves.py",
            "test_instructions.py", "test_tool_lines.py", "test_outside.py"} <= judging_files()
