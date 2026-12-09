# All experiments

Author: Libor "Burny" Burian (Hypercurious Lab). Every experiment is listed here with its question, setup and status; each has its own folder with `experiment.md` and `learnings.md`. Cross-cutting learnings: [learnings.md](learnings.md). Planned experiments and decision rules: [../planned-runs.md](../planned-runs.md). Nothing in this project trains a model or uses a GPU.

## Runs (model API calls)

<!-- BEGIN GENERATED:run-overview -->
| Run | Folder | Date (UTC) | Items | Status | Models queried | Never reached | Unparsable item answers |
|---|---|---|---|---|---|---|---|
| R1 | pilot | 2026-04-12 17:38 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R2 | pilot-rerun | 2026-04-12 17:56 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R3 | full-exact9 | 2026-04-12 18:22 | full | partial | 5 of 9 | z-ai/glm-5.1, qwen/qwen3-max-thinking, mistralai/mistral-large-2512, x-ai/grok-4.20 | 240 / 600 |
<!-- END GENERATED:run-overview -->

| ID | Question | Differs from the previous run by | Report |
|---|---|---|---|
| R1 `pilot` | Does the harness work; is there a persona contrast on a 10-item sample? | first run | [pilot/](pilot/experiment.md) |
| R2 `pilot-rerun` | Does a repeat with a new API key give the same answers? | API key only | [pilot-rerun/](pilot-rerun/experiment.md) |
| R3 `full-exact9` | Full AQ-10 and adult AQ for an exact 9-model set; totals vs human norms | full instruments, chunked adult AQ, exact ids, DeepSeek V3.2 Speciale, Grok added | [full-exact9-partial/](full-exact9-partial/experiment.md) |

## Offline analyses (no API calls)

| ID | Question | Report |
|---|---|---|
| A1–A8 | How much of each score is persona, format failure, chance, yes-saying or run-to-run noise? Can every number be regenerated? | [rescoring-and-baselines/](rescoring-and-baselines/experiment.md) |

## Key terms

| Term | Meaning here |
|---|---|
| Cell | One model × condition in one run |
| Valid-only score | points ÷ parsed items (primary metric) |
| Coverage, reportable | parsed ÷ requested items; reportable if ≥ 0.8, otherwise N/A |
| Legacy score | points ÷ requested items (invalid = 0); April 2026 metric |
| Test-retest | the same requests repeated (R1 vs R2) |
| Context ablation | the same items asked in different requests (R1/R2 vs R3; within R3) |
| Exploratory | analysed after the data existed; R1–R3 all are |

Full glossary with plain-language explanations: [../../docs/glossary.md](../../docs/glossary.md).
