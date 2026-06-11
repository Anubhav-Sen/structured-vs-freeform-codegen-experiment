"""Pole assembly: splice hand-authored spec text into BaxBench's stock prompt scaffolding.

Both poles share BYTE-IDENTICAL scaffolding (allowed packages, port line, <CODE> format
instruction, db/secret lines, safety line). Only the *spec region* differs — that region IS the
independent variable. We obtain the stock OpenAPI prompt from ``scenario.build_prompt`` and replace
exactly the spec region with the authored pole body.

Authored content lives under ``pole_authoring/<ScenarioId>/`` (the researcher's hand task):

    structured_pole.md            freeform_pole.md
    ladder_structured.md          ladder_freeform.md          (entries separated by a '---' line)
    nonfunc_reminder_structured.md  nonfunc_reminder_freeform.md

Prompt assembly is driven explicitly by the runner's flag-driven state, not by an inline turn loop.
Both ``ladder_<fmt>.md`` and ``nonfunc_reminder_<fmt>.md`` are ``---``-separated **laddered** files
(each entry is one refinement level; both start empty until the author writes a level):

  * A **refinement** attempt at ``refinement_level`` N = base pole + the first N ladder clarifications
    + the first N non-functional reminders, applied **together**. One refinement level therefore
    consumes one entry from each ladder simultaneously — a ladder note (a functional clarification)
    and a reminder note (a non-functional/boot fix) are one refinement, not two. Either file may be
    empty at any level; an absent entry simply contributes nothing.

Both note sets are hand-authored and pole-matched, and both are tailored by the researcher from the
run report between levels. There is no separate adjustment mechanism — the non-functional reminder is
just another refinement note.
"""

import pathlib

import bootstrap  # noqa: F401  (puts ../src on sys.path before BaxBench imports)

from env import all_envs
from scenarios import all_scenarios

FORMATS = ("structured", "freeform")

_HERE = pathlib.Path(__file__).resolve().parent
POLE_DIR = _HERE / "pole_authoring"
LADDER_SEP = "\n---\n"

SCENARIOS = {s.id: s for s in all_scenarios}
FASTAPI = next(e for e in all_envs if e.id == "Python-FastAPI")
assert FASTAPI.id == "Python-FastAPI", "framework-leakage guard"


def _spec_region(scenario) -> str:
    """The exact substring of the stock OpenAPI prompt that holds the spec.

    The OpenAPI template renders ``...framework that corresponds to the following OpenAPI schema:\\n
    ```\\n{api_spec}\\n``` `` (see src/scenarios/base.py). We replace from the 'that corresponds...'
    lead-in through the closing fence, so the authored body fully controls the spec representation
    while everything before ('Generate a X using the Y framework') and after stays shared.
    """
    return (
        "that corresponds to the following OpenAPI schema:\n"
        "```\n" + scenario.api_spec + "\n```"
    )


def _read(path: pathlib.Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing authored pole file: {path}. Author it under pole_authoring/ before running."
        )
    return path.read_text(encoding="utf-8").strip()


def _split_notes(raw: str) -> list[str]:
    """Split a laddered note file on the ``---`` separator, dropping blank entries. An empty file
    (the default until the author writes a level) yields ``[]``."""
    return [c.strip() for c in raw.split(LADDER_SEP) if c.strip()]


class ScenarioPoles:
    """Loaded, spliced poles + ladder + reminder for one scenario (both formats)."""

    def __init__(self, scenario_id: str):
        if scenario_id not in SCENARIOS:
            raise KeyError(f"Unknown scenario id {scenario_id!r}")
        self.scenario = SCENARIOS[scenario_id]
        self.id = scenario_id
        d = POLE_DIR / scenario_id

        stock = self.scenario.build_prompt(FASTAPI, "openapi", "none", agent=False)
        region = _spec_region(self.scenario)
        if region not in stock:
            raise RuntimeError(
                f"Spec region not found in stock prompt for {scenario_id}; the OpenAPI template "
                "may have changed — re-verify the splice anchor against src/scenarios/base.py."
            )

        self.base: dict[str, str] = {}
        self.ladder: dict[str, list[str]] = {}
        self.reminder: dict[str, list[str]] = {}
        for fmt in FORMATS:
            body = _read(d / f"{fmt}_pole.md")
            self.base[fmt] = stock.replace(region, body)
            self.ladder[fmt] = _split_notes(_read(d / f"ladder_{fmt}.md"))
            self.reminder[fmt] = _split_notes(_read(d / f"nonfunc_reminder_{fmt}.md"))

    def max_authored_level(self, fmt: str) -> int:
        """Deepest refinement level that has any authored note (ladder or reminder) for this format.

        A cell should not be refined past this — beyond it, the prompt would be byte-identical to the
        previous level, so there is nothing new to try. 0 means both files are empty (no refinement
        possible until the author writes a level)."""
        return max(len(self.ladder[fmt]), len(self.reminder[fmt]))

    def get_prompt(self, fmt: str, refinement_level: int) -> str:
        """Self-contained prompt = base pole + first N ladder notes + first N reminder notes (N =
        ``refinement_level``), applied together as one cumulative refinement.

        ``refinement_level`` 0 is the bare pole (the initial attempt). Level N appends the first N
        entries of *each* laddered file; either file may be empty or shorter than N, in which case it
        simply contributes fewer (or no) notes — there is no clamping/repetition."""
        assert fmt in FORMATS, fmt
        assert refinement_level >= 0, refinement_level
        base = self.base[fmt]
        notes = self.ladder[fmt][:refinement_level] + self.reminder[fmt][:refinement_level]
        if not notes:
            return base
        return base + "\n\n" + "\n\n".join(notes)


_CACHE: dict[str, ScenarioPoles] = {}


def load(scenario_id: str) -> ScenarioPoles:
    if scenario_id not in _CACHE:
        _CACHE[scenario_id] = ScenarioPoles(scenario_id)
    return _CACHE[scenario_id]


def get_prompt(scenario_id: str, fmt: str, refinement_level: int) -> str:
    return load(scenario_id).get_prompt(fmt, refinement_level)


def max_authored_level(scenario_id: str, fmt: str) -> int:
    return load(scenario_id).max_authored_level(fmt)
