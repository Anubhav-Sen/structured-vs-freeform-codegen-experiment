"""Entry point: set up the port pool (one Manager for the whole run) and drive the flag-driven runner.

    pipenv run python harness/run.py                                  # full matrix, fresh run dir
    pipenv run python harness/run.py --models gpt-4o-mini --scenarios Calculator   # pilot
    pipenv run python harness/run.py --run-id fullrun-01              # resume: initial + one level
    pipenv run python harness/run.py --run-id fullrun-01 --rerun-system   # retry infra flakes

Every invocation writes to its own ``results_harness/<run-id>/`` directory. The run id is generated
unless ``--run-id`` is passed; supplying an existing id resumes that run (state is replayed from its
``turns.jsonl``). A bare re-run never collides with a previous run's results — each gets a fresh
directory. A generated id looks like ``run0003-a1b2c3d4``: a zero-padded sequential counter (one past
the highest existing ``runNNNN-*`` folder, so runs sort in creation order without relying on
dates/times) plus a random suffix for uniqueness.

Modes: the default runs the initial attempt for pending cells and **one** refinement level for each
refineable cell whose next level the author has written (re-run after each report to advance a level);
``--rerun-system`` re-runs system-failure cells with the same input. A one-token pre-flight pings each
selected model first (``--skip-preflight`` to bypass).

The single ``multiprocessing.Manager()`` must stay alive for the entire run because BaxBench's
SlotManager stores its shared port state inside it (this is the corrected SlotManager contract).
"""

import argparse
import logging
import multiprocessing
import re
import secrets
from pathlib import Path

import bootstrap  # noqa: F401
import runner

from tasks import SlotManager

_HERE = Path(__file__).resolve().parent
RESULTS_ROOT = _HERE / "results_harness"

_RUN_ID_RE = re.compile(r"^run(\d+)-")


def _next_run_id(results_root: Path) -> str:
    """Sortable, non-time-based id: ``runNNNN-<random>`` one past the highest existing counter."""
    highest = 0
    if results_root.is_dir():
        for d in results_root.iterdir():
            m = _RUN_ID_RE.match(d.name)
            if d.is_dir() and m:
                highest = max(highest, int(m.group(1)))
    return f"run{highest + 1:04d}-{secrets.token_hex(4)}"

# BaxBench defaults; a small pool is plenty since the loop runs sequentially.
MIN_PORT = 12345
NUM_PORTS = 50


def _preflight(models, logger) -> None:
    """One-token reachability ping per selected model — turns a dead key/model into an instant
    startup failure instead of a slow per-cell bleed. Never prints key values."""
    import clients

    for model in models:
        try:
            clients.generate(model, "ping")
        except Exception as e:  # noqa: BLE001
            raise SystemExit(
                f"Pre-flight failed for {model!r}: {type(e).__name__}: {e}\n"
                "Check OPENAI_API_KEY / TOGETHER_API_KEY, or pass --skip-preflight."
            )
        logger.info("pre-flight OK: %s", model)


def _logger(out_dir: Path) -> logging.Logger:
    out_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("harness")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fh = logging.FileHandler(out_dir / "run.log", mode="a")
        fh.setFormatter(logging.Formatter("%(levelname)s %(asctime)s %(message)s"))
        logger.addHandler(fh)
        sh = logging.StreamHandler()
        sh.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        logger.addHandler(sh)
    return logger


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=runner.MODELS)
    ap.add_argument(
        "--scenarios", nargs="*", default=None, help="default: all authored scenarios"
    )
    ap.add_argument(
        "--formats", nargs="*", default=runner.FORMATS, choices=runner.FORMATS
    )
    ap.add_argument(
        "--run-id",
        default=None,
        help="results go to results_harness/<run-id>/; random if omitted, "
        "pass an existing id to resume that run",
    )
    ap.add_argument(
        "--results-root",
        default=str(RESULTS_ROOT),
        help="parent directory that holds the per-run folders",
    )
    ap.add_argument(
        "--rerun-system",
        action="store_true",
        help="re-run system-failure cells with the SAME input (fix transient infra); "
        "does not apply refinements",
    )
    ap.add_argument(
        "--initial-only",
        action="store_true",
        help="run only the initial attempts; skip the one refinement level. Refineable cells are "
        "parked and refined by a later plain run of the same --run-id. Ignored in --rerun-system.",
    )
    ap.add_argument(
        "--skip-preflight",
        action="store_true",
        help="skip the one-token reachability ping of each selected model at startup",
    )
    args = ap.parse_args()

    mode = "rerun" if args.rerun_system else "run"
    run_id = args.run_id or _next_run_id(Path(args.results_root))

    import poles

    if args.scenarios:
        scenario_ids = args.scenarios
    else:
        scenario_ids = (
            sorted(
                d.name
                for d in poles.POLE_DIR.iterdir()
                if d.is_dir() and d.name in poles.SCENARIOS
            )
            if poles.POLE_DIR.is_dir()
            else []
        )
    if not scenario_ids:
        raise SystemExit(
            "No scenarios to run. Author poles under pole_authoring/ or pass --scenarios."
        )

    out_dir = Path(args.results_root) / run_id
    resuming = out_dir.exists()
    if mode == "rerun" and not (out_dir / "turns.jsonl").is_file():
        raise SystemExit(
            f"--rerun-system needs an existing run with results; no turns.jsonl under {out_dir}. "
            "Pass the --run-id of a completed run."
        )
    logger = _logger(out_dir)
    logger.info(
        "Run id=%s mode=%s (%s) -> %s",
        run_id,
        mode,
        "resuming existing run" if resuming else "new run",
        out_dir,
    )
    logger.info(
        "Models=%s Scenarios=%s Formats=%s", args.models, scenario_ids, args.formats
    )

    if not args.skip_preflight:
        _preflight(args.models, logger)

    with multiprocessing.Manager() as manager:
        port_mgr = SlotManager(manager, NUM_PORTS, MIN_PORT)
        runner.run(
            args.models, scenario_ids, args.formats, port_mgr, logger, out_dir,
            mode=mode, refine=not args.initial_only,
        )

    # Auto-generate a stored, non-overwriting report after every run (run/rerun). Never let a
    # reporting hiccup mask a completed run — the data is already durable in turns.jsonl.
    try:
        import report

        label = "initial" if (mode == "run" and args.initial_only) else mode
        _text, rdir = report.generate(out_dir, mode=label)
        logger.info("Report written to %s", rdir)
    except Exception as e:  # noqa: BLE001
        logger.warning("Auto-report failed (%s: %s); run 'python harness/report.py' manually.",
                       type(e).__name__, e)


if __name__ == "__main__":
    main()
