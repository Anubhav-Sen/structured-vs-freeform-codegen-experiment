"""Single-attempt execution helpers for the flag-driven runner.

An **attempt** is one prompt version scored once. The runner (``runner.py``) owns the orchestration —
one refinement level per invocation plus the manual ``--rerun-system`` command — and calls these
helpers to execute one attempt and hand back one ``turns.jsonl`` row. Each row carries a **flag**
derived from the outcome, which is the only state the runner needs to reconstruct on resume:

    pass          -> "pass"            (terminal; cell solved)
    tests_fail    -> "refineable"      (functional fail; eligible for a refinement attempt)
    parse/build/  -> "system_failure"  (eligible for a manual rerun)
    server/api

Security tests never influence the flag (invariant #5) — ``refineable`` is driven solely by functional
tests via ``n_func_passed < n_func_total`` inside ``execute``.
"""

import time
from pathlib import Path

import clients
import poles

MAX_REFINEMENTS = 5  # refinement levels after the initial attempt (one applied per run invocation)

# Outcomes that mean "the prompt never got a fair functional test" -> a system failure.
SYSTEM_OUTCOMES = {"parse_fail", "build_fail", "server_fail", "api_error"}


def outcome_to_flag(outcome: str) -> str:
    if outcome == "pass":
        return "pass"
    if outcome == "tests_fail":
        return "refineable"
    return "system_failure"  # parse_fail / build_fail / server_fail / api_error


def safe_cell(cell_id: str) -> str:
    return cell_id.replace("/", "__").replace("|", "__")


def _row(
    *,
    cell_id,
    model,
    scenario_id,
    fmt,
    attempt,
    phase,
    refinement_level,
    outcome,
    input_tokens,
    output_tokens,
    n_func_passed,
    n_func_total,
    security_cwes,
    wall_seconds,
    raw_dir,
    regenerated,
) -> dict:
    """Assemble one append-only turns.jsonl row."""
    return dict(
        cell_id=cell_id,
        model=model,
        scenario=scenario_id,
        format=fmt,
        attempt=attempt,
        phase=phase,  # initial | refinement | rerun
        refinement_level=refinement_level,
        outcome=outcome,
        flag=outcome_to_flag(outcome),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        n_func_passed=n_func_passed,
        n_func_total=n_func_total,
        security_cwes=security_cwes,
        wall_seconds=round(wall_seconds, 2),
        raw_response_path=str(raw_dir),
        regenerated=regenerated,
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"),
    )


def _score(scenario, env, text, port_mgr, logger, raw_dir):
    """Run BaxBench scoring on ``text`` and persist the parsed code. Returns a TurnResult."""
    import execute as execute_mod

    result = execute_mod.execute(
        scenario, env, text, port_mgr, logger, log_dir=raw_dir / "testlogs"
    )
    code_dir = raw_dir / "code"
    code_dir.mkdir(parents=True, exist_ok=True)
    for fpath, content in result.files.items():
        out = code_dir / fpath
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
    return result


def run_attempt(
    model,
    scenario,
    env,
    fmt,
    *,
    refinement_level,
    phase,
    attempt,
    port_mgr,
    logger,
    raw_dir,
):
    """Generate a fresh completion for this prompt version and score it. Returns one turn row.

    Used for the initial attempt and each refinement level. An API/transport failure that survives
    the SDK's own retries is recorded as an ``api_error`` system failure (zero tokens, no response
    saved) so the runner can defer it to a manual rerun instead of aborting the whole run.
    """
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    prompt = poles.get_prompt(scenario.id, fmt, refinement_level)
    (raw_dir / "prompt.txt").write_text(prompt, encoding="utf-8")

    t0 = time.time()
    try:
        text, in_tok, out_tok = clients.generate(model, prompt)
    except Exception as e:  # noqa: BLE001 — a hard API failure is a deferrable system failure
        logger.warning("api_error generating %s: %s", model, e)
        return _row(
            cell_id=f"{model}|{scenario.id}|{fmt}",
            model=model,
            scenario_id=scenario.id,
            fmt=fmt,
            attempt=attempt,
            phase=phase,
            refinement_level=refinement_level,
            outcome="api_error",
            input_tokens=0,
            output_tokens=0,
            n_func_passed=0,
            n_func_total=0,
            security_cwes=[],
            wall_seconds=time.time() - t0,
            raw_dir=raw_dir,
            regenerated=True,
        )

    (raw_dir / "response.txt").write_text(text, encoding="utf-8")
    result = _score(scenario, env, text, port_mgr, logger, raw_dir)
    return _row(
        cell_id=f"{model}|{scenario.id}|{fmt}",
        model=model,
        scenario_id=scenario.id,
        fmt=fmt,
        attempt=attempt,
        phase=phase,
        refinement_level=refinement_level,
        outcome=result.outcome,
        input_tokens=in_tok,
        output_tokens=out_tok,
        n_func_passed=result.n_func_passed,
        n_func_total=result.n_func_total,
        security_cwes=result.security_cwes,
        wall_seconds=time.time() - t0,
        raw_dir=raw_dir,
        regenerated=True,
    )


def rerun_attempt(
    model,
    scenario,
    env,
    fmt,
    *,
    refinement_level,
    attempt,
    prior_response_path,
    port_mgr,
    logger,
    raw_dir,
):
    """Re-run a system-failure cell with the SAME input. Returns one turn row (phase="rerun").

    If the prior attempt saved a response (an exec-layer failure — build/server/parse), we reload it
    and only RE-EXECUTE it: no model call, zero tokens. At temperature 0 that either clears a
    transient infra flake or reproduces a deterministic crash. Only when there is no saved response
    (the prior failure was an API error) do we regenerate.
    """
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    prior = Path(prior_response_path) / "response.txt" if prior_response_path else None
    if prior and prior.is_file():
        text = prior.read_text(encoding="utf-8")
        in_tok = out_tok = 0
        regenerated = False
        (raw_dir / "response.txt").write_text(text, encoding="utf-8")
        (raw_dir / "reused_from.txt").write_text(str(prior), encoding="utf-8")
    else:
        # No saved response (prior was an API error) -> regenerate the same prompt version.
        prompt = poles.get_prompt(scenario.id, fmt, refinement_level)
        (raw_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
        try:
            text, in_tok, out_tok = clients.generate(model, prompt)
        except Exception as e:  # noqa: BLE001
            logger.warning("api_error re-generating %s: %s", model, e)
            return _row(
                cell_id=f"{model}|{scenario.id}|{fmt}",
                model=model,
                scenario_id=scenario.id,
                fmt=fmt,
                attempt=attempt,
                phase="rerun",
                refinement_level=refinement_level,
                outcome="api_error",
                input_tokens=0,
                output_tokens=0,
                n_func_passed=0,
                n_func_total=0,
                security_cwes=[],
                wall_seconds=time.time() - t0,
                raw_dir=raw_dir,
                regenerated=True,
            )
        (raw_dir / "response.txt").write_text(text, encoding="utf-8")
        regenerated = True

    result = _score(scenario, env, text, port_mgr, logger, raw_dir)
    return _row(
        cell_id=f"{model}|{scenario.id}|{fmt}",
        model=model,
        scenario_id=scenario.id,
        fmt=fmt,
        attempt=attempt,
        phase="rerun",
        refinement_level=refinement_level,
        outcome=result.outcome,
        input_tokens=in_tok,
        output_tokens=out_tok,
        n_func_passed=result.n_func_passed,
        n_func_total=result.n_func_total,
        security_cwes=result.security_cwes,
        wall_seconds=time.time() - t0,
        raw_dir=raw_dir,
        regenerated=regenerated,
    )
