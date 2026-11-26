"""Brief 232, send-back 2: a probe for the orchestrator's Windows run, not a test of its own. It prints what Windows
gives for item 3 (the plain `file:` address rows that differ from the Linux table `file_addresses_base_229.txt`) and
item 5 (the cost table of ordinary calls of tools with no line), so that the same file run on this branch and on the
bases `dc08bc33ec` and `078fbe3463` shows what Windows does and whether this branch changed it. Run it by its path:
`python -m pytest joybot-engine/tests/probe_232_windows.py -q -s -p no:cacheprovider`."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import part
from test_own_places import ORDINARY_FIELDS, ORDINARY_TEXT, judged, world  # world is a fixture
from test_tool_lines import ORDINARY_CONNECTOR_CALLS, _stand, _stand_inside

own = part("own_places")
lines = part("tool_lines")
TESTS = Path(__file__).parent

PLAIN_ADDRESSES = ["file:///srv/shop/cake.png", "FILE:///srv/shop/cake.png", "file:///C:/Users/ann/Pictures/cake.png",
                   "file:/srv/shop/cake.png", "file://localhost/srv/shop/cake.png", "file:///srv/shop/menu%20card.pdf",
                   "file:///tmp/a.txt"]
ADDRESS_TOOLS = {"vision_analyze": lambda v: {"image_url": v, "question": "q"},
                 "image_generate": lambda v: {"prompt": "p", "image_url": v},
                 "video_analyze": lambda v: {"video_url": v, "question": "q"},
                 "desktop_preview": lambda v: {"action": "open", "url": v},
                 "browser_navigate": lambda v: {"url": v},
                 "web_extract": lambda v: {"urls": [v]},
                 "delegate_task": lambda v: {"tasks": [{"goal": "g", "images": [v]}]},
                 "send_message": lambda v: {"action": "send", "target": "telegram", "message": v},
                 "memory": lambda v: {"target": "memory", "operations": [{"action": "add", "content": v}]},
                 "mcp__drive__get": lambda v: {"file": v}}


def _verdict(said) -> str:
    return "go" if said is None else "refused" if isinstance(said, str) else "asked"


def test_item_3_the_address_rows_that_differ_from_the_linux_table(world, monkeypatch):
    install = world["root"] / "hermes-agent"
    install.mkdir(exist_ok=True)
    inside = world["root"] / "elsewhere-inside"
    inside.mkdir(exist_ok=True)
    outside = world["root"].parent / "engine-stands-here"
    outside.mkdir(exist_ok=True)
    stands = {"engine in D": (world["root"], world["cakes"]), "engine in its install": (install, world["cakes"]),
              "engine inside D": (inside, world["cakes"]), "Agent in its home": (outside, world["frank"])}
    expected = dict(line.rsplit(" -> ", 1) for line in (TESTS / "file_addresses_base_229.txt").read_text(
        encoding="utf-8").splitlines() if line.strip() and not line.startswith("#"))
    differ = []
    for stand, (cwd, base) in stands.items():
        monkeypatch.chdir(cwd)
        for tool, make in ADDRESS_TOOLS.items():
            for value in PLAIN_ADDRESSES:
                row = f"{stand}|{tool}|{value}"
                got = _verdict(judged(world, tool, make(value), base=base))
                if got != expected[row]:
                    differ.append(f"{row} -> {got} (Linux table: {expected[row]})")
    print("\nPROBE-3", len(differ), "rows differ")
    for line in differ:
        print("PROBE-3", line)


def test_item_5_the_cost_table(world, monkeypatch, tmp_path):
    every = [*ORDINARY_TEXT, *ORDINARY_FIELDS, *ORDINARY_CONNECTOR_CALLS]
    mine = [(tool, args) for tool, args in every if lines.line(tool) is None]
    text = (TESTS / "ordinary_review222.txt").read_text(encoding="utf-8")
    theirs = [tuple(json.loads(line)) for line in text.splitlines() if line.strip() and not line.startswith("#")]

    def asked(calls, bases):
        found = [number for number, (tool, args) in enumerate(calls)
                 if any(judged(world, tool, args, base=base, home=world["frank"]) is not None for base in bases)]
        return len(found), found

    at_work, d_or_home = (world["cakes"],), (world["root"], world["frank"])
    empty = tmp_path / "engine-stands-here"
    empty.mkdir()
    counted = {}
    _stand(world, monkeypatch, "the data folder")
    counted["the data folder"] = (asked(mine, (world["cakes"], world["owner"])), asked(theirs, at_work))
    install = _stand(world, monkeypatch, "hermes-agent in it")
    monkeypatch.setattr(own, "_engine_install", lambda: str(install))
    counted["its install in it"] = (asked(mine, (world["cakes"], world["owner"])), asked(theirs, at_work))
    monkeypatch.chdir(world["frank"])
    counted["an Agent's home"] = (asked(mine, (world["cakes"], world["owner"])), asked(theirs, at_work))
    _stand_inside(world, monkeypatch)
    counted["another folder of it"] = (asked(mine, (world["cakes"], world["owner"])), asked(theirs, at_work))
    monkeypatch.chdir(empty)
    counted["an empty folder"] = (asked(mine, (world["cakes"], world["owner"])),
                                  asked(theirs, (world["cakes"], world["owner"])))
    counted["outside, the Agent in it"] = (asked(mine, d_or_home), asked(theirs, d_or_home))
    print()
    for stand, ((n_mine, which_mine), (n_theirs, which_theirs)) in counted.items():
        print(f"PROBE-5 {stand}: ({n_mine}, {n_theirs}) mine held: {which_mine} theirs held: {which_theirs}")
