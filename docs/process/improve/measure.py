"""Measures of the building process: autonomy, cost, cycle time, scores.

Reads the board and the briefs, asks Cloudroom for each job's thread log, and
writes runs.json (the facts, one entry per job) and metrics.md (the tables).
Standard library only. Run from the repository root:

    python docs/process/improve/measure.py            # fetch new threads, write both files
    python docs/process/improve/measure.py --offline  # rebuild metrics.md from runs.json

What each number means, and what it does not, is in README.md beside this file.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent / "board.md"
BRIEFS = HERE.parent / "briefs"
RUNS = HERE / "runs.json"
METRICS = HERE / "metrics.md"

# List prices in dollars per million tokens (input, output, cache read), 3 November 2026.
# A cache write is billed at 1.25 times input. The work runs on a subscription, so this
# is what the same tokens would cost at list price: a measure to compare jobs, not a bill.
PRICES = {
    "fable": (8.00, 40.00, 0.20),
    "opus": (4.00, 20.00, 0.20),
    "sonnet": (2.00, 10.00, 0.10),
    "haiku": (0.10, 0.50, 0.01),
}
SCORE_PARTS = ("done-when", "scope", "checks", "proof", "strategic", "record")
FINISHED = ("merged", "verified", "reported")


def parse_board(text: str) -> list[dict]:
    """One dict per board row: id, title, model, effort, where, thread, kind, outcome, verdict."""
    jobs = []
    for line in text.splitlines():
        if not re.match(r"\| \d{3}\w? \|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        title = re.sub(r"^\[(.*)\]\(.*\)$", r"\1", cells[1])
        model = next((m for m in PRICES if m in cells[2].lower()), "")
        effort = next((e for e in ("xhigh", "high", "medium", "low") if e in cells[2].lower()), "")
        thread = re.search(r"thr_[a-z0-9]+", cells[4])
        rest = " ".join(cells[5:]).lower()
        brief = re.search(r"\]\(briefs/([^)]+)\)", cells[1])
        jobs.append({
            "id": cells[0], "title": title, "model": model, "effort": effort,
            "where": "cloud" if "cloud" in cells[3].lower() else "local",
            "thread": thread.group(0) if thread else "",
            "brief": brief.group(1) if brief else "",
            "kind": kind_of(title), "outcome": outcome_of(rest), "verdict": verdict_of(rest),
        })
    return jobs


def kind_of(title: str) -> str:
    t = title.lower()
    if re.match(r"(security |second |third |final )?review", t):
        return "review"
    if "approach" in t:
        return "approach"
    if re.match(r"(what|why|where|how|inspection|a look)\b", t):
        return "report"
    return "build"


def outcome_of(rest: str) -> str:
    for word, name in (("dropped", "dropped"), ("parked", "dropped"), ("stopped", "dropped"),
                       ("merged", "merged"), ("done", "merged"), ("verified", "verified"),
                       ("reported", "reported"), ("report", "reported"), ("blocked", "blocked")):
        if word in rest:
            return name
    return "open"


def verdict_of(rest: str) -> str:
    if "pass with should-fix" in rest:
        return "should-fix"
    if re.search(r"\*\*block\*\*|: block\b", rest):
        return "block"
    if re.search(r"\*\*pass\*\*|: pass\b", rest):
        return "pass"
    return ""


def thread_facts(events: list[dict]) -> dict:
    """Working minutes, messages received and tokens, from one thread's event log."""
    started: dict[str, int] = {}
    working_ms = 0
    messages = 0
    tokens: dict = {}
    first = last = None
    for e in events:
        at, kind = int(e.get("createdAt") or 0), e.get("type")
        first = at if first is None else first
        last = at
        turn = (e.get("scope") or {}).get("turnId", "")
        if kind == "client/turn/requested":
            messages += 1
        elif kind == "turn/started":
            started[turn] = at
        elif kind in ("turn/completed", "turn/failed", "turn/interrupted") and turn in started:
            working_ms += at - started.pop(turn)
        elif kind == "thread/tokenUsage/updated":
            tokens = ((e.get("data") or {}).get("tokenUsage") or {}).get("total") or tokens
    return {
        "open_minutes": round(((last or 0) - (first or 0)) / 60000, 1),
        "working_minutes": round(working_ms / 60000, 1),
        "messages": messages,
        "input": tokens.get("inputTokens", 0), "output": tokens.get("outputTokens", 0),
        "cache_read": tokens.get("cacheReadInputTokens", 0),
        "cache_write": tokens.get("cacheWriteInputTokens", 0),
    }


def cost(model: str, facts: dict) -> float | None:
    """List-price dollars for a job's tokens; None when the model or the tokens are unknown."""
    if model not in PRICES or not (facts.get("output") or facts.get("cache_read")):
        return None
    inp, out, read = PRICES[model]
    total = (facts["input"] * inp + facts["output"] * out + facts["cache_read"] * read
             + facts["cache_write"] * inp * 1.25)
    return round(total / 1_000_000, 2)


def parse_score(brief_text: str) -> dict | None:
    """The orchestrator's line `Score: done-when=2 scope=2 ...` (each part 0, 1 or 2)."""
    found = re.findall(r"^Score:\s*(.+)$", brief_text, flags=re.MULTILINE)
    if not found:
        return None
    parts = dict(re.findall(r"([a-z-]+)=([012])\b", found[-1]))
    if set(parts) != set(SCORE_PARTS):
        return None
    return {k: int(v) for k, v in parts.items()}


def score_percent(score: dict | None) -> int | None:
    return None if score is None else round(100 * sum(score.values()) / (2 * len(SCORE_PARTS)))


def fetch_log(thread: str) -> list[dict] | None:
    cli = os.environ.get("ROOM_CLI_CMD") or "room-cli"
    try:
        out = subprocess.run([cli, "thread", "log", thread, "--json", "--all"], capture_output=True,
                             text=True, encoding="utf-8", timeout=120, shell=os.name == "nt", check=False)
        data = json.loads(out.stdout)
        return data if isinstance(data, list) else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def collect(jobs: list[dict], old: dict, fetch=fetch_log) -> dict:
    """Join each job with its thread's facts. A finished job already measured is not fetched again."""
    runs = {}
    for job in jobs:
        run = dict(job)
        before = old.get(job["id"], {})
        if before.get("measured") and before.get("outcome") == job["outcome"] and job["outcome"] != "open":
            run.update({k: before[k] for k in before if k not in job})
        elif job["thread"] and fetch is not None:
            events = fetch(job["thread"])
            if events:
                run.update(thread_facts(events))
                run["measured"] = True
        elif before.get("measured"):
            run.update({k: before[k] for k in before if k not in job})
        run["cost"] = cost(run["model"], run) if run.get("measured") else None
        brief = BRIEFS / job["brief"] if job["brief"] else None
        score = parse_score(brief.read_text(encoding="utf-8")) if brief and brief.is_file() else None
        run["score"] = score
        runs[job["id"]] = run
    return runs


def summarise(rows: list[dict]) -> dict:
    """The measures for one group of jobs."""
    done = [r for r in rows if r["outcome"] in FINISHED and r.get("measured")]
    costs = [r["cost"] for r in done if r.get("cost") is not None]
    scores = [score_percent(r.get("score")) for r in done if r.get("score")]
    med = lambda xs: round(statistics.median(xs), 1) if xs else None
    return {
        "jobs": len(rows), "measured": len(done),
        "alone": round(100 * sum(r["messages"] <= 1 for r in done) / len(done)) if done else None,
        "extra_messages": round(sum(max(r["messages"] - 1, 0) for r in done) / len(done), 1) if done else None,
        "working_minutes": med([r["working_minutes"] for r in done]),
        "open_minutes": med([r["open_minutes"] for r in done]),
        "cost": med(costs), "cost_total": round(sum(costs), 2) if costs else None,
        "score": round(statistics.mean(scores)) if scores else None, "scored": len(scores),
    }


def table(groups: dict[str, list[dict]], first: str) -> list[str]:
    show = lambda v, unit="": "not measured" if v is None else f"{v}{unit}"
    out = [f"| {first} | Jobs | Measured | Finished alone | Extra messages a job | Working minutes (median) | "
           "Open minutes (median) | Cost a job (median) | Cost in all | Score (mean) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for name, rows in groups.items():
        s = summarise(rows)
        score = "none scored" if s["score"] is None else f"{s['score']} of 100 ({s['scored']} scored)"
        out.append(f"| {name} | {s['jobs']} | {s['measured']} | {show(s['alone'], '%')} | {show(s['extra_messages'])} | "
                   f"{show(s['working_minutes'])} | {show(s['open_minutes'])} | {show(s['cost'], ' $')} | "
                   f"{show(s['cost_total'], ' $')} | {score} |")
    return out


def group(rows: list[dict], key) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    return dict(sorted(groups.items()))


def render(runs: dict, day: str) -> str:
    rows = list(runs.values())
    who = lambda r: f"{r['kind']}, {r['model'] or 'unknown'} {r['effort']}".strip()
    number = lambda r: int(re.match(r"\d+", r["id"]).group(0))
    newest = max((number(r) for r in rows), default=0)
    band = lambda r: f"{number(r) // 50 * 50:03d} to {number(r) // 50 * 50 + 49:03d}"
    verdicts = [r["verdict"] for r in rows if r["kind"] == "review" and r["verdict"]]
    lines = [
        "# The measures of the building process", "",
        f"Written by `measure.py` on {day}. Do not edit by hand. What each column means, and what it "
        "cannot say, is in [README.md](README.md).", "",
        "## All jobs", "", *table({"all": rows}, "Jobs"), "",
        "## By kind of job, model and effort (the benchmark from real work)", "",
        *table(group(rows, who), "Kind, model, effort"), "",
        "## Over time, by brief number", "", *table(group(rows, band), "Briefs"), "",
        "## Reviews", "",
        f"{len(verdicts)} reviews gave a verdict the board records: "
        + ", ".join(f"{verdicts.count(v)} {v}" for v in ("block", "should-fix", "pass")) + ".", "",
        "## The last twenty jobs", "",
        "| ID | Kind | Model | Outcome | Messages | Working minutes | Cost | Score |", "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(rows, key=number)[-20:] if newest else []:
        s = score_percent(r.get("score"))
        lines.append(f"| {r['id']} | {r['kind']} | {r['model']} {r['effort']} | {r['outcome']} | "
                     f"{r.get('messages', 'not measured')} | {r.get('working_minutes', 'not measured')} | "
                     f"{'not measured' if r.get('cost') is None else str(r['cost']) + ' $'} | "
                     f"{'not scored' if s is None else s} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    import datetime
    old = json.loads(RUNS.read_text(encoding="utf-8")) if RUNS.is_file() else {}
    jobs = parse_board(BOARD.read_text(encoding="utf-8"))
    runs = collect(jobs, old, fetch=None if "--offline" in argv else fetch_log)
    RUNS.write_text(json.dumps(runs, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    METRICS.write_text(render(runs, datetime.date.today().strftime("%d %B %Y").lstrip("0")),
                       encoding="utf-8", newline="\n")
    print(f"{len(runs)} jobs, {sum(1 for r in runs.values() if r.get('measured'))} measured")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
