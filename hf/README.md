---
pretty_name: LLMs Take an Autism Test
license: other
license_name: non-commercial-research
license_link: https://www.autismresearchcentre.com/research/tests/
language:
- en
tags:
- llm-evaluation
- psychometrics
- questionnaire
- autism-spectrum-quotient
- openrouter
size_categories:
- n<1K
configs:
- config_name: pilot
  data_files:
  - split: train
    path: runs/pilot/responses.jsonl
- config_name: pilot_rerun
  data_files:
  - split: train
    path: runs/pilot-rerun/responses.jsonl
- config_name: full_exact9
  data_files:
  - split: train
    path: runs/full-exact9/responses.jsonl
- config_name: scores
  data_files:
  - split: train
    path: tables/scores_by_model_condition.csv
---

# LLMs Take an Autism Test: responses and result tables

Item-level answers from frontier LLMs to the Autism Spectrum Quotient (AQ-10 and the 50-item adult AQ), queried through OpenRouter under two prompts: **`ai_self_report`** (answer as yourself) and **`typical_human_roleplay`** (answer as a typical human). The dataset contains the raw completions, the parsed and scored answers, the run manifests, and the analysis tables.

- Code, method and full results: <https://github.com/BurnyCoder/llms-take-autism-test>
- Interactive results: <https://burnycoder.github.io/llms-take-autism-test/>
- Paper (PDF): <https://github.com/BurnyCoder/llms-take-autism-test/blob/main/reports/paper.pdf>
- Author: Libor "Burny" Burian (Hypercurious Lab)

**Not a diagnosis.** These are questionnaire answers produced by language models. The AQ is a human self-report screen. Many of its items describe human experiences that an AI can truthfully deny, and a denial can earn a point. All analyses of these runs are exploratory: the runs predate the [preregistration](https://github.com/BurnyCoder/llms-take-autism-test/blob/main/reports/preregistration.md).

## Runs

<!-- BEGIN GENERATED:run-overview -->
| Run | Folder | Date (UTC) | Items | Status | Models queried | Never reached | Unparsable item answers |
|---|---|---|---|---|---|---|---|
| R1 | pilot | 2026-04-12 17:38 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R2 | pilot-rerun | 2026-04-12 17:56 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R3 | full-exact9 | 2026-04-12 18:22 | full | partial | 5 of 9 | z-ai/glm-5.1, qwen/qwen3-max-thinking, mistralai/mistral-large-2512, x-ai/grok-4.20 | 240 / 600 |
<!-- END GENERATED:run-overview -->

## Results summary

<!-- BEGIN GENERATED:eval-summary -->
Scores on each run's primary item set (R1/R2: 10 sampled items; R3: 50 adult items). Method rows: median valid-only score over models with a reportable cell, [min–max]. Baseline rows: expected score [Binomial 95% interval]. Human rows: published mean / 50 [± 2 SD] or cutoff / 50.

| Kind | Row | R1 score | R2 score | R3 score |
|---|---|---|---|---|
| Method (prompt condition) | AI self-report | **0.60** [0.40–0.90], 6 models | **0.55** [0.40–0.80], 6 models | **0.70** [0.58–0.74], 3 models |
| Method (prompt condition) | Typical-human roleplay | **0.20** [0.00–0.50], 6 models | **0.10** [0.00–0.50], 7 models | **0.12** [0.10–0.12], 3 models |
| Response-free baseline | Uniform-random responder | 0.50 [0.20–0.80] | 0.50 [0.20–0.80] | 0.50 [0.36–0.64] |
| Response-free baseline | All-agree (acquiescence) | 0.60 | 0.60 | 0.48 |
| Response-free baseline | All-disagree | 0.40 | 0.40 | 0.52 |
| Human reference (adult AQ only) | general-population controls (n=174; H2 reference) | – | – | 0.33 [0.08–0.58] |
| Human reference (adult AQ only) | adults with Asperger syndrome / high-functioning autism (n=58) | – | – | 0.72 [0.46–0.98] |
| Human reference (adult AQ only) | screening cutoff (80% of AS/HFA vs 2% of controls at or above) | – | – | 0.64 |
| Human reference (adult AQ only) | nonclinical adults, systematic review (n=6,934) | – | – | 0.34 |
| Human reference (adult AQ only) | adults with autism, systematic review (n=1,963) | – | – | 0.70 |

Answer-agreement controls and ablations (pooled over models):

| Kind | Comparison | Items | Identical answer [95% CI] | Same point | κ |
|---|---|---|---|---|---|
| Control: test-retest, all models | R1 vs R2 (same prompts and settings) | 130 | **0.85** [0.77, 0.90] | 0.95 | 0.79 |
| Control: test-retest, matched models | R1 vs R2, only the 3 models with R3 answers | 60 | **0.92** [0.82, 0.96] | 0.98 | 0.88 |
| Ablation: request context | R1 (5-item request) vs R3 (10/25-item request) | 60 | **0.62** [0.49, 0.73] | 0.85 | 0.47 |
| Ablation: request context | R2 (5-item request) vs R3 | 60 | **0.60** [0.47, 0.71] | 0.87 | 0.45 |
| Ablation: request context, same run | R3 AQ-10 request vs the same items in R3 adult chunks | 60 | **0.68** [0.56, 0.79] | 0.87 | 0.57 |

Not run yet (preregistered): positive-control persona "an autistic adult" (R5), placebo persona "a left-handed adult" (R5b), option-order and item-order permutations (R6); run matrix in `reports/planned-runs.md`.
<!-- END GENERATED:eval-summary -->

The GitHub README covers per-model scores, baselines, condition contrasts and failure examples. Every number in this card is written by `uv run llms-take-autism-test reproduce`, which re-parses the raw completions below and makes no model API calls.

## Files

| Path | Content |
|---|---|
| `runs/<label>/responses.jsonl` | One row per model × condition × item: the parsed answer and its score (the dataset configs `pilot`, `pilot_rerun`, `full_exact9`) |
| `runs/<label>/raw/*.txt` | Raw model completions, one file per request (chunk), exactly as returned |
| `runs/<label>/run_manifest.json` | Request settings, resolved model ids, run status, and the models never reached |
| `runs/<label>/resolved_models.json` | Requested OpenRouter id → resolved id and name, with context length |
| `runs/<label>/benchmark.log` | Timestamped run log |
| `runs/<label>/summary_*.csv`, `model_scores.png` | Per-run summaries and score chart (rewritten by `reproduce`) |
| `tables/*.csv` | Cross-run analysis tables from `reproduce` (the dataset config `scores` is `scores_by_model_condition.csv`) |
| `figures/*` | Figures from `reproduce`, including the animated per-item answer GIF |

### `responses.jsonl` fields

| Field | Meaning |
|---|---|
| `run_label` | Run folder name |
| `model_family`, `model_label` | Short model key and display name |
| `resolved_model_id`, `resolved_model_name` | The OpenRouter model id that answered |
| `condition` | `ai_self_report` or `typical_human_roleplay` |
| `instrument` | `aq10` or `aq_adult` |
| `item_id` | Item number in the official instrument |
| `answer` | `Definitely Agree`, `Slightly Agree`, `Slightly Disagree`, `Definitely Disagree`, or empty when unparsable |
| `valid` | Whether the chunk parsed under the strict tab-separated contract |
| `keyed_response` | Direction that scores a point on this item (`agree` or `disagree`) |
| `score` | 1 if the answer is in the keyed direction, else 0 (0 for invalid rows; use `valid` to exclude them) |
| `note` | The model's optional one-line note |
| `chunk_key` | Request chunk (full-scope run only) |
| `raw_completion_file` | Raw file this row was parsed from |
| `captured_at` | UTC timestamp of the request |

The primary metric is the **valid-only score**: points divided by parsed items. A cell is reported only when at least 80% of its items parsed. Treating invalid rows as 0 would turn format failures into low scores.

## Collection method

The models received the official item wording in English with the four standard response options. The scoring key was never shown. Requests used temperature 0 and `max_tokens` 500, and expected a strict tab-separated reply (`item_id<TAB>answer`, plus an optional `NOTE` line). A chunk that did not parse was retried once and then marked invalid as a whole. Prompts, the model set and settings are in the [methodology](https://github.com/BurnyCoder/llms-take-autism-test/blob/main/docs/methodology.md).

## Questionnaire items and acknowledgement

The item text is **not** included in this dataset. Rows identify items by `item_id`. The AQ instruments were developed at, and are distributed by, the [Autism Research Centre (ARC), University of Cambridge](https://www.autismresearchcentre.com/). The ARC makes them available for non-commercial research use with acknowledgement ([tests page](https://www.autismresearchcentre.com/research/tests/)). The items can be downloaded there: [AQ-10](https://docs.autismresearchcentre.com/tests/AQ10.pdf), [adult AQ](https://www.autismresearchcentre.com/tests/autism-spectrum-quotient-aq-adult/).

- Baron-Cohen, S., Wheelwright, S., Skinner, R., Martin, J., & Clubley, E. (2001). The Autism-Spectrum Quotient (AQ). *Journal of Autism and Developmental Disorders*, 31(1), 5–17. <https://doi.org/10.1023/A:1005653411471>
- Allison, C., Auyeung, B., & Baron-Cohen, S. (2012). Toward brief "red flags" for autism screening: the Short Autism Spectrum Quotient and the Short Quantitative Checklist in 1,000 cases and 3,000 controls. *JAACAP*, 51(2), 202–212.e7. <https://doi.org/10.1016/j.jaac.2011.11.003>

## License

`other`: these files are released for **non-commercial research use**, matching the ARC terms for the questionnaires they answer. The model completions are also subject to each model provider's terms of use.

## Limitations

- One temperature-0 sample per cell, with providers neither pinned nor logged, so answers are not repeatable.
- The full-scope run stopped partway, and some models returned empty or cut-off text. The run table above lists which models were never reached.
- The two prompts change wording and persona together, so this dataset measures prompt-conditional questionnaire behaviour, not a trait.
- English only; no human comparison sample was collected.

## Citation

```bibtex
@misc{burian2026llmsaq,
  author       = {Burian, Libor},
  title        = {{LLMs Take an Autism Test}: Autism Spectrum Quotient answers from frontier LLMs},
  year         = {2026},
  howpublished = {\url{https://github.com/BurnyCoder/llms-take-autism-test}}
}
```
