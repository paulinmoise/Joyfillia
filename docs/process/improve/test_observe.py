"""The observer speaks only when a rule trips, and says which jobs."""
import observe


def job(i, *, kind="build", messages=1, cost=2.0, score=None, outcome="merged", measured=True):
    return {"id": f"{i:03d}", "kind": kind, "outcome": outcome, "measured": measured, "messages": messages,
            "cost": cost, "score": score, "working_minutes": 10, "open_minutes": 20, "model": "opus"}


FULL = dict.fromkeys(("done-when", "scope", "checks", "proof", "strategic", "record"), 2)


def runs(rows):
    return {r["id"]: r for r in rows}


def test_nothing_to_say_prints_nothing():
    rows = [job(i, score=FULL if i >= 314 else None) for i in range(280, 340)]
    assert observe.observe(runs(rows)) == []


def test_autonomy_that_fell_is_said_with_both_shares():
    rows = [job(i) for i in range(1, 41)] + [job(i, messages=4) for i in range(41, 61)]
    said = observe.observe(runs(rows), first_scored=999)
    assert any("alone" in line and "100%" in line and "0%" in line for line in said)


def test_cost_that_rose_is_said():
    rows = [job(i, cost=2.0) for i in range(1, 41)] + [job(i, cost=9.0) for i in range(41, 61)]
    said = observe.observe(runs(rows), first_scored=999)
    assert any("cost" in line and "9.0" in line for line in said)


def test_a_finished_job_without_a_score_is_named():
    rows = [job(i, score=FULL) for i in range(314, 320)] + [job(320)]
    said = observe.observe(runs(rows))
    assert any("320" in line and "score" in line.lower() for line in said)
    assert not any("319" in line for line in said)


def test_a_weak_part_of_the_score_is_named():
    weak = dict(FULL, proof=1)
    rows = [job(i, score=weak) for i in range(314, 320)]
    said = observe.observe(runs(rows))
    assert any("proof" in line for line in said)
    assert not any("scope" in line for line in said)


def test_jobs_that_took_many_messages_are_named():
    rows = [job(i) for i in range(1, 59)] + [job(59, messages=5), job(60, messages=5), job(61, messages=4)]
    said = observe.observe(runs(rows), first_scored=60)
    line = next(line for line in said if "extra messages" in line)
    assert "060 (4)" in line and "059" not in line and "061" not in line


def test_open_and_unmeasured_jobs_are_left_out():
    rows = [job(i) for i in range(1, 41)] + [job(i, messages=9, outcome="open") for i in range(41, 61)]
    rows += [job(i, messages=9, measured=False) for i in range(61, 70)]
    assert observe.observe(runs(rows), first_scored=999) == []


def test_proof_is_read_over_builds_only():
    """A review or a report gets 1 for proof by its nature (the reading of 14 December 2026, point 2)."""
    weak = dict(FULL, proof=1)
    rows = [job(i, score=weak, kind="review") for i in range(314, 324)] + [job(i, score=FULL) for i in range(324, 330)]
    assert not any("proof" in line for line in observe.observe(runs(rows)))
    builds = [job(i, score=weak) for i in range(314, 320)]
    assert any("proof" in line for line in observe.observe(runs(builds)))
