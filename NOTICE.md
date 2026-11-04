# Notice, attribution, and provenance

This repository is distributed under the **MIT License**. The license text lives in [LICENSE](LICENSE)
and is kept **byte-for-byte as received from upstream**.

**Contents:** [Upstream work](#upstream-work) · [New work](#new-work-in-this-repository) ·
[What MIT requires](#what-mit-requires-of-you-if-you-copy-this) ·
[Trademarks and naming](#trademarks-and-naming) · [Citation](#citation)

---

## Upstream work

This repository is a derivative of **BaxBench**.

| | |
|:--|:--|
| **Project** | BaxBench |
| **Upstream repository** | https://github.com/logic-star-ai/baxbench |
| **Copyright** | © 2025 SRI Lab, LogicStar.ai |
| **License** | MIT, see [LICENSE](LICENSE), unmodified |
| **Version this work builds on** | release `v1.0.0` (13.09.2025) |
| **Paper** | [BaxBench: Can LLMs Generate Secure and Correct Backends?](https://arxiv.org/abs/2502.11844) |
| **Website** | [baxbench.com](https://baxbench.com) |

BaxBench's own README is preserved verbatim in [BAXBENCH.md](BAXBENCH.md). It was moved there from the
repository root to make room for this study's README; its contents were not edited.

This repository's git history retains the full upstream commit history, so the provenance of every
upstream file is verifiable with `git log -- <path>`.

### Which paths are upstream

Used **as received, unmodified**:

```text
src/                      the benchmark itself: scenarios, environments, prompts, tests, exploits
static/baxbench_icon.png  BaxBench's logo asset
scripts/                  upstream's mypy runner
Pipfile, Pipfile.lock     upstream's dependency pins
mypy.ini                  upstream's type-check config
.pre-commit-config.yaml   upstream's pre-commit hooks
.gitignore                upstream's ignore rules
.github/workflows/        upstream's CI
BAXBENCH.md               upstream's README, verbatim (moved from ./README.md)
LICENSE                   upstream's MIT license, verbatim
```

> [!NOTE]
> The harness reuses BaxBench as a **library**: it imports from `src/` and never forks it, never edits
> it, and never edits any `api_spec` string. This is enforced as a hard invariant of the experiment,
> see [Section 8.1](README.md#81-hard-invariants-experiment-validity-enforced-in-code) of the README.

---

## New work in this repository

```text
harness/                  the experiment harness (orchestration, pole authoring, run results)
README.md                 this study's README
NOTICE.md                 this file
```

Copyright © 2026 Anubhav Sen, CODE University of Applied Sciences, Berlin.

Released under the **same MIT terms** as the upstream work. This is a choice, not an obligation: the
MIT License is permissive and does not require a derivative's new code to carry the same license.
Licensing the harness identically keeps one set of terms over the whole repository, which is simpler
for anyone reproducing the study.

---

## What MIT requires of you, if you copy this

> [!IMPORTANT]
> Retain the copyright notice and the permission notice from [LICENSE](LICENSE) in any copy or
> substantial portion of the software, including the harness.

That is the whole of the obligation. The software is provided "as is", without warranty.

---

## Trademarks and naming

"BaxBench" is the name of the upstream project and is used here only to identify and attribute it.
This repository is **not** BaxBench, is not endorsed by or affiliated with SRI Lab or LogicStar.ai, and
is not a redistribution of BaxBench under its own name. The MIT License grants rights in the software,
not in names or logos.

---

## Citation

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
