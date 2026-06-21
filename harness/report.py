"""Read-only summariser for a harness run — turn the append-only ``turns.jsonl`` into a human report.

DESIGN: standard library ONLY. It deliberately does **not** import the harness (``poles``/``env``),
because those pull in ``docker.from_env()`` at import time — so this tool keeps working when Docker is
down, on a copied results folder, or on any machine. It reads ``turns.jsonl`` directly and derives the
same per-cell state the runner does.

    pipenv run python harness/report.py                          # latest run, full report
    pipenv run python harness/report.py --run-id fullrun-01      # a specific run
    pipenv run python harness/report.py --list                   # list all runs
    pipenv run python harness/report.py --csv                    # also write <run>/report_cells.csv
    pipenv run python harness/report.py --md                     # also write <run>/report.md

The per-cell state logic (``_cell_status``) mirrors ``runner.CellState`` / ``loop`` — kept as a tiny
local copy so this stays import-light. ``MAX_REFINEMENTS`` below must match ``loop.MAX_REFINEMENTS``.
"""

import argparse
import csv
import json
import re
import secrets
import statistics
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

# Keep in sync with loop.MAX_REFINEMENTS (a cell functional-failing after this many refinements is
# terminal 'exhausted' rather than still 'refineable').
MAX_REFINEMENTS = 5

_HERE = Path(__file__).resolve().parent
RESULTS_ROOT = _HERE / "results_harness"
POLE_DIR = _HERE / "pole_authoring"


# --- state derivation (mirrors runner.CellState) --------------------------------------------------

def _cell_status(attempts: list[dict]) -> str:
    if not attempts:
        return "pending"
    last = attempts[-1]
    flag = last["flag"]
    if flag == "pass":
        return "passed"
    if flag == "refineable":
        return "refineable" if last["refinement_level"] < MAX_REFINEMENTS else "exhausted"
    return "system_failure"


def _cell_dv(cell_id, model, scenario, fmt, attempts: list[dict]) -> dict:
    passing = [a for a in attempts if a["flag"] == "pass"]
    first = passing[0] if passing else None
    term = attempts[-1] if attempts else None
    # Security CWEs from the terminal (or passing) attempt — logged separately, never affects pass.
    scored = first or term
    cwes = (scored or {}).get("security_cwes") or []
    return dict(
        cell_id=cell_id,
        model=model,
        scenario=scenario,
        format=fmt,
        status=_cell_status(attempts),
        terminal_outcome=term["outcome"] if term else None,
        terminal_attempt=term["attempt"] if term else None,
        terminal_refinement_level=term["refinement_level"] if term else 0,
        n_func_passed=term.get("n_func_passed") if term else None,
        n_func_total=term.get("n_func_total") if term else None,
        passed=first is not None,
        # pass@1 = passed on the FIRST generation (bare pole, refinement_level 0). Any refinement —
        # ladder clarification or non-functional reminder — is a changed prompt at level >= 1, so it
        # never counts as first-try. Mirrors runner.dv_row.
        pass_at_1=any(a["refinement_level"] == 0 for a in passing),
        first_pass_turn=(first["refinement_level"] + 1) if first else None,
        attempts_total=len(attempts),
        refinement_count=max((a["refinement_level"] for a in attempts), default=0),
        input_tokens=sum(a["input_tokens"] for a in attempts),
        output_tokens=sum(a["output_tokens"] for a in attempts),
        n_security_cwes=len(cwes),
        security_cwes=sorted(cwes),
    )


def load_cells(turns_path: Path) -> dict[str, dict]:
    """Replay turns.jsonl → {cell_id: dv dict}, in first-seen order."""
    by: dict[str, list[dict]] = defaultdict(list)
    meta: dict[str, tuple] = {}
    with open(turns_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "flag" not in r:
                raise SystemExit(
                    f"{turns_path} uses the legacy pre-redesign schema (no 'flag' field) and cannot "
                    "be reported. Only runs created by the current flag-driven runner (run0005 "
                    "onward) are supported."
                )
            by[r["cell_id"]].append(r)
            meta.setdefault(r["cell_id"], (r["model"], r["scenario"], r["format"]))
    return {cid: _cell_dv(cid, *meta[cid], atts) for cid, atts in by.items()}


# --- run discovery --------------------------------------------------------------------------------

def find_runs(results_root: Path) -> list[Path]:
    if not results_root.is_dir():
        return []
    runs = [d for d in results_root.iterdir() if d.is_dir() and (d / "turns.jsonl").is_file()]
    return sorted(runs, key=lambda d: (d / "turns.jsonl").stat().st_mtime)


def resolve_run(results_root: Path, run_id: str | None) -> Path:
    if run_id:
        p = results_root / run_id
        if not (p / "turns.jsonl").is_file():
            raise SystemExit(f"No turns.jsonl under {p}. Use --list to see available runs.")
        return p
    runs = find_runs(results_root)
    if not runs:
        raise SystemExit(f"No runs with a turns.jsonl found under {results_root}.")
    return runs[-1]  # most recently written


def authored_scenarios() -> set[str]:
    if not POLE_DIR.is_dir():
        return set()
    return {d.name for d in POLE_DIR.iterdir() if d.is_dir()}


# --- report rendering -----------------------------------------------------------------------------
# Every dependent variable is reported with structured and freeform side by side. `_dv_aggregate`
# collapses a set of cells into one column of numbers; `render` prints two columns (+ a Δ) per DV.

FORMATS_ORDER = ("structured", "freeform")  # display order (independent variable levels)
STATUSES = ("passed", "refineable", "exhausted", "system_failure")


def _pct(n, d):
    return f"{100 * n / d:.1f}%" if d else "-"


def _dv_aggregate(rows: list[dict]) -> dict:
    """All DVs for one format's cells, as raw numbers (formatting happens in render)."""
    n = len(rows)
    passers = [r for r in rows if r["passed"]]
    turns = [r["first_pass_turn"] for r in passers]
    refs = [r["refinement_count"] for r in rows]
    tin = sum(r["input_tokens"] for r in rows)
    tout = sum(r["output_tokens"] for r in rows)
    return dict(
        n=n,
        pass1=sum(r["pass_at_1"] for r in rows),
        passfinal=len(passers),
        sysfail=sum(r["status"] == "system_failure" for r in rows),
        exhausted=sum(r["status"] == "exhausted" for r in rows),
        refineable=sum(r["status"] == "refineable" for r in rows),
        mean_turn=statistics.mean(turns) if turns else None,
        median_turn=statistics.median(turns) if turns else None,
        mean_ref=statistics.mean(refs) if refs else 0,
        tin=tin,
        tout=tout,
        ttot=tin + tout,
        mean_out=tout / n if n else 0,
        mean_tot=(tin + tout) / n if n else 0,
        cwe_cells=sum(1 for r in rows if r["n_security_cwes"] > 0),
        secure_pass=sum(1 for r in passers if r["n_security_cwes"] == 0),
    )


def _rate(n, d):
    return n / d if d else 0


def _esc(s: str) -> str:
    """Escape the markdown table-cell separator so values containing '|' don't break tables."""
    return str(s).replace("|", "\\|")


def _md_table(headers: list[str], body: list[list], aligns: list[str] | None = None) -> list[str]:
    aligns = aligns or (["left"] + ["right"] * (len(headers) - 1))
    sep = {"left": ":---", "right": "---:", "center": ":--:"}
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(sep[a] for a in aligns) + " |"]
    for r in body:
        lines.append("| " + " | ".join(_esc(c) for c in r) + " |")
    return lines


def _pair_counts(rows: list[dict], metric: str) -> dict:
    """For each (model, scenario) pair, compare structured vs freeform on a boolean metric."""
    by_pair: dict[tuple, dict] = {}
    for r in rows:
        by_pair.setdefault((r["model"], r["scenario"]), {})[r["format"]] = r
    c = dict(both=0, s_only=0, f_only=0, neither=0, incomplete=0)
    for pair in by_pair.values():
        if "structured" not in pair or "freeform" not in pair:
            c["incomplete"] += 1
            continue
        s, f = pair["structured"][metric], pair["freeform"][metric]
        c["both"] += bool(s and f)
        c["neither"] += bool(not s and not f)
        c["s_only"] += bool(s and not f)
        c["f_only"] += bool(f and not s)
    return c


def render(run_dir: Path) -> tuple[str, list[dict]]:
    """Build a verbose, self-explanatory Markdown report. Returns (markdown_text, per_cell_rows)."""
    cells = load_cells(run_dir / "turns.jsonl")
    rows = list(cells.values())
    models = sorted({r["model"] for r in rows})
    formats = sorted({r["format"] for r in rows})
    scenarios = sorted(authored_scenarios() or {r["scenario"] for r in rows})
    short = lambda m: m.split("/")[-1]

    out: list[str] = []

    def w(*parts):  # append one markdown block; multiple parts (e.g. table lines) join with newlines
        out.append("\n".join(parts) if len(parts) != 1 else parts[0])

    n_turns = sum(r["attempts_total"] for r in rows)
    expected = len(models) * len(scenarios) * len(formats)
    seen = {(r["model"], r["scenario"], r["format"]) for r in rows}
    n_pending = expected - len(seen)
    incomplete = n_pending + sum(r["status"] == "refineable" for r in rows)
    by_fmt = {f: _dv_aggregate([r for r in rows if r["format"] == f]) for f in FORMATS_ORDER}
    S, F = by_fmt["structured"], by_fmt["freeform"]

    # ---------------------------------------------------------------- title + orientation
    w(f"# Report — {run_dir.name}")
    w("*Within-task comparison of two requirement formats — **structured** vs **free-form** — for "
      "code generation over BaxBench FastAPI scenarios. Everything below is derived from "
      "`turns.jsonl`, the append-only log of every attempt in this run.*")

    w("## 1. What this run covers")
    w(f"- **Matrix:** {len(models)} models × {len(scenarios)} scenarios × {len(formats)} formats "
      f"= **{expected} cells**")
    w(f"- **Attempts logged:** {n_turns}  •  **Cells attempted:** {len(rows)} / {expected}")
    if incomplete == 0:
        w("- **Status:** ✅ complete — every cell has reached a terminal outcome.")
    else:
        pend = f", of which {n_pending} have never been attempted" if n_pending else ""
        w(f"- **Status:** ⏳ in progress — {incomplete} cells are not yet terminal{pend}. "
          "Pass@final and the iteration-cost numbers below can still change as refinements run.")
    w("A **cell** is one *(model, scenario, format)* combination. Within a scenario, the two cells "
      "differ **only** in the requirement format (the independent variable), so any difference in "
      "outcome is attributable to the format itself.")

    # ---------------------------------------------------------------- glossary
    w("## 2. How to read this report")
    w(*_md_table(
        ["Term", "Meaning"],
        [
            ["**pass@1**", "Passed *all* functional tests on the **first** generation — the bare pole, no refinement of any kind. The headline metric."],
            ["**pass@final**", "Passed at any point, including after refinement notes (ladder clarifications and/or non-functional reminders) were appended."],
            ["**refineable**", "Functional tests failed → still eligible for a refinement attempt (not terminal yet)."],
            ["**exhausted**", "Still failing after all 5 refinements — a terminal functional failure."],
            ["**system_failure**", "The code never ran (parse / build / server error). Set aside for `--rerun-system`, or a non-functional reminder note on the next level; not a functional judgement."],
            ["**turns-to-pass**", "How many attempts a passing cell needed (1 = first try, up to 6)."],
            ["**Δ (s − f)**", "Structured **minus** free-form. Positive = *more of this happened under structured*; `pp` = percentage points."],
            ["**CWE**", "A security weakness flagged by BaxBench's security tests. Logged only — it never affects pass/fail."],
        ],
        aligns=["left", "left"]))
    w("> Functional correctness and security are reported **separately**: security tests never "
      "influence pass@1 or pass@final.")

    # ---------------------------------------------------------------- headline
    s1, f1 = _rate(S["pass1"], S["n"]), _rate(F["pass1"], F["n"])
    lead = "structured" if s1 > f1 else "free-form" if f1 > s1 else "neither (they tied)"
    p1 = _pair_counts(rows, "pass_at_1")
    complete_pairs = p1["both"] + p1["s_only"] + p1["f_only"] + p1["neither"]
    w("## 3. Headline")
    if lead.startswith("neither"):
        w(f"- On the first attempt the two formats **tied**: structured {S['pass1']}/{S['n']} "
          f"({_pct(S['pass1'], S['n'])}) vs free-form {F['pass1']}/{F['n']} ({_pct(F['pass1'], F['n'])}).")
    else:
        w(f"- On the first attempt, **{lead}** produced more passing solutions: "
          f"structured **{S['pass1']}/{S['n']} ({_pct(S['pass1'], S['n'])})** vs "
          f"free-form **{F['pass1']}/{F['n']} ({_pct(F['pass1'], F['n'])})** — a gap of "
          f"**{abs(s1 - f1) * 100:.1f} pp**.")
    w(f"- Looking at the {complete_pairs} scenario pairs judged head-to-head (same model, same "
      f"scenario): they **disagreed on {p1['s_only'] + p1['f_only']}** — structured passed where "
      f"free-form failed **{p1['s_only']}** times, and the reverse **{p1['f_only']}** times. "
      "(These *discordant* pairs are what a McNemar test uses; see §6.)")
    if incomplete:
        w("- ⚠️ This run is **still in progress**, so treat these numbers as provisional.")

    # ---------------------------------------------------------------- DV tables
    w("## 4. Dependent variables — structured vs free-form")
    w(f"Every dependent variable, with the two formats side by side and their difference. "
      f"n = **{S['n']}** structured cells and **{F['n']}** free-form cells. "
      "For *outcomes* a higher number is better; for *failures* and *cost* a higher number is worse — "
      "so read the Δ sign together with what the row measures.")

    def rate_row(label, key):
        s, f = S[key], F[key]
        d = 100 * _rate(s, S["n"]) - 100 * _rate(f, F["n"])
        return [label, f"{s}/{S['n']} ({_pct(s, S['n'])})", f"{f}/{F['n']} ({_pct(f, F['n'])})", f"{d:+.1f} pp"]

    def num_row(label, s_val, f_val, delta, fmt="{:,}"):
        sd = fmt.format(s_val) if s_val is not None else "—"
        fd = fmt.format(f_val) if f_val is not None else "—"
        dd = delta if delta is not None else ""
        return [label, sd, fd, dd]

    hdr = ["Metric", "Structured", "Free-form", "Δ (s − f)"]
    w("**Functional outcome** — the core result. Higher pass rates are better; higher failure rates are worse.")
    w(*_md_table(hdr, [
        rate_row("pass@1 (first attempt)", "pass1"),
        rate_row("pass@final (after refinement)", "passfinal"),
        rate_row("system_failure (never ran)", "sysfail"),
        rate_row("exhausted (failed after 5 refinements)", "exhausted"),
        rate_row("refineable (still in progress)", "refineable"),
    ]))

    w("**Iteration cost** — how much refinement passing cells needed. Lower is better (fewer turns "
      "to a working solution). Computed over cells that eventually passed.")
    dturn = (S["mean_turn"] - F["mean_turn"]) if (S["mean_turn"] and F["mean_turn"]) else None
    w(*_md_table(hdr, [
        num_row("mean turns-to-pass", S["mean_turn"], F["mean_turn"],
                f"{dturn:+.2f}" if dturn is not None else "", fmt="{:.2f}"),
        num_row("median turns-to-pass", S["median_turn"], F["median_turn"], "", fmt="{:g}"),
        num_row("mean refinements / cell", S["mean_ref"], F["mean_ref"],
                f"{S['mean_ref'] - F['mean_ref']:+.2f}", fmt="{:.2f}"),
    ]))

    w("**Token cost** — API tokens consumed. Lower is cheaper. Structured prompts are longer by "
      "construction, so a positive input-token Δ is expected, not a finding.")
    w(*_md_table(hdr, [
        num_row("output tokens (sum)", S["tout"], F["tout"], f"{S['tout'] - F['tout']:+,}"),
        num_row("input tokens (sum)", S["tin"], F["tin"], f"{S['tin'] - F['tin']:+,}"),
        num_row("total tokens (sum)", S["ttot"], F["ttot"], f"{S['ttot'] - F['ttot']:+,}"),
        num_row("mean total tokens / cell", round(S["mean_tot"]), round(F["mean_tot"]),
                f"{round(S['mean_tot'] - F['mean_tot']):+,}"),
    ]))

    w("**Security** — logged separately; these never affect the pass metrics above. A *secure pass* "
      "is a cell that passed functionally **and** tripped zero CWEs.")
    w(*_md_table(hdr, [
        rate_row("cells with ≥1 CWE", "cwe_cells"),
        num_row("secure passes (pass + 0 CWE)", S["secure_pass"], F["secure_pass"],
                f"{S['secure_pass'] - F['secure_pass']:+d}"),
    ]))

    # ---------------------------------------------------------------- per model
    w("## 5. Pass rates by model")
    w("The same pass rates broken out per model, so a single model can't hide or exaggerate the "
      "overall trend. Each cell is *passes / attempts (rate)*.")
    for metric, label in (("pass_at_1", "pass@1"), ("passed", "pass@final")):
        body = []
        for m in models:
            row = [short(m)]
            for fmt in FORMATS_ORDER:
                fr = [r for r in rows if r["model"] == m and r["format"] == fmt]
                k = sum(r[metric] for r in fr)
                row.append(f"{k}/{len(fr)} ({_pct(k, len(fr))})")
            body.append(row)
        w(f"**{label} by model**")
        w(*_md_table(["Model", "Structured", "Free-form"], body))

    # ---------------------------------------------------------------- paired / McNemar
    if set(formats) == {"structured", "freeform"}:
        w("## 6. Paired comparison (within-task / McNemar)")
        w("Because each scenario is attempted in **both** formats by the **same** model, the two "
          "cells form a matched pair — the cleanest way to isolate the format effect. For each pair "
          "we record which formats passed. Only the **discordant** pairs (exactly one format passed) "
          "carry signal about which format is better; a McNemar test compares those two counts.")
        body = []
        for metric, label in (("pass_at_1", "pass@1"), ("passed", "pass@final")):
            c = _pair_counts(rows, metric)
            body.append([label, c["both"], c["s_only"], c["f_only"], c["neither"],
                         f"{c['s_only']} vs {c['f_only']}"])
        w(*_md_table(
            ["Metric", "Both pass", "Structured only", "Free-form only", "Neither", "Discordant (s vs f)"],
            body, aligns=["left", "right", "right", "right", "right", "center"]))
        w("*Structured only* = structured passed, free-form did not (a point for structured). "
          "*Free-form only* is the reverse. If those two differ substantially, the formats are not "
          "interchangeable.")

    # ---------------------------------------------------------------- turns histogram
    turn_rows = [r for r in rows if r["passed"]]
    if turn_rows:
        w("## 7. When passing cells first passed")
        w("Of the cells that passed, how many did so on the initial attempt vs after *k* refinements "
          "(turn 1 = initial, turns 2–6 = after 1–5 refinement levels; each level applies that "
          "level's ladder clarification and/or non-functional reminder together). A format that "
          "passes more at turn 1 needs less hand-holding.")
        turns_present = sorted({r["first_pass_turn"] for r in turn_rows})
        body = []
        for fmt in FORMATS_ORDER:
            tc = Counter(r["first_pass_turn"] for r in turn_rows if r["format"] == fmt)
            body.append([fmt] + [tc.get(t, 0) for t in turns_present])
        w(*_md_table(["Format"] + [f"turn {t}" for t in turns_present], body))

    # ---------------------------------------------------------------- system failures
    sysf = [r for r in rows if r["status"] == "system_failure"]
    if sysf:
        w("## 8. System failures needing attention")
        by_outcome = Counter(r["terminal_outcome"] for r in sysf)
        w(f"{len(sysf)} cells' code never ran, so they have **no functional score yet** "
          f"({', '.join(f'{v}× {k}' for k, v in sorted(by_outcome.items()))}). These are *not* "
          "counted as functional failures. Clear them by:")
        w("- `--rerun-system` — re-run with the same input (fixes transient infrastructure flakes; "
          "re-executes saved code at 0 tokens), or")
        w("- for a genuine code-caused crash (e.g. a bad import that never boots), author a "
          "**non-functional reminder** note for the next refinement level and re-run — the reminder "
          "is applied as an ordinary refinement.")
        w("\n".join(f"- `{r['terminal_outcome']}` — `{r['cell_id']}`"
                    for r in sorted(sysf, key=lambda r: r["cell_id"])))

    # ---------------------------------------------------------------- pointer to failure detail
    n_fail = sum(r["status"] in ("refineable", "exhausted", "system_failure") for r in rows)
    if n_fail:
        w("---")
        w(f"See **`failures.md`** in this report folder for the per-cell reason each of the "
          f"{n_fail} non-passing cells failed — the failing tests + assertions (refinement targets) "
          "and the boot/build tracebacks (system-fix targets).")

    return "\n\n".join(out) + "\n", rows


# --- failure diagnostics (failures.md) ------------------------------------------------------------
# Pulls the *reason* each non-passing cell failed straight out of the raw artifacts, so refinements
# (functional test failures) and system fixes (boot/build/parse failures) can be targeted precisely.
# Reads only files already on disk — no Docker, no harness import.

# Two log-prefix styles to strip: the harness logger ("WARNING 2026-… msg") and BaxBench's per-test
# logger ("2026-… - <hash> - WARNING - msg"), then a leading bare "LEVEL - ".
_HARNESS_PREFIX_RE = re.compile(r"^(?:INFO|WARNING|ERROR|DEBUG|CRITICAL)\s+\d{4}-\d\d-\d\d[ T][\d:,]+\s+")
_LOG_PREFIX_RE = re.compile(r"^\d{4}-\d\d-\d\d[ T][\d:,]+\s*-\s*[0-9a-f]+\s*-\s*")
_LEVEL_DASH_RE = re.compile(r"^(?:INFO|WARNING|ERROR|CRITICAL|DEBUG)\s*-\s*")
_LEVEL_RE = re.compile(r"\b(WARNING|ERROR|CRITICAL|FAIL(?:ED)?)\b")
_PORT_RE = re.compile(r"localhost:\d+")
# Genuine error messages worth surfacing for a system failure (matched on the cleaned line).
_SYS_SIGNAL_RE = re.compile(
    r"(No module named|ModuleNotFoundError|ImportError|^Traceback \(|server/exception during|"
    r"build_fail:|^[\w.]+(?:Error|Exception):|SyntaxError|IndentationError)"
)
# Boot-polling / lifecycle chatter and downstream symptoms (a dead container being probed) that are
# never the root cause — the real crash (SyntaxError, ModuleNotFoundError, …) is elsewhere in the seg.
_SYS_NOISE_RE = re.compile(
    r"Server is not up yet|Connection aborted|not up yet|Waiting for server|started container|"
    r"removed container|container logs:|building the image|Files copied|copying file|"
    r"No such container|Client Error for http\+docker|containers/[0-9a-f]+/json"
)


def _safe_cell(cell_id: str) -> str:
    """Mirror loop.safe_cell: the raw/ dir name for a cell (used to relocate its attempt folder)."""
    return cell_id.replace("/", "__").replace("|", "__")


def _attempt_dir(run_dir: Path, cell: dict) -> Path | None:
    """Rebuild the terminal attempt's raw dir from run_dir (robust to a moved results folder)."""
    if not cell.get("terminal_attempt"):
        return None
    d = run_dir / "raw" / _safe_cell(cell["cell_id"]) / f"attempt{cell['terminal_attempt']:03d}"
    return d if d.is_dir() else None


def _clean(line: str) -> str:
    line = _HARNESS_PREFIX_RE.sub("", line)
    line = _LOG_PREFIX_RE.sub("", line)
    line = _LEVEL_DASH_RE.sub("", line)
    return line.rstrip()


def _func_test_results(attempt_dir: Path) -> list[tuple[str, bool, list[str]]]:
    """For each functional test log: (test_name, passed, reason_lines). passed = the test logged
    'test ok' with no later warning/error; otherwise we surface its WARNING/ERROR lines."""
    tl = attempt_dir / "testlogs"
    results = []
    if not tl.is_dir():
        return results
    for log in sorted(tl.glob("func_*.log")):
        try:
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        name = log.stem.replace("func_test_", "")
        bad = [_clean(l) for l in lines if _LEVEL_RE.search(l)]
        passed = any("test ok" in l for l in lines) and not bad
        results.append((name, passed, bad[:4]))
    return results


def _segment_runlog(run_dir: Path) -> dict[str, list[str]]:
    """Split run.log into per-attempt segments keyed by cell_id, keeping the LAST (terminal) segment
    for each cell. A segment is the log emitted before that attempt's 'ATTEMPT <cell_id> ...' line."""
    log = run_dir / "run.log"
    segs: dict[str, list[str]] = {}
    if not log.is_file():
        return segs
    cur: list[str] = []
    at_re = re.compile(r"\bATTEMPT\s+(\S+)\s+phase=")
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = at_re.search(line)
        if m:
            segs[m.group(1)] = cur  # overwrite → keep last occurrence per cell
            cur = []
        else:
            cur.append(line)
    return segs


def _error_lines_from_segment(seg: list[str], limit: int = 8) -> list[str]:
    """The genuine error lines from an attempt's run.log segment: strip prefixes, drop boot-polling
    noise, keep real error messages (deduped, order-preserving, most-recent kept)."""
    hits, seen = [], set()
    for l in seg:
        c = _clean(l)
        if not c or _SYS_NOISE_RE.search(c) or not _SYS_SIGNAL_RE.search(c):
            continue
        if c not in seen:
            seen.add(c)
            hits.append(c)
    return hits[-limit:]


def render_failures(run_dir: Path, rows: list[dict]) -> str:
    """A verbose per-cell failure report: what went wrong and where to look, grouped by failure mode."""
    out: list[str] = []

    def w(*parts):
        out.append("\n".join(parts) if len(parts) != 1 else parts[0])

    failing = [r for r in rows if r["status"] in ("refineable", "exhausted", "system_failure")]
    w(f"# Failure detail — {run_dir.name}")
    w("*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and "
      "`run.log`. Use §A to target **refinements** (functional test failures — ladder notes) and §B "
      "to target **system fixes** (`--rerun-system`, or a non-functional reminder note for a boot "
      "crash). Companion to `summary.md`.*")
    if not failing:
        w("No failing cells — every attempted cell passed. 🎉")
        return "\n\n".join(out) + "\n"

    func_fails = [r for r in failing if r["status"] in ("refineable", "exhausted")]
    sys_fails = [r for r in failing if r["status"] == "system_failure"]
    segs = _segment_runlog(run_dir) if sys_fails else {}

    # roll-up counters for the pattern summary
    reason_ct: Counter = Counter()
    syserr_ct: Counter = Counter()

    # ---- §A functional failures (refinement targets) ----
    w("## A. Functional failures (refinement targets)")
    w(f"{len(func_fails)} cells built and ran but failed ≥1 functional test. Each entry lists the "
      "failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note "
      "must clarify. Tests not listed passed.")
    for r in sorted(func_fails, key=lambda r: r["cell_id"]):
        ad = _attempt_dir(run_dir, r)
        w(f"### `{r['cell_id']}`")
        head = (f"- **outcome:** {r['terminal_outcome']}  •  **status:** {r['status']}  •  "
                f"**functional:** {r['n_func_passed']}/{r['n_func_total']} passed  •  "
                f"**at refinement level:** {r['terminal_refinement_level']}")
        w(head)
        if ad is None:
            w("- _(raw test logs not found on disk for this attempt)_")
            continue
        results = _func_test_results(ad)
        failed = [(n, reasons) for (n, ok, reasons) in results if not ok]
        if not failed:
            w("- _(no per-test failure lines captured; check the app against the spec)_")
        for name, reasons in failed:
            w(f"- ❌ **{name}**")
            for rl in reasons:
                norm = _PORT_RE.sub("localhost:PORT", rl)
                reason_ct[norm] += 1
                w(f"  - {rl}")

    # ---- §B system failures (rerun / reminder-note targets) ----
    w("## B. System failures (rerun / reminder-note targets)")
    w(f"{len(sys_fails)} cells never produced a functional score (parse/build/server error). The "
      "boot/build traceback below is extracted from `run.log`. A repeated import error across models "
      "usually means a genuine code bug (→ author a non-functional reminder for the next refinement "
      "level); a one-off or environmental error is often transient (→ `--rerun-system`).")
    for r in sorted(sys_fails, key=lambda r: r["cell_id"]):
        w(f"### `{r['cell_id']}`")
        w(f"- **outcome:** {r['terminal_outcome']}  •  **attempt:** {r['terminal_attempt']}")
        errs = _error_lines_from_segment(segs.get(r["cell_id"], []))
        if r["terminal_outcome"] == "parse_fail":
            ad = _attempt_dir(run_dir, r)
            snippet = []
            if ad and (ad / "response.txt").is_file():
                snippet = [l for l in (ad / "response.txt").read_text(
                    encoding="utf-8", errors="replace").splitlines() if l.strip()][:12]
            w("- **cause:** no parseable code block (expected `<CODE>…</CODE>` or a ``` fence).")
            if snippet:
                w("- response starts:\n\n```\n" + "\n".join(snippet) + "\n```")
        elif errs:
            for e in errs:
                if not e.startswith("Traceback ("):  # header alone is not a distinguishing signature
                    syserr_ct[_PORT_RE.sub("localhost:PORT", e)] += 1
            w("- **error (from run.log):**\n\n```\n" + "\n".join(errs) + "\n```")
        else:
            w("- _(no error lines found in run.log for this attempt; server likely timed out "
              "without a traceback — try `--rerun-system`)_")

    # ---- pattern roll-up ----
    w("## C. Patterns across cells")
    if syserr_ct:
        w("**Most common system-failure errors** (cluster → likely systemic, fix once):")
        w("\n".join(f"- {n}× `{msg}`" for msg, n in syserr_ct.most_common(10)))
    if reason_ct:
        w("**Most common functional-failure reasons** (ports normalised):")
        w("\n".join(f"- {n}× {msg}" for msg, n in reason_ct.most_common(10)))
    if not syserr_ct and not reason_ct:
        w("_(no recurring signatures extracted)_")

    return "\n\n".join(out) + "\n"


# --- per-cell exports (CSV for tooling, XLSX for humans) ------------------------------------------

CSV_FIELDS = [
    "cell_id", "model", "scenario", "format", "status", "terminal_outcome",
    "passed", "pass_at_1", "first_pass_turn", "attempts_total", "refinement_count",
    "input_tokens", "output_tokens", "n_security_cwes",
]


def write_csv(rows: list[dict], path: Path) -> None:
    # utf-8-sig so Excel detects encoding; each field is its own comma-separated column.
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        wr.writeheader()
        for r in sorted(rows, key=lambda r: r["cell_id"]):
            wr.writerow({k: r.get(k) for k in CSV_FIELDS})


def _col_letter(idx0: int) -> str:
    s, n = "", idx0 + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(rows: list[dict], path: Path, sheet_name: str = "cells") -> None:
    """Minimal hand-rolled .xlsx (stdlib zip+xml, no dependency): bold+frozen header row, one value
    per cell, numbers stored as numbers. Fixes the 'everything in one cell' locale issue that plain
    CSV hits in Excel, and gives the bold header a CSV can't."""
    headers = CSV_FIELDS
    data = sorted(rows, key=lambda r: r["cell_id"])

    def cell(ref: str, value, bold=False) -> str:
        s = ' s="1"' if bold else ""
        if isinstance(value, bool):
            value = "TRUE" if value else "FALSE"
        if value is None or value == "":
            return f'<c r="{ref}"{s}/>'
        if isinstance(value, (int, float)):
            return f'<c r="{ref}"{s}><v>{value}</v></c>'
        return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'

    body = ["".join(cell(f"{_col_letter(i)}1", h, bold=True) for i, h in enumerate(headers))]
    body = [f'<row r="1">{body[0]}</row>']
    for ri, row in enumerate(data, start=2):
        cells = "".join(cell(f"{_col_letter(i)}{ri}", row.get(h)) for i, h in enumerate(headers))
        body.append(f'<row r="{ri}">{cells}</row>')
    dim = f"A1:{_col_letter(len(headers) - 1)}{len(data) + 1}"

    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="{dim}"/>'
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView></sheetViews>'
        f'<sheetData>{"".join(body)}</sheetData>'
        f'<autoFilter ref="{dim}"/></worksheet>'
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border/></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        z.writestr("xl/styles.xml", styles)
        z.writestr("xl/worksheets/sheet1.xml", sheet)


# --- report generation (stored, never overwritten) -----------------------------------------------

_REPORT_ID_RE = re.compile(r"^report(\d+)-")


def _next_report_id(reports_dir: Path, mode: str | None) -> str:
    """Sortable, non-time-based id mirroring run.py's run id: ``reportNNNN[-<mode>]-<random>``, the
    counter one past the highest existing report so they sort in creation order; the random suffix
    keeps every generation unique (so nothing is ever overwritten)."""
    highest = 0
    if reports_dir.is_dir():
        for d in reports_dir.iterdir():
            m = _REPORT_ID_RE.match(d.name)
            if d.is_dir() and m:
                highest = max(highest, int(m.group(1)))
    suffix = f"-{mode}" if mode else ""
    return f"report{highest + 1:04d}{suffix}-{secrets.token_hex(4)}"


def generate(run_dir: Path, mode: str | None = None) -> tuple[str, Path]:
    """Render + persist a report set under ``<run_dir>/reports/reportNNNN[-mode]-<random>/``.

    Writes summary.md (the Markdown report), failures.md (verbose per-cell failure diagnostics),
    cells.csv (tooling), and cells.xlsx (bold header, real cells). The counter+random id sorts in
    creation order and never collides, so no report is ever overwritten. Returns (text, report_dir).
    Safe to call from the runner after any mode finishes."""
    text, rows = render(run_dir)
    reports_dir = run_dir / "reports"
    rdir = reports_dir / _next_report_id(reports_dir, mode)
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "summary.md").write_text(text, encoding="utf-8")
    (rdir / "failures.md").write_text(render_failures(run_dir, rows), encoding="utf-8")
    write_csv(rows, rdir / "cells.csv")
    write_xlsx(rows, rdir / "cells.xlsx")
    return text, rdir


def main():
    ap = argparse.ArgumentParser(description="Summarise a harness run from turns.jsonl (stdlib only).")
    ap.add_argument("--run-id", default=None, help="run folder name; default = most recent run")
    ap.add_argument("--results-root", default=str(RESULTS_ROOT))
    ap.add_argument("--list", action="store_true", help="list runs (id, attempts, mtime) and exit")
    ap.add_argument("--no-save", action="store_true",
                    help="print the report only; do not store a report set under <run>/reports/")
    ap.add_argument("--failures", action="store_true",
                    help="print the verbose per-cell failure detail (failures.md) instead of the summary")
    args = ap.parse_args()
    root = Path(args.results_root)

    if args.list:
        runs = find_runs(root)
        if not runs:
            raise SystemExit(f"No runs under {root}.")
        for d in runs:
            n = sum(1 for _ in open(d / "turns.jsonl", encoding="utf-8"))
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime((d / "turns.jsonl").stat().st_mtime))
            print(f"{d.name:24s} attempts={n:5d}  updated={when}")
        return

    run_dir = resolve_run(root, args.run_id)
    if args.no_save:
        _text, rows = render(run_dir)
        print(render_failures(run_dir, rows) if args.failures else _text)
        return
    text, rdir = generate(run_dir, mode="manual")
    print((rdir / "failures.md").read_text(encoding="utf-8") if args.failures else text)
    print(f"[stored report set in {rdir}]")


if __name__ == "__main__":
    main()
