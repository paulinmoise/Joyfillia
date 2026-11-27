"""The add-on's modules that import each other: today's ten, and never one more (brief 249; brief 247, part 3).

The source files are read, never imported. An import is counted wherever it is written: at the top of a file, inside
a function (a deferred import), or behind a loader that names a module by a fixed string (`_part("store")`,
`importlib.import_module(f"{_PACKAGE}.guard")`, `spec_from_file_location(..., HERE / "missions.py")`).

`KNOWN` is the set as it stands on `main` on 27 November 2026, the ten of brief 244's Approach (part 2). Slices 8
and 9 of the guard's restructure remove pairs: each removal deletes its line here, and nothing is ever added. The
package's own `__init__` ↔ `guard` is not one of the ten (brief 247, part 3: it stays) and is named apart.

Loops longer than two are pinned too (review 248, change 1): with the ten pairs' edges taken out, no loop of any length
is left, so every loop the add-on has goes through one of the ten.
"""

from __future__ import annotations

import ast
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1] / "addon" / "joybot"

KNOWN = {
    frozenset({"actions", "handed"}),
    frozenset({"apps", "guard"}),
    frozenset({"apps", "outside"}),
    frozenset({"books", "online"}),
    frozenset({"folder", "handed"}),
    frozenset({"folder", "online"}),
    frozenset({"guard", "loops"}),
    frozenset({"online", "plan"}),
    frozenset({"online", "signing"}),
    frozenset({"plugin_door", "plugin_shelf"}),
}
"""Only ever shrinks."""

PACKAGE_OWN = {frozenset({"__init__", "guard"})}
"""`guard.py` takes `agent_id_for` from the package that loads it; it stays (brief 247, part 3)."""

LOADERS = {"_part", "part", "import_module"}
"""Functions that load a module of the add-on named by their one string argument."""


def modules(root: Path = ADDON) -> dict[str, Path]:
    """Every module of the add-on by its dotted name inside it: `guard`, `dashboard.plugin_api`, `__init__`."""
    found = {}
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        parts = list(path.relative_to(root).with_suffix("").parts)
        if parts[-1] == "__init__" and len(parts) > 1:
            parts = parts[:-1]
        found[".".join(parts)] = path
    return found


def _named(found: dict[str, Path], base: list[str], name: str) -> str | None:
    whole = ".".join([*base, name]) if name else ".".join(base)
    if whole in found:
        return whole
    package = ".".join(base) or "__init__"
    return package if package in found else None


def _text_of(node: ast.AST) -> str | None:
    """A string fixed in the source: a constant, or an f-string's last fixed piece when it starts with a dot."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr) and node.values:
        last = node.values[-1]
        if isinstance(last, ast.Constant) and isinstance(last.value, str) and last.value.startswith("."):
            return last.value
    return None


def _loaded(node: ast.AST) -> str | None:
    """The module a loader names: `"store"`, or `f"{_PACKAGE}.guard"`. A dotted constant (`"pm.shell"`) is the
    engine's, not the add-on's."""
    text = _text_of(node)
    if text is None or (isinstance(node, ast.Constant) and "." in text):
        return None
    return text.removeprefix(".") or None


def imports(name: str, path: Path, found: dict[str, Path]) -> set[str]:
    """The add-on's modules that `name` imports, anywhere in its file."""
    here = [] if name == "__init__" else name.split(".")
    package = here if path.name == "__init__.py" else here[:-1]
    out: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.ImportFrom) and node.level:
            base = package[: len(package) - (node.level - 1)] if node.level > 1 else list(package)
            base = [*base, *(node.module.split(".") if node.module else [])]
            for alias in node.names:
                out.add(_named(found, base, alias.name))
        elif isinstance(node, ast.Call) and node.args:
            callee = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", None)
            if callee in LOADERS:
                loaded = _loaded(node.args[0])
                if loaded in found:
                    out.add(loaded)
            elif callee == "spec_from_file_location":
                for arg in node.args:
                    for piece in ast.walk(arg):
                        text = _text_of(piece)
                        if text and text.endswith(".py"):
                            module = path.parent.joinpath(text).resolve()
                            out.update(m for m, p in found.items() if p.resolve() == module)
    out.discard(None)
    out.discard(name)
    return out


def graph(root: Path = ADDON) -> dict[str, set[str]]:
    found = modules(root)
    return {name: imports(name, path, found) for name, path in found.items()}


def pairs(edges: dict[str, set[str]]) -> set[frozenset[str]]:
    """Every two modules that import each other."""
    return {frozenset({a, b}) for a, targets in edges.items() for b in targets if a in edges.get(b, set())}


def loops_without(edges: dict[str, set[str]], allowed: set[frozenset[str]]) -> list[list[str]]:
    """The loops left once both edges of every allowed pair are taken out: one loop per tangle, as a path."""
    kept = {a: {b for b in targets if frozenset({a, b}) not in allowed} for a, targets in edges.items()}
    left, colour, stack = [], dict.fromkeys(kept, 0), []

    def visit(node: str) -> None:
        colour[node] = 1
        stack.append(node)
        for nxt in sorted(kept.get(node, ())):
            if colour.get(nxt, 0) == 1:
                left.append([*stack[stack.index(nxt):], nxt])
            elif colour.get(nxt, 0) == 0:
                visit(nxt)
        stack.pop()
        colour[node] = 2

    for node in sorted(kept):
        if colour[node] == 0:
            visit(node)
    return left


def test_the_modules_that_import_each_other_are_todays_ten_and_the_packages_own():
    found = pairs(graph())
    assert found - PACKAGE_OWN == KNOWN, (
        f"new: {sorted(map(sorted, found - PACKAGE_OWN - KNOWN))}; "
        f"gone (delete its line from KNOWN): {sorted(map(sorted, KNOWN - found))}")
    assert PACKAGE_OWN <= found


def test_every_loop_of_any_length_goes_through_one_of_the_ten():
    assert loops_without(graph(), KNOWN | PACKAGE_OWN) == []


def test_the_walk_sees_a_deferred_import_and_a_loader(tmp_path):
    """The walk itself: a pair through an import inside a function, and one through `_part("...")`."""
    (tmp_path / "__init__.py").write_bytes(b"")
    (tmp_path / "a.py").write_bytes(b"from . import b\n")
    (tmp_path / "b.py").write_bytes(b"def f():\n    from . import a\n    return a\n")
    (tmp_path / "c.py").write_bytes(b"from .d import X\n")
    (tmp_path / "d.py").write_bytes(b"def f():\n    return _part('c')\n")
    (tmp_path / "e.py").write_bytes(b"from . import f\n")
    (tmp_path / "f.py").write_bytes(b"from . import g\n")
    (tmp_path / "g.py").write_bytes(b"import importlib\nX = importlib.import_module(f'{__package__}.e')\n")
    edges = graph(tmp_path)
    assert pairs(edges) == {frozenset({"a", "b"}), frozenset({"c", "d"})}
    assert loops_without(edges, pairs(edges)) == [["e", "f", "g", "e"]]
