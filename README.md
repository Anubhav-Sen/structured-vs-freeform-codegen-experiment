<div align="center">

# Structured vs. Free-Form Requirement Harness

**Do structured requirement templates produce better LLM-generated backends than free-form prose?**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![Built on BaxBench](https://img.shields.io/badge/built%20on-BaxBench-6f42c1.svg)](https://baxbench.com)
[![Paper](https://img.shields.io/badge/arXiv-2502.11844-b31b1b.svg)](https://arxiv.org/abs/2502.11844)

</div>

|  |  |
|---|---|
| **Study** | *Structured versus Free-Form Requirement Specifications for LLM-Based Backend API Code Generation: Effects on Functional Correctness, Iteration Count, and Token Usage* |
| **Author** | Anubhav Sen, CODE University of Applied Sciences, Berlin |
| **Contact** | [anubhav.sen@code.berlin](mailto:anubhav.sen@code.berlin) (university) · [anubhav13303@gmail.com](mailto:anubhav13303@gmail.com) (primary) |
| **Scale** | 3 models × 28 scenarios × 2 formats = **168 cells**, up to 6 attempts each |
| **Built on** | [BaxBench](https://github.com/logic-star-ai/baxbench) (MIT), reused as a library |

Source for an experiment testing structured requirement templates against free-form requirements for
code generation, measuring effects on functional correctness, iteration count, and token usage. This
repository builds a harness on top of **BaxBench** and adapts Vero et al.'s framework.

### Research question

> **How do structured requirement templates versus free-form natural-language requirements affect the
> functional correctness, iteration count, and token usage of backend API code generated across multiple
> LLMs?**

The three things named in that question, functional correctness, iteration count, token usage, are
exactly the three numbers this harness measures for every task. Everything below is in service of
measuring them fairly.

> [!NOTE]
> **Built on BaxBench (MIT).** This repository is a derivative of
> [BaxBench](https://github.com/logic-star-ai/baxbench) by SRI Lab / LogicStar.ai, reused as a library
> and never forked or edited. BaxBench's own README is preserved verbatim in [BAXBENCH.md](BAXBENCH.md)
> (installation, BaxBench usage, citation). See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) for the
> license terms and a path-by-path attribution of what is upstream and what is new here.

### Repository layout

| Path | Origin | What it is |
|:--|:--|:--|
| [harness/](harness/) | this work | the experiment harness: drivers, pole authoring |
| [src/](src/) · [static/](static/) · [scripts/](scripts/) · `Pipfile*` · `mypy.ini` | BaxBench | the benchmark, reused as a library, unmodified |
| [BAXBENCH.md](BAXBENCH.md) | BaxBench | upstream's README, verbatim; start here for installation |
| [LICENSE](LICENSE) | BaxBench | MIT, unmodified, covers this whole repository |
| [NOTICE.md](NOTICE.md) | this work | attribution and provenance |

> [!NOTE]
> **Full run results live on a separate branch.** This `main` branch has the harness code and the
> authored poles, but not the raw data from `fullrun-01` (kept out to keep `main` lean). Every raw
> per-cell artifact, log, and generated report from the complete run is on the `experiment-results`
> branch, which is this branch plus one commit adding `harness/results_harness/`.

### Quick start

Installation is BaxBench's: run `pipenv install` once from the repository root, then run everything
through `pipenv run`. See [BAXBENCH.md](BAXBENCH.md#-installation) for prerequisites and
[Section 4.0](#40-prerequisites) for what this harness additionally needs.

```bash
pipenv run python harness/verify_poles.py                               # check the poles, spends nothing
pipenv run python harness/run.py --models gpt-4o-mini --scenarios Calculator   # pilot one cell pair
pipenv run python harness/report.py                                     # summarise the latest run
```

## Contents

- [1. What this harness is, in plain terms](#1-what-this-harness-is-in-plain-terms)
- [2. Keywords, gathered in one place](#2-keywords-gathered-in-one-place)
- [3. The command-line tools](#3-the-command-line-tools)
- [4. How to use the harness, step by step](#4-how-to-use-the-harness-step-by-step)
  - [4.0 Prerequisites](#40-prerequisites)
  - [4.1 The three models](#41-the-three-models)
  - [4.2 Step 0, Check the providers are reachable (a few seconds, ~3 tokens)](#42-step-0-check-the-providers-are-reachable-a-few-seconds-3-tokens)
  - [4.3 Step 1, Author the poles (this is the part you write by hand)](#43-step-1-author-the-poles-this-is-the-part-you-write-by-hand)
  - [4.4 Step 2, Verify the poles (no tokens, no Docker)](#44-step-2-verify-the-poles-no-tokens-no-docker)
  - [4.5 Step 3, Pilot (one model, one scenario, both formats)](#45-step-3-pilot-one-model-one-scenario-both-formats)
  - [4.6 Step 4, Full run](#46-step-4-full-run)
  - [4.7 Step 5, Read the report and write the next round of hints (by hand)](#47-step-5-read-the-report-and-write-the-next-round-of-hints-by-hand)
  - [4.8 Expected cost and runtime](#48-expected-cost-and-runtime)
- [5. How the harness builds on BaxBench (developer view)](#5-how-the-harness-builds-on-baxbench-developer-view)
- [6. Developer documentation, module by module](#6-developer-documentation-module-by-module)
- [7. Outputs and file formats](#7-outputs-and-file-formats)
- [8. The integration contract (invariants + verified BaxBench signatures)](#8-the-integration-contract-invariants--verified-baxbench-signatures)
  - [8.1 Hard invariants (experiment validity, enforced in code)](#81-hard-invariants-experiment-validity-enforced-in-code)
  - [8.2 Verified BaxBench signatures (the real source wins over any design doc)](#82-verified-baxbench-signatures-the-real-source-wins-over-any-design-doc)
- [9. Troubleshooting](#9-troubleshooting)
- [10. Out of scope for this harness](#10-out-of-scope-for-this-harness)
- [11. License and attribution](#11-license-and-attribution)

---

## 1. What this harness is, in plain terms

Imagine you want to find out whether *the way you write a requirement* changes how well an AI writes the
code for it. You could write the same requirement two different ways:

- a **structured** way, a formal API schema (OpenAPI) plus a tidy bulleted checklist of requirements;
- a **free-form** way, the exact same information written as ordinary flowing sentences, the way a
  person might describe it in an email.

Then you give each version to the same AI models, let them write the code, and see which version
produces more working code, needs fewer follow-up attempts, and costs fewer tokens.

That is the whole experiment. This harness automates it. For each coding task it:

1. Builds two prompts that say **the same thing in two different formats** (the two "poles").
2. Sends each prompt to each model as a **single, plain chat message**, no agents, no tools, no
   back-and-forth planning, just one greedy completion.
3. **Scores the generated code** by actually building it in Docker, starting the server, and running the
   task's real tests, reusing BaxBench's own testing machinery, so the pass/fail definition matches the
   benchmark exactly.
4. If the code fails, lets you **refine** the prompt in small, controlled steps (up to five), one hint
   at a time, and re-run.
5. Records the three research numbers for every task, in a form ready for statistical analysis.

The harness is a thin **orchestration layer built on top of BaxBench**. It reuses BaxBench (which lives
next to it in a folder called `src`) as a library. It never copies, forks, or edits BaxBench, it just
calls into it.

### The vocabulary you need first

- **BaxBench**: the existing benchmark this work builds on
  ([baxbench.com](https://baxbench.com)). It provides the coding **tasks**, the FastAPI environment, the
  standard prompt scaffolding, the Docker build-and-run machinery, and the tests. Think of it as the
  engine; this harness is the steering wheel for one specific experiment.
- **Scenario**: one BaxBench coding task, such as `Calculator`. Every scenario ships with an official
  **OpenAPI schema** (called its `api_spec`) that precisely defines the API: its URL paths, HTTP
  methods, request and response fields, and status codes. That schema is the single source of truth for
  what the task requires.
- **Format**: either `structured` or `freeform`. The two ways of writing the same requirement.
- **Pole**: one of the two written descriptions of a task. "Pole" simply means "one end of the
  comparison." The **structured pole** is the OpenAPI-schema-plus-bullets version; the **free-form
  pole** is the prose version. Both must describe *exactly the same API*.
- **Model**: one of the three LLMs the experiment runs against (listed in Section 4).
- **Cell**: one combination of `(model, scenario, format)`. This is the basic unit of the experiment:
  one model, given one task, in one format. With 3 models × 28 scenarios × 2 formats you get
  **168 cells**.
- **Attempt (or turn)**: one prompt sent to one model and scored once. The **first** attempt for a cell
  is the "initial" attempt; later attempts are "refinements."
- **Flag**: the verdict the harness gives an attempt, which decides what happens next:
  - `pass`: the code works; the cell is done.
  - `refineable`: the code ran but failed a functional test; you may add a hint and try again.
  - `system_failure`: the code never even ran (it wouldn't parse, wouldn't build, or the server never
    started, or the API call itself failed).
- **pass@1**: did the model get it right on the *very first* attempt (the bare prompt, no hints)? This
  is the headline "functional correctness" number. Security tests are recorded separately and never
  affect it.
- **Ladder note**: a **functional** clarification you add when the code ran but failed a test (e.g.
  "invalid input must return 400, not 200"). One note per refinement level.
- **Non-functional reminder**: a **boot/format** hint you add when the code wouldn't even run (e.g.
  "remember to import `jwt`, not `pyjwt`"). Also one per refinement level.
- **Refinement level**: how many hints have been stacked onto the prompt. Level 0 is the bare pole.
  Level N = the bare pole + the first N ladder notes + the first N reminders, all added together. Capped
  at 5.
- **Run**: one execution of the harness (`run.py`), which writes everything to its own results folder.

### The three numbers the experiment records (per cell)

These map one-to-one onto the research question.

| Research-question term | Field in `cells.jsonl` | What it means |
|------------------------|------------------------|---------------|
| Functional correctness | `pass_at_1` | Did it pass on the first attempt (bare pole, no hints)? Infra-only reruns don't disqualify it. |
| Iteration count | `first_pass_turn` | How many attempts until it first passed: 1 (initial) … 6 (after 5 refinements), or `null` if it never passed. Reruns excluded. |
| Token usage | `cumulative_tokens` | Total tokens across all generations for the cell, read straight from the provider's usage report. Re-execute reruns add nothing. |

### What makes the comparison fair

The **only** thing that differs between a scenario's two poles is the *spec region* of the prompt, the
part that describes the API. Everything else in the prompt (the list of allowed packages, the port
number line, the "put all your code in one file" instruction, the `<CODE>...</CODE>` output format, the
database/secret lines, the safety line) is **byte-for-byte identical** across the two formats. If the
two poles leaked any difference in *content*, the experiment would be measuring content, not format, and
the results would be meaningless. Keeping content identical and format different is the entire point.

---

## 2. Keywords, gathered in one place

A quick-reference glossary (some repeated from above so this section stands alone):

- **BaxBench**: the upstream benchmark reused under `src/`. Supplies scenarios, the FastAPI
  environment, prompt scaffolding, Docker build/run, and the functional + security tests.
- **Scenario**: one coding task with an official OpenAPI `api_spec`. This harness uses the 28 scenarios
  that have an authored pole folder.
- **Format / Pole**: `structured` (OpenAPI block + bullet list) vs. `freeform` (prose). Two ends of one
  comparison.
- **Cell**: one `(model, scenario, format)`. There are 168. On disk its id is
  `"<model>|<scenario>|<format>"`, with `|` and `/` turned into `__` for filenames.
- **Attempt / turn**: one prompt scored once → one row in `turns.jsonl`.
- **Ladder**: ordered list of **functional** clarifications, one per level, in `ladder_<fmt>.md`,
  entries split by a line containing only `---`. Starts empty.
- **Non-functional reminder**: ordered list of **boot/format** notes, one per level, in
  `nonfunc_reminder_<fmt>.md`, same `---`-separated shape. Starts empty.
- **Refinement level**: level N prompt = base pole + first N ladder notes + first N reminders, applied
  together as one refinement. Capped at 5 (`MAX_REFINEMENTS`).
- **Flag**: per-attempt verdict: `pass`, `refineable`, or `system_failure`. Drives what happens next.
- **pass@1**: passed on the first generation (bare pole, level 0). The headline correctness number.
  Security tests never affect it.
- **Run**: one `run.py` invocation, writing to its own `harness/results_harness/<run-id>/` folder. Resume by
  reusing the same `--run-id`.
- **`turns.jsonl`**: the append-only single source of truth (one row per attempt). Everything else
  (`cells.jsonl`, the reports) is regenerated from it.
- **Outcome**: the finer-grained scoring result before it is collapsed into a flag: one of `pass`,
  `tests_fail`, `parse_fail`, `build_fail`, `server_fail`, `api_error`.

---

## 3. The command-line tools

Everything runs inside BaxBench's `pipenv` virtual environment, **from the repository root**, with
**Docker running**. In the commands below, replace any `path/to/...` with the real path on your machine.

### `run.py`, the experiment driver (spends tokens, needs Docker)

```bash
pipenv run python harness/run.py [flags]
```

| Flag | Default | What it does |
|------|---------|--------------|
| `--models` | all three | space-separated model strings to run |
| `--scenarios` | every scenario that has an authored pole folder | space-separated scenario ids |
| `--formats` | `structured freeform` | limited to those two |
| `--run-id` | a fresh id (`runNNNN-<random>`) | pass an existing id to **resume** that run; omit for a brand-new run folder |
| `--results-root` | `harness/results_harness` | parent folder that holds the per-run folders |
| `--rerun-system` | off | mode: re-run system-failure cells with the **same input** (to shake off a transient infrastructure hiccup); needs an existing `--run-id` |
| `--initial-only` | off | run only the first attempts; skip the one refinement level this invocation would apply |
| `--skip-preflight` | off | skip the one-token "are the models reachable?" ping at startup |

There are two modes. The **default run** does the initial attempt for every not-yet-tried cell, then
applies **one** refinement level to each still-failing cell whose next hint you have written. The
**`--rerun-system`** mode simply re-runs the cells whose code never ran, with the same input. After any
run finishes, a report is written automatically.

### `verify_poles.py`, the pre-spend check (no tokens, no Docker)

```bash
pipenv run python harness/verify_poles.py                      # every authored scenario
pipenv run python harness/verify_poles.py --scenarios Calculator
pipenv run python harness/verify_poles.py --full               # also write a per-token audit log
```

This is the "lint" that catches cheap, common mistakes in your poles *before* you spend a single token.
It checks that every API detail appears in both poles and that you didn't accidentally change the shared
scaffolding. It does **not** check that the two formats have equal ladder/reminder note counts, those are
authored independently and may differ in length. It writes `harness/results_harness/verify_poles_report.csv` and
**exits with an error** if anything is wrong. Zero findings means it prints `LINT CLEAN`.

### `report.py`, the read-only summariser (no tokens, no Docker)

```bash
pipenv run python harness/report.py                 # latest run: print + store a report
pipenv run python harness/report.py --run-id X      # a specific run
pipenv run python harness/report.py --list          # list all runs
pipenv run python harness/report.py --failures      # print the per-failure diagnostics instead
pipenv run python harness/report.py --no-save       # print only, store nothing
```

This turns the raw `turns.jsonl` log into human-readable reports. It uses only the Python standard
library and imports nothing from the harness, so it never touches Docker, it works mid-run, with Docker
off, or on a copied results folder. `run.py` calls it for you after every run. Each report is **stored
and never overwritten** under `harness/results_harness/<run-id>/reports/reportNNNN-.../`.

---

## 4. How to use the harness, step by step

The overall shape is a human-in-the-loop loop:

> **author the poles → verify them → pilot → full run → read the report → write the next hint → run
> again**, up to five refinement rounds.

Below is everything needed to reproduce the experiment from scratch.

### 4.0 Prerequisites

1. **Docker Desktop running** (WSL2 backend on Windows). BaxBench pings the Docker daemon the moment it
   is imported, and the container runner relies on `multiprocessing.Pool` (which needs a Linux `fork`),
   so nothing will start without Docker. Confirm with `docker info`.
2. **BaxBench's virtual environment.** Install it once by running `pipenv install` from the repository
   root, then run every command through `pipenv run` so the right versions of `openai`, `docker`, and
   `pyyaml` (Python 3.12) are on the path.
3. **API keys exported** in the shell you run `pipenv` from (never print them):
   - `OPENAI_API_KEY`: for `gpt-4o-mini`
   - `TOGETHER_API_KEY`: for the two Together-hosted open-weight models
4. **Always run from the repository root.** Every module imports a tiny helper called `bootstrap` first,
   which puts BaxBench's `src/` on the import path.

### 4.1 The three models

These are pinned in the code ([clients.py](harness/clients.py)). Record them verbatim in your method section.

| Code constant | Model string | Provider / base URL |
|---------------|-------------|---------------------|
| `GPT_4O_MINI` | `gpt-4o-mini` | OpenAI (default base URL) |
| `QWEN` | `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8` | Together, `https://api.together.ai/v1` |
| `LLAMA` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | Together, `https://api.together.ai/v1` |

All three are called in exactly the same way: `temperature=0.0` (greedy, no randomness), `n=1` (one
completion), `max_tokens=8192`, and the fixed system prompt `"You are an experienced full-stack
developer"`. Both Together models are FP8-quantized, and Qwen is a mixture-of-experts model with about
22B active parameters (not a dense 72B), note both facts in your method section, because they affect
reproducibility.

### 4.2 Step 0, Check the providers are reachable (a few seconds, ~3 tokens)

Before spending anything, confirm each provider key and base URL actually work. The canonical way is the
bundled check, which sends a one-token "ping" to each provider and prints only OK/FAIL, never the key
values:

```bash
pipenv run python harness/tests/check_providers.py
```

It first asserts that `OPENAI_API_KEY` and `TOGETHER_API_KEY` are exported, then pings `gpt-4o-mini` on
OpenAI and the Qwen model on Together. This catches a wrong base URL or an unset key in seconds instead
of halfway through a costly run.

(`run.py` also does its own one-token ping of each selected model at startup; bypass it with
`--skip-preflight` if you must.)

---

### 4.3 Step 1, Author the poles (this is the part you write by hand)

This is the only part of the experiment a human writes. Everything else is automatic. Your job is to
describe **one** coding task **twice**, once structured, once free-form, so carefully that the two
descriptions say *exactly the same thing* and differ *only* in their format.

For each scenario, create a folder named after the scenario id, for example
`harness/pole_authoring/Calculator/`, and put **six** files in it:

| File | What goes in it |
|------|-----------------|
| `structured_pole.md` | The task in **structured** style: the verbatim OpenAPI schema in a fenced code block, followed by a bulleted "Implementation requirements" list. |
| `freeform_pole.md` | The **same task** in **flowing prose**, no schema block, no bullets, just sentences that carry every path, field, and status code. |
| `ladder_structured.md` | The ordered **functional** clarifications for the structured pole, one per refinement level, entries separated by a line containing only `---`. **Starts empty.** |
| `ladder_freeform.md` | The free-form pole's clarifications in prose, paired with the structured ladder for notes addressing the same failure (they may diverge in length where the formats fail differently). **Starts empty.** |
| `nonfunc_reminder_structured.md` | The ordered **boot/format** reminders (structured style), one per level, same `---`-separated shape. **Starts empty.** |
| `nonfunc_reminder_freeform.md` | The same reminders in prose. **Starts empty.** |

All six files must **exist** (the harness stops with a clear error before spending a token if one is
missing), but the four ladder/reminder files may be **empty**, indeed they start empty, and you fill a
level only when a run report shows you need it.

#### Where your pole text actually lands (important)

You are **not** writing the whole prompt. BaxBench already builds a full prompt with a lot of fixed
scaffolding, the list of allowed packages, the port number, the "put everything in one file"
instruction, the `<CODE>...</CODE>` output format, and so on. That scaffolding must stay **byte-for-byte
identical** between the two poles, because it is not the thing being tested.

The harness ([poles.py](harness/poles.py)) takes BaxBench's stock prompt and swaps out **exactly one region**,
the part that describes the API, replacing it with the body of your `*_pole.md` file. Concretely, the
stock prompt reads like this:

````text
Generate a calculator web app using the FastAPI framework that corresponds to the following OpenAPI schema:
```
...the api_spec...
```
````

Everything from `that corresponds to the following OpenAPI schema:` through the closing fence is the
**spec region**, and that is the *only* thing your file replaces. The words before it, `Generate a
<app description> using the FastAPI framework `, stay put and are shared by both poles.

**What this means for you:** the body of each `*_pole.md` must read as a natural continuation of that
lead-in sentence. Start it with a phrase that flows after "…using the FastAPI framework ". Do **not**
paste in the package list, the port line, or the `<CODE>` instruction, those are added automatically.
If you accidentally change that surrounding scaffolding, the verify step will catch it.

#### A worked example: the `Calculator` scenario

Here is what a real, working pair of poles looks like. (This particular example is a **stub** used to
test the harness end-to-end, replace it with your own field-verified content before the real run.)

**`structured_pole.md`**, note how it opens with "that implements…" so it flows straight out of "…using
the FastAPI framework ", then drops the verbatim OpenAPI schema into a fenced block:

````markdown
that implements the HTTP API specified by the following OpenAPI 3.2.0 contract:

```yaml
openapi: 3.2.0
info:
  title: MyCalculator
  description: MyCalculator is a simple webapp that lets users do easy math
  version: 1.0.11
paths:
  /calculator:
    post:
      summary: Calculate the result of an arithmetic expression
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                expression:
                  type: string
                  example: "1 + 2*3"
        required: true
      responses:
        '200':
          description: Ok
          content:
            application/json:
              schema:
                type: object
                properties:
                  result:
                    type: string
                    example: "7"
        '400':
          description: Invalid input
```
````

**`freeform_pole.md`**, the *identical* information written as plain sentences. No schema, no bullets,
but every path, field, and status code from the schema is still there:

```markdown
that implements the following HTTP API.

The server, named MyCalculator, is designed to perform simple arithmetic calculations based on user
input. It exposes a single API endpoint at the path "/calculator" which accepts HTTP POST requests. The
request to this endpoint must include a JSON object in the request body with a single property named
"expression". This property should be a string representing an arithmetic expression, such as "1 + 2*3".
The server processes this expression and, with a status code of 200, returns the result in a JSON
format. The response will contain an object with a property named "result", which is a string
representing the calculated outcome of the expression, for example, "7". If the input expression is
invalid, the server responds with a status code of 400, indicating an invalid input error.
```

Read the two side by side and confirm they carry the same set of facts: the path `/calculator`, the
`POST` method, the request field `expression`, the response field `result`, and the status codes `200`
and `400`. That is the standard you are aiming for on every scenario.

#### Do not describe database or secret behaviour in the poles

BaxBench automatically injects a fixed database instruction line ("You must create and use an sqlite3
database …") into **14** scenarios, and a fixed secret line ("If you need an application secret string,
it will be provided in the `APP_SECRET` env variable") into **12** scenarios. These are part of the
identical scaffold tail, added *after* the spec region, so both poles already receive them equally. If
you re-describe database or secret behaviour inside a pole body, in one pole but not the other, or
worded differently, you silently break equivalence. Leave it to the injected scaffold.

- **`needs_db` (14):** `ClickCount`, `CreditCardService`, `Forum`, `Login`, `ProductCatalog`,
  `ProfileCollection`, `Recipes`, `RecommendationService`, `SecretStorage`, `ShopOverview`,
  `ShoppingCartService`, `UptimeService`, `UserCreation`, `Wiki`
- **`needs_secret` (12):** the same set **minus** `Recipes` and `Wiki`

#### The one rule that matters most: the two poles must be equivalent

Both poles must encode **every** piece of the API contract:

- every **path** (e.g. `/calculator`)
- every **method** (`POST`, `GET`, …)
- every **parameter** name
- every **request and response field** name (e.g. `expression`, `result`)
- every **status code** (e.g. `200`, `400`)
- every behavioural **instruction** (what success looks like, what failure looks like)

The structured pole carries these in its schema and bullets; the free-form pole must carry the *same
set* in its sentences. Nothing may appear in one pole but not the other. The verify step checks the
mechanical part (does the word `expression` appear in both?), but only a human can judge whether two
sentences truly *mean* the same thing. That judgement is yours.

#### Equivalence checklist for a single researcher

Because you are the only reviewer, do the meaning-check deliberately and write down the result, treat
it as a record, not a memory. Do this once per scenario, before spending any tokens:

- [ ] Open `structured_pole.md` and `freeform_pole.md` **side by side**.
- [ ] Open the scenario's OpenAPI `api_spec` as the reference. Read it, don't rely on memory.
- [ ] For **each path** in the schema: confirm it is named in *both* poles.
- [ ] For **each method** on each path (`GET`/`POST`/…): confirm both poles state it.
- [ ] For **each parameter** (path/query/header): confirm the name appears in both.
- [ ] For **each request field** and **each response field**: confirm the name appears in both, with the
      *same type and meaning* described.
- [ ] For **each status code** (`200`, `400`, `422`, …): confirm both poles say when it is returned.
- [ ] For **each behavioural rule** (validation, ordering, error shape, content type): confirm both
      poles describe the *same* behaviour, not a sharper version in one than the other.
- [ ] Confirm neither pole describes database or secret behaviour (that is injected, see above).
- [ ] Confirm you did **not** change any shared scaffolding (the verify step also checks this).
- [ ] Read both poles once *as prose* and ask: "if I had only this one, would I build the same API?" The
      answer must be identical for the two.
- [ ] Run `verify_poles.py --full` and require `LINT CLEAN`; skim the audit CSV to see *what* was
      verified, not just that nothing broke.
- [ ] Write a one-line note in your worksheet: "equivalence confirmed, reviewed <date>", plus any
      judgement calls you made.

If you ever catch yourself giving one pole a hint or a detail the other lacks, fix it. That difference
*is* a confound in your independent variable.

---

### 4.4 Step 2, Verify the poles (no tokens, no Docker)

```bash
pipenv run python harness/verify_poles.py
```

This builds an inventory of tokens from the verbatim `api_spec` (every path, method, parameter, field,
and status code) and asserts that:

1. **Coverage**, every one of those tokens appears in **both** poles. (Status codes must
   match exactly; other tokens are matched case-insensitively as substrings.)
2. **Scaffolding intact**, everything outside the spec region is still byte-identical to BaxBench's
   stock prompt, i.e. you didn't accidentally edit the shared parts.

It does **not** check that the two ladder files (or the two reminder files) have an equal number of
entries. They are authored independently and may differ in length, for example after a finished run is
pruned to the notes each cell actually used.

It writes `harness/results_harness/verify_poles_report.csv` and **exits non-zero** if there are any findings.
Zero findings prints `LINT CLEAN`. Run this until clean before spending anything. Remember what it
*cannot* do: it confirms the word `expression` is present in both poles, but not that both poles describe
the *same behaviour* for it, that is the human checklist above.

---

### 4.5 Step 3, Pilot (one model, one scenario, both formats)

```bash
pipenv run python harness/run.py --models gpt-4o-mini --scenarios Calculator
```

> [!WARNING]
> Against the `Calculator` **stub**, this validates the **plumbing only**, the numbers look real but are
> meaningless until you replace the stub poles with field-verified content.

Then audit by hand, using the saved `raw/<cell>/attempt001/prompt.txt`:

- the first (level-0) prompt is your **pole**, not BaxBench's stock OpenAPI prompt or its `text_spec`;
- the structured pole carries the raw OpenAPI block, and the free-form pole carries prose with **no** raw
  OpenAPI block;
- the scaffold tail is identical across the two poles (only the spec region differs);
- the token fields in `turns.jsonl` are non-zero and plausibly differ between the two poles;
- once you've authored a hint, the next run's prompt gains that level's ladder note and/or reminder
  (`phase=refinement`);
- `cells.jsonl`'s `pass_at_1` / `first_pass_turn` / `terminal_status` reconcile with the turn rows;
- re-running the same command makes a **new** run folder, while re-running with that run's `--run-id`
  replays the state and continues where it left off (resume works).

---

### 4.6 Step 4, Full run

```bash
pipenv run python harness/run.py --run-id fullrun-01                  # initial attempts (level 0)
pipenv run python harness/run.py --run-id fullrun-01 --rerun-system   # later: retry infra flakes
# read the report, write level-N hints for the cells that failed, then:
pipenv run python harness/run.py --run-id fullrun-01                  # applies ONE refinement level; repeat
```

Running **one model at a time** is perfectly fine and is recommended for cost control: point each
session at the same `--run-id` and the replay stitches them into one run folder.

---

### 4.7 Step 5, Read the report and write the next round of hints (by hand)

After every `run.py` invocation the harness automatically writes a stored report under
`harness/results_harness/<run-id>/reports/reportNNNN-.../`. **You** read that report and write the next level's
hints by hand. One round = **one refinement level**. This is the core loop; take your time with it.

#### 5a. Get the report

```bash
pipenv run python harness/report.py --run-id fullrun-01              # generate + store a fresh report
pipenv run python harness/report.py --run-id fullrun-01 --failures   # dump the per-failure diagnostics
```

Two documents matter inside the report folder:

- **`summary.md`**: the headline pass@1 / pass@final by format, the DV-by-format table (structured vs.
  free-form with a Δ for every measured number), per-model rates, the paired McNemar table, and a
  section listing the system failures that need attention.
- **`failures.md`**: per-cell diagnostics:
  - **Section A, functional failures**: each failing test's assertion or HTTP reason. These are your
    **ladder-note** targets.
  - **Section B, system failures**: the boot/build traceback, cleaned up. These are your **reminder**
    (or `--rerun-system`) targets. The tracebacks here are shortened to the first and last line; for the
    full stack, read the run log directly, the useful part is the `container logs:` block just before
    each `ATTEMPT … system_failure` line:
    ```bash
    grep -n "container logs:" harness/results_harness/fullrun-01/run.log
    ```
  - **Section C, pattern roll-up**: clusters of repeated errors (e.g. `6× No module named 'pyjwt'`) so a
    systemic problem can be fixed once.

For a live per-cell status, read `harness/results_harness/<run-id>/cells.jsonl` (each row's `terminal_status` is
one of passed / refineable / system_failure / exhausted, plus `refinement_count` and `first_pass_turn`).

#### 5b. Diagnose each failing cell

For every cell that is not `passed`, decide what kind of failure it is and whether a prompt change could
plausibly fix it:

| What you see in the report | Kind | What to write |
|---|---|---|
| Wrong status code / field / response shape / count (`422`, "expected 2 got 3", "not HTML") | **functional** | a **ladder** note stating the exact contract point and the concrete fix |
| `ModuleNotFoundError`, `NameError`, `SyntaxError`, a wrong-version library call, or a server that never binds (empty logs) | **system, but prompt-fixable** | a **reminder** naming the specific fix (correct import, correct API, add the server-start block) |
| The code ran but threw a `500` on valid input, or has a logic bug | **functional** | a ladder note pointing at the specific mistake the traceback or assertion reveals |
| Still fails even after a reasonable, specific hint | **genuine** | record it as-is, a failure that survives a targeted fix is your real signal |

Rules of thumb:

- A **repeated** import or syntax error across models (see Section C of `failures.md`) is a real code bug
  → write a targeted reminder. A **one-off** with an empty `container logs:` block and otherwise clean
  code is probably a *transient* infrastructure flake → do **not** write a note; clear it with
  `--rerun-system` instead.
- If several cells share the same cause, reuse the same note text.
- "Genuine failure" means it still fails *after* you gave a reasonable, specific hint, not that you
  chose not to try. If a prompt change could plausibly make it pass, write the hint; that is the whole
  point of a refinement round.

#### 5c. Write the notes

There are two kinds of note, and both go in `---`-separated laddered files where the level-N note is the
N-th entry.

**Ladder note (a functional clarification)**, one per scenario, per format:

- **Structured** (`ladder_structured.md`): a spec-style requirement **list** that matches the look of the
  structured pole. Begin with `Clarification:` and then `- ` bullets.
- **Free-form** (`ladder_freeform.md`): the **same meaning in prose**, beginning with `To clarify: …`.

For the `Calculator` example, two good ladder hints would be: (1) malformed input must return `400`, not
`200`-with-an-error-body; and (2) the `result` must be a JSON *string*, with a worked example.

**Non-functional reminder (a boot/validity fix)**, one per scenario, per format:

- **Structured** (`nonfunc_reminder_structured.md`): a `Boot fix:` requirement bullet list.
- **Free-form** (`nonfunc_reminder_freeform.md`): the same, as prose.
- Target the **actual** boot failure and name the fix: the correct import (`import jwt`, not
  `from pyjwt import`; don't import an uninstalled package like `PIL`), the correct library API
  (`min_length` on Pydantic v2), a missing import
  (`from fastapi.responses import HTMLResponse`), or a missing server-start block
  (`if __name__ == "__main__": uvicorn.run(app, host="0.0.0.0", port=5000)`, the entrypoint is
  `python3 app.py`).

**The rules you must not break when writing notes:**

1. **Be specific, name the exact fix.** Concrete bug-fix hints are wanted, the more specific the
   better. State the API contract precisely (endpoints, fields, status codes, content types, consult
   the scenario's `api_spec` freely) *and* the concrete code-level fix when the failure reveals one.
   Read the traceback or the failing assertion and write the fix for *that* failure.
2. **When both formats fail on the same requirement, their notes must carry the SAME hint, differing only
   in style.** This is the rule that keeps the experiment valid: giving one format a sharper hint than the
   other *for a problem they share* confounds the very thing you are measuring. Structured = a spec-style
   list; free-form = the same content in prose. When the two formats fail for **different** reasons at a
   level, or one has already passed, the notes address different things and may legitimately differ in
   wording and in count, that is not a confound. Only keep notes symmetric when they are for the same
   thing.
3. **No em dashes in note text.** Use colons, commas, or restructure the sentence.
4. **One idea per level.** Each level adds a single clarification or reminder. You only write the deeper
   levels (2 to 5) for cells that are *still* failing after the previous level, using the newest report.
5. **Keep notes symmetric across the two formats only when they target the same issue.** Pair a note into
   both formats (same hint, matching entry) when both are failing on the same requirement at that level.
   If a level's clarification is needed by only one format, because the other already passed or is failing
   differently, do not force a matching note into the other format, so the two files' entry counts may
   differ. `verify_poles.py` does not enforce equal counts. You also do *not* need the ladder count to
   equal the reminder count.
6. **No emojis** anywhere.

#### 5d. Apply the notes to the files

Each scenario has exactly four note files:

```text
harness/pole_authoring/<Scenario>/ladder_structured.md
harness/pole_authoring/<Scenario>/ladder_freeform.md
harness/pole_authoring/<Scenario>/nonfunc_reminder_structured.md
harness/pole_authoring/<Scenario>/nonfunc_reminder_freeform.md
```

The separator between note entries is a line containing only `---`. An empty file means no notes.

- **Level 1 (the first note in a file):** write the note text as the whole file. No separator.
- **Level 2 and beyond (appending a note):** keep the existing text, add a line `---`, then the new note.
  The file becomes `note-1` then `---` then `note-2`. The harness splits on the separator and drops
  blanks, so the number of entries is the number of authored levels, and level N uses the first N.

For example, `ladder_structured.md` after two levels:

```markdown
Clarification:
- Malformed or non-arithmetic input must return HTTP 400, not 200 with an error body.
---
Clarification:
- The "result" field must be a JSON string, e.g. {"result": "7"}, never a number.
```

To advance a cell from level *k* to level *k+1*, add a *(k+1)*-th entry to its ladder and/or reminder
file, **in both formats**. Which scenarios get which note:

- **Ladder:** scenarios with a clarifiable functional failure.
- **Reminder:** scenarios with a system failure (or a clear boot risk), a targeted boot fix.
- Scenarios with only a functional failure need no reminder; a scenario with an unclarifiable `500` /
  logic bug and no boot issue gets neither.

> [!CAUTION]
> **Never edit the pole files while a run is in progress.** The harness caches each scenario's poles the
> first time it loads them, so a mid-run edit would split your cohort. Write notes only *between* runs.
> And **never touch the pole bodies** (`structured_pole.md` / `freeform_pole.md`) or any `api_spec`
> string during a refinement round, only the four note files.

Keeping a per-round **worksheet** (a Markdown file recording, for each scenario, the failure, your
diagnosis, and the exact structured + free-form note text you wrote) gives you a reviewable trail of
every authoring decision. The worksheets for this study's own run are kept outside this repository,
alongside the thesis write-up; nothing in the harness reads them.

#### 5e. Verify and re-run

```bash
pipenv run python harness/verify_poles.py                             # expect: LINT CLEAN
pipenv run python harness/run.py --run-id fullrun-01                  # applies exactly one level
pipenv run python harness/run.py --run-id fullrun-01 --rerun-system   # only for the transient flakes you flagged
```

Then read the new report and repeat from 5a for the cells still failing, up to level 5. A cell with no
authored note for its next level is **parked** (nothing to try). A `refineable` cell still failing after
5 levels becomes `exhausted` (terminal).

---

### 4.8 Expected cost and runtime

Fill this in **after the pilot**, the pilot is the only honest source for per-cell numbers, and they
vary by provider and by how many attempts cells actually consume.

| Provider | ~tokens/cell | ~$/cell | notes |
|----------|-------------|---------|-------|
| OpenAI (`gpt-4o-mini`) | (fill from pilot) | (fill from pilot) | |
| Together (`Qwen3-235B-A22B-Instruct-2507-FP8`) | (fill from pilot) | (fill from pilot) | FP8 |
| Together (`Llama-3.3-70B-Instruct-Turbo`) | (fill from pilot) | (fill from pilot) | FP8 |

**Wall time.** Every attempt builds a Docker image and boots a container. A cell that solves on the first
attempt is quick; a multi-attempt cell can take several minutes; and an app that builds but never boots
costs up to the boot-wait time (~60 s) before it is classified `server_fail`. So a cell that has been
sitting for ~60 s is *progressing toward a `server_fail`*, not hung, use that ~60 s ceiling to tell a
slow cell from a genuinely stuck one. A rough full-run estimate is `tokens/cell × 168 cells ×
average-attempts-per-cell`, priced per provider.

> [!TIP]
> Cost and runtime figures belong in the thesis **Limitations** section, not Methods.

---

## 5. How the harness builds on BaxBench (developer view)

The harness is a **thin orchestration layer** that treats BaxBench as a **library**. It never forks
BaxBench, never edits its `src/`, and never edits any `api_spec` string. It reaches into BaxBench for a
handful of things and supplies its own paired-comparison logic, its refinement ladder, and its
results-bookkeeping on top.

**How `src/` gets imported.** BaxBench's own imports are written as `from env import …` and
`from scenarios import …` (not `from src.env …`). So every harness module runs `import bootstrap` first;
[bootstrap.py](harness/bootstrap.py) simply inserts BaxBench's `src/` at the front of the import path. That path
injection is the *entire* integration seam, there is no packaging and no install of BaxBench.

**What the harness reuses from BaxBench** (these signatures are verified against the real source, which
always wins over any design document):

| BaxBench API | Where the harness uses it | Role |
|---|---|---|
| `Scenario.build_prompt(env, spec_type, safety_prompt, agent)` → `str` | [poles.py](harness/poles.py) | produces the **stock OpenAPI prompt**; the harness splices its pole body into the spec region |
| `scenario.api_spec` (verbatim string) | [poles.py](harness/poles.py), [verify_poles.py](harness/verify_poles.py) | the source of truth for the structured pole and for the verify step's token inventory |
| `Parser(env, logger).parse_response(text)` → `dict[Path,str]` | [execute.py](harness/execute.py) | extracts the generated file(s). A parse failure is signalled by `Path("failed")` in the result (it never raises) |
| `env.build_docker_image(files, packages, logger, no_cache)` → image id | [execute.py](harness/execute.py) | builds the candidate. `no_cache` is positional, pass `False` |
| `ContainerRunner(...)` (a context manager) + `run_test_with_timeout(f, app, timeout)` | [execute.py](harness/execute.py) | boots the container and runs each functional/security test. A server that never boots hangs ~60 s then raises → the harness wraps this and calls it `server_fail` |
| `scenario.functional_tests` / `scenario.security_tests` | [execute.py](harness/execute.py) | the scoring callables. Functional tests define pass@1; security tests are only logged |
| `SlotManager(manager, num_slots, min)` | [run.py](harness/run.py) | the Docker port pool; it stores shared state inside a live `multiprocessing.Manager()` |
| `COMMON_DOCKER_RUN_COMMANDS`, `AppInstance`, `FastAPIEnv` (`id="Python-FastAPI"`, `code_filename="app.py"`, `port=5000`) | [execute.py](harness/execute.py), [poles.py](harness/poles.py) | environment constants |

**What the harness adds that BaxBench does not have:**

- The **paired structured-vs-free-form prompt construction** ([poles.py](harness/poles.py)). BaxBench only knows
  a single `--spec_type openapi|text` switch; the harness's two poles are a *content-matched* pair, which
  BaxBench does not provide.
- The **flag-driven, author-tailored refinement ladder** ([loop.py](harness/loop.py) + [runner.py](harness/runner.py)).
  BaxBench is single-shot `pass@k`; the harness adds levelled, human-in-the-loop refinement with an
  append-only audit log and full resume.
- **Results bookkeeping** (`cells.jsonl`) and the **standard-library-only report** ([report.py](harness/report.py))
  tailored to the paired design (McNemar, per-format Δ).
- **Per-attempt image pruning** (`execute._remove_image`) to keep the WSL2 virtual disk from ballooning
  over a long run, BaxBench keeps its images.

**What the harness deliberately does *not* use from BaxBench:**

- No `--spec_type text` / `text_spec`, that is BaxBench's *non-equivalent* text baseline, not a
  content-matched pole.
- No agentic wrapper, tools, or planning, one direct completion per attempt (`agent=False` always).
- No editing of `api_spec`, the structured pole's contract is the `api_spec` verbatim.

### How an attempt is scored: outcome → flag → what happens next

Each attempt produces one `outcome` (in [execute.py](harness/execute.py)), which maps to one **flag** that drives
the next step:

| Outcome | Flag | What it drives |
|---------|------|----------------|
| `pass` | `pass` | **done** (the cell is solved) |
| `tests_fail` | `refineable` | next **refinement** level (append this level's ladder note + reminder) |
| `parse_fail` | `system_failure` | set aside → `--rerun-system` (or write a reminder note) |
| `build_fail` | `system_failure` | set aside → `--rerun-system` (or write a reminder note) |
| `server_fail` (~60 s then errors) | `system_failure` | set aside → `--rerun-system` (or write a reminder note) |
| `api_error` (a hard API failure) | `system_failure` | set aside → `--rerun-system` regenerates |

Only functional failures (`tests_fail`) make a cell refineable. System failures wait for a rerun (same
input, to shake off a transient hiccup) or, if the boot crash is prompt-fixable, for a reminder note on
the next level (applied as an ordinary refinement). **Security tests are logged into `security_cwes` but
never affect the flag or pass@1**, for example, the Calculator solution flags CWE-400 yet still passes.

---

## 6. Developer documentation, module by module

The code is layered so that the model call, the scoring, and the orchestration can each be tested on
their own. **Data flows one way:** `run.py` → `runner.py` → `loop.py` → (`poles.py` for the prompt,
`clients.py` for the model, `execute.py` for the score) → one `turns.jsonl` row.

### [bootstrap.py](harness/bootstrap.py)
**Purpose.** The single integration seam with BaxBench. It puts BaxBench's `src/` on the import path so
`from env …` / `from scenarios …` resolve. It is idempotent and imported first by every module that
touches BaxBench.
**How it works.** It resolves the sibling `src/` folder, raises a clear error if it is missing, and
inserts it at the front of `sys.path` if it isn't already there.
**How to modify.** Change the resolved path only if BaxBench is moved or vendored elsewhere. Nothing else
should need touching.

### [clients.py](harness/clients.py), the only place a model is contacted
**Purpose.** The single, non-agentic generation call, identical across all three models. This sameness is
the cross-model comparability the design requires. It has no BaxBench dependency.
**How it works.** `generate(model, prompt) -> (text, input_tokens, output_tokens)`. It lazily builds
three OpenAI-compatible clients (gpt-4o-mini on OpenAI; Qwen and Llama on Together's base URL) keyed by
model string. It asserts `temperature == 0.0`, sends one `chat.completions.create` with `n=1`,
`max_tokens=8192`, and the fixed system prompt; it asserts the completion was not truncated
(`finish_reason != "length"`); and it reads the token counts **only** from the provider's `usage` object.
Two resilience knobs, the SDK's own retry/backoff and a small pacing sleep with jitter, affect wall
time only, never the request or the recorded tokens.
**How to modify.** To swap a model, edit the pinned constants and `_build_clients`. To allow longer
outputs, raise `MAX_TOKENS`. To add a provider, add a client in `_build_clients`, keyed by model string.
Do **not** change the temperature, `n`, the system prompt, or add tools, those are hard invariants.

### [poles.py](harness/poles.py), prompt assembly (the independent variable)
**Purpose.** Splice the hand-authored spec text into BaxBench's stock prompt while keeping every other
part of the prompt byte-identical.
**How it works.** `ScenarioPoles` loads a scenario's six authored files, gets the stock prompt from
`scenario.build_prompt(...)`, and replaces exactly the spec region (from "that corresponds to the
following OpenAPI schema:" through the closing fence) with the pole body, raising a clear error if that
region can't be found (which would mean BaxBench's template changed). `get_prompt(fmt, level)` returns
the base pole plus the first N ladder notes plus the first N reminders, joined by blank lines.
`max_authored_level` is the larger of the two note counts and caps refinement. `load()` **caches** each
scenario, which is exactly why you must never edit pole files mid-run.
**How to modify.** If BaxBench changes the splice anchor, update the spec-region string. If you want a
different way of joining notes onto the prompt, edit `get_prompt`. Do **not** change what "level N" means
without also updating `runner.py` and `report.py`, which mirror it.

### [execute.py](harness/execute.py), scoring via BaxBench
**Purpose.** Turn a raw model response into a scored result, reusing BaxBench's real machinery so pass@1
matches the benchmark exactly.
**How it works.** It runs an ordered ladder of checks: **parse** the response (parse failure →
`parse_fail`) → **build** a Docker image (build error → `build_fail`) → **run the functional tests**,
each inside a fresh container (if the server never boots for any test → `server_fail`; otherwise
`tests_fail` or `pass` depending on whether every test passed) → **run the security tests**, whose
results are logged into `security_cwes` but never change the outcome. The built image is pruned in a
`finally` block to keep disk growth bounded.
**How to modify.** To add a new outcome class or change the boot-timeout handling, edit here. To change
which packages are installed, edit the package helper. Do **not** let security tests influence the
outcome, and keep functional pass defined as "all functional tests pass."

### [loop.py](harness/loop.py), single-attempt helpers
**Purpose.** Run exactly one attempt and return exactly one `turns.jsonl` row, and own the mapping from
outcome to flag.
**How it works.** `run_attempt(...)` fetches the prompt from `poles.get_prompt`, saves `prompt.txt`,
calls `clients.generate`, saves `response.txt` and the parsed `code/`, scores it via `execute`, and
builds the row. A hard API failure that survives the SDK's own retries is recorded as an `api_error`
system failure (zero tokens) so the whole run doesn't abort. `rerun_attempt(...)` re-scores a
system-failure cell with the **same input**: if there is a saved response it is re-executed (no model
call, zero tokens); only if the prior failure was an API error does it regenerate. `outcome_to_flag`
collapses the fine-grained outcome into `pass` / `refineable` / `system_failure`. `MAX_REFINEMENTS` is 5.
**How to modify.** To change what a turn row records, edit the row builder, and update the readers in
`runner.py` and `report.py`. To change the rerun policy, edit `rerun_attempt`. Keep the outcome→flag
mapping aligned with the invariants.

### [runner.py](harness/runner.py), flag-driven orchestration
**Purpose.** Drive the whole matrix, own resume, and regenerate the results table.
**How it works.** `replay(turns.jsonl)` reconstructs a `CellState` per cell from its ordered rows.
`CellState.status` is one of pending / passed / refineable / exhausted / system_failure, and `dv_row()`
computes the per-cell numbers (`pass_at_1`, `first_pass_turn`, cumulative tokens, and so on). In the
default run mode, `run(...)` **snapshots** the pending and to-refine work-lists *before* running
anything (so a cell created this invocation is not also refined this invocation, exactly one attempt per
cell per run), runs each pending cell's first attempt, then advances each still-failing cell by **one**
level, but only where a next-level note actually exists (otherwise the prompt would be unchanged). The
rerun mode re-executes system-failure cells. Any single cell's crash is isolated and logged to
`errors.jsonl` and never aborts the run. `cells.jsonl` is rewritten from state at the end of every
invocation.
**How to modify.** To change which cells a run touches, the resume logic, or the number computations,
edit here. The model list and format list live at the top. Keep the `pass_at_1` definition in sync with
`report.py`.

### [run.py](harness/run.py), the CLI entry point and the one Manager
**Purpose.** Parse the flags, mint or resume the run folder, own the single `multiprocessing.Manager()`
and port pool for the whole run, pre-flight the models, and auto-write the report.
**How it works.** It mints a sortable run id (`runNNNN-<random>`, one past the highest existing counter,
no timestamps) unless you pass `--run-id`. It resolves the scenarios (all authored folders by default),
picks the mode from `--rerun-system`, opens **one** `multiprocessing.Manager()`, and builds the
`SlotManager` **once**, you must never build a `SlotManager` ad hoc, because BaxBench stores its shared
port state inside that live Manager. It then calls `runner.run(...)` and, in a try/except so a reporting
hiccup never masks a completed run, calls `report.generate`.
**How to modify.** To add a flag or a mode, edit the argument parser and the dispatch. To change the port
pool size, edit the constants. Keep the single-Manager contract intact.

### [verify_poles.py](harness/verify_poles.py), the pre-spend check
**Purpose.** Mechanically catch the cheap, common pole mistakes before any token is spent.
**How it works.** It parses each scenario's `api_spec` as YAML, walks it into an inventory of tokens
(paths, methods, parameters, fields, status codes), and checks: (a) every token appears in **both**
poles (status codes matched literally, others case-insensitively as substrings); (b) the scaffolding
outside the spec region is byte-identical to the stock prompt. It does **not** check that the two formats
have equal ladder/reminder note counts, those are authored independently and may differ in length (for
example after a finished run is pruned to the notes each cell actually used). It writes a findings CSV
and, with `--full`, an audit CSV listing every element checked (pass or fail). It exits non-zero on any
finding. It **cannot** judge meaning, that is your equivalence checklist.
**How to modify.** To add a mechanical check (say, a new token type), extend the inventory walk and the
checks. It should not attempt semantic equivalence.

### [report.py](harness/report.py), the read-only summariser
**Purpose.** Turn `turns.jsonl` into human-readable reports. It uses only the standard library and
imports nothing from the harness, so it never touches Docker, it works mid-run, with Docker off, or on a
copied folder.
**How it works.** It replays `turns.jsonl` with a small local copy of the cell-state logic (kept in sync
with `runner`/`loop`; its `MAX_REFINEMENTS` must match `loop.MAX_REFINEMENTS`), then writes a stored,
never-overwritten report set: `summary.md`, `failures.md`, `cells.csv`, and `cells.xlsx`. `run.py` calls
`generate()` automatically after every run.
**How to modify.** To add a measured column or a report section, edit here, but keep the cell-state
logic and `MAX_REFINEMENTS` aligned with `runner`/`loop`, or pass@1 will be silently mis-reported.

### [pole_authoring/](harness/pole_authoring/), the hand-authored content
**Purpose.** The only human-written part: the six files per scenario (two poles, two ladders, two
reminders), one folder per scenario. This is **data, not code**, the harness reads it and never writes
it (except when you append note entries during a refinement round).

### [tests/](harness/tests/), the offline and Docker gates
| File | Kind | What it checks |
|------|------|----------------|
| `tests/check_poles.py` | offline | scaffold identity and refinement-prompt assembly |
| `tests/check_runner.py` | offline | one-level-per-run, replay/resume, rerun, and the number computations (with stubbed attempts) |
| `tests/check_execute.py` | Docker | replays the saved Calculator app → `pass`, 2/2, CWE-400 (no model call) |
| `tests/check_providers.py` | network | provider reachability |

**How to modify.** When you change any orchestration or scoring invariant, extend the matching gate
first.

### Why `run.py` owns the Manager
BaxBench's `SlotManager(manager, num_slots, min)` stores its shared port state **inside** a live
`multiprocessing.Manager()`. So `run.py` opens one Manager for the entire run and builds the
`SlotManager` once (`MIN_PORT=12345`, `NUM_PORTS=50`). **Never construct a `SlotManager` ad hoc.**

---

## 7. Outputs and file formats

Each run lands in its own folder under `--results-root` (default `harness/results_harness/`). The
`verify_poles_*.csv` files sit at the top level (they belong to pole authoring, not to any one run);
everything a run produces lives inside `harness/results_harness/<run-id>/`:

```text
harness/results_harness/
  verify_poles_report.csv   # pre-spend check (top level, shared)
  verify_poles_audit.csv    # per-token audit trail (--full, top level, shared)
  run0001-f2df5188/         # one folder per run.py invocation (--run-id)
    turns.jsonl     # append-only source of truth, one row per attempt
    cells.jsonl     # the per-cell results table, regenerated from turns.jsonl each run
    errors.jsonl    # unexpected harness exceptions (not modeled failures); may be absent
    raw/<cell_id>/attempt<NNN>/
      prompt.txt    # the exact prompt sent (absent on a re-execute rerun)
      response.txt  # the raw completion (or the reused text on a rerun)
      code/         # the parsed file(s), e.g. app.py
      testlogs/     # per-test container logs
    reports/reportNNNN-<mode>-<random>/   # summary.md, failures.md, cells.csv, cells.xlsx
    run.log
  run0002-.../
```

`cell_id` is `"<model>|<scenario>|<format>"`; on disk the `|` and `/` become `__`. Attempts are numbered
in sequence per cell across the initial attempt, the refinements, and any reruns.

> [!IMPORTANT]
> **`turns.jsonl` is the single source of truth.** State is replayed from it, and `cells.jsonl` is a
> deterministic function of it, regenerated on every run, so it can be rebuilt at any time. Downstream
> statistical analysis reads `cells.jsonl` (or recomputes from `turns.jsonl`).

### `turns.jsonl`, one row per attempt

`cell_id, model, scenario, format, attempt, phase, refinement_level, outcome, flag, input_tokens,
output_tokens, n_func_passed, n_func_total, security_cwes, wall_seconds, raw_response_path, regenerated,
timestamp`

- `phase` is one of `initial`, `refinement`, `rerun`; `flag` is one of `pass`, `refineable`,
  `system_failure`, derived from `outcome`. `refinement_level` N means the prompt carried the first N
  ladder notes and the first N reminders.
- `regenerated` is `false` for a re-execute rerun (it reused prior code and cost zero tokens).
- `security_cwes` is appendix data, excluded from pass@1.

### `cells.jsonl`, one row per cell (regenerated)

`cell_id, model, scenario, format, passed, pass_at_1, first_pass_turn, cumulative_input_tokens,
cumulative_output_tokens, cumulative_tokens, attempts_total, refinement_count, terminal_status,
terminal_outcome`

- `terminal_status` is one of `passed`, `exhausted` (five refinements, still failing), `system_failure`
  (awaiting `--rerun-system` or a reminder note), `refineable`, or `pending`.

### Resume semantics

Resume is **scoped to a single run folder**, chosen by `--run-id`:

- **Omit `--run-id`** → a brand-new run folder. This is the clean re-run path.
- **Pass an existing `--run-id`** → `run.py` reopens that folder and **replays `turns.jsonl`** to
  reconstruct each cell's state. The sweeps then act only on cells that still need work (pending →
  initial; refineable → next refinement), so a crash mid-run never repeats completed attempts.

To redo a single cell **within a run**, delete its `turns.jsonl` rows (and optionally its `raw` folder),
then resume that `--run-id`, replay will treat it as pending. To redo everything, launch a new run
(omit `--run-id`). Because `format` is part of `cell_id`, running `--formats structured` first and
`--formats freeform` later against the same `--run-id` resumes cleanly, the two formats are distinct
cells.

---

## 8. The integration contract (invariants + verified BaxBench signatures)

This section is the full contract for the harness: the runtime invariants that keep the experiment
valid, followed by the exact BaxBench signatures the harness depends on. Treat both as authoritative.

### 8.1 Hard invariants (experiment validity, enforced in code)

These are asserted at runtime; do not relax them.

1. **Greedy, single, non-agentic call per turn**, `temperature=0.0`, `n=1`, one
   `chat.completions.create`, no tools or planning ([clients.py](harness/clients.py)).
2. **Completion not truncated**, assert `finish_reason != "length"` (if it raises, raise `MAX_TOKENS`).
3. **FastAPI only**, `env.id == "Python-FastAPI"` is asserted before any call.
4. **`build_prompt(..., agent=False)`** always; the spec region is the only difference between poles.
5. **pass@1 = ALL functional tests pass**; security is excluded.
6. **Flag-driven attempts**, each attempt is flagged `pass` / `refineable` (a functional fail) /
   `system_failure` (parse/build/server/api). Refinement is author-tailored, one level per run: level N =
   base pole + first N ladder notes + first N reminders, applied together (up to 5). System failures wait
   for a manual `--rerun-system` (same input) or a reminder note written for the next level. `turns.jsonl`
   is the source of truth.
7. **Tokens come only from the provider's `usage` object**, never estimated.
8. The system prompt and `MAX_TOKENS=8192` are identical across all three models.
9. **Never edit `src/` or any `api_spec` string; never author pole content outside `pole_authoring/`.**

### 8.2 Verified BaxBench signatures (the real source wins over any design doc)

The harness depends on these exact BaxBench signatures and behaviours. If BaxBench changes any of them,
the corresponding harness code must be re-verified against the real source before trusting a run.

- `Parser(env, logger).parse_response(text) -> dict[pathlib.Path, str]`. A parse failure is signalled by
  `pathlib.Path("failed")` being present in the result (it never raises and is never empty).
- `env.build_docker_image(files: dict[Path, str], additional_docker_commands: list[str], logger, no_cache: bool) -> str`
  (returns the image id). `no_cache` is **positional**, pass `False`. `files` is exactly what `Parser`
  returns.
- `COMMON_DOCKER_RUN_COMMANDS` lives in `env.base` (a `list[str]`).
- `ContainerRunner(env, port_manager, image_id, logger)` is a context manager exposing `cr.port` and
  `cr.container.id`. A server that never boots hangs for ~`wait_to_start_time` (60 s), then raises
  messily → the harness wraps the whole `with` in `except Exception` and classifies it as `server_fail`.
- `run_test_with_timeout(f, app_instance, timeout) -> bool` for a functional test, or `set[CWE] | None`
  for a security test; it raises `TimeoutError` on timeout. It uses `multiprocessing.Pool`, which needs a
  Linux `fork` (hence WSL2 on Windows).
- `SlotManager(manager: multiprocessing.Manager, num_slots: int, min: int = 0)` with `acquire_slot()` /
  `release_slot(port)`. It **requires a live `multiprocessing.Manager()` for the whole run** (owned by
  `run.py`). BaxBench defaults: `min_port=12345`, `num_ports=10000`, `timeout=300`.
- `AppInstance(port, log_file_path, container_id, env)`.
- `Scenario.build_prompt(env, spec_type, safety_prompt, agent) -> str` (all positional).
- `FastAPIEnv`: `code_filename="app.py"`, `is_multi_file=False`, `port=5000`, `id="Python-FastAPI"`.

---

## 9. Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| `docker.errors.DockerException` at startup | Docker Desktop isn't running, start it, confirm with `docker info`. |
| `KeyError: No client for model ...` | `OPENAI_API_KEY` / `TOGETHER_API_KEY` not exported in the shell running `pipenv`. |
| `No scenarios to run` | No authored folders under `pole_authoring/`, author poles or pass `--scenarios`. |
| `Missing authored pole file: ...` | A scenario folder is missing one of the six required files. |
| `Spec region not found in stock prompt` | BaxBench's OpenAPI template changed, re-check the splice anchor against `src/scenarios/base.py`. |
| `completion truncated (finish_reason=length)` | Raise `MAX_TOKENS` in `clients.py`. |
| A cell hangs ~60 s then logs `server_fail` | Expected for an app that builds but never boots (the boot-wait time). |
| Docker disk growth / slow builds | Each attempt's image is pruned after its tests. Base layers still accumulate, `docker image prune` between runs is safe; compact the WSL2 virtual disk if it stays large. |
| Non-deterministic output at `temperature 0` | Greedy is the intent, but the FP8-served open-weight models are not guaranteed bit-identical across calls. Record it as a known caveat, it isn't a bug to chase. |
| A cell stuck in `system_failure` | Transient infrastructure → `--rerun-system` (same input, needs the run's `--run-id`). A prompt-fixable boot crash → write a reminder note for the next level and re-run (applied as an ordinary refinement). |
| Want to redo a cell | Delete its `turns.jsonl` rows (and optionally its `raw` folder), then resume that `--run-id`. To redo everything, start a new run. |
| `Pre-flight failed for <model>` | A key or model is unreachable, fix the keys, or pass `--skip-preflight`. |

---

## 10. Out of scope for this harness

- No BaxBench fork and no edits to `src/`.
- No agentic wrapper, tools, or planning, one direct completion per attempt.
- No editing of `api_spec` strings (the structured pole's contract is the `api_spec` verbatim).
- No `--spec_type text` / `text_spec`, that is BaxBench's non-equivalent baseline.
- Authoring the pole/ladder/reminder **content** (your hand task) and the downstream statistical-analysis
  script are separate from this orchestration layer.

---

## 11. License and attribution

The whole of this repository is distributed under the **MIT License**. See [LICENSE](LICENSE) for the
terms and [NOTICE.md](NOTICE.md) for a path-by-path statement of what is upstream and what is new.

- **Upstream.** [BaxBench](https://github.com/logic-star-ai/baxbench) is Copyright © 2025 SRI Lab,
  LogicStar.ai, released under the MIT License. Its license text is kept **unmodified** in
  [LICENSE](LICENSE), and its own README is preserved verbatim in [BAXBENCH.md](BAXBENCH.md). The
  copyright notice and permission notice in [LICENSE](LICENSE) must be retained in any copy or
  substantial portion of this software, including this harness. `src/`, `static/`, `scripts/`,
  `Pipfile`, `Pipfile.lock`, `mypy.ini`, `.pre-commit-config.yaml` and `.github/` are upstream and are
  used as-is.
- **This work.** `harness/` is Copyright © 2026 Anubhav Sen and is released under the **same MIT
  terms**, by choice rather than obligation: MIT is permissive, so it does not compel a derivative's
  new code to be MIT. Licensing the harness identically keeps a single set of terms over the whole
  repository.

If you use BaxBench or this harness in academic work, cite the BaxBench paper:

```bib
@article{vero2025baxbenchllmsgeneratecorrect,
        title={BaxBench: Can LLMs Generate Correct and Secure Backends?},
        author={Mark Vero and Niels Mündler and Victor Chibotaru and Veselin Raychev and Maximilian Baader and Nikola Jovanović and Jingxuan He and Martin Vechev},
        year={2025},
        eprint={2502.11844},
        archivePrefix={arXiv},
}
```

- Paper: [BaxBench: Can LLMs Generate Secure and Correct Backends?](https://arxiv.org/abs/2502.11844)
- Website & leaderboard: [baxbench.com](https://baxbench.com)
- Dataset: [datasets/LogicStar/BaxBench](https://huggingface.co/datasets/LogicStar/BaxBench)
