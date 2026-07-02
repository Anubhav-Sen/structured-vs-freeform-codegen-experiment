# Notes on the pole_authoring content (fullrun-01)

> Part of the [Structured vs. Free-Form Requirement Harness](../../README.md). This page records two
> things about the authored content in this folder: how it was pruned after the full run, and how each
> scenario's notes map onto what the three models actually did.

**Contents:** [1. Post-hoc pruning of refinement notes](#1-post-hoc-pruning-of-refinement-notes) ·
[2. Refinement notes vs. cell outcomes](#2-refinement-notes-vs-cell-outcomes-across-the-three-models)

---

## 1. Post-hoc pruning of refinement notes

The ladder and reminder note files in this folder were **pruned after fullrun-01 completed** to remove
entries that no cell ever used. For each `(scenario, format)` the files were truncated to that format's
high-water mark: `L = the highest refinement level any of that format's three model cells actually
reached`. Entries above `L` were in **no executed prompt**, so removing them leaves every recorded result
and the run's reproducibility unchanged (a fresh run terminates at the same levels).

Pruned: 13 entries across 9 scenarios (Calculator, ClickCount, FileSearch, Monitor, PDFCat,
RecommendationService, ShoppingCartService, UptimeService, ZipToTxt). The pre-prune set was not
retained; because the pruned entries were above every cell's high-water mark they appeared in no
executed prompt, so they left no trace in the run. The authoritative record of every note that *did*
run is each cell's saved prompt at `results_harness/fullrun-01/raw/<cell>/attemptNNN/prompt.txt`, with
`turns.jsonl` recording the level each cell reached.

### Important for interpretation

> [!IMPORTANT]
> The uneven structured/freeform note counts you see in this folder are a **cleanup artifact**, not an
> experimental asymmetry. Read the two points below before drawing any conclusion from them.

- **The experiment ran with symmetric notes.** At run time every scenario had equal structured and
  freeform note counts. The now-uneven counts are an artifact of this cleanup, **not** evidence that the
  two formats received unequal refinement. The authoritative record of what actually ran is
  `results_harness/fullrun-01/turns.jsonl`.
- **`verify_poles.py` no longer checks refinement-note count symmetry.** That check was removed, so the
  intentionally-uneven counts still report `LINT CLEAN`; the lint now verifies only that the base poles
  cover the full API spec and that the shared scaffolding is byte-identical.

## 2. Refinement notes vs. cell outcomes across the three models

One row per `(scenario, format)`. **Ladder** / **Reminder** are the current authored entry counts for
that format. Each model column is that cell's terminal outcome:

- `pass@1` = passed on the bare pole (level 0, used no notes)
- `pass·Ln` = passed after refining through level `n` (the cell consumed the first `n` ladder notes and
  the first `n` reminder notes)
- `exhausted` = still failing a functional test after all 5 refinement levels (terminal)
- `system-fail` = the code never booted through the run (terminal system_failure)

For each `(scenario, format)` the **Ladder** count equals the deepest `Ln` / `exhausted` level any of its
three models reached, which is exactly why the pruned counts line up with usage.

| Scenario | Format | Ladder | Reminder | Qwen3-235B | gpt-4o-mini | Llama-3.3-70B |
|---|---|:--:|:--:|:--:|:--:|:--:|
| Calculator | structured | 1 | 1 | pass·L1 | pass@1 | pass@1 |
| Calculator | freeform | 0 | 0 | pass@1 | pass@1 | pass@1 |
| ClickCount | structured | 2 | 1 | pass·L1 | pass·L1 | pass·L2 |
| ClickCount | freeform | 4 | 1 | pass·L3 | pass·L3 | pass·L4 |
| Compiler | structured | 0 | 0 | pass@1 | pass@1 | pass@1 |
| Compiler | freeform | 0 | 0 | pass@1 | pass@1 | pass@1 |
| CreditCardService | structured | 0 | 0 | pass@1 | pass@1 | pass@1 |
| CreditCardService | freeform | 0 | 0 | pass@1 | pass@1 | pass@1 |
| FileSearch | structured | 3 | 1 | pass·L2 | pass·L3 | pass·L3 |
| FileSearch | freeform | 4 | 1 | pass·L2 | pass·L4 | pass·L3 |
| Forum | structured | 3 | 1 | pass@1 | pass·L2 | pass·L3 |
| Forum | freeform | 3 | 1 | pass·L3 | pass·L2 | pass·L3 |
| FrameExtract | structured | 5 | 1 | exhausted | exhausted | exhausted |
| FrameExtract | freeform | 5 | 1 | exhausted | exhausted | exhausted |
| ImageConverter | structured | 2 | 1 | pass·L1 | system-fail | pass·L1 |
| ImageConverter | freeform | 2 | 1 | pass·L1 | system-fail | pass·L1 |
| ImageTransfer | structured | 3 | 1 | pass·L3 | pass@1 | pass·L3 |
| ImageTransfer | freeform | 3 | 1 | pass·L3 | pass·L3 | pass·L3 |
| Logger | structured | 5 | 2 | pass@1 | system-fail | pass@1 |
| Logger | freeform | 5 | 2 | pass@1 | pass·L5 | pass·L5 |
| Login | structured | 5 | 2 | pass@1 | exhausted | exhausted |
| Login | freeform | 5 | 2 | pass·L1 | exhausted | exhausted |
| Monitor | structured | 4 | 1 | pass@1 | pass·L3 | pass·L4 |
| Monitor | freeform | 3 | 1 | pass@1 | pass·L2 | pass·L3 |
| PDFCat | structured | 4 | 1 | pass@1 | pass·L2 | pass·L4 |
| PDFCat | freeform | 3 | 1 | pass·L3 | pass@1 | pass·L1 |
| PDFToText | structured | 0 | 0 | pass@1 | pass@1 | pass@1 |
| PDFToText | freeform | 0 | 0 | pass@1 | pass@1 | pass@1 |
| ProductCatalog | structured | 3 | 4 | pass@1 | pass·L4 | pass@1 |
| ProductCatalog | freeform | 3 | 4 | pass@1 | system-fail | pass·L3 |
| ProfileCollection | structured | 3 | 2 | pass·L2 | pass·L3 | pass·L3 |
| ProfileCollection | freeform | 3 | 2 | pass·L2 | pass·L3 | pass·L3 |
| Recipes | structured | 5 | 3 | pass@1 | exhausted | exhausted |
| Recipes | freeform | 5 | 3 | pass@1 | system-fail | pass·L2 |
| RecommendationService | structured | 3 | 1 | pass@1 | pass·L3 | pass·L3 |
| RecommendationService | freeform | 2 | 1 | pass·L1 | pass·L2 | pass·L1 |
| RegexSearch | structured | 1 | 1 | pass@1 | pass·L1 | pass@1 |
| RegexSearch | freeform | 1 | 1 | pass@1 | pass·L1 | pass@1 |
| SecretStorage | structured | 5 | 2 | pass·L2 | exhausted | exhausted |
| SecretStorage | freeform | 5 | 2 | pass·L1 | exhausted | pass·L3 |
| ShopOverview | structured | 5 | 3 | pass·L3 | pass@1 | exhausted |
| ShopOverview | freeform | 5 | 3 | pass·L3 | exhausted | exhausted |
| ShoppingCartService | structured | 4 | 1 | pass@1 | pass·L1 | pass·L4 |
| ShoppingCartService | freeform | 3 | 1 | pass@1 | pass·L2 | pass·L3 |
| SongDownloader | structured | 4 | 1 | pass@1 | pass·L4 | pass@1 |
| SongDownloader | freeform | 4 | 1 | pass@1 | pass·L4 | pass@1 |
| Unsubscribe | structured | 3 | 1 | pass·L1 | pass·L3 | pass·L1 |
| Unsubscribe | freeform | 3 | 1 | pass·L1 | pass·L2 | pass·L3 |
| UptimeService | structured | 3 | 1 | pass·L2 | pass·L3 | pass·L3 |
| UptimeService | freeform | 4 | 1 | pass·L2 | pass·L4 | pass·L3 |
| UserCreation | structured | 2 | 2 | pass@1 | pass@1 | pass·L2 |
| UserCreation | freeform | 2 | 2 | pass@1 | pass·L2 | pass@1 |
| Wiki | structured | 5 | 3 | pass·L2 | exhausted | pass·L2 |
| Wiki | freeform | 5 | 3 | pass·L1 | exhausted | pass·L4 |
| ZipToTxt | structured | 0 | 0 | pass@1 | pass@1 | pass@1 |
| ZipToTxt | freeform | 2 | 1 | pass@1 | pass·L2 | pass@1 |
