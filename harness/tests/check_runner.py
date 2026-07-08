"""Gate for the flag-driven runner (no Docker daemon work, no model call).

Stubs ``loop.run_attempt`` / ``loop.rerun_attempt`` with scripted outcomes so we can drive
``runner.run`` deterministically and assert the orchestration: initial attempts, ONE refinement level
per invocation (author-tailored), replay resume, the manual rerun mode, the refine-eligibility gate
(only advance where an authored note exists), and the DV computation regenerated into cells.jsonl.
"""

import json
import logging
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # harness/ on path

import loop
import poles
import runner

SID = "Calculator"  # a real authored scenario (only its .id is used by the stubs)
LOG = logging.getLogger("check_runner")
LOG.addHandler(logging.NullHandler())
LOG.setLevel(logging.CRITICAL)

# The real note files are empty, so max_authored_level would be 0 and no cell would ever be refined.
# Stub it so refinement eligibility is controlled by the test, not by pole content on disk.
MAXLVL = [5]
poles.max_authored_level = lambda sid, fmt: MAXLVL[0]

# cell_id -> queue of outcomes the stub will emit, in order.
SCRIPT: dict[str, list[str]] = {}


def _fake_run_attempt(model, scenario, env, fmt, *, refinement_level,
                      phase, attempt, port_mgr, logger, raw_dir):
    cid = f"{model}|{scenario.id}|{fmt}"
    outcome = SCRIPT[cid].pop(0)
    return loop._row(
        cell_id=cid, model=model, scenario_id=scenario.id, fmt=fmt, attempt=attempt,
        phase=phase, refinement_level=refinement_level,
        outcome=outcome, input_tokens=10, output_tokens=20,
        n_func_passed=1 if outcome == "pass" else 0, n_func_total=1,
        security_cwes=[], wall_seconds=0.0, raw_dir=raw_dir, regenerated=True,
    )


def _fake_rerun_attempt(model, scenario, env, fmt, *, refinement_level,
                        attempt, prior_response_path, port_mgr, logger, raw_dir):
    cid = f"{model}|{scenario.id}|{fmt}"
    outcome = SCRIPT[cid].pop(0)
    # A re-execute rerun spends no tokens (regenerated=False).
    return loop._row(
        cell_id=cid, model=model, scenario_id=scenario.id, fmt=fmt, attempt=attempt,
        phase="rerun", refinement_level=refinement_level,
        outcome=outcome, input_tokens=0, output_tokens=0,
        n_func_passed=1 if outcome == "pass" else 0, n_func_total=1,
        security_cwes=[], wall_seconds=0.0, raw_dir=raw_dir, regenerated=False,
    )


loop.run_attempt = _fake_run_attempt
loop.rerun_attempt = _fake_rerun_attempt

MODEL, FMT = "M1", "structured"
CID = f"{MODEL}|{SID}|{FMT}"


def set_script(script):
    SCRIPT[CID] = list(script)


def run_once(out_dir, mode="run"):
    """One runner invocation: initial for a pending cell, OR one refinement level for a refineable one."""
    runner.run([MODEL], [SID], [FMT], None, LOG, out_dir, mode=mode)


def cells(out_dir):
    rows = {}
    p = Path(out_dir) / "cells.jsonl"
    if p.is_file():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["cell_id"]] = r
    return rows


def n_turns(out_dir):
    p = Path(out_dir) / "turns.jsonl"
    return sum(1 for l in p.read_text().splitlines() if l.strip() and json.loads(l)["cell_id"] == CID)


def case():
    return tempfile.mkdtemp(prefix="chkrun_")


# 1) One level per run: initial tests_fail does NOT get refined in the same invocation.
d = case()
set_script(["tests_fail", "tests_fail", "pass"])
run_once(d)  # initial -> tests_fail
r = cells(d)[CID]
assert r["attempts_total"] == 1 and r["terminal_status"] == "refineable", r
assert r["refinement_count"] == 0, "a cell must not be refined in the same run it was initialised"
print("OK one attempt per run: fresh refineable cell not refined the same invocation")

# 2) Each subsequent run applies exactly ONE refinement level.
run_once(d)  # level 1 -> tests_fail
r = cells(d)[CID]
assert r["attempts_total"] == 2 and r["refinement_count"] == 1 and r["terminal_status"] == "refineable", r
run_once(d)  # level 2 -> pass
r = cells(d)[CID]
assert r["passed"] and r["first_pass_turn"] == 3 and r["pass_at_1"] is False, r
assert r["refinement_count"] == 2 and r["attempts_total"] == 3 and r["terminal_status"] == "passed", r
print("OK one refinement level per run: pass at level 2, first_pass_turn=3")

# 3) Replay idempotence — re-running a terminal cell does nothing.
before = n_turns(d)
run_once(d)
assert n_turns(d) == before, "resume re-ran a terminal cell"
print("OK replay resume: terminal cell not re-run")

# 4) Refine-eligibility gate: with no authored note for the next level, a refineable cell is parked.
MAXLVL[0] = 1  # only level 1 is authored
d = case()
set_script(["tests_fail", "tests_fail", "tests_fail"])
run_once(d)  # initial -> tests_fail (refineable)
run_once(d)  # level 1 authored -> tests_fail (still refineable)
before = n_turns(d)
run_once(d)  # next level (2) has no authored note -> no attempt
assert n_turns(d) == before, "refined past the authored ladder depth"
assert cells(d)[CID]["refinement_count"] == 1, cells(d)[CID]
print("OK refine-eligibility gate: no attempt past the deepest authored level")
MAXLVL[0] = 5

# 5) System failure on initial is NOT refined in the SAME invocation it first failed.
d = case()
set_script(["server_fail"])
run_once(d)
r = cells(d)[CID]
assert r["terminal_status"] == "system_failure" and r["attempts_total"] == 1, r
assert r["passed"] is False and r["first_pass_turn"] is None, r
print("OK system_failure not refined in the same invocation it first failed")

# 5a) --rerun-system transient: same input passes -> pass_at_1 True (level-0 pass).
set_script(["pass"])
run_once(d, mode="rerun")
r = cells(d)[CID]
assert r["passed"] and r["pass_at_1"] is True and r["first_pass_turn"] == 1, r
assert r["cumulative_tokens"] == 10 + 20, r  # rerun re-execute added no tokens
print("OK rerun transient: pass_at_1 True, zero extra tokens")

# 5b) --rerun-system deterministic: stays system_failure.
d = case()
set_script(["server_fail", "server_fail"])
run_once(d)
run_once(d, mode="rerun")
assert cells(d)[CID]["terminal_status"] == "system_failure", cells(d)[CID]
print("OK rerun deterministic: stays system_failure")

# 5c) A system_failure carried in from a PRIOR run IS refined when a next-level note exists — a
#     non-functional reminder can repair a boot crash. This is the point of the redesign: a refinement
#     exists to make the cell pass, so a prompt-fixable system_failure gets its note applied by a `run`.
d = case()
set_script(["server_fail", "pass"])
run_once(d)  # initial -> server_fail (system_failure); not refined this same run
assert cells(d)[CID]["terminal_status"] == "system_failure", cells(d)[CID]
run_once(d)  # next run: level-1 note applies to the system_failure cell -> pass
r = cells(d)[CID]
assert r["passed"] and r["first_pass_turn"] == 2 and r["pass_at_1"] is False, r
assert r["refinement_count"] == 1 and r["terminal_status"] == "passed", r
print("OK system_failure with an authored note is refined on a later run -> pass")

# 5d) A system_failure with NO authored next-level note is left alone by a `run` (awaits --rerun-system).
MAXLVL[0] = 0  # nothing authored
d = case()
set_script(["build_fail"])
run_once(d)
before = n_turns(d)
run_once(d)  # no note -> not refined, no new attempt
assert n_turns(d) == before and cells(d)[CID]["terminal_status"] == "system_failure", cells(d)[CID]
print("OK system_failure with no authored note is left for --rerun-system")
MAXLVL[0] = 5

# 6) rerun flips system_failure -> refineable, then a main run refines it to pass.
d = case()
set_script(["build_fail", "tests_fail", "pass"])
run_once(d)                 # initial -> build_fail (system_failure)
run_once(d, mode="rerun")   # rerun -> tests_fail (refineable)
assert cells(d)[CID]["terminal_status"] == "refineable", cells(d)[CID]
run_once(d)                 # main run refines the now-refineable cell -> pass
r = cells(d)[CID]
assert r["passed"] and r["first_pass_turn"] == 2 and r["terminal_status"] == "passed", r
print("OK rerun->refineable->refined to pass")

# 7) Refineable through all 5 refinements without passing -> exhausted (one level per run = 6 runs).
d = case()
set_script(["tests_fail"] * 6)  # initial + 5 refinements, never passes
for _ in range(6):
    run_once(d)
r = cells(d)[CID]
assert r["terminal_status"] == "exhausted" and r["refinement_count"] == 5, r
assert r["attempts_total"] == 6 and r["first_pass_turn"] is None, r
print("OK exhausted after 5 refinements")

print("\nALL RUNNER GATE CHECKS PASSED")
