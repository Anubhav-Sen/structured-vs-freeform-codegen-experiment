# harness/

The experiment harness for the [Structured vs. Free-Form Requirement Harness](../README.md) study.
**Its full documentation is the repository's front page: [../README.md](../README.md).**

> This branch (`main`) has the harness code and authored poles but not run output. The full
> `fullrun-01` results (`results_harness/`) are on the `experiment-results` branch.

| | |
|:--|:--|
| [run.py](run.py) | the experiment driver (spends tokens, needs Docker) |
| [verify_poles.py](verify_poles.py) | the pre-spend lint on the authored poles (no tokens, no Docker) |
| [report.py](report.py) | the read-only summariser (no tokens, no Docker) |
| [poles.py](poles.py) | prompt assembly: splices a pole into BaxBench's stock prompt |
| [clients.py](clients.py) | the single, non-agentic model call |
| [execute.py](execute.py) | scoring: parse, build, boot, run the tests |
| [loop.py](loop.py) · [runner.py](runner.py) | one attempt, and the flag-driven orchestration over all cells |
| [bootstrap.py](bootstrap.py) | the one integration seam: puts BaxBench's `../src` on the import path |
| [pole_authoring/](pole_authoring/) | the hand-authored pole content ([authoring guide](pole_authoring/README.md)) |
| [tests/](tests/) | the offline, Docker, and network gates |
| [CLAUDE.md](CLAUDE.md) | the invariants and verified BaxBench signatures, condensed |

Always run from the **repository root** so `../src` lands on `sys.path`:

```bash
pipenv run python harness/run.py --models gpt-4o-mini --scenarios Calculator
```
