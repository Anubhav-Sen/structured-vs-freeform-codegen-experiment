"""Flag-driven orchestration over the model x scenario x format matrix.

``turns.jsonl`` is the single source of truth: every attempt appends one row (see ``loop._row``). On
start we **replay** it to reconstruct each cell's state, so the run is fully resumable and ``cells.jsonl``
(the DV table) is a deterministic function of the audit log — regenerated at the end of every invocation.

Two modes (selected by ``run.py``):
  * ``run``    — an initial attempt for every pending cell, then **one** refinement level for each
                 non-terminal failing cell (flagged refineable OR system_failure) that has an authored
                 note for its next level. A refinement regenerates with base pole + ladder[:N] +
                 reminder[:N], so a boot crash whose fix is a non-functional reminder is repaired here,
                 not by a separate command. Exactly one refinement per invocation (author-tailored,
                 human-in-the-loop): review the report, write the next level's ladder/reminder notes,
                 run again.
  * ``rerun``  — ``--rerun-system``: re-run each system-failure cell with the SAME input (re-execute the
                 saved code; regenerate only if the prior failure was an API error). For a *transient*
                 infra flake where no prompt change is needed and you don't want to spend tokens.

The goal of a refinement is to make a scenario pass: wherever a prompt change could plausibly get there,
author the note and let a ``run`` apply it. The mechanisms compose through the shared flag — a rerun can
flip a transient system_failure to refineable, and a note-driven refinement can flip a prompt-fixable
system_failure straight to pass. A system_failure with no authored note is left for ``--rerun-system``.
"""

import json
from pathlib import Path

import clients
import loop
import poles

MODELS = [clients.GPT_4O_MINI, clients.QWEN, clients.LLAMA]
FORMATS = ["structured", "freeform"]

MAX_REFINEMENTS = loop.MAX_REFINEMENTS


def append_jsonl(path: Path, obj: dict) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")


class CellState:
    """Replayed state for one cell, derived entirely from its ordered attempt rows."""

    def __init__(self, cell_id: str, model: str, scenario: str, fmt: str):
        self.cell_id = cell_id
        self.model = model
        self.scenario = scenario
        self.format = fmt
        self.attempts: list[dict] = []

    @property
    def latest(self) -> dict | None:
        return self.attempts[-1] if self.attempts else None

    @property
    def refinement_level(self) -> int:
        return self.latest["refinement_level"] if self.latest else 0

    @property
    def status(self) -> str:
        if not self.latest:
            return "pending"
        flag = self.latest["flag"]
        if flag == "pass":
            return "passed"
        if flag == "refineable":
            return "refineable" if self.refinement_level < MAX_REFINEMENTS else "exhausted"
        return "system_failure"  # flag == "system_failure"

    # -- DV computation (deterministic function of the attempts) ----------------
    def dv_row(self) -> dict:
        passing = [a for a in self.attempts if a["flag"] == "pass"]
        first = passing[0] if passing else None
        cum_in = sum(a["input_tokens"] for a in self.attempts)
        cum_out = sum(a["output_tokens"] for a in self.attempts)
        return dict(
            cell_id=self.cell_id,
            model=self.model,
            scenario=self.scenario,
            format=self.format,
            passed=first is not None,
            # pass@1 = passed on the FIRST generation (bare pole, refinement_level 0). A refinement
            # of either variety — ladder clarification or non-functional reminder — is a changed
            # prompt at level >= 1, so it never counts as first-try. report.py mirrors this.
            pass_at_1=any(a["refinement_level"] == 0 for a in passing),
            first_pass_turn=(first["refinement_level"] + 1) if first else None,
            cumulative_input_tokens=cum_in,
            cumulative_output_tokens=cum_out,
            cumulative_tokens=cum_in + cum_out,
            attempts_total=len(self.attempts),
            refinement_count=max((a["refinement_level"] for a in self.attempts), default=0),
            terminal_status=self.status,
            terminal_outcome=self.latest["outcome"] if self.latest else None,
        )


def replay(turns_path: Path) -> dict[str, CellState]:
    """Reconstruct per-cell state from the append-only turns log (file order == attempt order)."""
    states: dict[str, CellState] = {}
    if turns_path.is_file():
        with open(turns_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                cid = row["cell_id"]
                st = states.get(cid)
                if st is None:
                    st = states[cid] = CellState(
                        cid, row["model"], row["scenario"], row["format"]
                    )
                st.attempts.append(row)
    return states


def _persist(state: CellState, row: dict, turns_path: Path, logger) -> None:
    append_jsonl(turns_path, row)
    state.attempts.append(row)
    logger.info(
        "ATTEMPT %s phase=%s level=%s -> outcome=%s flag=%s",
        state.cell_id,
        row["phase"],
        row["refinement_level"],
        row["outcome"],
        row["flag"],
    )


def _log_error(errors_path: Path, cell_id: str, phase: str, exc: Exception, logger) -> None:
    import time
    import traceback

    logger.warning("UNEXPECTED ERROR on %s (%s): %s", cell_id, phase, exc)
    append_jsonl(
        errors_path,
        dict(
            cell_id=cell_id,
            phase=phase,
            error=f"{type(exc).__name__}: {exc}",
            traceback=traceback.format_exc(),
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"),
        ),
    )


def _run_one(state, scenario, env, *, phase, refinement_level,
             port_mgr, logger, turns_path, errors_path, raw_root):
    """Generate + score one attempt (initial / refinement), isolating hard errors."""
    attempt_idx = len(state.attempts) + 1
    raw_dir = raw_root / loop.safe_cell(state.cell_id) / f"attempt{attempt_idx:03d}"
    try:
        row = loop.run_attempt(
            state.model, scenario, env, state.format,
            refinement_level=refinement_level,
            phase=phase, attempt=attempt_idx, port_mgr=port_mgr, logger=logger, raw_dir=raw_dir,
        )
    except Exception as e:  # noqa: BLE001 — one cell's crash must not abort the run
        _log_error(errors_path, state.cell_id, phase, e, logger)
        return
    _persist(state, row, turns_path, logger)


def _rerun_one(state, scenario, env, *, port_mgr, logger, turns_path, errors_path, raw_root):
    attempt_idx = len(state.attempts) + 1
    raw_dir = raw_root / loop.safe_cell(state.cell_id) / f"attempt{attempt_idx:03d}"
    prior = state.latest["raw_response_path"] if state.latest else None
    try:
        row = loop.rerun_attempt(
            state.model, scenario, env, state.format,
            refinement_level=state.refinement_level,
            attempt=attempt_idx, prior_response_path=prior,
            port_mgr=port_mgr, logger=logger, raw_dir=raw_dir,
        )
    except Exception as e:  # noqa: BLE001
        _log_error(errors_path, state.cell_id, "rerun", e, logger)
        return
    _persist(state, row, turns_path, logger)


def run(models, scenario_ids, formats, port_mgr, logger, out_dir, mode="run", refine=True):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    turns_path = out_dir / "turns.jsonl"
    errors_path = out_dir / "errors.jsonl"
    cells_path = out_dir / "cells.jsonl"
    raw_root = out_dir / "raw"

    env = poles.FASTAPI
    assert env.id == "Python-FastAPI", "framework-leakage guard"

    states = replay(turns_path)
    # Ensure a state exists for every requested matrix cell (pending ones have no attempts yet).
    matrix: list[tuple[str, str, str]] = []
    for model in models:
        for sid in scenario_ids:
            for fmt in formats:
                cid = f"{model}|{sid}|{fmt}"
                matrix.append((model, sid, fmt))
                if cid not in states:
                    states[cid] = CellState(cid, model, sid, fmt)

    def scen(sid):
        return poles.SCENARIOS[sid]

    kw = dict(
        port_mgr=port_mgr, logger=logger, turns_path=turns_path,
        errors_path=errors_path, raw_root=raw_root,
    )

    if mode == "run":
        # Snapshot both work lists BEFORE running anything, so a cell initialised in this invocation
        # is NOT also refined in the same invocation — exactly one attempt per cell per run.
        pending = [
            states[f"{m}|{s}|{f}"] for (m, s, f) in matrix
            if states[f"{m}|{s}|{f}"].status == "pending"
        ]
        # One refinement LEVEL for every non-terminal failing cell coming in — refineable (a functional
        # failure) OR system_failure (a boot crash a non-functional reminder may repair) — but only where
        # the author has written a note for the next level, else the prompt would be unchanged. A
        # system_failure with no authored note is left untouched here for --rerun-system.
        refine_targets: list[tuple[CellState, int]] = []
        if refine:
            for model, sid, fmt in matrix:
                st = states[f"{model}|{sid}|{fmt}"]
                if st.status not in ("refineable", "system_failure"):
                    continue
                nxt = st.refinement_level + 1
                if nxt <= MAX_REFINEMENTS and nxt <= poles.max_authored_level(sid, fmt):
                    refine_targets.append((st, nxt))
        else:
            logger.info("refine=False: initial attempts only, skipping the refinement level")

        for st in pending:
            _run_one(st, scen(st.scenario), env, phase="initial", refinement_level=0, **kw)
        # One level per run (author-tailored): each refineable cell advances by a single refinement.
        for st, nxt in refine_targets:
            _run_one(st, scen(st.scenario), env, phase="refinement", refinement_level=nxt, **kw)

    elif mode == "rerun":
        for model, sid, fmt in matrix:
            st = states[f"{model}|{sid}|{fmt}"]
            if st.status == "system_failure":
                _rerun_one(st, scen(sid), env, **kw)
    else:
        raise ValueError(f"unknown mode {mode!r}")

    _regenerate_cells(states, cells_path)
    _log_summary(states, matrix, mode, logger)


def _regenerate_cells(states: dict[str, CellState], cells_path: Path) -> None:
    """Rewrite cells.jsonl from current state — one row per cell that has any attempts."""
    with open(cells_path, "w", encoding="utf-8") as f:
        for st in states.values():
            if st.attempts:
                f.write(json.dumps(st.dv_row()) + "\n")


def _log_summary(states, matrix, mode, logger) -> None:
    from collections import Counter

    counts = Counter(states[f"{m}|{s}|{f}"].status for (m, s, f) in matrix)
    logger.info(
        "Mode=%s finished. matrix=%d passed=%d refineable=%d exhausted=%d system_failure=%d pending=%d",
        mode,
        len(matrix),
        counts.get("passed", 0),
        counts.get("refineable", 0),
        counts.get("exhausted", 0),
        counts.get("system_failure", 0),
        counts.get("pending", 0),
    )
