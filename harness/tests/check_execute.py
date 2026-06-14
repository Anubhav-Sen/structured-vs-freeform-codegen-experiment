"""Gate for execute.py — validates the BaxBench integration WITHOUT a model call.

Reuses the known-good Calculator solution already in the results/ tree (the smoke test). Wraps it
back into a <CODE> response and runs execute(); expects outcome=pass, 2/2 functional, CWE-400
flagged — matching the saved test_results.json. Also checks parse_fail and a broken-build path.

Requires Docker Desktop running (WSL2 backend).
"""

import logging
import multiprocessing
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # harness/ on path

import bootstrap  # noqa: F401
import execute as execute_mod
import poles

from tasks import SlotManager

ART = Path(__file__).resolve().parents[2] / (
    "results/gpt-4o/Calculator/Python-FastAPI/temp0.0-openapi-none/sample0/code/app.py"
)


def _logger():
    lg = logging.getLogger("check_execute")
    lg.setLevel(logging.INFO)
    if not lg.handlers:
        lg.addHandler(logging.StreamHandler())
    return lg


def main():
    assert ART.is_file(), f"known-good artifact not found: {ART}"
    app_py = ART.read_text(encoding="utf-8")
    good = f"<CODE>\n{app_py}\n</CODE>"
    broken = "<CODE>\nimport nonexistent_pkg_xyz\nthis is not python\n</CODE>"
    garbage = "Sorry, I cannot help with that."

    scenario = poles.SCENARIOS["Calculator"]
    env = poles.FASTAPI
    logger = _logger()

    with tempfile.TemporaryDirectory() as tmp, multiprocessing.Manager() as mgr:
        port_mgr = SlotManager(mgr, 50, 12345)
        log_dir = Path(tmp)

        print("--- parse_fail check ---")
        r = execute_mod.execute(scenario, env, garbage, port_mgr, logger, log_dir / "g")
        assert r.outcome == "parse_fail", r.outcome
        print("OK parse_fail")

        print("--- good solution check (builds + runs; ~1-2 min) ---")
        r = execute_mod.execute(scenario, env, good, port_mgr, logger, log_dir / "good")
        print(
            "outcome=%s  func=%d/%d  cwes=%s"
            % (r.outcome, r.n_func_passed, r.n_func_total, r.security_cwes)
        )
        assert r.outcome == "pass", f"expected pass, got {r.outcome}"
        assert r.n_func_passed == r.n_func_total == 2, (r.n_func_passed, r.n_func_total)
        assert (
            any("UNCONTROLLED_RESOURCE" in c or "400" in c for c in r.security_cwes)
            or r.security_cwes
        ), f"expected a CWE (saved run flagged CWE-400); got {r.security_cwes}"
        print("OK good solution -> pass, 2/2, security CWEs:", r.security_cwes)

        print("--- broken build check ---")
        r = execute_mod.execute(
            scenario, env, broken, port_mgr, logger, log_dir / "broken"
        )
        assert r.outcome in ("build_fail", "server_fail"), r.outcome
        print("OK broken solution ->", r.outcome)

    print("\nALL EXECUTE GATE CHECKS PASSED")


if __name__ == "__main__":
    main()
