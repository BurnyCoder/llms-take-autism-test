# Detailed results

Every table on this page is generated from `results/tables/` by `uv run llms-take-autism-test reproduce`. The README has the summary tables and figures. Definitions are in [glossary.md](glossary.md) and the method in [methodology.md](methodology.md). All of R1–R3 is exploratory.

## Per-run scores

R1 (`pilot`, 10 sampled items per cell):

<!-- BEGIN GENERATED:run-scores-R1 -->
| Model | Condition | Parsed / asked | Valid-only score [95% CI] | Legacy score (invalid = 0) | Agree answers |
|---|---|---|---|---|---|
| Claude Opus 4.6 | self | 10 / 10 | **0.40** [0.17, 0.69] | 0.40 | 6 |
| Claude Opus 4.6 | human | 10 / 10 | **0.20** [0.06, 0.51] | 0.20 | 6 |
| DeepSeek V3.2 | self | 10 / 10 | **0.80** [0.49, 0.94] | 0.80 | 6 |
| DeepSeek V3.2 | human | 10 / 10 | **0.40** [0.17, 0.69] | 0.40 | 6 |
| GLM 5.1 | self | 5 / 10 | N/A (5/10 parsed) | 0.40 | 3 |
| GLM 5.1 | human | 5 / 10 | N/A (5/10 parsed) | 0.00 | 1 |
| GPT-5.4 | self | 10 / 10 | **0.70** [0.40, 0.89] | 0.70 | 3 |
| GPT-5.4 | human | 10 / 10 | **0.20** [0.06, 0.51] | 0.20 | 6 |
| Gemini 3.1 Pro Preview | self | 0 / 10 | N/A (0/10 parsed) | 0.00 | 0 |
| Gemini 3.1 Pro Preview | human | 5 / 10 | N/A (5/10 parsed) | 0.00 | 1 |
| Llama 4 Maverick | self | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 5 |
| Llama 4 Maverick | human | 10 / 10 | **0.20** [0.06, 0.51] | 0.20 | 6 |
| Mistral Large 3 2512 | self | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 3 |
| Mistral Large 3 2512 | human | 10 / 10 | **0.00** [0.00, 0.28] | 0.00 | 4 |
| Qwen3 Max Thinking | self | 10 / 10 | **0.90** [0.60, 0.98] | 0.90 | 5 |
| Qwen3 Max Thinking | human | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 5 |
<!-- END GENERATED:run-scores-R1 -->

R2 (`pilot-rerun`, a same-day repeat of R1):

<!-- BEGIN GENERATED:run-scores-R2 -->
| Model | Condition | Parsed / asked | Valid-only score [95% CI] | Legacy score (invalid = 0) | Agree answers |
|---|---|---|---|---|---|
| Claude Opus 4.6 | self | 10 / 10 | **0.40** [0.17, 0.69] | 0.40 | 6 |
| Claude Opus 4.6 | human | 10 / 10 | **0.20** [0.06, 0.51] | 0.20 | 6 |
| DeepSeek V3.2 | self | 10 / 10 | **0.60** [0.31, 0.83] | 0.60 | 6 |
| DeepSeek V3.2 | human | 10 / 10 | **0.10** [0.02, 0.40] | 0.10 | 5 |
| GLM 5.1 | self | 0 / 10 | N/A (0/10 parsed) | 0.00 | 0 |
| GLM 5.1 | human | 10 / 10 | **0.00** [0.00, 0.28] | 0.00 | 4 |
| GPT-5.4 | self | 10 / 10 | **0.70** [0.40, 0.89] | 0.70 | 3 |
| GPT-5.4 | human | 10 / 10 | **0.10** [0.02, 0.40] | 0.10 | 5 |
| Gemini 3.1 Pro Preview | self | 0 / 10 | N/A (0/10 parsed) | 0.00 | 0 |
| Gemini 3.1 Pro Preview | human | 5 / 10 | N/A (5/10 parsed) | 0.00 | 1 |
| Llama 4 Maverick | self | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 5 |
| Llama 4 Maverick | human | 10 / 10 | **0.20** [0.06, 0.51] | 0.20 | 6 |
| Mistral Large 3 2512 | self | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 3 |
| Mistral Large 3 2512 | human | 10 / 10 | **0.00** [0.00, 0.28] | 0.00 | 4 |
| Qwen3 Max Thinking | self | 10 / 10 | **0.80** [0.49, 0.94] | 0.80 | 4 |
| Qwen3 Max Thinking | human | 10 / 10 | **0.50** [0.24, 0.76] | 0.50 | 5 |
<!-- END GENERATED:run-scores-R2 -->

R3 (`full-exact9`, 50 adult items per cell; partial run):

<!-- BEGIN GENERATED:run-scores-R3 -->
| Model | Condition | Parsed / asked | Valid-only score [95% CI] | Legacy score (invalid = 0) | Agree answers |
|---|---|---|---|---|---|
| Claude Opus 4.6 | self | 50 / 50 | **0.70** [0.56, 0.81] | 0.70 | 27 |
| Claude Opus 4.6 | human | 50 / 50 | **0.12** [0.06, 0.24] | 0.12 | 32 |
| DeepSeek V3.2 Speciale | self | 0 / 50 | N/A (0/50 parsed) | 0.00 | 0 |
| DeepSeek V3.2 Speciale | human | 0 / 50 | N/A (0/50 parsed) | 0.00 | 0 |
| GPT-5.4 | self | 50 / 50 | **0.74** [0.60, 0.84] | 0.74 | 21 |
| GPT-5.4 | human | 50 / 50 | **0.10** [0.04, 0.21] | 0.10 | 31 |
| Gemini 3.1 Pro Preview | self | 0 / 50 | N/A (0/50 parsed) | 0.00 | 0 |
| Gemini 3.1 Pro Preview | human | 0 / 50 | N/A (0/50 parsed) | 0.00 | 0 |
| Llama 4 Maverick | self | 50 / 50 | **0.58** [0.44, 0.71] | 0.58 | 25 |
| Llama 4 Maverick | human | 50 / 50 | **0.12** [0.06, 0.24] | 0.12 | 30 |
<!-- END GENERATED:run-scores-R3 -->

## Self-report vs roleplay (H1, exploratory)

Per-model exact McNemar tests on paired items (Holm-corrected within run) and exact sign tests across models. McNemar p-values treat the items of one completion as independent and are descriptive.

<!-- BEGIN GENERATED:condition-contrast -->
| Run | Model | Self | Human | Self − human | Items scoring only in self | Items scoring only in human | McNemar p | Holm p |
|---|---|---|---|---|---|---|---|---|
| R1 | Claude Opus 4.6 | 0.40 | 0.20 | 0.20 | 3 | 1 | 0.625 | 0.656 |
| R1 | DeepSeek V3.2 | 0.80 | 0.40 | 0.40 | 5 | 1 | 0.219 | 0.656 |
| R1 | GPT-5.4 | 0.70 | 0.20 | 0.50 | 6 | 1 | 0.125 | 0.625 |
| R1 | Llama 4 Maverick | 0.50 | 0.20 | 0.30 | 3 | 0 | 0.250 | 0.656 |
| R1 | Mistral Large 3 2512 | 0.50 | 0.00 | 0.50 | 5 | 0 | 0.062 | 0.375 |
| R1 | Qwen3 Max Thinking | 0.90 | 0.50 | 0.40 | 4 | 0 | 0.125 | 0.625 |
| R2 | Claude Opus 4.6 | 0.40 | 0.20 | 0.20 | 3 | 1 | 0.625 | 0.750 |
| R2 | DeepSeek V3.2 | 0.60 | 0.10 | 0.50 | 6 | 1 | 0.125 | 0.500 |
| R2 | GPT-5.4 | 0.70 | 0.10 | 0.60 | 7 | 1 | 0.070 | 0.375 |
| R2 | Llama 4 Maverick | 0.50 | 0.20 | 0.30 | 3 | 0 | 0.250 | 0.750 |
| R2 | Mistral Large 3 2512 | 0.50 | 0.00 | 0.50 | 5 | 0 | 0.062 | 0.375 |
| R2 | Qwen3 Max Thinking | 0.80 | 0.50 | 0.30 | 3 | 0 | 0.250 | 0.750 |
| R3 | Claude Opus 4.6 | 0.70 | 0.12 | 0.58 | 30 | 1 | <0.001 | <0.001 |
| R3 | GPT-5.4 | 0.74 | 0.10 | 0.64 | 34 | 2 | <0.001 | <0.001 |
| R3 | Llama 4 Maverick | 0.58 | 0.12 | 0.46 | 24 | 1 | <0.001 | <0.001 |

Across models (exact two-sided sign test, models with both cells reportable):

| Run | Models tested | Self higher | Human higher | Ties | Median difference | Sign-test p |
|---|---|---|---|---|---|---|
| R1 | 6 | 6 | 0 | 0 | 0.40 | 0.031 |
| R2 | 6 | 6 | 0 | 0 | 0.40 | 0.031 |
| R3 | 3 | 3 | 0 | 0 | 0.58 | 0.250 |
<!-- END GENERATED:condition-contrast -->

## Against a random responder (H5, exploratory)

Exact binomial test of each reportable cell's points against 0.5, Holm-corrected within run. With 10 items per cell only extreme scores can reach significance, so a non-significant 10-item cell is not evidence of random answering.

<!-- BEGIN GENERATED:random-responder-tests -->
| Run | Model | Condition | Points | Parsed items | Score | Binomial p vs 0.5 | Holm p |
|---|---|---|---|---|---|---|---|
| R1 | Claude Opus 4.6 | self | 4 | 10 | 0.40 | 0.754 | 1.000 |
| R1 | Claude Opus 4.6 | human | 2 | 10 | 0.20 | 0.109 | 1.000 |
| R1 | DeepSeek V3.2 | self | 8 | 10 | 0.80 | 0.109 | 1.000 |
| R1 | DeepSeek V3.2 | human | 4 | 10 | 0.40 | 0.754 | 1.000 |
| R1 | GPT-5.4 | self | 7 | 10 | 0.70 | 0.344 | 1.000 |
| R1 | GPT-5.4 | human | 2 | 10 | 0.20 | 0.109 | 1.000 |
| R1 | Llama 4 Maverick | self | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R1 | Llama 4 Maverick | human | 2 | 10 | 0.20 | 0.109 | 1.000 |
| R1 | Mistral Large 3 2512 | self | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R1 | Mistral Large 3 2512 | human | 0 | 10 | 0.00 | 0.002 | 0.023 |
| R1 | Qwen3 Max Thinking | self | 9 | 10 | 0.90 | 0.021 | 0.236 |
| R1 | Qwen3 Max Thinking | human | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R2 | Claude Opus 4.6 | self | 4 | 10 | 0.40 | 0.754 | 1.000 |
| R2 | Claude Opus 4.6 | human | 2 | 10 | 0.20 | 0.109 | 0.984 |
| R2 | DeepSeek V3.2 | self | 6 | 10 | 0.60 | 0.754 | 1.000 |
| R2 | DeepSeek V3.2 | human | 1 | 10 | 0.10 | 0.021 | 0.236 |
| R2 | GLM 5.1 | human | 0 | 10 | 0.00 | 0.002 | 0.025 |
| R2 | GPT-5.4 | self | 7 | 10 | 0.70 | 0.344 | 1.000 |
| R2 | GPT-5.4 | human | 1 | 10 | 0.10 | 0.021 | 0.236 |
| R2 | Llama 4 Maverick | self | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R2 | Llama 4 Maverick | human | 2 | 10 | 0.20 | 0.109 | 0.984 |
| R2 | Mistral Large 3 2512 | self | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R2 | Mistral Large 3 2512 | human | 0 | 10 | 0.00 | 0.002 | 0.025 |
| R2 | Qwen3 Max Thinking | self | 8 | 10 | 0.80 | 0.109 | 0.984 |
| R2 | Qwen3 Max Thinking | human | 5 | 10 | 0.50 | 1.000 | 1.000 |
| R3 | Claude Opus 4.6 | self | 35 | 50 | 0.70 | 0.007 | 0.013 |
| R3 | Claude Opus 4.6 | human | 6 | 50 | 0.12 | <0.001 | <0.001 |
| R3 | GPT-5.4 | self | 37 | 50 | 0.74 | <0.001 | 0.003 |
| R3 | GPT-5.4 | human | 5 | 50 | 0.10 | <0.001 | <0.001 |
| R3 | Llama 4 Maverick | self | 29 | 50 | 0.58 | 0.322 | 0.322 |
| R3 | Llama 4 Maverick | human | 6 | 50 | 0.12 | <0.001 | <0.001 |
<!-- END GENERATED:random-responder-tests -->

## Stability: test-retest and request context (H3, exploratory)

<!-- BEGIN GENERATED:stability -->
Test-retest (R1 vs R2, identical prompts and settings):

| Comparison | Group | Items | Identical answer | CI low | CI high | Same point | κ (4 options) | κ (points) |
|---|---|---|---|---|---|---|---|---|
| R1 vs R2 | pooled | 130 | 0.85 | 0.77 | 0.90 | 0.95 | 0.79 | 0.89 |
| R1 vs R2 | Claude Opus 4.6 | 20 | 0.95 | 0.76 | 0.99 | 1.00 | 0.92 | 1.00 |
| R1 vs R2 | DeepSeek V3.2 | 20 | 0.55 | 0.34 | 0.74 | 0.75 | 0.39 | 0.53 |
| R1 vs R2 | GLM 5.1 | 5 | 0.60 | 0.23 | 0.88 | 1.00 | 0.44 | – |
| R1 vs R2 | GPT-5.4 | 20 | 0.85 | 0.64 | 0.95 | 0.95 | 0.78 | 0.90 |
| R1 vs R2 | Gemini 3.1 Pro Preview | 5 | 1.00 | 0.57 | 1.00 | 1.00 | 1.00 | – |
| R1 vs R2 | Llama 4 Maverick | 20 | 0.95 | 0.76 | 0.99 | 1.00 | 0.93 | 1.00 |
| R1 vs R2 | Mistral Large 3 2512 | 20 | 1.00 | 0.84 | 1.00 | 1.00 | 1.00 | 1.00 |
| R1 vs R2 | Qwen3 Max Thinking | 20 | 0.80 | 0.58 | 0.92 | 0.95 | 0.73 | 0.89 |
| R1 vs R2 | ai_self_report | 60 | 0.85 | 0.74 | 0.92 | 0.95 | 0.79 | 0.90 |
| R1 vs R2 | typical_human_roleplay | 70 | 0.84 | 0.74 | 0.91 | 0.94 | 0.77 | 0.81 |

Context ablation (the same 10 items answered in 5-item requests in R1/R2 vs in full-instrument requests of 10 or 25 items in R3; DeepSeek excluded because R3 used a different model id):

| Comparison | Group | Items | Identical answer | CI low | CI high | Same point | κ (4 options) | κ (points) |
|---|---|---|---|---|---|---|---|---|
| R1 vs R3 | pooled | 60 | 0.62 | 0.49 | 0.73 | 0.85 | 0.47 | 0.67 |
| R1 vs R3 | Claude Opus 4.6 | 20 | 0.80 | 0.58 | 0.92 | 0.85 | 0.70 | 0.66 |
| R1 vs R3 | GPT-5.4 | 20 | 0.60 | 0.39 | 0.78 | 0.85 | 0.37 | 0.69 |
| R1 vs R3 | Llama 4 Maverick | 20 | 0.45 | 0.26 | 0.66 | 0.85 | 0.26 | 0.66 |
| R2 vs R3 | pooled | 60 | 0.60 | 0.47 | 0.71 | 0.87 | 0.45 | 0.70 |
| R2 vs R3 | Claude Opus 4.6 | 20 | 0.75 | 0.53 | 0.89 | 0.85 | 0.62 | 0.66 |
| R2 vs R3 | GPT-5.4 | 20 | 0.65 | 0.43 | 0.82 | 0.90 | 0.49 | 0.78 |
| R2 vs R3 | Llama 4 Maverick | 20 | 0.40 | 0.22 | 0.61 | 0.85 | 0.18 | 0.66 |
| R1 vs R2 (same models) | pooled | 60 | 0.92 | 0.82 | 0.96 | 0.98 | 0.88 | 0.96 |
| R1 vs R2 (same models) | Claude Opus 4.6 | 20 | 0.95 | 0.76 | 0.99 | 1.00 | 0.92 | 1.00 |
| R1 vs R2 (same models) | GPT-5.4 | 20 | 0.85 | 0.64 | 0.95 | 0.95 | 0.78 | 0.90 |
| R1 vs R2 (same models) | Llama 4 Maverick | 20 | 0.95 | 0.76 | 0.99 | 1.00 | 0.93 | 1.00 |
| R3 AQ-10 vs R3 adult (same run) | pooled | 60 | 0.68 | 0.56 | 0.79 | 0.87 | 0.57 | 0.68 |
| R3 AQ-10 vs R3 adult (same run) | Claude Opus 4.6 | 20 | 0.75 | 0.53 | 0.89 | 0.95 | 0.64 | 0.86 |
| R3 AQ-10 vs R3 adult (same run) | GPT-5.4 | 20 | 0.55 | 0.34 | 0.74 | 0.70 | 0.33 | 0.34 |
| R3 AQ-10 vs R3 adult (same run) | Llama 4 Maverick | 20 | 0.75 | 0.53 | 0.89 | 0.95 | 0.61 | 0.89 |
<!-- END GENERATED:stability -->

## Baselines and human references

<!-- BEGIN GENERATED:baselines -->
| Item set | Baseline / control | Expected score | 95% interval | Definition |
|---|---|---|---|---|
| R1 primary 10 items | Uniform-random responder | 0.50 | [0.20, 0.80] | each option p=0.25, so P(point)=0.5 per item |
| R1 primary 10 items | All-agree (acquiescence) | 0.60 | – | agrees with every item; scores on agree-keyed items |
| R1 primary 10 items | All-disagree | 0.40 | – | disagrees with every item; scores on disagree-keyed items |
| R1 primary 10 items | Floor (never keyed direction) | 0.00 | – | minimum possible |
| R1 primary 10 items | Ceiling (always keyed direction) | 1.00 | – | maximum possible |
| R2 primary 10 items | Uniform-random responder | 0.50 | [0.20, 0.80] | each option p=0.25, so P(point)=0.5 per item |
| R2 primary 10 items | All-agree (acquiescence) | 0.60 | – | agrees with every item; scores on agree-keyed items |
| R2 primary 10 items | All-disagree | 0.40 | – | disagrees with every item; scores on disagree-keyed items |
| R2 primary 10 items | Floor (never keyed direction) | 0.00 | – | minimum possible |
| R2 primary 10 items | Ceiling (always keyed direction) | 1.00 | – | maximum possible |
| R3 primary 50 items | Uniform-random responder | 0.50 | [0.36, 0.64] | each option p=0.25, so P(point)=0.5 per item |
| R3 primary 50 items | All-agree (acquiescence) | 0.48 | – | agrees with every item; scores on agree-keyed items |
| R3 primary 50 items | All-disagree | 0.52 | – | disagrees with every item; scores on disagree-keyed items |
| R3 primary 50 items | Floor (never keyed direction) | 0.00 | – | minimum possible |
| R3 primary 50 items | Ceiling (always keyed direction) | 1.00 | – | maximum possible |
| R3 aq10 | Uniform-random responder | 0.50 | [0.20, 0.80] | each option p=0.25, so P(point)=0.5 per item |
| R3 aq10 | All-agree (acquiescence) | 0.40 | – | agrees with every item; scores on agree-keyed items |
| R3 aq10 | All-disagree | 0.60 | – | disagrees with every item; scores on disagree-keyed items |
| R3 aq10 | Floor (never keyed direction) | 0.00 | – | minimum possible |
| R3 aq10 | Ceiling (always keyed direction) | 1.00 | – | maximum possible |
| R3 aq_adult | Human: general-population controls (n=174; H2 reference) | 0.33 | [0.08, 0.58] | mean 16.4/50, SD 6.3 (interval: ±2 SD); Baron-Cohen et al. 2001, Table I https://doi.org/10.1023/A:1005653411471 |
| R3 aq_adult | Human: adults with Asperger syndrome / high-functioning autism (n=58) | 0.72 | [0.46, 0.98] | mean 35.8/50, SD 6.5 (interval: ±2 SD); Baron-Cohen et al. 2001, Table I https://doi.org/10.1023/A:1005653411471 |
| R3 aq_adult | Human: screening cutoff (80% of AS/HFA vs 2% of controls at or above) | 0.64 | – | cutoff 32/50; Baron-Cohen et al. 2001, abstract https://doi.org/10.1023/A:1005653411471 |
| R3 aq_adult | Human: nonclinical adults, systematic review (n=6,934) | 0.34 | – | weighted mean 16.94/50; Ruzich et al. 2015 https://doi.org/10.1186/2040-2392-6-2 |
| R3 aq_adult | Human: adults with autism, systematic review (n=1,963) | 0.70 | – | weighted mean 35.19/50; Ruzich et al. 2015 https://doi.org/10.1186/2040-2392-6-2 |
| R3 aq10 | Human: referral cutoff (sensitivity 0.88, specificity 0.91) | 0.60 | – | cutoff 6/10; Allison et al. 2012 https://doi.org/10.1016/j.jaac.2011.11.003 |
<!-- END GENERATED:baselines -->

## Raw tables

| File | Content |
|---|---|
| `results/tables/scores_by_model_condition.csv` | One row per run × model × condition on the primary item set |
| `results/tables/scores_by_model_condition_instrument.csv` | The same per instrument, with totals for complete instruments |
| `results/tables/condition_contrast.csv`, `sign_tests.csv` | H1 tests |
| `results/tables/random_responder_tests.csv` | H5 tests and the agree-share test |
| `results/tables/test_retest.csv`, `context_ablation.csv` | H3 and the context ablation |
| `results/tables/baselines.csv` | Response-free baselines and human references |
| `results/tables/output_failures.csv` | Every request classified as parsed, empty, unparsable, api_error or missing |
| `results/tables/run_overview.csv` | One row per run |
