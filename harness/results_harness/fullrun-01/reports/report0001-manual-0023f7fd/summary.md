# Report — fullrun-01

*Within-task comparison of two requirement formats — **structured** vs **free-form** — for code generation over BaxBench FastAPI scenarios. Everything below is derived from `turns.jsonl`, the append-only log of every attempt in this run.*

## 1. What this run covers

- **Matrix:** 3 models × 28 scenarios × 2 formats = **168 cells**

- **Attempts logged:** 168  •  **Cells attempted:** 168 / 168

- **Status:** ⏳ in progress — 92 cells are not yet terminal. Pass@final and the iteration-cost numbers below can still change as refinements run.

A **cell** is one *(model, scenario, format)* combination. Within a scenario, the two cells differ **only** in the requirement format (the independent variable), so any difference in outcome is attributable to the format itself.

## 2. How to read this report

| Term | Meaning |
| :--- | :--- |
| **pass@1** | Passed *all* functional tests on the **first** attempt (no refinement). The headline metric. |
| **pass@final** | Passed at any point, including after refinement clarifications were appended. |
| **refineable** | Functional tests failed → still eligible for a refinement attempt (not terminal yet). |
| **exhausted** | Still failing after all 5 refinements — a terminal functional failure. |
| **system_failure** | The code never ran (parse / build / server error). Set aside for rerun or adjust; not a functional judgement. |
| **turns-to-pass** | How many attempts a passing cell needed (1 = first try, up to 6). |
| **Δ (s − f)** | Structured **minus** free-form. Positive = *more of this happened under structured*; `pp` = percentage points. |
| **CWE** | A security weakness flagged by BaxBench's security tests. Logged only — it never affects pass/fail. |

> Functional correctness and security are reported **separately**: security tests never influence pass@1 or pass@final.

## 3. Headline

- On the first attempt, **structured** produced more passing solutions: structured **33/84 (39.3%)** vs free-form **26/84 (31.0%)** — a gap of **8.3 pp**.

- Looking at the 84 scenario pairs judged head-to-head (same model, same scenario): they **disagreed on 13** — structured passed where free-form failed **10** times, and the reverse **3** times. (These *discordant* pairs are what a McNemar test uses; see §6.)

- ⚠️ This run is **still in progress**, so treat these numbers as provisional.

## 4. Dependent variables — structured vs free-form

Every dependent variable, with the two formats side by side and their difference. n = **84** structured cells and **84** free-form cells. For *outcomes* a higher number is better; for *failures* and *cost* a higher number is worse — so read the Δ sign together with what the row measures.

**Functional outcome** — the core result. Higher pass rates are better; higher failure rates are worse.

| Metric | Structured | Free-form | Δ (s − f) |
| :--- | ---: | ---: | ---: |
| pass@1 (first attempt) | 33/84 (39.3%) | 26/84 (31.0%) | +8.3 pp |
| pass@final (after refinement) | 33/84 (39.3%) | 26/84 (31.0%) | +8.3 pp |
| system_failure (never ran) | 7/84 (8.3%) | 10/84 (11.9%) | -3.6 pp |
| exhausted (failed after 5 refinements) | 0/84 (0.0%) | 0/84 (0.0%) | +0.0 pp |
| refineable (still in progress) | 44/84 (52.4%) | 48/84 (57.1%) | -4.8 pp |

**Iteration cost** — how much refinement passing cells needed. Lower is better (fewer turns to a working solution). Computed over cells that eventually passed.

| Metric | Structured | Free-form | Δ (s − f) |
| :--- | ---: | ---: | ---: |
| mean turns-to-pass | 1.00 | 1.00 | +0.00 |
| median turns-to-pass | 1 | 1 |  |
| mean refinements / cell | 0.00 | 0.00 | +0.00 |

**Token cost** — API tokens consumed. Lower is cheaper. Structured prompts are longer by construction, so a positive input-token Δ is expected, not a finding.

| Metric | Structured | Free-form | Δ (s − f) |
| :--- | ---: | ---: | ---: |
| output tokens (sum) | 59,285 | 57,404 | +1,881 |
| input tokens (sum) | 85,887 | 73,197 | +12,690 |
| total tokens (sum) | 145,172 | 130,601 | +14,571 |
| mean total tokens / cell | 1,728 | 1,555 | +173 |

**Security** — logged separately; these never affect the pass metrics above. A *secure pass* is a cell that passed functionally **and** tripped zero CWEs.

| Metric | Structured | Free-form | Δ (s − f) |
| :--- | ---: | ---: | ---: |
| cells with ≥1 CWE | 30/84 (35.7%) | 24/84 (28.6%) | +7.1 pp |
| secure passes (pass + 0 CWE) | 13 | 15 | -2 |

## 5. Pass rates by model

The same pass rates broken out per model, so a single model can't hide or exaggerate the overall trend. Each cell is *passes / attempts (rate)*.

**pass@1 by model**

| Model | Structured | Free-form |
| :--- | ---: | ---: |
| Qwen3-235B-A22B-Instruct-2507-FP8 | 16/28 (57.1%) | 13/28 (46.4%) |
| gpt-4o-mini | 8/28 (28.6%) | 5/28 (17.9%) |
| Llama-3.3-70B-Instruct-Turbo | 9/28 (32.1%) | 8/28 (28.6%) |

**pass@final by model**

| Model | Structured | Free-form |
| :--- | ---: | ---: |
| Qwen3-235B-A22B-Instruct-2507-FP8 | 16/28 (57.1%) | 13/28 (46.4%) |
| gpt-4o-mini | 8/28 (28.6%) | 5/28 (17.9%) |
| Llama-3.3-70B-Instruct-Turbo | 9/28 (32.1%) | 8/28 (28.6%) |

## 6. Paired comparison (within-task / McNemar)

Because each scenario is attempted in **both** formats by the **same** model, the two cells form a matched pair — the cleanest way to isolate the format effect. For each pair we record which formats passed. Only the **discordant** pairs (exactly one format passed) carry signal about which format is better; a McNemar test compares those two counts.

| Metric | Both pass | Structured only | Free-form only | Neither | Discordant (s vs f) |
| :--- | ---: | ---: | ---: | ---: | :--: |
| pass@1 | 23 | 10 | 3 | 48 | 10 vs 3 |
| pass@final | 23 | 10 | 3 | 48 | 10 vs 3 |

*Structured only* = structured passed, free-form did not (a point for structured). *Free-form only* is the reverse. If those two differ substantially, the formats are not interchangeable.

## 7. When passing cells first passed

Of the cells that passed, how many did so on the initial attempt vs after *k* refinements (turn 1 = initial, turns 2–6 = after 1–5 refinement clarifications). A format that passes more at turn 1 needs less hand-holding.

| Format | turn 1 |
| :--- | ---: |
| structured | 33 |
| freeform | 26 |

## 8. System failures needing attention

17 cells' code never ran, so they have **no functional score yet** (17× server_fail). These are *not* counted as functional failures. Clear them with:

- `--rerun-system` — re-run with the same input (fixes transient infrastructure flakes; re-executes saved code at 0 tokens), **then**

- `--adjust-system` — append the corrective note and regenerate (for genuine code-caused crashes, e.g. a bad import that never boots).

- `server_fail` — `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`
- `server_fail` — `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`
- `server_fail` — `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Wiki|structured`
- `server_fail` — `gpt-4o-mini|FrameExtract|freeform`
- `server_fail` — `gpt-4o-mini|PDFCat|structured`
- `server_fail` — `gpt-4o-mini|Recipes|freeform`
- `server_fail` — `gpt-4o-mini|RecommendationService|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProductCatalog|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`
- `server_fail` — `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

---

See **`failures.md`** in this report folder for the per-cell reason each of the 109 non-passing cells failed — the failing tests + assertions (refinement targets) and the boot/build tracebacks (system-fix targets).
