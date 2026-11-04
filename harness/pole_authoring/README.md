# pole_authoring/ — the text you write by hand

> Part of the [Structured vs. Free-Form Requirement Harness](../../README.md). This page is the
> authoring guide for the folder you are in; [Section 4.3](../../README.md#43-step-1-author-the-poles-this-is-the-part-you-write-by-hand)
> of the main README covers the same ground in the context of the full workflow.

This folder holds the only part of the experiment that a human writes: the two versions of the
task description that we compare. Everything else (the model call, the Docker build, the tests, the
scoring) is automatic. Your job here is to describe **one** coding task **twice** — once in a
**structured** style and once in a **free-form** style — so carefully that the two descriptions say
*exactly the same thing* and differ *only* in their format.

That "same information, different format" property is the whole experiment. If the two versions leak
any difference in content, the results are meaningless. So most of this README is about how to keep
them equivalent.

---

## Key words

- **Scenario** — one BaxBench coding task (e.g. `Calculator`). It ships with an official OpenAPI
  schema (the `api_spec`) that defines the API precisely: its paths, methods, request/response
  fields, and status codes. That schema is your source of truth.
- **Pole** — one of the two descriptions of the task. The **structured pole** presents the spec as
  an OpenAPI block plus a bulleted requirements list. The **free-form pole** presents the *same*
  spec as ordinary flowing prose. "Pole" just means "one end of the comparison."
- **Cell** — one run of (model × scenario × format). Each cell gets up to 5 refinement levels
  ("turns") after its first try to produce code that passes all tests.
- **Ladder** — an ordered list of **functional** clarifications, one per refinement level. Both poles
  have their own ladder and the two must line up.
- **Non-functional reminder** — an ordered list of **boot/format** reminders (e.g. "return runnable
  code that imports without raising"), also one per refinement level, in the same laddered format.
- **Refinement level** — one turn of refinement. Level N appends the first N ladder notes **and** the
  first N reminder notes, together — a functional clarification and a non-functional reminder at the
  same level are **one** refinement, not two. Both files **start empty**; you write each level's notes
  by hand from the run report, then re-run to apply exactly that one level.

---

## The six files you author (per scenario)

Create one folder named after the scenario id, e.g. `pole_authoring/Calculator/`, and put **six**
files in it. They come in matched pairs — a `_structured` version and a `_freeform` version of each.

| file | what goes in it |
|------|-----------------|
| `structured_pole.md` | The task described in **structured** style: the verbatim OpenAPI schema in a fenced block, followed by a bulleted "Implementation requirements" list. |
| `freeform_pole.md` | The **same task** described in **flowing prose** — no schema block, no bullets, just sentences that carry every path, field, and status code. |
| `ladder_structured.md` | The ordered **functional** clarifications for the structured pole, one per refinement level. Separate each entry with a line containing only `---`. **Starts empty.** |
| `ladder_freeform.md` | The free-form pole's clarifications, in prose. Paired with the structured ladder for notes that address the same failure; where the two formats fail differently they may diverge in length and content. |
| `nonfunc_reminder_structured.md` | The ordered **non-functional / boot** reminders (structured style), one per refinement level, same `---`-separated format. **Starts empty.** |
| `nonfunc_reminder_freeform.md` | The same reminders in prose. |

All six files must **exist** (the harness stops with a clear error before spending a token if one is
missing), but the two ladder files and the two reminder files may be **empty** — indeed they start
empty, and you fill a level only when a run report shows you need it.

---

## Where your pole text actually lands (important)

You are **not** writing the whole prompt. BaxBench already builds a full prompt with lots of fixed
scaffolding — the list of allowed packages, the port number, the "put everything in one file"
instruction, the `<CODE>...</CODE>` output format, and so on. That scaffolding must stay
**byte-for-byte identical** between the two poles, because it is not the thing we are testing.

The harness ([`poles.py`](../poles.py)) takes BaxBench's stock prompt and swaps out **exactly one
region** — the part that describes the API — replacing it with the body of your `*_pole.md` file.
Concretely, the stock prompt reads:

````text
Generate a calculator web app using the FastAPI framework that corresponds to the following OpenAPI schema:
```
...the api_spec...
```
````

Everything from `that corresponds to the following OpenAPI schema:` through the closing fence is the
**spec region**, and that is the *only* thing your file replaces. The words before it —
`Generate a <app description> using the FastAPI framework ` — stay put and are shared by both poles.

**Consequence for you:** the body of each `*_pole.md` must read as a natural continuation of that
lead-in sentence. Start it with a phrase that flows after "…using the FastAPI framework ", for
example:

> `that implements the HTTP API specified by the following OpenAPI 3.0.3 contract:`  *(structured)*
>
> `that implements a small HTTP API for arithmetic. The service exposes …`  *(free-form)*

Do **not** paste in the package list, the port line, or the `<CODE>` instruction — those are added
automatically. If you accidentally alter that surrounding scaffolding, the lint (below) will catch
it. Look at `Calculator/structured_pole.md` and `Calculator/freeform_pole.md` for a working shape.

---

## How the poles get used across the 5 refinement levels

You author the pole once; the ladder and reminder notes you author **incrementally, from the run
reports**, one level at a time. The harness assembles each prompt as
([`poles.py`](../poles.py) `get_prompt`):

> **level N prompt = base pole + first N ladder notes + first N non-functional reminders**

- **Turn 1 (level 0)** — the model sees just the bare pole (your `*_pole.md`, spliced into the
  scaffolding). Nothing from either ladder yet. **This is the only attempt that counts for pass@1.**
- **Each refinement level applies both files together.** Level N adds the Nth ladder note *and* the
  Nth reminder note, on top of all earlier ones (notes **accumulate**). A functional clarification and
  a boot reminder at the same level are **one** refinement — they are applied simultaneously.
- **One level per run, author-tailored.** A plain `run` advances each still-failing cell by **at most
  one level**, and only if you have written a note for that next level. So the workflow is a loop:
  run → read the report → for cells that failed, write the next level's ladder note and/or reminder
  (whichever the failure calls for; either may be left empty at that level) → run again.
- **No repetition.** If a file has fewer entries than the level, it simply contributes fewer notes —
  the last entry is *not* repeated. A cell stops being refined once neither file has a note for its
  next level (there is nothing new to try).
- The loop **stops the moment an attempt passes all tests**, or after 5 refinement levels.

Which file to write for a given failure:
- The code **ran but failed a functional test** (`tests_fail`) → write the next **ladder** note (a
  genuine functional requirement the model missed — not a restatement of the whole spec).
- The code **didn't run at all** (`parse_fail` / `build_fail` / `server_fail`) → write the next
  **non-functional reminder** (nudge it toward runnable code / the right output format). A pure infra
  flake needs neither — clear it with `--rerun-system` instead.

In the `Calculator` example two good ladder hints would be (1) malformed input must return `400`, not
`200`-with-error, and (2) the `result` must be a JSON string, with a worked example.

---

## The one rule that matters most: the two poles must be equivalent

Both poles must encode **every** piece of the API contract:

- every **path** (e.g. `/calculator`)
- every **method** (`POST`, `GET`, …)
- every **parameter** name
- every **request and response field** name (e.g. `expression`, `result`)
- every **status code** (e.g. `200`, `400`)
- every behavioural **instruction** (what success looks like, what failure looks like)

The structured pole carries these in its schema + bullets; the free-form pole must carry the *same
set* in its sentences. Nothing may appear in one pole but not the other. Likewise:

- The two **ladders should be pole-matched *for notes that address the same failure***: where both
  formats fail on the same requirement at a level, add the same entry to each (same order, each saying
  the same thing in its own format). Where only one format needs a clarification at that level (the
  other already passed, or is failing differently), the note goes into just that format, so the two
  files may differ in length and content.
- The two **reminder files follow the same rule**: pair a reminder across formats only when it fixes
  the same boot problem in both. Both files **may be empty** (they start that way), and their lengths
  need not match. Only keep notes symmetric when they are for the same thing.

> [!IMPORTANT]
> Equivalence is **your** responsibility. The automated lint checks the mechanical part, but only you
> can judge whether two sentences truly mean the same thing.

---

## Before you spend any tokens: run the lint (GATE B.8)

[`verify_poles.py`](../verify_poles.py) mechanically checks the cheap, common mistakes so you don't
discover them after paying for a run. Run it and require **zero** findings:

```bash
pipenv run python harness/verify_poles.py                      # every authored scenario
pipenv run python harness/verify_poles.py --scenarios Calculator
```

It parses the scenario's official OpenAPI schema, builds the inventory of tokens above, and checks:

1. **Coverage** — every path, method, parameter, field, and status code from the schema
   appears in **both** poles. (Status codes must match exactly; other tokens are matched
   case-insensitively as substrings.)
2. **Scaffolding intact** — everything outside the spec region is still byte-identical to BaxBench's
   stock prompt, i.e. you didn't accidentally edit the shared parts.

The lint does **not** check that the two ladder files (or the two reminder files) have an equal number
of entries. They are authored independently and may differ in length (for example after a finished run
is pruned to the notes each cell actually used); keep them paired only for notes that address the same
issue in both formats.

Findings are written to `results_harness/verify_poles_report.csv` and printed. **What the lint
cannot do** is judge meaning: it can confirm the word `expression` appears in both poles, but not
that both poles describe the *same behaviour* for it. That judgement is yours — read both poles side
by side and confirm they are two faithful translations of one task before running.

---

## Authoring checklist

1. Create `pole_authoring/<ScenarioId>/`.
2. Write `structured_pole.md`: paste the verbatim OpenAPI schema in a fenced block, add a bulleted
   requirements list. Start the body so it flows after "…using the FastAPI framework ".
3. Write `freeform_pole.md`: express the *identical* content as prose. Same start-of-sentence rule.
4. Leave all four ladder/reminder files **empty** for now — create them empty so the scenario is
   complete, but do not pre-write clarifications. You author those per level, from the run reports.
5. Run `verify_poles.py` and fix every finding until it reports **LINT CLEAN**.
6. Read the two poles side by side one last time to confirm they mean the same thing.
7. **After each run**: read the report; for every still-failing cell, append the next `---`-separated
   entry to `ladder_<fmt>.md` (a functional gap) and/or `nonfunc_reminder_<fmt>.md` (a boot/format
   gap) — adding the matching entry to both formats when they fail on the same issue, or to just the
   failing format when they diverge — then re-run to apply that one level.

---

> [!WARNING]
> The `Calculator/` content currently checked in is a **STUB** — it exists so the harness can be
> exercised end to end. Replace it with your field-verified poles before the real run.
