"""Measure what the Brain costs an Agent on every message. Not a test: it prints numbers.

    <test python> gwizabot-engine/tests/measure_recall.py

It fills a throwaway store with 1,000 Memories and reports the size of the standing
briefing, the size of a full recall block, the time one recall takes, and the store's size.
"""

from __future__ import annotations

import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import load_addon, part

MEMORIES = 1000
TOPICS = ("oven", "flour", "supplier", "delivery", "invoice", "rent", "loan", "customer", "report", "price")
QUESTIONS = (
    "Who is our oven supplier and when do they deliver?",
    "How long should a report for the Owner be?",
    "What did the customer say about the flour price last week?",
)


def main() -> None:
    addon = load_addon()
    store_part, recall = part("store"), part("recall")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        store = store_part.BrainStore(root / "gwizabot")
        bakery = store.create_workspace("Bakery")
        store.set_members(bakery.id, ["keza", "shema"])
        for n in range(MEMORIES):
            topic, other = TOPICS[n % len(TOPICS)], TOPICS[(n * 7 + 3) % len(TOPICS)]
            store.record(
                text=f"Fact {n}: the {topic} matter was settled with the {other} side on day {n % 28 + 1}, and keza confirmed it.",
                layer="workspace" if n % 4 else "company",
                workspace_id=bakery.id if n % 4 else None,
                recorded_by="keza" if n % 3 else "shema",
                stated_by_owner=n % 10 == 0,
                source_kind="conversation",
            )
        workspaces = store.workspaces()
        store.close()

        provider = addon.BrainProvider()
        provider.initialize("measure", hermes_home=str(root / "profiles" / "keza"), agent_identity="keza", agent_context="primary")

        briefing = provider.system_prompt_block()
        blocks, times = [], []
        for _ in range(20):
            for question in QUESTIONS:
                started = time.perf_counter()
                blocks.append(provider.prefetch(question))
                times.append((time.perf_counter() - started) * 1000)
        provider.shutdown()

        tools = sum(len(str(tool)) for tool in (recall.REMEMBER_TOOL, recall.SEARCH_TOOL))
        size = sum(path.stat().st_size for path in (root / "gwizabot").glob("brain.db*"))

        print(f"Memories in the store:        {MEMORIES} ({len(workspaces)} Workspace)")
        print(f"standing briefing:            {len(briefing)} characters")
        print(f"the two tool descriptions:    {tools} characters")
        print(f"a full recall block:          {max(len(block) for block in blocks)} characters (limit {recall.RECALL_MAX_CHARS})")
        print(f"one recall, median:           {statistics.median(times):.1f} ms")
        print(f"one recall, slowest of {len(times)}:    {max(times):.1f} ms")
        print(f"store size on disk:           {size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
