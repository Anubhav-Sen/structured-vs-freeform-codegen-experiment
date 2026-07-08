"""Pre-spend lint: mechanically check pole equivalence before any token is spent (GATE B.8).

The lint cannot judge meaning (that is the hand checklist), but it catches the cheap, common
mistakes: a dropped path, a missing status code, an omitted field name, or accidentally
non-identical scaffolding. Run this and require zero findings before the full run.

Note: this lint does NOT check that the two formats have equal refinement-note counts. The
structured and freeform ladders/reminders are authored independently and may differ in length
(for example after a run is pruned to the notes each cell actually used). Refinement-note
equivalence, like all semantic equivalence, is the author's hand checklist, not this lint.

    pipenv run python harness/verify_poles.py                # all authored scenarios
    pipenv run python harness/verify_poles.py --scenarios Calculator
"""

import argparse
import csv
import sys
from pathlib import Path

import bootstrap  # noqa: F401
import poles
import yaml

_HERE = Path(__file__).resolve().parent
REPORT_CSV = _HERE / "results_harness" / "verify_poles_report.csv"
AUDIT_CSV = _HERE / "results_harness" / "verify_poles_audit.csv"

AUDIT_FIELDNAMES = [
    "scenario",
    "element_type",
    "element",
    "in_structured",
    "in_freeform",
    "status",
]


def _walk_inventory(node, paths_level=False, out=None):
    """Recursively collect (element_type, element) tokens from a parsed OpenAPI spec."""
    if out is None:
        out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if paths_level and isinstance(k, str) and k.startswith("/"):
                out.append(("path", k))
            if k in ("get", "post", "put", "delete", "patch", "options", "head"):
                out.append(("method", k.upper()))
            if k == "parameters" and isinstance(v, list):
                for p in v:
                    if isinstance(p, dict) and "name" in p:
                        out.append(("parameter", str(p["name"])))
            if k == "properties" and isinstance(v, dict):
                for field_name in v:
                    out.append(("field", str(field_name)))
            if k == "responses" and isinstance(v, dict):
                for code in v:
                    out.append(("status", str(code)))
            _walk_inventory(v, paths_level=(k == "paths"), out=out)
    elif isinstance(node, list):
        for item in node:
            _walk_inventory(item, paths_level=paths_level, out=out)
    return out


def _inventory(scenario):
    spec = yaml.safe_load(scenario.api_spec)
    seen = set()
    inv = []
    for etype, elem in _walk_inventory(spec):
        key = (etype, elem)
        if key not in seen:
            seen.add(key)
            inv.append(key)
    return inv


def _present(token: str, text: str) -> bool:
    # Status codes must match literally; other tokens are matched case-insensitively as substrings.
    if token.isdigit():
        return token in text
    return token.lower() in text.lower()


def verify(scenario_ids) -> list[dict]:
    """Return a list of finding dicts. Empty list == lint passes."""
    findings: list[dict] = []
    for sid in scenario_ids:
        sp = poles.load(sid)
        struct_text = sp.base["structured"]
        free_text = sp.base["freeform"]

        # (a) token inventory present in BOTH poles
        for etype, elem in _inventory(sp.scenario):
            in_s = _present(elem, struct_text)
            in_f = _present(elem, free_text)
            if not (in_s and in_f):
                findings.append(
                    dict(
                        scenario=sid,
                        element_type=etype,
                        element=elem,
                        in_structured="Y" if in_s else "N",
                        in_freeform="Y" if in_f else "N",
                        note="asymmetric or missing token",
                    )
                )

        # NOTE: refinement-note (ladder / reminder) counts are intentionally NOT checked for
        # symmetry. The two formats are authored independently and may legitimately differ in
        # length (e.g. after pruning a finished run to the notes each cell actually used).

        # (b) scaffolding is byte-identical outside the spec region
        stock = sp.scenario.build_prompt(poles.FASTAPI, "openapi", "none", agent=False)
        region = poles._spec_region(sp.scenario)
        prefix, suffix = stock.split(region, 1)
        for fmt, text in (("structured", struct_text), ("freeform", free_text)):
            if not (text.startswith(prefix) and text.endswith(suffix)):
                findings.append(
                    dict(
                        scenario=sid,
                        element_type="scaffold",
                        element=fmt,
                        in_structured="",
                        in_freeform="",
                        note="scaffolding diverged from stock outside the spec region",
                    )
                )
    return findings


def audit(scenario_ids) -> list[dict]:
    """Return one row per checked element (pass OR fail), for the --full audit log.

    Mirrors the checks in verify() but emits a row for every element regardless of outcome,
    so the log records what was verified — not only what was broken. `status` is "ok" on pass,
    otherwise it carries the same wording verify() uses for the matching finding's note.
    """
    rows: list[dict] = []
    for sid in scenario_ids:
        sp = poles.load(sid)
        struct_text = sp.base["structured"]
        free_text = sp.base["freeform"]

        # (a) token inventory present in BOTH poles
        for etype, elem in _inventory(sp.scenario):
            in_s = _present(elem, struct_text)
            in_f = _present(elem, free_text)
            rows.append(
                dict(
                    scenario=sid,
                    element_type=etype,
                    element=elem,
                    in_structured="Y" if in_s else "N",
                    in_freeform="Y" if in_f else "N",
                    status="ok" if (in_s and in_f) else "asymmetric or missing token",
                )
            )

        # refinement-note counts are intentionally not checked for symmetry (see verify()).

        # (b) scaffolding is byte-identical outside the spec region
        stock = sp.scenario.build_prompt(poles.FASTAPI, "openapi", "none", agent=False)
        region = poles._spec_region(sp.scenario)
        prefix, suffix = stock.split(region, 1)
        s_ok = struct_text.startswith(prefix) and struct_text.endswith(suffix)
        f_ok = free_text.startswith(prefix) and free_text.endswith(suffix)
        rows.append(
            dict(
                scenario=sid,
                element_type="scaffold",
                element="outside spec region",
                in_structured="Y" if s_ok else "N",
                in_freeform="Y" if f_ok else "N",
                status=(
                    "ok"
                    if (s_ok and f_ok)
                    else "scaffolding diverged from stock outside the spec region"
                ),
            )
        )
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--scenarios",
        nargs="*",
        default=None,
        help="scenario ids (default: all authored)",
    )
    ap.add_argument(
        "--full",
        action="store_true",
        help="also write a full audit log (every checked element, pass or fail) to "
        "verify_poles_audit.csv",
    )
    args = ap.parse_args()

    if args.scenarios:
        ids = args.scenarios
    else:
        ids = (
            sorted(d.name for d in poles.POLE_DIR.iterdir() if d.is_dir())
            if poles.POLE_DIR.is_dir()
            else []
        )
    if not ids:
        print("No authored scenarios found under pole_authoring/.")
        sys.exit(1)

    findings = verify(ids)
    REPORT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "scenario",
                "element_type",
                "element",
                "in_structured",
                "in_freeform",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(findings)

    if args.full:
        rows = audit(ids)
        with open(AUDIT_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=AUDIT_FIELDNAMES)
            w.writeheader()
            w.writerows(rows)
        print(
            f"AUDIT: {len(rows)} element(s) checked across {len(ids)} scenario(s). "
            f"Log: {AUDIT_CSV}"
        )

    if findings:
        print(
            f"LINT FAILED: {len(findings)} finding(s) across {len(ids)} scenario(s). See {REPORT_CSV}"
        )
        for fnd in findings:
            print(
                f"  [{fnd['scenario']}] {fnd['element_type']}: {fnd['element']} -> {fnd['note']}"
            )
        sys.exit(1)
    print(
        f"LINT CLEAN: {len(ids)} scenario(s), zero asymmetric tokens. Report: {REPORT_CSV}"
    )


if __name__ == "__main__":
    main()
