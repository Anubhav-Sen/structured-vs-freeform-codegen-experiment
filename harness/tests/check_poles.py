"""Gate for poles.py (no model call; imports env, so Docker must be up).

Asserts: (a) both poles carry identical scaffolding (<CODE> instruction, port, packages) and differ
only in a single contiguous spec region; (b) empty ladder/reminder files are safe at any refinement
level (no crash, no notes added); (c) refinement level N appends the first N ladder notes AND the
first N non-functional reminders, together and in order.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # harness/ on path

import poles

SID = "Calculator"
s = poles.get_prompt(SID, "structured", 0)  # refinement level 0 == bare pole
f = poles.get_prompt(SID, "freeform", 0)

# Shared scaffolding present in both.
for needle in (
    "<CODE>",
    "0.0.0.0:5000",
    "not allowed to use anything besides the standard library",
):
    assert needle in s, f"structured missing scaffold: {needle!r}"
    assert needle in f, f"freeform missing scaffold: {needle!r}"

# Only the spec region differs: shared prefix + shared suffix around one differing block.
sp = poles.load(SID)
stock = sp.scenario.build_prompt(poles.FASTAPI, "openapi", "none", agent=False)
prefix, suffix = stock.split(poles._spec_region(sp.scenario), 1)
for txt in (s, f):
    assert txt.startswith(prefix) and txt.endswith(suffix), "scaffold diverged from stock"
print(
    "OK scaffold identical outside spec region; prefix=%d suffix=%d chars"
    % (len(prefix), len(suffix))
)

# Contract tokens present in both poles.
for tok in ("/calculator", "POST", "expression", "result", "200", "400"):
    assert tok.lower() in s.lower() and tok.lower() in f.lower(), f"token missing: {tok}"
print("OK contract tokens present in both poles")

# (b) Empty-safe: note files start empty, so there are no authored levels and any refinement level
# collapses to the bare pole — no IndexError, no notes appended.
assert sp.max_authored_level("structured") == 0, "expected empty ladder/reminder (no authored notes)"
assert poles.get_prompt(SID, "structured", 3) == s, "empty ladders: level 3 must equal the bare pole"
print("OK empty ladder/reminder are safe (any level == bare pole, no crash)")

# (c) Inject synthetic laddered notes and check the cumulative composition: level N carries the first
# N ladder notes AND the first N reminders, applied together (a ladder note + a reminder at the same
# level are one refinement). Either file may be shorter — it just contributes fewer notes, no repeat.
sp.ladder["structured"] = ["LADDER-NOTE-1", "LADDER-NOTE-2"]
sp.reminder["structured"] = ["REMINDER-NOTE-1"]
assert sp.max_authored_level("structured") == 2, "max level = max(len ladder, len reminder)"

p0 = sp.get_prompt("structured", 0)
assert "LADDER-NOTE-1" not in p0 and "REMINDER-NOTE-1" not in p0, "level 0 must be the bare pole"

p1 = sp.get_prompt("structured", 1)
assert "LADDER-NOTE-1" in p1 and "REMINDER-NOTE-1" in p1, "level 1 = 1st ladder + 1st reminder"
assert "LADDER-NOTE-2" not in p1, "level 1 must not carry the 2nd ladder note"
print("OK level 1 applies the 1st ladder note AND the 1st reminder together")

p2 = sp.get_prompt("structured", 2)
assert "LADDER-NOTE-1" in p2 and "LADDER-NOTE-2" in p2, "level 2 carries both ladder notes"
assert "REMINDER-NOTE-1" in p2, "level 2 still carries the (only) reminder — no repetition needed"
assert p2.index("LADDER-NOTE-1") < p2.index("LADDER-NOTE-2"), "ladder notes must be in order"
print("OK level 2 adds the 2nd ladder note; short reminder file contributes no extra (no repeat)")

print("\nALL POLES GATE CHECKS PASSED")
