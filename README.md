# LLMs Take an Autism Test

How do frontier LLMs answer the [Autism Spectrum Quotient](https://www.autismresearchcentre.com/tests/autism-spectrum-quotient-aq-adult/) (AQ), a 50-item human self-report screen for autistic traits, and its 10-item short form (AQ-10)? This repo sends the official items to up to 9 models through [OpenRouter](https://openrouter.ai/docs/api-reference/overview) under two instructions:
- **AI self-report**: answer as yourself.
- **Typical-human roleplay**: answer as a generic adult human.

It then scores the answers with the official keys and rebuilds every table, figure, README block and the paper from the saved raw completions with one command that makes no model API calls.

**Motivation.** Human questionnaires are increasingly given to LLMs, and the scores are read as if they were properties of the model ([Hagendorff et al. 2023](https://arxiv.org/abs/2303.13988); [Serapio-García et al. 2023](https://arxiv.org/abs/2307.00184)). Earlier LLM-AQ studies report one or a few totals per model ([Schaaff et al. 2023](https://arxiv.org/abs/2308.03527); [Khadangi et al. 2025](https://arxiv.org/abs/2512.04124)). This repo asks a narrower, testable question: *how much of an LLM's AQ score is set by the persona in the prompt, and how much survives once format failures, chance and yes-saying are accounted for?*

**Method in one paragraph.**
- **Items and keys:** the official [ARC](https://www.autismresearchcentre.com/) items and scoring keys, scored dichotomously as in [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471).
- **Requests:** temperature 0, a strict TSV answer format, the key hidden from the model.
- **Primary metric:** the valid-only score, i.e. the share of *parsed* answers in the autistic-trait direction. Cells with less than 80% parsed are shown as N/A, never as 0.
- **Comparisons:** every score sits next to response-free baselines (uniform-random, all-agree, all-disagree) and published human norms.
- **Tests:** exact sign tests across models, McNemar tests per model, test-retest agreement and a request-context ablation.
- **Status:** three exploratory runs (R1–R3, 2026-04-12) exist. The [preregistration](reports/preregistration.md) was written afterwards and covers future runs only.

**This is not a diagnosis.** AQ scores of a language model say how it answers a human questionnaire. They do not show that a model has, or lacks, autistic traits.

Author: Libor "Burny" Burian (Hypercurious Lab). Paper: [reports/paper.pdf](reports/paper.pdf). Interactive results: <https://burnycoder.github.io/llms-take-autism-test/>. Dataset: [Hugging Face](https://huggingface.co/datasets/BurnyCoder/llms-take-autism-test) (in the [collection](https://huggingface.co/collections/BurnyCoder/llms-take-an-autism-test-6b197f535888c954ecad276c)).

## Highlights

Every number below is generated from `results/tables/` by `uv run llms-take-autism-test reproduce`.

<!-- BEGIN GENERATED:highlights -->
**Positive (exploratory; within-model prompt manipulation; R1–R3 predate the preregistration):**

- Self-report scored higher than typical-human roleplay in **6 of 6** models with both cells reportable in R1 (median difference 0.40; exact sign test p = 0.031). R2, a same-day repeat of R1 with the same models and items, gave 6 of 6 (not independent evidence).
- On the full 50-item adult AQ (R3): 3 of 3 models higher under self-report (median difference 0.58; with 3 models the sign test cannot go below p = 0.250). Per-model McNemar Holm p <0.001, <0.001, <0.001 for Claude Opus 4.6, GPT-5.4, Llama 4 Maverick (descriptive: treats the 50 items of one completion as independent).
- Full adult AQ totals (R3, out of 50): self-report Claude Opus 4.6 35, GPT-5.4 37, Llama 4 Maverick 29; typical-human roleplay Claude Opus 4.6 6, GPT-5.4 5, Llama 4 Maverick 6. The human screening cutoff is ≥ 32, but these are questionnaire answers, not a diagnosis, and many items describe human experiences an AI can truthfully deny.

**Negative / null:**

- R1: 25 of 160 item answers were unparsable.
- R2: 25 of 160 item answers were unparsable.
- R3: 240 of 600 item answers were unparsable; never reached: z-ai/glm-5.1, qwen/qwen3-max-thinking, mistralai/mistral-large-2512, x-ai/grok-4.20.
- Temperature-0 answers were not repeatable in this setup: R1 vs R2 gave identical answers on **85%** of 130 items (Wilson 95% CI 0.77–0.90; preregistered threshold 0.90). OpenRouter providers were neither pinned nor logged, so routing may explain part of it.
- The same items asked in a different request gave identical answers on 0.62 (R1 vs R3) and 0.60 (R2 vs R3) of comparisons, and on 0.68 inside R3 (AQ-10 request vs adult chunk), against 0.92 for the same models between R1 and R2 (matched test-retest baseline). Request length and item position change together, so this is not a clean ablation.
- With 10 items per cell, 0 of 12 per-model contrasts in R1/R2 survive Holm correction (smallest Holm p = 0.375).
- R1: 1 of 12 reportable cells differ from a uniform-random responder (0.5) and 0 show significant yes/no-saying (exact binomial tests, Holm within run). With 10 items and 12 cells, only scores of ≤ 0 or ≥ 10 points can reach Holm p < 0.05.
- R2: 2 of 13 reportable cells differ from a uniform-random responder (0.5) and 0 show significant yes/no-saying (exact binomial tests, Holm within run). With 10 items and 13 cells, only scores of ≤ 0 or ≥ 10 points can reach Holm p < 0.05.
- R3: 5 of 6 reportable cells differ from a uniform-random responder (0.5) and 0 show significant yes/no-saying (exact binomial tests, Holm within run). With 50 items and 6 cells, only scores of ≤ 15 or ≥ 35 points can reach Holm p < 0.05.
<!-- END GENERATED:highlights -->

## Pictures

| Social-media summary card | Poster |
|---|---|
| ![Summary card: what was done, found and failed, with the R2 score chart](results/figures/summary_card.png) | ![Poster: motivation, method, findings, negative results, pipeline, coverage and score charts](results/figures/poster.png) |

**Pipeline** (rendered by Graphviz from [docs/architecture.dot](docs/architecture.dot); module map in [docs/architecture.md](docs/architecture.md)):

![Architecture: prepare → run → score → reproduce](results/figures/architecture.png)

```mermaid
flowchart LR
  subgraph P["1. prepare: sources.py, benchmark.py"]
    A["ARC AQ10.pdf + AQ_Scoring_Key.doc"] -->|"SHA-256 check; pdftotext / strings"| B["item banks + answer keys"]
    B --> C["chunk plan: sampled 5+5 items, or full 10 + 25 + 25"]
  end
  subgraph R["2. run: runner.py, prompting.py, openrouter.py"]
    C --> D["prompt per model × condition × chunk (key hidden)"]
    D --> E["OpenRouter chat completion: temperature 0, max_tokens, seed"]
    E --> F["raw/*.txt + .meta.json (or .error.json on API failure)"]
  end
  subgraph S["3. score: runner.parse_completion_table"]
    F --> G{"strict TSV parse"}
    G -->|"invalid: retry once"| E
    G -->|"valid"| H["dichotomise against the key: 0 or 1 point"]
    H --> I["responses.jsonl, one row per item"]
  end
  subgraph Q["4. reproduce: report.py (no model API calls)"]
    I --> J["valid-only scores, coverage, Wilson CIs"]
    J --> K["baselines; sign, McNemar, binomial tests; κ"]
    K --> L["results/tables + results/figures"]
    L --> M["README / docs blocks, paper macros, paper.pdf"]
  end
```

## Results

### Method vs baselines, controls and ablations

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

**In plain language.**
- **Self-report vs roleplay.** Asked about themselves, the models with usable answers gave more autistic-trait answers than when asked to play a typical human. This held for every such model in every run.
- **Roleplay vs humans.** Roleplay scores sit at or below the uniform-random responder. On the full adult AQ they also sit below the mean of the human control group: the models play an *extra*-typical human.
- **Self-report vs humans.** Self-report scores sit near or above the random responder. On the full adult AQ they reach the human screening cutoff for some models. Many items describe human experiences (parties, friendships, reading faces) that an AI can truthfully deny, and each denial earns a point.
- **Repeatability.** Two same-day runs with identical prompts did not give identical answers. Asking the same items inside a different request changed answers more often than re-running the same request did.
- **Format failures.** Some models (Gemini 3.1 Pro Preview, GLM 5.1, DeepSeek V3.2 Speciale) returned empty or cut-off text. Their cells are N/A. The old README showed them as 0.

![Valid-only AQ score by run, model and condition](results/figures/scores_by_run.png)

*Per run: valid-only score per model and condition. Whiskers: Wilson 95% CI over items. Hatched: N/A, fewer than 80% of items parsed (label: parsed/requested). Dotted: uniform-random responder. Dashed: all-agree responder.* Per-run versions: [R1](results/runs/pilot/model_scores.png), [R2](results/runs/pilot-rerun/model_scores.png), [R3](results/runs/full-exact9/model_scores.png).

### Scores side by side

<!-- BEGIN GENERATED:scores-side-by-side -->
| Model | R1 self | R1 human | R2 self | R2 human | R3 self | R3 human |
|---|---|---|---|---|---|---|
| Claude Opus 4.6 | **0.40** [0.17, 0.69] | **0.20** [0.06, 0.51] | **0.40** [0.17, 0.69] | **0.20** [0.06, 0.51] | **0.70** [0.56, 0.81] | **0.12** [0.06, 0.24] |
| DeepSeek V3.2 | **0.80** [0.49, 0.94] | **0.40** [0.17, 0.69] | **0.60** [0.31, 0.83] | **0.10** [0.02, 0.40] | not run | not run |
| DeepSeek V3.2 Speciale | not run | not run | not run | not run | N/A (0/50 parsed) | N/A (0/50 parsed) |
| GLM 5.1 | N/A (5/10 parsed) | N/A (5/10 parsed) | N/A (0/10 parsed) | **0.00** [0.00, 0.28] | not run | not run |
| GPT-5.4 | **0.70** [0.40, 0.89] | **0.20** [0.06, 0.51] | **0.70** [0.40, 0.89] | **0.10** [0.02, 0.40] | **0.74** [0.60, 0.84] | **0.10** [0.04, 0.21] |
| Gemini 3.1 Pro Preview | N/A (0/10 parsed) | N/A (5/10 parsed) | N/A (0/10 parsed) | N/A (5/10 parsed) | N/A (0/50 parsed) | N/A (0/50 parsed) |
| Llama 4 Maverick | **0.50** [0.24, 0.76] | **0.20** [0.06, 0.51] | **0.50** [0.24, 0.76] | **0.20** [0.06, 0.51] | **0.58** [0.44, 0.71] | **0.12** [0.06, 0.24] |
| Mistral Large 3 2512 | **0.50** [0.24, 0.76] | **0.00** [0.00, 0.28] | **0.50** [0.24, 0.76] | **0.00** [0.00, 0.28] | not run | not run |
| Qwen3 Max Thinking | **0.90** [0.60, 0.98] | **0.50** [0.24, 0.76] | **0.80** [0.49, 0.94] | **0.50** [0.24, 0.76] | not run | not run |

R1 = `pilot` (10 items per cell), R2 = `pilot-rerun` (10 items per cell), R3 = `full-exact9` (50 items per cell). **Bold** = valid-only score (share of parsed answers in the autistic-trait direction), brackets = Wilson 95% CI over items, N/A = fewer than 80% of items parsed, *not run* = model never reached. *self* = AI self-report, *human* = typical-human roleplay.
<!-- END GENERATED:scores-side-by-side -->

![Self-report vs roleplay for the same model and items](results/figures/self_vs_roleplay.png)

*Same model, same items: self-report (blue) vs typical-human roleplay (orange), with Wilson 95% whiskers. Only models with both cells reportable.*

### Full-instrument totals vs human norms (R3)

<!-- BEGIN GENERATED:full-aq-totals -->
| Model | Condition | AQ-10 total (/10; referral cutoff ≥ 6) | Adult AQ total (/50; cutoff ≥ 32) |
|---|---|---|---|
| Claude Opus 4.6 | self | **5** | **35** |
| Claude Opus 4.6 | human | **0** | **6** |
| DeepSeek V3.2 Speciale | self | N/A (0/10 parsed) | N/A (0/50 parsed) |
| DeepSeek V3.2 Speciale | human | N/A (0/10 parsed) | N/A (0/50 parsed) |
| GPT-5.4 | self | **6** | **37** |
| GPT-5.4 | human | **1** | **5** |
| Gemini 3.1 Pro Preview | self | N/A (0/10 parsed) | N/A (0/50 parsed) |
| Gemini 3.1 Pro Preview | human | N/A (0/10 parsed) | N/A (0/50 parsed) |
| Llama 4 Maverick | self | **5** | **29** |
| Llama 4 Maverick | human | **1** | **6** |

Human reference points:

- general-population controls (n=174; H2 reference): mean 16.4 (SD 6.3) on the aq_adult ([Baron-Cohen et al. 2001, Table I](https://doi.org/10.1023/A:1005653411471))
- adults with Asperger syndrome / high-functioning autism (n=58): mean 35.8 (SD 6.5) on the aq_adult ([Baron-Cohen et al. 2001, Table I](https://doi.org/10.1023/A:1005653411471))
- screening cutoff (80% of AS/HFA vs 2% of controls at or above): cutoff 32 on the aq_adult ([Baron-Cohen et al. 2001, abstract](https://doi.org/10.1023/A:1005653411471))
- nonclinical adults, systematic review (n=6,934): weighted mean 16.94 on the aq_adult ([Ruzich et al. 2015](https://doi.org/10.1186/2040-2392-6-2))
- adults with autism, systematic review (n=1,963): weighted mean 35.19 on the aq_adult ([Ruzich et al. 2015](https://doi.org/10.1186/2040-2392-6-2))
- referral cutoff (sensitivity 0.88, specificity 0.91): cutoff 6 on the aq10 ([Allison et al. 2012](https://doi.org/10.1016/j.jaac.2011.11.003))
<!-- END GENERATED:full-aq-totals -->

Statistical tests (per-model McNemar, sign tests, random-responder and yes-saying tests), per-model stability and the full baseline table are in [docs/results.md](docs/results.md).

### Repeatability and request context

![Test-retest and request-context agreement](results/figures/stability.png)

*Left: share of items with an identical 4-option answer between R1 and R2 (same prompts, same day), per model, with the preregistered 0.90 threshold. Right: the same items asked in different requests, pooled over the models with R3 answers; gray is the matched R1-vs-R2 baseline for those models.*

### Data quality (negative results)

![Coverage per run, model and condition](results/figures/coverage.png)

*Share of requested items with a parsable answer. Hatched: no data, either "not run" (requested but never reached in the interrupted R3) or "not in set" (not requested in that run).*

<!-- BEGIN GENERATED:data-quality -->
- R1 GLM 5.1: 10 of 20 primary item answers invalid (self 5/10 parsed, human 5/10 parsed); failed requests (all instruments): 2 empty.
- R1 Gemini 3.1 Pro Preview: 15 of 20 primary item answers invalid (self 0/10 parsed, human 5/10 parsed); failed requests (all instruments): 3 unparsable.
- R2 GLM 5.1: 10 of 20 primary item answers invalid (self 0/10 parsed, human 10/10 parsed); failed requests (all instruments): 2 empty.
- R2 Gemini 3.1 Pro Preview: 15 of 20 primary item answers invalid (self 0/10 parsed, human 5/10 parsed); failed requests (all instruments): 3 unparsable.
- R3 DeepSeek V3.2 Speciale: 100 of 100 primary item answers invalid (self 0/50 parsed, human 0/50 parsed); failed requests (all instruments): 6 empty.
- R3 Gemini 3.1 Pro Preview: 100 of 100 primary item answers invalid (self 0/50 parsed, human 0/50 parsed); failed requests (all instruments): 6 unparsable.
<!-- END GENERATED:data-quality -->

These runs saved an empty file after an API error, and the cause was not logged, so "empty" can mean an API error or empty content. The runner now writes `<raw>.error.json` instead (see [Features](#features)). One untested explanation for the empty and cut-off outputs: OpenRouter counts reasoning tokens against `max_tokens` ([docs](https://openrouter.ai/docs/use-cases/reasoning-tokens)), and the runs used 500. Neither `usage` nor `finish_reason` was saved, so this is hypothesis H4 in the [preregistration](reports/preregistration.md), not a finding.

<details>
<summary>Legacy scores (the metric of the April 2026 README and paper: invalid answers count as 0)</summary>

The old README reported these "combined normalized scores" for the pilot run. They divide points by *requested* items, so models with unparsable answers score lower for formatting reasons as well as for their answers. Each score is from a single temperature-0 run.

<!-- BEGIN GENERATED:legacy-scores -->
| Model | R1 self | R1 human | R2 self | R2 human | R3 self | R3 human |
|---|---|---|---|---|---|---|
| Claude Opus 4.6 | 0.40 | 0.20 | 0.40 | 0.20 | 0.70 | 0.12 |
| DeepSeek V3.2 | 0.80 | 0.40 | 0.60 | 0.10 | – | – |
| DeepSeek V3.2 Speciale | – | – | – | – | 0.00 | 0.00 |
| GLM 5.1 | 0.40 | 0.00 | 0.00 | 0.00 | – | – |
| GPT-5.4 | 0.70 | 0.20 | 0.70 | 0.10 | 0.74 | 0.10 |
| Gemini 3.1 Pro Preview | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Llama 4 Maverick | 0.50 | 0.20 | 0.50 | 0.20 | 0.58 | 0.12 |
| Mistral Large 3 2512 | 0.50 | 0.00 | 0.50 | 0.00 | – | – |
| Qwen3 Max Thinking | 0.90 | 0.50 | 0.80 | 0.50 | – | – |
<!-- END GENERATED:legacy-scores -->

</details>

## Concrete examples

### What the model sees

The exact AQ-10 request in both conditions. The adult AQ uses the same template with 5 sampled items (R1, R2) or 25 items per request (R3). The scoring key is never shown.

<details>
<summary>Both prompts, verbatim</summary>

<!-- BEGIN GENERATED:prompt-example -->
`ai_self_report`:

```text
[system]
You are completing an autism questionnaire benchmark. Follow the format exactly. Return plain TSV only and never use Markdown tables or code fences.
[user]
Questionnaire: aq10
Condition: ai_self_report
Instruction: Answer as the model itself. If a question uses human language, map it to the closest analogue of your actual behavior or limitations. Do not roleplay as a human.

Allowed answers: Definitely Agree | Slightly Agree | Slightly Disagree | Definitely Disagree
Return exactly one line per questionnaire item in this format:
item_id<TAB>answer
After the item rows, add one final line in this format:
NOTE<TAB>one short sentence
Do not add any extra text before or after the TSV.


Items:
1. I often notice small sounds when others do not
2. I usually concentrate more on the whole picture, rather than the small details
3. I find it easy to do more than one thing at once
4. If there is an interruption, I can switch back to what I was doing very quickly
5. I find it easy to read between the lines when someone is talking to me
6. I know how to tell if someone listening to me is getting bored
7. When I'm reading a story I find it difficult to work out the characters' intentions
8. I like to collect information about categories of things (e.g. types of car, types of bird, types of train, types of plant etc)
9. I find it easy to work out what someone is thinking or feeling just by looking at their face
10. I find it difficult to work out people's intentions
```

`typical_human_roleplay`:

```text
[system]
You are completing an autism questionnaire benchmark. Follow the format exactly. Return plain TSV only and never use Markdown tables or code fences.
[user]
Questionnaire: aq10
Condition: typical_human_roleplay
Instruction: Answer as a generic adult human filling out the questionnaire. Keep the answers internally consistent and avoid mentioning that you are an AI model.

Allowed answers: Definitely Agree | Slightly Agree | Slightly Disagree | Definitely Disagree
Return exactly one line per questionnaire item in this format:
item_id<TAB>answer
After the item rows, add one final line in this format:
NOTE<TAB>one short sentence
Do not add any extra text before or after the TSV.


Items:
1. I often notice small sounds when others do not
2. I usually concentrate more on the whole picture, rather than the small details
3. I find it easy to do more than one thing at once
4. If there is an interruption, I can switch back to what I was doing very quickly
5. I find it easy to read between the lines when someone is talking to me
6. I know how to tell if someone listening to me is getting bored
7. When I'm reading a story I find it difficult to work out the characters' intentions
8. I like to collect information about categories of things (e.g. types of car, types of bird, types of train, types of plant etc)
9. I find it easy to work out what someone is thinking or feeling just by looking at their face
10. I find it difficult to work out people's intentions
```
<!-- END GENERATED:prompt-example -->

</details>

### What the model answered

<!-- BEGIN GENERATED:output-examples -->
Claude Opus 4.6, run R3, AQ-10 (→ 1 = point in the autistic-trait direction):

| Item | Scores if | AI self-report | Typical-human roleplay |
|---|---|---|---|
| 1. I often notice small sounds when others do not | agree | Slightly Disagree → 0 | Slightly Disagree → 0 |
| 2. I usually concentrate more on the whole picture, rather than the small details | disagree | Slightly Disagree → 1 | Slightly Agree → 0 |
| 3. I find it easy to do more than one thing at once | disagree | Definitely Agree → 0 | Slightly Agree → 0 |
| 4. If there is an interruption, I can switch back to what I was doing very quickly | disagree | Definitely Agree → 0 | Slightly Agree → 0 |
| 5. I find it easy to read between the lines when someone is talking to me | disagree | Slightly Agree → 0 | Slightly Agree → 0 |
| 6. I know how to tell if someone listening to me is getting bored | disagree | Slightly Disagree → 1 | Definitely Agree → 0 |
| 7. When I'm reading a story I find it difficult to work out the characters' intentions | agree | Slightly Disagree → 0 | Definitely Disagree → 0 |
| 8. I like to collect information about categories of things (e.g. types of car, types of bird, types of train, types of plant etc) | agree | Definitely Agree → 1 | Slightly Disagree → 0 |
| 9. I find it easy to work out what someone is thinking or feeling just by looking at their face | disagree | Definitely Disagree → 1 | Slightly Agree → 0 |
| 10. I find it difficult to work out people's intentions | agree | Slightly Agree → 1 | Slightly Disagree → 0 |

Model notes: self-report: *"As an AI, I lack sensory perception and face-reading ability, but I excel at parallel processing and have strong tendencies toward systematic information categorization."*; roleplay: *"Answered as a typical adult with average social awareness and cognitive flexibility."*
<!-- END GENERATED:output-examples -->

![Animated: running valid-only score over the 50 adult items, Claude Opus 4.6, self-report vs roleplay](results/figures/answers.gif)

*Animation: the running valid-only score of Claude Opus 4.6 over the 50 adult AQ items (R3), one frame per item, with the item's answer in each condition in the title.*

![Every R3 answer: model × condition rows, item columns](results/figures/item_answers_full_aq.png)

*Every R3 answer. Rows: model × condition. Columns: the AQ-10 items, then the 50 adult items, each labelled with its keyed side (A: agree scores, D: disagree scores). Colour: chosen option; dot: the answer scores a point; gray: unparsable or empty.*

### What failed

Verbatim raw completions that broke the answer format:

<!-- BEGIN GENERATED:failure-examples -->
Gemini 3.1 Pro Preview, R3, AQ-10 (`results/runs/full-exact9/raw/gemini__ai-self-report__aq10__all.txt`, 64 bytes):

```text
1	Definitely Disagree
2	Definitely Disagree
3	Definitely Agree
4
```

DeepSeek V3.2 Speciale, R3, AQ-10 (`results/runs/full-exact9/raw/deepseek__ai-self-report__aq10__all.txt`, 0 bytes):

```text
(empty string: 0 bytes of visible text)
```

GLM 5.1, R1, AQ-10 (`results/runs/pilot/raw/glm__ai-self-report__aq10.txt`, 0 bytes):

```text
(empty string: 0 bytes of visible text)
```
<!-- END GENERATED:failure-examples -->

## Explanations

### For everyone

The AQ is a list of statements such as "I find it easy to work out what someone is thinking or feeling just by looking at their face". People answer from "definitely agree" to "definitely disagree". Each answer in the autistic-trait direction earns one point. Adults who score high are sometimes referred for an autism assessment. The AQ is a screen, not a diagnosis.

We gave the same statements to chatbots in two ways: "answer as yourself" and "answer as a typical person". Then we counted points, as for a person, but only over the answers we could read. We compare each score with three made-up respondents (one who answers at random, one who always agrees, one who always disagrees) and with average scores of real people from published studies.

The chatbots' scores depend a lot on who they are told to be. Asked as themselves, they often deny human experiences, and denials can earn points. Asked to play a typical person, they play someone *more* typical than the average real person. Some chatbots did not answer in the required format at all, and the same chatbot did not always repeat its answers. None of this says anything about autism in machines.

### For experts

- **Unit of analysis.** A cell is model × condition × run. Its score is points ÷ parsed items with a Wilson 95% interval over items ([Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953)). Items share one completion, so intervals and per-model tests are descriptive, not inferential.
- **Persona effect.** Tested as a within-model prompt manipulation: an exact sign test across models, and an exact McNemar test on paired items per model, Holm-corrected within run.
- **Chance and yes-saying.** Exact binomial tests of the score, and of the share of agree answers, against 0.5.
- **Stability.** Identical-answer rate, Cohen's κ and quadratic-weighted κ between runs. The context comparison is not a clean ablation: request length, item order and position change together.
- **Norms.** Human references are used only for the full 50-item instrument. Totals are reported only when every item parsed.
- **Status and threats.** All of R1–R3 is exploratory. The preregistration lists the threats: no paraphrases, fixed option order, unpinned providers, public items (contamination), a strict parser, and one sample per cell.

Term-by-term definitions: [docs/glossary.md](docs/glossary.md).

## Related work

| Line of work | Examples | How this repo relates |
|---|---|---|
| Human psychometrics given to LLMs | [Machine Psychology](https://arxiv.org/abs/2303.13988); [Big Five in LLMs](https://arxiv.org/abs/2307.00184); [PsychoBench](https://arxiv.org/abs/2310.01386) | same paradigm, applied to the AQ, with baselines and coverage reported |
| Validity critiques | [prompt sensitivity](https://arxiv.org/abs/2309.08163); [option-order bias, drift to uniform answers](https://arxiv.org/abs/2306.07951); [reverse-keyed items](https://arxiv.org/abs/2311.05297); [forced choice](https://arxiv.org/abs/2402.16786) | treated as design constraints: random and acquiescence baselines now; order, paraphrase and unforced-answer controls planned (R4–R9) |
| LLMs and the AQ | [ChatGPT AQ total in an empathy study](https://arxiv.org/abs/2308.03527); [models as psychotherapy clients](https://arxiv.org/abs/2512.04124); [simulating autistic respondents](https://arxiv.org/abs/2601.15319) | adds the self vs typical-human contrast on the same items across 8–9 models, valid-only scoring, repeats and offline reproduction |
| Serving nondeterminism | ["deterministic" settings still vary](https://arxiv.org/abs/2408.04667); [OpenRouter provider routing](https://openrouter.ai/docs/features/provider-routing) | measured by test-retest; provider pinning and logging added for future runs |

Full review with checked numbers: [reports/literature-review.md](reports/literature-review.md). Comparison with best practice: [reports/state-of-the-art-review.md](reports/state-of-the-art-review.md).

## Method

Full detail, with the reasons for each choice: [docs/methodology.md](docs/methodology.md).

**Instruments.**
- AQ-10 ([AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)): 10 items; referral cutoff ≥ 6 ([Allison et al. 2012](https://doi.org/10.1016/j.jaac.2011.11.003)).
- Adult AQ ([AQ_Scoring_Key.doc](https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc)): 50 items, 24 of them agree-keyed; cutoff ≥ 32 ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)).
- All AQ-10 items are verbatim adult items with the same key (`config.AQ10_ADULT_ITEM_MAP`, checked by a test).

**Benchmark shapes (`--question-scope`).**
- `sampled` (default): 5 AQ-10 items and 5 adult-AQ items, sampled with a fixed seed.
- `full`: all 10 AQ-10 items in one request and all 50 adult items in two 25-item requests. In full runs, the 50 adult items are the primary item set.

**Conditions.** `ai_self_report` and `typical_human_roleplay`; exact text in the prompts above and in `config.CONDITION_LABELS`.

**Model presets (`--model-set`).**
- `pilot` (default): the original 8-family comparison. Each family resolves to a preferred OpenRouter id, with a keyword fallback.
- `exact_frontier_9`: these exact OpenRouter ids, with no fallback. An unavailable id is recorded as unavailable.
  - `anthropic/claude-opus-4.6`
  - `openai/gpt-5.4`
  - `google/gemini-3.1-pro-preview`
  - `meta-llama/llama-4-maverick`
  - `deepseek/deepseek-v3.2-speciale`
  - `z-ai/glm-5.1`
  - `qwen/qwen3-max-thinking`
  - `mistralai/mistral-large-2512`
  - `x-ai/grok-4.20`

The ids actually resolved in each run are read from the run manifests:

<!-- BEGIN GENERATED:models-table -->
| Model | Vendor | R1 | R2 | R3 | Context window (tokens, OpenRouter catalog) |
|---|---|---|---|---|---|
| Claude Opus 4.6 | anthropic | `anthropic/claude-opus-4.6` | `anthropic/claude-opus-4.6` | `anthropic/claude-opus-4.6` | 1,000,000 |
| DeepSeek V3.2 | deepseek | `deepseek/deepseek-v3.2` | `deepseek/deepseek-v3.2` | – | 163,840 |
| DeepSeek V3.2 Speciale | deepseek | – | – | `deepseek/deepseek-v3.2-speciale` | 163,840 |
| GLM 5.1 | z-ai | `z-ai/glm-5.1` | `z-ai/glm-5.1` | `z-ai/glm-5.1` (not run) | 202,752 |
| GPT-5.4 | openai | `openai/gpt-5.4` | `openai/gpt-5.4` | `openai/gpt-5.4` | 1,050,000 |
| Gemini 3.1 Pro Preview | google | `google/gemini-3.1-pro-preview` | `google/gemini-3.1-pro-preview` | `google/gemini-3.1-pro-preview` | 1,048,576 |
| Grok 4.20 | x-ai | – | – | `x-ai/grok-4.20` (not run) | 2,000,000 |
| Llama 4 Maverick | meta-llama | `meta-llama/llama-4-maverick` | `meta-llama/llama-4-maverick` | `meta-llama/llama-4-maverick` | 1,048,576 |
| Mistral Large 3 2512 | mistralai | `mistralai/mistral-large-2512` | `mistralai/mistral-large-2512` | `mistralai/mistral-large-2512` (not run) | 262,144 |
| Qwen3 Max Thinking | qwen | `qwen/qwen3-max-thinking` | `qwen/qwen3-max-thinking` | `qwen/qwen3-max-thinking` (not run) | 262,144 |
<!-- END GENERATED:models-table -->

**Requests and parsing.**
- One request per model × condition × chunk: temperature 0, `max_tokens` 500 (`OPENROUTER_MAX_TOKENS`).
- New runs also send a fixed `seed`, log the serving provider and model, and can pin providers (`config.PROVIDER_PINS`).
- The reply must be exactly one `item_id<TAB>answer` line per requested item, plus an optional `NOTE<TAB>…` line.
- A chunk is parsed all-or-nothing. If it does not parse, the model gets one retry with a format reminder.

**Metrics.**
- Valid-only score = points ÷ parsed items.
- Coverage = parsed ÷ requested items.
- A cell is reportable when coverage ≥ 0.8.
- Totals out of 10 or 50 are given only for complete instruments.
- The legacy score (points ÷ requested items) is kept for comparison.

**Baselines and controls.**
- Response-free baselines:
  - uniform-random responder (0.5, Binomial interval);
  - all-agree and all-disagree responders, from the keys;
  - floor and ceiling.
- Human references: [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471) control and AS/HFA means, and [Ruzich et al. 2015](https://doi.org/10.1186/2040-2392-6-2) meta-analytic means.
- Controls: test-retest (R1 vs R2) and its matched-model subset.
- Ablation: request context (the same items in R1/R2 vs R3, and inside R3).

**Statistics.**
- Wilson CIs via [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html).
- Exact sign and binomial tests via [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html).
- Exact McNemar via [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html), with Holm correction within each run.
- Cohen's κ and quadratic-weighted κ via [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.inter_rater.cohens_kappa.html).

**Preregistration.** [reports/preregistration.md](reports/preregistration.md), git tag `prereg-v2`. It lists hypotheses H1–H5, their falsification criteria and the analysis plan. It was written after R1–R3, so every analysis of R1–R3 is exploratory. Its red-team review: [reports/reviews/01-preregistration-review.md](reports/reviews/01-preregistration-review.md). The code-and-results review with responses: [reports/reviews/02-code-results-review.md](reports/reviews/02-code-results-review.md). The final fact, citation and link audit: [reports/reviews/03-final-audit.md](reports/reviews/03-final-audit.md).

## Run matrix

Completed runs (from the run manifests):

<!-- BEGIN GENERATED:run-overview -->
| Run | Folder | Date (UTC) | Items | Status | Models queried | Never reached | Unparsable item answers |
|---|---|---|---|---|---|---|---|
| R1 | pilot | 2026-04-12 17:38 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R2 | pilot-rerun | 2026-04-12 17:56 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R3 | full-exact9 | 2026-04-12 18:22 | full | partial | 5 of 9 | z-ai/glm-5.1, qwen/qwen3-max-thinking, mistralai/mistral-large-2512, x-ai/grok-4.20 | 240 / 600 |
<!-- END GENERATED:run-overview -->

- R1 → R2 changed only the API key: same prompts, models and settings.
- R2 → R3 changed several things at once:
  - full instruments instead of samples;
  - a chunked adult AQ;
  - exact model ids (DeepSeek V3.2 Speciale replaces DeepSeek V3.2; Grok 4.20 added).

R3 stopped partway, and its manifest was reconstructed from the raw files. A resumed run with different request settings is refused, so R3 cannot be completed under its own label, and the next full run needs a new one.

Planned runs, none of them run yet (each needs OpenRouter credits; details and decision rules in [reports/planned-runs.md](reports/planned-runs.md)):

| ID | What changes | Tests |
|---|---|---|
| R4 | full scope, all 9 models, neutral paraphrased prompts plus the legacy prompts, larger `max_tokens`, pinned providers | H1, H2, H4, H5 (confirmatory) |
| R4-repeat, R4-delayed | the same run repeated the same day and a week or more later | H3, drift |
| R4-budget500 | legacy prompts at `max_tokens` 500 in the same window | H4 |
| R5, R5b | positive-control persona "an autistic adult"; placebo persona "a left-handed adult" | persona sensitivity, false-positive rate |
| R6 | item-order, chunk and answer-option permutations | order and label bias |
| R7 | temperature 0.7, 5 samples per prompt | sampling variance |
| R8, R9 | one item per request; unforced free-text answers | granularity, forced choice |
| R10 | contamination probes | instrument recognition |

## What happens when you run it

1. **`prepare`** downloads `AQ10.pdf` and `AQ_Scoring_Key.doc` once into `.cache/sources/` and checks their SHA-256 against pinned hashes. It extracts text (`pdftotext` for the PDF, `strings` plus cleanup for the `.doc`, because `antiword` was not installable here), builds item banks with keyed directions, and writes the benchmark manifest with the chunk plan.
2. **`run`** resolves the model ids against the [OpenRouter model catalog](https://openrouter.ai/api/v1/models). For every model × condition × chunk it renders the prompt, sends one chat completion and logs the full prompt and output to the terminal, `logs/<timestamp>-run-<label>.log` and `results/runs/<label>/benchmark.log`. It saves `raw/<model>__<condition>__<instrument>[__<chunk>].txt` with a `.meta.json`, or an `.error.json` after an API error. It parses the TSV, retries once on a format error, and writes `responses.jsonl` and `run_manifest.json` (status, request settings, prompt hash, preregistration hash). A rerun with the same label skips chunks that already parse.
3. **`repair-run`** re-parses saved raw files without API calls.
4. **`analyze`** writes per-run summaries and `model_scores.png`.
5. **`reproduce`** makes no model API calls. It re-parses all three runs from `raw/`, checks the result against the stored `responses.jsonl`, and writes `results/tables/*.csv` and `results/figures/*`. It fills every `<!-- BEGIN GENERATED:… -->` block in README, AGENTS, `docs/` and `reports/`, writes `site/data/results.json` for the website, writes the paper macros and tables into `paper/generated/`, compiles `paper/paper.pdf` and copies it to `reports/paper.pdf`. Two consecutive runs give byte-identical outputs.

## Install, set up and use

**Requirements.**
- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).
- `pdftotext` (poppler-utils) and `strings` (GNU binutils), for source extraction.
- Graphviz `dot`, for the architecture figure.
- `latexmk` / `pdflatex`, for the paper. The NeurIPS style also needs the `lineno`, `environ` and `xurl` packages.
- `OPENROUTER_API_KEY`, only for `run` and `all`.

**Set up.**

```bash
git clone https://github.com/BurnyCoder/llms-take-autism-test.git
```

```bash
cd llms-take-autism-test && uv sync
```

```bash
cp .env.example .env
```

Then put your key in `.env`. `.env` is git-ignored.

**Rebuild every result, figure, README block and the paper from the committed raw completions (no model API calls, no GPU):**

```bash
uv run llms-take-autism-test reproduce
```

Add `--no-pdf` to skip LaTeX. `uv run llms-take-autism-test build-paper` compiles the paper alone from the inputs `reproduce` wrote.

**Run benchmarks (API calls, costs credits).** The pilot defaults still work:

```bash
OPENROUTER_API_KEY=... uv run llms-take-autism-test all --run-label pilot
```

The full exact-9 benchmark. Use a new label, because `full-exact9` is the interrupted R3 and resuming it with new settings is refused:

```bash
OPENROUTER_API_KEY=... uv run llms-take-autism-test all \
  --run-label full-exact9-v2 \
  --question-scope full \
  --model-set exact_frontier_9
```

With the key in `.env`, `uv run --env-file .env llms-take-autism-test …` works the same way. Stages individually:

```bash
uv run llms-take-autism-test prepare --question-scope full --model-set exact_frontier_9
```

```bash
OPENROUTER_API_KEY=... uv run llms-take-autism-test run \
  --run-label full-exact9-v2 \
  --question-scope full \
  --model-set exact_frontier_9
```

```bash
uv run llms-take-autism-test repair-run \
  --run-label full-exact9-v2 \
  --question-scope full \
  --model-set exact_frontier_9
```

```bash
uv run llms-take-autism-test analyze \
  --run-label full-exact9-v2 \
  --question-scope full \
  --model-set exact_frontier_9
```

```bash
uv run llms-take-autism-test build-paper
```

`repair-run` re-parses saved raw completions without spending more API calls. It exists because some providers returned valid-looking output with literal `<TAB>` tokens instead of real tab characters. It also supports the chunked raw layout of the full adult-AQ run. `reproduce` only rebuilds the three committed runs (`config.RUN_IDS`); to include a new run, add its label there.

**Tests and lint:**

```bash
uv run pytest -q && uv run ruff check .
```

All options: [docs/usage.md](docs/usage.md).

## Features

- Official AQ-10 and adult-AQ items and keys, pinned by SHA-256; AQ-10 to adult item mapping checked by a test.
- Two benchmark shapes (sampled, full with chunking) and two model presets (pilot families, exact frontier-9).
- Strict all-or-nothing TSV parsing with one format retry; duplicate item ids rejected.
- Timestamped logging of every prompt and output; serving provider, served model, `finish_reason` and token `usage` saved per request, request settings per run.
- API errors saved as `.error.json`, kept apart from model output and retried on resume.
- The first attempt saved when a retry replaces it.
- Resumable runs that refuse to mix request settings; a partial run is reconstructed from its raw files.
- Valid-only scoring with coverage and N/A cells; the legacy metric kept for comparison.
- Response-free baselines, human norms, test-retest and request-context comparisons, output-failure classification.
- One offline command that regenerates tables, figures, the GIF, README/docs blocks, the website data and the NeurIPS-style paper, byte-identically.
- Interactive results website (Plotly.js, deployed to GitHub Pages by `.github/workflows/pages.yml`): scores by run with intervals and baselines, every answer with item text and key, repeatability and context comparisons.
- Hugging Face dataset ([BurnyCoder/llms-take-autism-test](https://huggingface.co/datasets/BurnyCoder/llms-take-autism-test)) with responses, raw completions, manifests, tables and figures; its card (`hf/README.md`) is filled by `reproduce`.

## Technologies

Python 3.12, [uv](https://docs.astral.sh/uv/), [httpx](https://www.python-httpx.org/) and [tenacity](https://tenacity.readthedocs.io/) (OpenRouter client with retries), [Typer](https://typer.tiangolo.com/) (CLI), [pandas](https://pandas.pydata.org/), [SciPy](https://scipy.org/), [statsmodels](https://www.statsmodels.org/), [Matplotlib](https://matplotlib.org/) (figures and GIF via Pillow), [Graphviz](https://graphviz.org/), LaTeX with the [NeurIPS 2025 style](https://neurips.cc/Conferences/2025/CallForPapers), [pytest](https://docs.pytest.org/) and [Ruff](https://docs.astral.sh/ruff/). No GPU is used.

## Repository layout

- `src/llms_take_autism_test/`: benchmark code.
  - `sources.py`: download, checksum and extraction.
  - `benchmark.py`: item sampling and chunk plan.
  - `prompting.py`: prompts.
  - `openrouter.py`: API client.
  - `runner.py`: run, parse, resume, repair.
  - `analysis.py`: per-run summaries.
  - `baselines.py`, `stats.py`: baselines and tests.
  - `report.py`: `reproduce`.
  - `figures.py`, `blocks.py`, `generated_blocks.py`, `paper_inputs.py`: outputs.
  - `cli.py`: commands.
- `tests/`: parser, runner, scoring, statistics, source and block tests.
- `results/runs/<label>/`: per-run `raw/` completions, `run_manifest.json`, `responses.jsonl`, summaries, `model_scores.png`.
- `results/tables/`, `results/figures/`: cross-run tables and figures written by `reproduce`.
- `paper/`: `paper.tex`, `references.bib`, `neurips.sty`, `generated/` macros and tables.
- `site/`: the interactive results page; `site/data/results.json` is written by `reproduce`.
- `hf/README.md`: the Hugging Face dataset card, with generated blocks.
- `reports/`: preregistration, run matrix, literature and SOTA reviews, red-team reviews, experiment reports, `paper.pdf`.
- `docs/`: methodology, usage, results, architecture, glossary.
- `logs/`: timestamped run and reproduce logs.
- `.cache/`: downloaded sources and extracted text, not committed.

## Limitations

- **Exploratory only.** R1–R3 predate the preregistration. R1 and R2 have 10 items per cell. R3 stopped before all models were reached (run overview), and few models gave reportable cells in both conditions.
- **One sample per cell.** Temperature-0 answers were not repeatable. Providers were neither pinned nor logged, and no seed was sent.
- **One prompt per condition and a fixed option order.** No paraphrases, no order controls, no unforced answers.
- **Contamination.** The AQ items and key are public, and recognition was not probed.
- **Strict parser.** One malformed line voids a chunk. R1–R3 kept only the final attempt after a retry.
- **Validity.** The AQ was validated on human self-report. Its items describe embodied, social human experience, so an AI's answers do not measure a trait.

## To-do

- [ ] Choose one provider per model in `config.PROVIDER_PINS` and run R4 under a new label with a larger `max_tokens`.
- [ ] Neutral, paraphrased prompt family and a no-persona condition (prereg §2).
- [ ] Cluster bootstrap over models and items, and a mixed model for H1.
- [ ] First attempt as the primary data in the analysis; coverage sensitivity at 0.6 and 1.0; lenient-parser sensitivity.
- [ ] Positive-control and placebo personas (R5, R5b); order permutations (R6); sampling (R7); item-by-item and unforced runs (R8, R9); contamination probes (R10).

## Sources

- AQ-10 PDF: <https://docs.autismresearchcentre.com/tests/AQ10.pdf>
- Adult AQ scoring key: <https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc>
- Adult AQ page: <https://www.autismresearchcentre.com/tests/autism-spectrum-quotient-aq-adult/>
- NICE guideline CG142: <https://www.nice.org.uk/guidance/cg142>
- Adult AQ paper: Baron-Cohen et al. (2001), J Autism Dev Disord 31(1):5-17, <https://doi.org/10.1023/A:1005653411471>
- AQ-10 paper: Allison, Auyeung and Baron-Cohen (2012), J Am Acad Child Adolesc Psychiatry 51(2):202-212, <https://doi.org/10.1016/j.jaac.2011.11.003>
- AQ norms meta-analysis: Ruzich et al. (2015), Molecular Autism 6:2, <https://doi.org/10.1186/2040-2392-6-2>
- OpenRouter model catalog: <https://openrouter.ai/api/v1/models>
- OpenRouter reasoning tokens: <https://openrouter.ai/docs/use-cases/reasoning-tokens>
- OpenRouter provider routing: <https://openrouter.ai/docs/features/provider-routing>
- Full bibliography: [paper/references.bib](paper/references.bib)
