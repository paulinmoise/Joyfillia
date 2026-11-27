"""Every place a test patches or reaches a name on `guard`: the census slice 1 of the guard's restructure uses (brief 249).

Run from the repository's root: `python joybot-engine/tests/guard_census.py` (counts by name), `--sites` (each place,
with its file and line), `--names NAME ...` (only those). Source files are read, never imported: the tests', and
`guard.py`'s own to know its names.

What counts as reaching `guard` (review 248, change 4: not only `setattr(guard, "`):
- direct: `guard.NAME` read, `guard.NAME = ...`, `setattr`/`monkeypatch.setattr`/`delattr`/`getattr`/`hasattr` and
  `monkeypatch.setitem` on `guard` or on what is reached through it (`guard.folder_rules`, `guard.CALLBACKS`), and a
  dotted target written as a string (`"joybot_addon.guard._home"`);
- through a helper: a function that patches or reads, on a module it is handed, a name it is handed
  (`_counted(monkeypatch, guard, "_keep_versions")`), counted at each call that hands it `guard`;
- through a variable: `guard` bound to another name (`target = guard`), a name taken from a loop over a table, from
  `pytest.mark.parametrize`, or set once to a constant;
- through a table: a name that cannot be followed is counted once for every string of the function, and of the
  tables it reads, that names something of `guard` (marked `table?`): too many rather than one missed.

`guard` is any name bound to `part("guard")`, `_part("guard")`, `load_addon().guard`, `import_module("...guard")`,
`importlib.reload(...)` of one, or a fixture or parameter called `guard`.
"""

from __future__ import annotations

import argparse
import ast
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

TESTS = Path(__file__).resolve().parent
GUARD = TESTS.parent / "addon" / "joybot" / "guard.py"
PATCHERS = {"setattr", "delattr", "setitem", "delitem", "object"}  # `object`: `patch.object`
READERS = {"getattr", "hasattr"}


@dataclass(frozen=True)
class Site:
    file: str
    line: int
    name: str
    kind: str  # "patch" or "read"
    way: str  # "direct", "helper", "variable", "table?", "unresolved"


def guard_names(path: Path = GUARD) -> set[str]:
    """The names `guard.py` binds at its top level: what `guard.NAME` can reach."""
    names: set[str] = {"__file__", "__name__", "__dict__", "__spec__", "__package__"}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update((alias.asname or alias.name).split(".")[0] for alias in node.names)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                names.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
    return names


def _callee(call: ast.Call) -> str | None:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else None


def _strings(node: ast.AST | None) -> list[str]:
    return [] if node is None else [
        n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


class File:
    def __init__(self, path: Path, known: set[str]):
        self.path, self.known = path, known
        self.tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        self.parent: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(self.tree):
            for child in ast.iter_child_nodes(node):
                self.parent[child] = node
        self.tables = {t.id: node.value for node in self.tree.body if isinstance(node, (ast.Assign, ast.AnnAssign))
                       for t in (node.targets if isinstance(node, ast.Assign) else [node.target])
                       if isinstance(t, ast.Name) and node.value is not None}
        self.aliases = self._aliases()

    # ── which names stand for `guard` ──

    def _is_guard_source(self, value: ast.AST) -> bool:
        if isinstance(value, ast.Name):
            return value.id in getattr(self, "aliases", set())
        if isinstance(value, ast.Attribute) and value.attr == "guard":
            return True
        if isinstance(value, ast.Call):
            name = _callee(value)
            args = value.args
            if name in {"part", "_part"} and args and _strings(args[0])[:1] == ["guard"]:
                return True
            if name == "import_module" and args and any(s.endswith("guard") for s in _strings(args[0])):
                return True
            if name == "reload" and args and isinstance(args[0], ast.Name) and args[0].id in self.aliases:
                return True
        if isinstance(value, ast.Subscript):
            return any(s.endswith(".guard") for s in _strings(value.slice))
        return False

    def _aliases(self) -> set[str]:
        self.aliases: set[str] = {"guard"} if self._binds_guard() else set()
        while True:
            more = {t.id for node in ast.walk(self.tree) if isinstance(node, ast.Assign)
                    and self._is_guard_source(node.value) for t in node.targets if isinstance(t, ast.Name)}
            if more <= self.aliases:
                return self.aliases
            self.aliases |= more

    def _binds_guard(self) -> bool:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.arg) and node.arg == "guard":
                return True
            if isinstance(node, ast.Name) and node.id == "guard" and isinstance(node.ctx, ast.Store):
                return True
        return False

    def _path_on_guard(self, node: ast.AST) -> str | None:
        """'' for `guard` itself, 'a.b' for `guard.a.b`, None for anything else."""
        if isinstance(node, ast.Name):
            return "" if node.id in self.aliases else None
        if isinstance(node, ast.Attribute):
            above = self._path_on_guard(node.value)
            return None if above is None else (f"{above}.{node.attr}" if above else node.attr)
        return None

    # ── a name written as a variable ──

    def _function(self, node: ast.AST) -> ast.FunctionDef | None:
        while node in self.parent:
            node = self.parent[node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return node
        return None

    def _from_table(self, node: ast.AST, position: int | None) -> list[str] | None:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"items", "keys",
                                                                                                        "values"}:
            return self._from_table(node.func.value, position)
        if isinstance(node, ast.Call) and _callee(node) in {"list", "tuple", "sorted", "set"} and node.args:
            return self._from_table(node.args[0], position)
        if isinstance(node, ast.Name) and node.id in self.tables:
            return self._from_table(self.tables[node.id], position)
        if isinstance(node, ast.Dict):
            return [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            found = []
            for item in node.elts:
                if isinstance(item, ast.Constant) and isinstance(item.value, str):
                    found.append(item.value)
                elif isinstance(item, (ast.Tuple, ast.List)) and position is not None and position < len(item.elts):
                    found += _strings(item.elts[position])
                else:
                    return None
            return found
        return None

    def _enclosing(self, node: ast.AST) -> Iterator[ast.AST]:
        while node in self.parent:
            node = self.parent[node]
            yield node

    def resolve(self, expr: ast.AST) -> tuple[list[str], str]:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            return [expr.value], "direct"
        if isinstance(expr, ast.JoinedStr):  # f"_{nobody}": each value the names inside it take
            made, way = [""], "variable"
            for piece in expr.values:
                if isinstance(piece, ast.Constant):
                    made = [m + str(piece.value) for m in made]
                    continue
                names, way = self.resolve(piece.value)
                if way in {"helper", "table?"} or not names:
                    break
                made = [m + n for m in made for n in names]
            else:
                return made, way
        function = self._function(expr)
        if isinstance(expr, ast.Name) and function is not None:
            loops = [n for n in self._enclosing(expr) if isinstance(n, ast.For)]
            loops += [g for n in self._enclosing(expr) if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp,
                                                                            ast.DictComp)) for g in n.generators]
            for node in [*loops, *ast.walk(function)]:
                if isinstance(node, (ast.For, ast.comprehension)):
                    target = node.target
                    names = [target] if isinstance(target, ast.Name) else list(getattr(target, "elts", []))
                    for position, one in enumerate(names):
                        if isinstance(one, ast.Name) and one.id == expr.id:
                            found = self._from_table(node.iter, position if len(names) > 1 else None)
                            if found is not None:
                                return found, "variable"
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == expr.id
                                                        for t in node.targets):
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        return [node.value.value], "variable"
            for decorator in function.decorator_list:
                if isinstance(decorator, ast.Call) and _callee(decorator) == "parametrize" and len(decorator.args) > 1:
                    params = [p.strip() for p in "".join(_strings(decorator.args[0])).split(",")]
                    if expr.id in params:
                        found = self._from_table(decorator.args[1], params.index(expr.id) if len(params) > 1 else None)
                        if found is not None:
                            return found, "variable"
            if any(a.arg == expr.id for a in function.args.args):
                return [], "helper"
        return self._candidates(function or self.tree), "table?"

    def _candidates(self, scope: ast.AST) -> list[str]:
        """Every string of `scope`, and of the module's tables it reads, that names something of `guard`."""
        strings = _strings(scope)
        for node in ast.walk(scope):
            if isinstance(node, ast.Name) and node.id in self.tables:
                strings += _strings(self.tables[node.id])
        return sorted({s for s in strings if s.split(".")[0] in self.known and s.isidentifier() or (
            "." in s and all(p.isidentifier() for p in s.split(".")) and s.split(".")[0] in self.known)})

    # ── the places ──

    def sites(self) -> Iterator[Site]:
        helpers = self._helpers()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Attribute):
                where = self._path_on_guard(node)
                if where and not isinstance(self.parent.get(node), ast.Attribute):
                    store = isinstance(node.ctx, (ast.Store, ast.Del))
                    yield self._site(node, where, "patch" if store else "read", "direct")
            elif isinstance(node, ast.Call):
                yield from self._call_sites(node, helpers)

    def _site(self, node: ast.AST, name: str, kind: str, way: str) -> Site:
        return Site(self.path.name, node.lineno, name, kind, way)

    def _call_sites(self, call: ast.Call, helpers: dict[str, tuple[int, int, str]]) -> Iterator[Site]:
        name = _callee(call)
        if name in PATCHERS | READERS and len(call.args) >= 2:
            kind = "read" if name in READERS else "patch"
            on = self._path_on_guard(call.args[0])
            if on is not None:
                names, way = self.resolve(call.args[1])
                if way != "helper":
                    for one in names or ["?"]:
                        yield self._site(call, f"{on}[{one}]" if name in {"setitem", "delitem"} else
                                         f"{on}.{one}" if on else one, kind, way if names else "unresolved")
        if name in PATCHERS and call.args:
            for text in _strings(call.args[0]) if isinstance(call.args[0], ast.Constant) else []:
                if ".guard." in text:
                    yield self._site(call, text.split(".guard.", 1)[1], "patch", "direct")
        if name in helpers:
            owner, named, kind = helpers[name]
            args = call.args
            if owner < len(args) and named < len(args):
                on = self._path_on_guard(args[owner])
                if on is not None:
                    names, way = self.resolve(args[named])
                    for one in names or ["?"]:
                        yield self._site(call, f"{on}.{one}" if on else one, kind, "helper")

    def _helpers(self) -> dict[str, tuple[int, int, str]]:
        """Functions that patch or read, on a module they are handed, a name they are handed: name -> (the module's
        argument, the name's argument, "patch" or "read")."""
        found = {}
        for function in ast.walk(self.tree):
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            params = [a.arg for a in function.args.args]
            for node in ast.walk(function):
                if isinstance(node, ast.Call) and _callee(node) in PATCHERS | READERS and len(node.args) >= 2:
                    owner, named = node.args[0], node.args[1]
                    if isinstance(owner, ast.Name) and owner.id in params and isinstance(named, ast.Name) \
                            and named.id in params and owner.id not in self.aliases:
                        kind = "read" if _callee(node) in READERS else "patch"
                        if found.get(function.name, (0, 0, "read"))[2] != "patch":
                            found[function.name] = (params.index(owner.id), params.index(named.id), kind)
        return found


def census(tests: Path = TESTS) -> list[Site]:
    known = guard_names()
    found = []
    for path in sorted(tests.glob("*.py")):
        if path.name in {Path(__file__).name, "trace_guard.py"}:  # the tools of brief 249, not tests
            continue
        found += File(path, known).sites()
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--sites", action="store_true", help="each place, with its file and line")
    parser.add_argument("--names", nargs="*", help="only these names (as counted: `a`, `a.b`, `a[b]`)")
    shown = parser.parse_args(argv)
    known = guard_names()
    sites = [s for s in census() if not shown.names or s.name in shown.names]
    if shown.sites:
        for s in sorted(sites, key=lambda s: (s.name, s.file, s.line)):
            print(f"{s.name}\t{s.kind}\t{s.way}\t{s.file}:{s.line}")
        return 0
    for kind in ("patch", "read"):
        mine = [s for s in sites if s.kind == kind]
        print(f"{kind}: {len(mine)} places, {len({s.name for s in mine})} names, "
              f"{len({s.file for s in mine})} files; by way: {dict(Counter(s.way for s in mine))}")
        for name, count in Counter(s.name for s in mine).most_common():
            ways = Counter(s.way for s in mine if s.name == name)
            absent = "" if name.split(".")[0].split("[")[0] in known else "  NOT ON GUARD"
            print(f"  {count:4d}  {name}{absent}" + ("" if set(ways) == {"direct"} else f"  ({dict(ways)})"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
