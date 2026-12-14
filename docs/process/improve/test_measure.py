"""Tests for measure.py. Run: python -m pytest docs/process/improve -q -p no:cacheprovider"""
import measure as m

ROW = ("| 310 | [Review of a freer level (brief 304)](briefs/310-review.md) | Sonnet 5.5, high | cloud | "
       "thr_npjjin4ui5 | reported and read, 7 December: **block**; two roads |")
BUILD = ("| 307 | [The packaged app's fuses are turned off](briefs/307-fuses.md) | Opus 5.5, medium | "
         "local, own worktree | thr_x5n2jqvja3 | **done, merged 7 December** (`37c97e9562`) | a | b | c |")


def ev(kind, at, turn="t1", data=None):
    return {"type": kind, "createdAt": at, "scope": {"turnId": turn}, "data": data or {}}


def test_a_review_row_is_read():
    job = m.parse_board("| ID | Task |\n|---|---|\n" + ROW)[0]
    assert (job["id"], job["model"], job["effort"], job["where"]) == ("310", "sonnet", "high", "cloud")
    assert (job["thread"], job["brief"]) == ("thr_npjjin4ui5", "310-review.md")
    assert (job["kind"], job["outcome"], job["verdict"]) == ("review", "reported", "block")


def test_a_build_row_is_read():
    job = m.parse_board(BUILD)[0]
    assert (job["kind"], job["outcome"], job["verdict"], job["where"]) == ("build", "merged", "", "local")


def test_kinds_and_verdicts():
    assert m.kind_of("Second review of the terminal") == "review"
    assert m.kind_of("The api door: the approach") == "approach"
    assert m.kind_of("What stage 3 still lacks") == "report"
    assert m.verdict_of("7 december: **pass with should-fix**; one") == "should-fix"
    assert m.outcome_of("parked. the respelling works") == "dropped"
    assert m.outcome_of("started 14 december") == "open"


def test_thread_facts_count_work_and_not_waiting():
    usage = {"tokenUsage": {"total": {"inputTokens": 10, "outputTokens": 20,
                                      "cacheReadInputTokens": 30, "cacheWriteInputTokens": 40}}}
    events = [ev("client/turn/requested", 0), ev("turn/started", 60_000), ev("turn/completed", 660_000),
              ev("client/turn/requested", 3_600_000, "t2"), ev("turn/started", 3_600_000, "t2"),
              ev("thread/tokenUsage/updated", 3_700_000, "t2", usage), ev("turn/completed", 3_900_000, "t2")]
    facts = m.thread_facts(events)
    assert facts["working_minutes"] == 15.0 and facts["open_minutes"] == 65.0
    assert facts["messages"] == 2
    assert (facts["input"], facts["output"], facts["cache_read"], facts["cache_write"]) == (10, 20, 30, 40)


def test_cost_at_list_price():
    facts = {"input": 1_000_000, "output": 1_000_000, "cache_read": 1_000_000, "cache_write": 1_000_000}
    assert m.cost("sonnet", facts) == 2 + 10 + 0.10 + 2.5
    assert m.cost("", facts) is None
    assert m.cost("opus", {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}) is None


def test_a_score_line_needs_every_part():
    full = "## Verification\n\nScore: done-when=2 scope=2 checks=2 proof=1 strategic=1 record=2\n"
    assert m.score_percent(m.parse_score(full)) == 83
    assert m.parse_score("Score: done-when=2 scope=2") is None
    assert m.parse_score("no score here") is None


def test_collect_keeps_a_finished_job_and_fetches_an_open_one():
    jobs = m.parse_board(ROW + "\n" + BUILD.replace("**done, merged 7 December**", "started"))
    old = {"310": {"measured": True, "outcome": "reported", "messages": 1, "working_minutes": 18.0,
                   "open_minutes": 19.0, "input": 1, "output": 1000, "cache_read": 0, "cache_write": 0}}
    asked = []

    def fetch(thread):
        asked.append(thread)
        return [ev("client/turn/requested", 0), ev("turn/started", 0), ev("turn/completed", 120_000)]

    runs = m.collect(jobs, old, fetch=fetch)
    assert asked == ["thr_x5n2jqvja3"]
    assert runs["310"]["working_minutes"] == 18.0 and runs["310"]["cost"] == 0.01
    assert runs["307"]["working_minutes"] == 2.0 and runs["307"]["cost"] is None


def test_summary_counts_only_finished_measured_jobs():
    rows = [
        {"outcome": "merged", "measured": True, "messages": 1, "working_minutes": 10, "open_minutes": 20, "cost": 2.0,
         "score": dict.fromkeys(m.SCORE_PARTS, 2)},
        {"outcome": "merged", "measured": True, "messages": 3, "working_minutes": 30, "open_minutes": 90, "cost": 4.0,
         "score": None},
        {"outcome": "open", "measured": True, "messages": 1, "working_minutes": 1, "open_minutes": 1, "cost": 0.1},
        {"outcome": "merged"},
    ]
    s = m.summarise(rows)
    assert (s["jobs"], s["measured"], s["alone"], s["extra_messages"]) == (4, 2, 50, 1.0)
    assert (s["working_minutes"], s["cost"], s["cost_total"], s["score"], s["scored"]) == (20.0, 3.0, 6.0, 100, 1)


def test_render_says_not_measured_and_never_invents():
    runs = m.collect(m.parse_board(ROW), {}, fetch=lambda t: None)
    text = m.render(runs, "14 December 2026")
    assert "not measured" in text and "none scored" in text and "| 310 | review |" in text
