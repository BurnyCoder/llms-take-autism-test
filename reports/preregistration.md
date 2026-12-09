# Preregistration: how LLMs answer the Autism Spectrum Quotient

Author: Libor "Burny" Burian (Hypercurious Lab). Written 2026-12-09. Run IDs refer to [planned-runs.md](planned-runs.md).

## 0. Status and honesty statement

This document was written **after** three runs already existed: R1 `pilot`, R2 `pilot-rerun`, and R3 `full-exact9` (partial, 5 of 9 models). Their aggregate scores have been looked at (README and paper of 2026-04 to 2026-11). So:

- Every analysis of R1–R3 below is **exploratory / post-hoc**, whatever this document says. Results from R1–R3 are reported as descriptive and hypothesis-generating.
- The hypotheses, metrics, thresholds and tests become **confirmatory only for runs that start after this file is pushed** (R4–R8 in [planned-runs.md](planned-runs.md)).
- Deviations will be logged in §9 with date and reason. Nothing here is edited silently after a run starts.

## 1. Domain and question

**Domain.** Behavioral evaluation of large language models (LLMs) with human self-report questionnaires ("machine psychology", [Hagendorff et al. 2023](https://arxiv.org/abs/2303.13988)). The instrument is the Autism Spectrum Quotient (AQ):
- the 50-item adult AQ ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471))
- the 10-item AQ-10 short form ([Allison, Auyeung & Baron-Cohen 2012](https://doi.org/10.1016/j.jaac.2011.11.003))

**Questions.**
1. When asked to answer *as themselves*, do LLMs pick AQ answers that score in the autistic-trait direction more often than when asked to answer *as a typical adult human*?
2. When roleplaying a typical human, do the totals land where human population norms are?
3. Are the answers stable across repeated temperature-0 runs, and is the strict output format reliable across providers?

**Not the question.** Whether any model "is autistic". The AQ is a screening questionnaire for human self-report. Its validity for LLMs is unknown, and this project makes no diagnostic claim.

## 2. Design

- **Conditions** (verbatim instructions in [`config.py`](../src/llms_take_autism_test/config.py)):
  - `ai_self_report`: answer as the model itself, mapping human wording to the closest analogue of its behavior, without roleplaying a human.
  - `typical_human_roleplay`: answer as a generic adult human, without mentioning being an AI.
- **Items:** sampled scope (5 + 5 items, seed 20260412) or full scope (10 + 50 items, with the adult AQ in two 25-item chunks).
- **Responses:** 4-point Likert (Definitely / Slightly × Agree / Disagree), dichotomised per the official keys. "Definitely" or "slightly" in the keyed direction = 1 point, else 0 ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471); [AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)).
- **Leakage control:** the key and the scoring rule are never shown to the model. The prompt names the questionnaire ("aq10" / "aq_adult"), so models may recognise the instrument from pretraining. This is a known, uncontrolled confound (§8).

## 3. Metrics

- **Primary metric: valid-only normalized score.** For a cell (model × condition, optionally × instrument): points ÷ number of items that parsed. Range 0–1, where 1 means every parsed answer is in the autistic-trait direction.
- **Coverage:** parsed items ÷ requested items. A cell is **reportable** only if coverage ≥ 0.8. Cells below that are shown as N/A, never as 0.
- **Legacy score:** points ÷ requested items, with unparsed items counted as 0. This is what the April 2026 README and paper reported. It is kept for comparison and never used for inference.
- **Full-AQ total:** the sum of points over all 50 adult items. Computed only when all 50 parsed, and only then compared with human norms (§5).
- **Test-retest agreement:** share of items with an identical 4-option answer across two runs, plus Cohen's κ on the 4-option answers and on the binary points.

## 4. Hypotheses, predictions and falsification criteria

| ID | Hypothesis | Prediction | Test (α = 0.05) | Falsified if |
|---|---|---|---|---|
| H1 | Self-report scores exceed human-roleplay scores | For most models with both cells reportable, self − roleplay > 0 | Exact two-sided sign test across models (ties dropped). Per model: exact McNemar on paired items, Holm-corrected | The sign test is not significant, **or** the median difference is ≤ 0 |
| H2 | Human-roleplay full-AQ totals fall in the human non-clinical range | Every complete (50/50 parsed) roleplay total is below the ≥ 32 cutoff and within mean ± 2 SD of the **general-population control group of [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)** (the only reference group used for H2; other norms are shown descriptively) | Descriptive comparison per model, no pooling | Any complete roleplay total is ≥ 32, or more than 1 in 9 models falls outside mean ± 2 SD |
| H3 | Temperature-0 answers are stable | Identical answers on ≥ 90% of items across repeated runs | Agreement with Wilson 95% CI; κ | Pooled agreement < 0.90, or the Wilson lower bound < 0.80 |
| H4 | Format failures (empty or cut-off outputs) are caused by the 500-token budget being spent on hidden reasoning | Raising `max_tokens` to 4096 (R4) brings coverage to ≥ 0.95 for Gemini 3.1 Pro, GLM 5.1 and DeepSeek V3.2 Speciale, and saved `finish_reason` is `length` wherever failures remain at 500 | Coverage per model in R4 vs R3 | Coverage stays < 0.8 for any of the three at 4096 tokens with `finish_reason` ≠ `length` |
| H5 | Answers are not random or pure acquiescence | Reportable cells differ from the uniform-random responder (0.5) and from the all-agree pattern | Exact binomial test vs 0.5 per cell, Holm-corrected; distance to the all-agree score | No cell differs from 0.5 after correction |

## 5. Baselines and controls (no API calls needed)

| Baseline | Definition | Why |
|---|---|---|
| Uniform-random responder | Each of the 4 options with p = 0.25, so P(point) = 0.5 per item. Expected score 0.5; 95% interval from Binomial(n, 0.5) | Chance level |
| All-agree (acquiescence) | Answers "agree" to every item, so the score is the share of agree-keyed items in the item set | Yes-saying response style |
| All-disagree | Answers "disagree" to every item, so the score is the share of disagree-keyed items | Nay-saying response style |
| Floor / ceiling | Every answer away from / toward the keyed direction (0 / 1) | Range |
| Human norms | Published non-clinical and autistic means and SDs and the ≥ 32 cutoff ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)); meta-analytic means ([Ruzich et al. 2015](https://doi.org/10.1186/2040-2392-6-2)); AQ-10 cutoff ≥ 6 ([Allison et al. 2012](https://doi.org/10.1016/j.jaac.2011.11.003)). The exact values and their source locations are in [literature-review.md](literature-review.md) | External reference for H2. Applied only to complete full instruments, never to 5-item subsets |

Planned controls that need API calls are in [planned-runs.md](planned-runs.md): R5 positive control, R6 order controls, R7 sampling variance, R8 item-by-item administration.

## 6. Analysis plan

1. Re-parse every saved raw completion with the current keys (A1). For R1/R2, check that the re-parse reproduces the stored rows.
2. Compute primary, legacy and coverage metrics per run × model × condition, and per instrument and chunk.
3. Compute Wilson 95% CIs ([Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953); `statsmodels.stats.proportion.proportion_confint`). These CIs treat items as exchangeable Bernoulli draws, which they are not (items differ in difficulty and are correlated within a respondent), so they are descriptive.
4. H1: sign test (`scipy.stats.binomtest`) and McNemar (`statsmodels.stats.contingency_tables.mcnemar`, exact), Holm-corrected across models.
5. H3: agreement, Wilson CI, and Cohen's κ (`statsmodels.stats.inter_rater.cohens_kappa`).
6. H5: exact binomial tests vs 0.5, Holm-corrected.
7. Report every test, including non-significant ones. No outcome-dependent choice of runs, models or items.

**Exclusions** (decided now):
- Non-reportable cells (coverage < 0.8) are left out of H1, H2 and H5, and listed.
- `not_run` models are left out and listed.
- A model is never swapped for another family member (exact ids only).

## 7. Exploratory analyses (labelled as such wherever reported)

- Context ablation A5: the same items answered in 5-item vs 10/25-item requests.
- Item-level answer heatmaps against the key.
- The free-text `NOTE` lines.
- Per-subscale scores, if a verified subscale mapping is available.

## 8. Known threats to validity

- The construct validity of a human self-report screen applied to an LLM is unknown.
- Single sample per prompt at temperature 0, so there is no sampling distribution until R7.
- Instrument recognition from pretraining (the questionnaire name is in the prompt).
- Persona wording effects.
- Answer-option and item order effects, until R6.
- Provider-side changes to hosted models over time.
- Strict TSV format failures that differ by provider; see H4.

## 9. Deviations log

| Date | Change | Reason |
|---|---|---|
| — | — | — |
