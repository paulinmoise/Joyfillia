"""The first Library: every item on the shelf fits the format, and the words are clean.

The shelf is `joybot-engine/library/<kind>/<id>/item.json` with the item's own files under `files/`.
Until `library.py` can read the shelf, `SHELF_LOADER` reads `item.json` by the format written in
`docs/plan/stage-4-plan.md` ("Names fixed now"). Swap that one line for the add-on's own loader.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

SHELF = Path(__file__).resolve().parents[1] / "library"

KINDS = {"skill": "skill", "starter-kit": "starter-kit", "design-pack": "design-pack", "guided": "guided", "prompt": "prompt"}
COUNTS = {"skill": 3, "starter-kit": 2, "design-pack": 2, "guided": 3, "prompt": 8}
FIELDS = {"id", "kind", "name", "line", "adds", "skills", "prompts"}
GUIDED_FIELDS = FIELDS | {"steps", "instruction"}
WINDOWS_BAD = set('\\:*?"<>|')
WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"com{n}" for n in range(1, 10)), *(f"lpt{n}" for n in range(1, 10))}
INSTRUCTION_LIMIT = 2000

# The names the Library must never hold: the app's earlier names and other products. They are kept
# as SHA-256 digests of the lower-case word, so no other product is named in this repository.
# TOKEN: a whole word. PREFIX: a word that starts with it.
TOKEN_DIGESTS = {
    "51b3708316a057ddcffabc990cdd4d39c079d8a2c5f20291ae9afb403d384a78",
    "2d7c44f6b9e56e6dbc135e78c0ddc5722cb3898597fbddbbea9b78270b958624",
    "8cfde6efdfc4ed5ab1f6acbbd1ba49bf31932f84d0a4c090eb41c7d151e8b180",
    "c857d09db23e6822e3600bc06ad8d58f92ed62bc8efd81c753f77048662cb97d",
    "c70eca6b0f88f44d81a41311647e50fda1ac454ec04ffd442b0eb4743a993131",
    "7d3194f79e645c42e4396dda38be04766810ec6a00d00aced3ffc2a0a1f1a9ef",
    "60965168ce762e949600281ba6d01fee136e5b6e8257b1f216f9025ed324474c",
    "5d72436256ada53828b51895a94bb8489e9f1ac4fe937a8024ef1594e7045ff6",
    "3ea125d0bff386e6754b3782b300016fc79a9cf8f8669c0a5c3db64467ddb681",
    "57de4cf40144bdf7d00010f2f5557a7d642c2b9705309bfade167dd313e2ca93",
    "4e2295dd929e424aa1afde7049924cb231f451c9884d7915ae33690b73b227ec",
    "3db1f560db626918c55619d64ee4f32a0cdafd42eb319b641581edf619a2d36f",
    "8a72266588ef612e2a307a78d4a903496240406ed2635e18ab918c27e8b60c40",
    "576473d6a73d7f55ed882786af3060c6979bb16fe59962549cce647efe8f9f3f",
    "82b818c5f0192223be0b142fdfaf8f8038e09f30926474648b0522bdc899527a",
    "8c0f664ba26e8dcd29fc8f23411403ce3b3f671ee8d96056222df2e31ecb630c",
    "5b79d0d574eedd091c02692026ecfa1c617af2432c0a9b401e623e67d78a179c",
}
PREFIX_DIGESTS = {
    "002fd638bb69a8993b58aabdc0a782d535e5732d696da3c44d7c3f9c6bc1df02": 5,
}


def _digest(word: str) -> str:
    return hashlib.sha256(word.encode("utf-8")).hexdigest()


def _read_shelf_plainly() -> list[dict]:
    """Every item.json on the shelf, with where it was read from. `library.py` replaces this."""
    found = []
    for kind_folder in sorted(p for p in SHELF.iterdir() if p.is_dir()):
        for item_folder in sorted(p for p in kind_folder.iterdir() if p.is_dir()):
            data = json.loads((item_folder / "item.json").read_text(encoding="utf-8"))
            found.append({"folder": item_folder, "kind_folder": kind_folder.name, "item": data})
    return found


SHELF_LOADER = _read_shelf_plainly


@pytest.fixture(scope="module")
def shelf():
    return SHELF_LOADER()


def _items(shelf, kind=None):
    return [e for e in shelf if kind is None or e["item"]["kind"] == kind]


def _text_files():
    return [p for p in SHELF.rglob("*") if p.is_file()]


# ── the format ───────────────────────────────────────────────────────────────


def test_the_counts_are_three_two_two_three_and_eight(shelf):
    counts = {kind: len(_items(shelf, kind)) for kind in COUNTS}
    assert counts == COUNTS
    assert len(shelf) == sum(COUNTS.values())


def test_every_item_fits_the_format(shelf):
    seen = set()
    for entry in shelf:
        item, folder = entry["item"], entry["folder"]
        where = f"{entry['kind_folder']}/{folder.name}"
        guided = item.get("kind") == "guided"
        assert set(item) == (GUIDED_FIELDS if guided else FIELDS), f"{where}: fields {sorted(item)}"
        assert item["id"] == folder.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", item["id"]), where
        assert item["kind"] == entry["kind_folder"] and item["kind"] in KINDS, where
        assert item["id"] not in seen, f"{where}: id used twice"
        seen.add(item["id"])
        assert isinstance(item["name"], str) and 3 <= len(item["name"]) <= 40, where
        line = item["line"]
        assert isinstance(line, str) and line.endswith(".") and len(line) <= 140, where
        assert ". " not in line and "!" not in line, f"{where}: the line is one sentence"
        assert isinstance(item["adds"], list) and all(isinstance(a, str) for a in item["adds"]), where
        assert isinstance(item["skills"], list) and isinstance(item["prompts"], list), where


def test_the_skills_an_item_also_adds_are_on_the_shelf(shelf):
    skill_ids = {e["item"]["id"] for e in _items(shelf, "skill")}
    for entry in shelf:
        for skill in entry["item"]["skills"]:
            assert skill in skill_ids, f"{entry['item']['id']} names a skill that is not on the shelf: {skill}"


def test_each_kind_adds_what_its_kind_adds(shelf):
    for entry in _items(shelf, "skill"):
        assert entry["item"]["adds"] == ["SKILL.md"] and entry["item"]["prompts"] == []
    for entry in _items(shelf, "starter-kit"):
        assert len(entry["item"]["adds"]) >= 2 and entry["item"]["skills"]
    for entry in _items(shelf, "design-pack"):
        assert sorted(entry["item"]["adds"]) == [
            ".agents/skills/follow-the-design-pack/SKILL.md",
            "design-pack/Design.md",
            "design-pack/style.css",
        ]
    for kind in ("guided", "prompt"):
        for entry in _items(shelf, kind):
            assert entry["item"]["adds"] == [] and not (entry["folder"] / "files").exists()
    for entry in _items(shelf, "prompt"):
        (prompt,) = entry["item"]["prompts"]
        assert set(prompt) == {"name", "words"} and prompt["name"].strip() and 20 <= len(prompt["words"]) <= 600


# ── paths ────────────────────────────────────────────────────────────────────


def test_every_path_in_adds_stays_inside_the_files_folder_and_the_workspaces_folder(shelf):
    fake_workspace = Path("C:/workspace-folder").resolve()
    for entry in shelf:
        files = (entry["folder"] / "files").resolve()
        listed = entry["item"]["adds"]
        assert len(set(listed)) == len(listed), f"{entry['item']['id']}: a path twice"
        for path in listed:
            where = f"{entry['item']['id']}: {path}"
            assert path and not path.startswith(("/", "~")) and not re.match(r"^[A-Za-z]:", path), where
            assert "\\" not in path and not (set(path) & WINDOWS_BAD), where
            parts = path.split("/")
            assert all(p and p not in {".", ".."} and p == p.strip() and not p.endswith(".") for p in parts), where
            assert all(p.split(".")[0].lower() not in WINDOWS_RESERVED for p in parts), where
            inside_files = (files / path).resolve()
            assert inside_files.is_relative_to(files) and inside_files.is_file(), f"{where}: not a file of the item"
            assert (fake_workspace / path).resolve().is_relative_to(fake_workspace), where


def test_every_file_under_files_is_listed_in_adds(shelf):
    for entry in shelf:
        files = entry["folder"] / "files"
        on_disk = sorted(p.relative_to(files).as_posix() for p in files.rglob("*") if p.is_file()) if files.exists() else []
        assert on_disk == sorted(entry["item"]["adds"]), entry["item"]["id"]


def test_a_skill_holds_a_skill_file_with_its_own_name(shelf):
    for entry in _items(shelf, "skill"):
        text = (entry["folder"] / "files" / "SKILL.md").read_text(encoding="utf-8")
        head = re.match(r"---\r?\nname: (.+)\r?\ndescription: (.+)\r?\n---\r?\n", text)
        assert head, entry["item"]["id"]
        assert head.group(1) == entry["item"]["id"] and len(head.group(2)) <= 300
        assert len(text) <= 3000, "a skill stays short"
    for entry in _items(shelf, "design-pack"):
        text = (entry["folder"] / "files" / ".agents" / "skills" / "follow-the-design-pack" / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\nname: follow-the-design-pack\ndescription: ")


# ── guided Sessions ──────────────────────────────────────────────────────────


def test_each_guided_instruction_is_short_and_asks_one_question_at_a_time(shelf):
    for entry in _items(shelf, "guided"):
        item = entry["item"]
        assert 3 <= len(item["steps"]) <= 5 and all(isinstance(s, str) and s.strip() for s in item["steps"]), item["id"]
        instruction = item["instruction"]
        assert isinstance(instruction, str) and 0 < len(instruction) < INSTRUCTION_LIMIT, item["id"]
        assert "one question at a time" in instruction.lower(), item["id"]
        assert instruction == instruction.strip()


def test_the_launch_week_session_opens_as_drawn(shelf):
    (launch,) = [e["item"] for e in _items(shelf, "guided") if e["item"]["id"] == "plan-a-launch-week"]
    assert launch["name"] == "Plan a launch week"
    assert launch["instruction"].startswith("You are guiding the Owner through planning a launch week. Ask one question at a time")
    assert len(launch["steps"]) == 4 and "notes/Launch week.md" in launch["steps"][3]


# ── the starter kits work when opened ────────────────────────────────────────


def test_a_kits_page_is_plain_and_makes_no_call_to_the_network(shelf):
    pages = [p for p in SHELF.glob("*/*/files/**/*") if p.suffix in {".html", ".css"}]
    assert any(p.suffix == ".html" for p in pages) and any(p.suffix == ".css" for p in pages)
    for page in pages:
        text = page.read_text(encoding="utf-8").lower()
        for call in ("http:", "https:", "//", "@import", "url(", "<script", "<iframe", "<link rel=\"preconnect", "fetch(", "xmlhttp"):
            assert call not in text, f"{page.name} has {call}"
        if page.suffix == ".html":
            assert page.is_relative_to(SHELF / "starter-kit"), "only a kit holds a page"
            assert re.search(r"<link rel=\"stylesheet\" href=\"style\.css\">", text), "the page uses its own style sheet"
            assert "<html" in text and "<title>" in text and "</html>" in text
            assert not re.search(r"(src|href|action)=\"(?!#|style\.css\")", text), f"{page.name} points outside itself"


# ── the words ────────────────────────────────────────────────────────────────


def refused_in(text: str, tokens=TOKEN_DIGESTS, prefixes=PREFIX_DIGESTS) -> bool:
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        if _digest(token) in tokens:
            return True
        if any(_digest(token[:size]) in prefixes for size in set(prefixes.values())):
            return True
    return False


def test_no_file_holds_a_refused_name():
    files = _text_files()
    assert files
    for path in files:
        text = path.relative_to(SHELF).as_posix() + "\n" + path.read_text(encoding="utf-8")
        assert not refused_in(text), f"{path.relative_to(SHELF)} holds a refused name"


def test_the_refusal_catches_a_whole_word_and_a_start_and_nothing_else():
    tokens, prefixes = {_digest("zebra")}, {_digest("quokk"): 5}
    assert refused_in("A Zebra, here.", tokens, prefixes)
    assert refused_in("the quokkas came", tokens, prefixes)
    assert not refused_in("zebras and quokk", tokens, {})
    assert not refused_in("An ordinary line about a shop page.", tokens, prefixes)
    assert len(TOKEN_DIGESTS) >= 10 and all(re.fullmatch(r"[0-9a-f]{64}", d) for d in [*TOKEN_DIGESTS, *PREFIX_DIGESTS])


def test_every_file_is_plain_utf8_text_without_a_byte_order_mark():
    for path in _text_files():
        data = path.read_bytes()
        assert not data.startswith(b"\xef\xbb\xbf"), path.name
        data.decode("utf-8")
        assert data.endswith(b"\n"), f"{path.name} ends with a line break"


# ── through library.py ───────────────────────────────────────────────────────


def test_library_py_reads_every_item_the_plain_reader_reads(shelf):
    from conftest import part

    read = part("library").read_shelf(SHELF)
    assert read.left_out == []
    assert sorted(read.items) == sorted(e["item"]["id"] for e in shelf)
    for entry in shelf:
        assert read.items[entry["item"]["id"]].as_dict() == entry["item"], entry["item"]["id"]
