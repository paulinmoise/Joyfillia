"""Several programs open the same brand-new store at once and all write to it."""

import os
import subprocess
import sys
from pathlib import Path

from conftest import ADDON_DIR, part

WRITERS = 4
EACH = 500

WRITER = """
import importlib.util, sys
from pathlib import Path

addon, folder, tag, count = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
spec = importlib.util.spec_from_file_location("brain_store", addon / "store.py")
store_part = importlib.util.module_from_spec(spec)
sys.modules["brain_store"] = store_part
spec.loader.exec_module(store_part)

store = store_part.BrainStore(folder)
try:
    store.create_workspace("Bakery")
except ValueError:
    pass  # another writer made it first
for n in range(count):
    store.record(text=f"writer {tag} fact {n}", layer="workspace", workspace_id=1, recorded_by=f"agent-{tag}",
                 stated_by_owner=False, source_kind="conversation")
store.close()
"""


def test_four_programs_writing_at_once_lose_nothing(root, tmp_path):
    folder = root / "joybot"
    script = tmp_path / "writer.py"
    script.write_text(WRITER)

    writers = [
        subprocess.Popen(
            [sys.executable, str(script), str(ADDON_DIR), str(folder), str(tag), str(EACH)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env=dict(os.environ, LOCALAPPDATA=str(tmp_path / "local")),  # their witness, never the computer's
        )
        for tag in range(WRITERS)
    ]
    outcomes = [(writer.wait(timeout=180), writer.stderr.read()) for writer in writers]

    assert [code for code, _ in outcomes] == [0] * WRITERS, [err[-400:] for _, err in outcomes]

    store_part = part("store")
    store = store_part.BrainStore(folder)
    assert store.health()["memories"] == WRITERS * EACH
    for tag in range(WRITERS):
        mine = [m for m in store.recent(store_part.EVERYTHING, limit=WRITERS * EACH) if m.recorded_by == f"agent-{tag}"]
        assert len(mine) == EACH
    assert store._db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    store.close()
