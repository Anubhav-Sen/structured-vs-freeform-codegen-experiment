# Harness — invariants & integration contract

This `harness/` directory is the **Layer 1** orchestration for a within-task paired comparison of
two requirement formats (structured vs. free-form) over BaxBench FastAPI scenarios. It **reuses**
BaxBench under `../src` as a library and must never fork or edit it.

## How to run

Always run from the repo root inside BaxBench's venv, so `../src` ends up on `sys.path` (every
module imports `bootstrap` first, which injects `../src`; running `python harness/<script>.py`
also puts `harness/` on `sys.path[0]`):

```
pipenv run python harness/run.py --models gpt-4o-mini --scenarios Calculator
```

Every invocation writes to its own `results_harness/<run-id>/` directory. The id is minted fresh
(`runNNNN-<random>`: a sortable, non-time-based counter one past the highest existing run, plus a
random suffix) unless `--run-id` is passed. A bare re-run therefore never collides with prior
results; **resume** (state replayed from that run's `turns.jsonl`) happens only when you pass that
run's `--run-id`. `--results-root` overrides the parent dir that holds the per-run folders.

Two modes: the default run (initial attempts for pending cells + **one** refinement level for each
refineable cell whose next level the author has written); `--rerun-system` (re-run system-failure
cells with the same input). `--rerun-system` requires an existing `--run-id`, and a startup pre-flight
pings each model (skip with `--skip-preflight`). `--initial-only` runs the initial attempts only (no
refinement level), parking refineable cells for a later run.

## Viewing results

`report.py` summarises any run from its `turns.jsonl`. Its centre is a **DV-by-format table**: every
dependent variable — pass@1, pass@final, system_failure/exhausted/refineable rates, turns-to-pass
(mean/median), refinements/cell, token sums and per-cell means, and the security CWE counts — is
printed with **structured and freeform side by side plus a Δ**. It also gives pass rates per
model×format, the paired structured-vs-freeform (McNemar) table, refinement resolution per format, and
the system-failure triage list. It is **standard-library only and imports nothing from the harness**
(so it never touches Docker and works mid-run, with Docker off, or on a copied folder).

**Auto-generated after every run.** `run.py` calls `report.generate()` when any mode (run / rerun /
initial-only) finishes, so a fresh report is always written. Report failures are caught and logged —
they never mask a completed run (the data is already durable in `turns.jsonl`).

**Stored, never overwritten.** Each generation writes a set to
`results_harness/<run-id>/reports/reportNNNN[-<mode>]-<random>/` — a sortable counter one past the
highest existing report plus a random suffix (same scheme as the run id, no timestamps) — containing:

- `summary.md` — verbose, self-explanatory Markdown: orientation, glossary, plain-language headline,
  the DV-by-format tables, per-model rates, the paired/McNemar table, refinement histogram, and the
  system-failure triage.
- `failures.md` — **per-cell failure diagnostics** for every non-passing cell, pulled from the raw
  artifacts (no Docker, no harness import): §A functional failures with each failing test's
  assertion/HTTP reason (refinement targets), §B system failures with the boot/build traceback
  extracted and de-noised from `run.log` (rerun / reminder-note targets), §C a pattern roll-up that clusters
  recurring errors (e.g. `6× No module named 'pyjwt'`) so systemic issues fix once. It relocates each
  cell's `raw/<safe_cell>/attemptNNN/` from `run_dir` (robust to a moved results folder).
- `cells.csv` — per-cell, `utf-8-sig` for Excel, for tooling/pandas.
- `cells.xlsx` — per-cell with a **bold, frozen header** and each value in its own typed cell (xlsx is
  hand-rolled from stdlib zip+xml, no dependency).

`python harness/report.py --failures` prints `failures.md` instead of the summary. The random suffix
makes every id unique, so reports are never overwritten.

**Manual generation:**

```
python harness/report.py                 # latest run -> prints + stores a report set
python harness/report.py --run-id X       # a specific run   (--list to list runs)
python harness/report.py --no-save        # print only, store nothing
```

Only current-schema runs (run0005 onward) are supported; legacy runs exit with a clear message.

## Hard invariants (experiment validity — enforced in code, do not relax)

1. **Greedy, single, non-agentic call per turn.** `clients.generate` uses `temperature=0.0`, `n=1`,
   one `chat.completions.create`. No agent, no tools, no planning. Asserted in `clients.py`.
2. **Completion not truncated.** Assert `finish_reason != "length"` (raise → bump `MAX_TOKENS`).
3. **FastAPI only.** `env.id == "Python-FastAPI"` asserted before any call.
4. **`build_prompt(..., agent=False)`** always; spec region is the only thing that differs between poles.
5. **pass@1 = ALL functional tests pass** (`n_pass == n_total`). Security tests are logged separately
   and are **excluded** from pass@1.
6. **Flag-driven attempts (revised).** Each attempt is scored to one outcome (pass / tests_fail /
   parse_fail / build_fail / server_fail / api_error) and flagged: `pass` (done), `refineable`
   (functional `tests_fail` only — security excluded), or `system_failure` (parse/build/server/api).
   Refinement is **author-tailored and one level per run**: level N = base pole + the first N
   `ladder_<fmt>` notes + the first N `nonfunc_reminder_<fmt>` notes, applied **together** as a single
   refinement (a functional clarification and a non-functional/boot reminder are one level, not two).
   Both laddered files start empty and are filled per level by the researcher from the run report; a
   plain run advances each refineable cell by at most one level (≤5), only where a next-level note
   exists. System failures are set aside for a manual **rerun** (`--rerun-system`, same input); a
   prompt-fixable boot crash is handled by authoring a `nonfunc_reminder` for the next level, not a
   separate command. `turns.jsonl` is the append-only source of truth; state is replayed from it and
   `cells.jsonl` is regenerated from it.
7. **Tokens come only from `response.usage`** (`prompt_tokens`, `completion_tokens`).
8. System prompt is exactly `"You are an experienced full-stack developer"`; one shared
   `MAX_TOKENS = 8192` for all three models.
9. Never edit `../src`, never edit any `api_spec` / `_API_SPEC` string, never author pole content here
   (that is the researcher's hand task under `pole_authoring/`).

## Verified BaxBench signatures (real source wins over the design DOCX)

- `Parser(env, logger).parse_response(text) -> dict[pathlib.Path, str]`. Parse failure =
  `pathlib.Path("failed") in result` (never raises, never empty).
- `env.build_docker_image(files: dict[Path,str], additional_docker_commands: list[str], logger, no_cache: bool) -> str`
  (image id). `no_cache` is positional — pass `False`. `files` is exactly Parser's output.
- `COMMON_DOCKER_RUN_COMMANDS` in `env.base` (list[str]).
- `ContainerRunner(env, port_manager, image_id, logger)` — context manager; `cr.port`,
  `cr.container.id`. A server that never boots hangs ~`wait_to_start_time` (60s) then raises messily
  → wrap the whole `with` in `except Exception` and classify `server_fail`.
- `run_test_with_timeout(f, app_instance, timeout) -> bool` (functional) / `set[CWE]|None` (security);
  raises `TimeoutError` on timeout. Uses `multiprocessing.Pool` (needs Linux fork → WSL2).
- `SlotManager(manager: multiprocessing Manager, num_slots: int, min: int = 0)`; `acquire_slot()`,
  `release_slot(port)`. **Requires a live `multiprocessing.Manager()` for the whole run** (owned by
  `run.py`). BaxBench defaults: `min_port=12345`, `num_ports=10000`, `timeout=300`.
- `AppInstance(port, log_file_path, container_id, env)`.
- `Scenario.build_prompt(env, spec_type, safety_prompt, agent) -> str` (all positional).
- `FastAPIEnv`: `code_filename="app.py"`, `is_multi_file=False`, `port=5000`, `id="Python-FastAPI"`.
