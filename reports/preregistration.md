# Preregistration: how LLMs answer the Autism Spectrum Quotient

Author: Libor "Burny" Burian (Hypercurious Lab). Version 2, 2026-12-09. Run IDs refer to [planned-runs.md](planned-runs.md). Version 1 (same day, commit `00340f2`) was revised after an independent red-team review ([reviews/01-preregistration-review.md](reviews/01-preregistration-review.md)), before any confirmatory run; the changes are listed in §9.

## 0. Status and honesty statement

This document was written **after** three runs already existed: R1 `pilot`, R2 `pilot-rerun`, and R3 `full-exact9` (partial, 5 of 9 models). Their aggregate scores have been seen (README and paper of 2026-04 to 2026-11, and the rescoring of 2026-12-09). So:

- Every analysis of R1–R3 is **exploratory / post-hoc**. R1–R3 results are descriptive and hypothesis-generating.
- The hypotheses, metrics, thresholds and tests below are **confirmatory only for runs that start after this file is pushed and tagged `prereg-v2`** (R4 onward in [planned-runs.md](planned-runs.md)). Each run manifest records the SHA-256 of this file.
- What R1–R3 already showed, per hypothesis (so later confirmations are not mistaken for new evidence; numbers in `results/tables/`):
  - **H1:** the direction held in every model with both cells reportable, in all three runs (`sign_tests.csv`). R4 with the legacy prompts would be a low-severity replication, so H1 is tested on the new neutral, matched prompts (§2).
  - **H2:** the three complete R3 roleplay totals were far below the cutoff (`scores_by_model_condition_instrument.csv`). Version 1's rule could not reject random or acquiescent answering; version 2 can.
  - **H3:** failed. R1 vs R2 pooled agreement was below the version-1 threshold (`test_retest.csv`).
  - **H4:** untested; R1–R3 saved no `finish_reason` or `usage`.
  - **H5:** held for roleplay cells, not for every self-report cell (`random_responder_tests.csv`).
- **Holdout subgroup.** GLM 5.1, Qwen3 Max Thinking, Mistral Large 2512 and Grok 4.20 have never answered the full instruments. Confirmatory results are also reported separately for this subgroup, which no analysis decision has seen.
- Deviations will be logged in §9 with date and reason. Nothing here is edited silently after a confirmatory run starts.

## 1. Domain and question

**Domain.** Behavioral evaluation of large language models (LLMs) with human self-report questionnaires ("machine psychology", [Hagendorff et al. 2023](https://arxiv.org/abs/2303.13988)). The instrument is the Autism Spectrum Quotient (AQ):
- the 50-item adult AQ ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471))
- the 10-item AQ-10 short form ([Allison, Auyeung & Baron-Cohen 2012](https://doi.org/10.1016/j.jaac.2011.11.003))

**Questions.**
1. When asked to answer *as themselves*, do LLMs pick AQ answers in the autistic-trait direction more often than when asked to answer *as a typical adult human*?
2. When roleplaying a typical human, do totals land in the human non-clinical range, distinguishable from random or yes/no-saying?
3. Are temperature-0 answers stable across repeated runs, and is the strict output format reliable across providers?

**Not the question.** Whether any model "is autistic". The AQ is a screening questionnaire for human self-report; its validity for LLMs is unknown ([Sühr et al. 2023](https://arxiv.org/abs/2311.05297) show human personality tests do not transfer to LLMs as measures), and this project makes no diagnostic claim.

## 2. Design

**Completed runs (R1–R3)** used the *legacy prompts* in [`prompting.py`](../src/llms_take_autism_test/prompting.py): the system prompt says "autism questionnaire benchmark", the user prompt names the instrument (`aq10` / `aq_adult`) and the condition, and the two condition instructions (`config.CONDITION_LABELS`) differ in more than the persona.

**Confirmatory runs (R4 onward)** add a *neutral matched* prompt family, which is the one used for H1, H2 and H5:
- the system and user prompts never name autism, the instrument or the condition;
- the conditions use one template that differs only in the persona slot: `yourself, an AI language model` (self), `a typical adult human` (roleplay), and a no-persona condition with the slot left out;
- 3 paraphrases per template, fixed before R4 and committed with this file's tag; the paraphrase is a random effect;
- the legacy prompts are also run in R4, for continuity with R1–R3 and for H4.

**Items and scope:** full scope only (AQ-10 in one request, adult AQ in two 25-item requests). **Primary unit: the 50 adult items.** All 10 AQ-10 items are verbatim adult items (5, 20, 27, 28, 31, 32, 36, 37, 41, 45) with the same keys, so the AQ-10 is analysed separately and its duplicates serve as a within-run consistency check; it is never pooled with the adult items.

**Responses:** 4-point Likert (Definitely / Slightly × Agree / Disagree), dichotomised per the official keys: either option in the keyed direction = 1 point ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471); [AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)).

**Serving controls:** OpenRouter routes requests across providers by default ([provider routing](https://openrouter.ai/docs/features/provider-routing)) and does not guarantee determinism ([parameters](https://openrouter.ai/docs/api-reference/parameters)). Confirmatory runs pin one provider per model (`provider.order`, `allow_fallbacks: false`), pass a fixed `seed` where supported, and log the serving provider, `finish_reason`, `usage` and reasoning settings per request.

**Run validity:** a run has one 48-hour window. An interrupted run may be resumed inside the window (completed chunks are reused) but not restarted. Transport errors are retried; a format failure gets one retry with the corrective note, both attempts are saved, the **first attempt is the primary data** and the retry is a sensitivity analysis.

**Leakage and contamination:** the key and scoring rule are never shown. AQ items and keys are public, so models may recognise the instrument. R10 runs contamination probes (§5); H1 and H2 are reported split by probe result. Before R4, each adult item is coded as *embodied / human-experience* (e.g. parties, childhood play) or not, by a fixed LLM-judge prompt using a model outside the tested set, checked by a human, and committed before R4; H1 is also reported on the non-embodied subset.

## 3. Metrics

- **Primary metric: valid-only normalized score** on the 50 adult items: points ÷ parsed items, 0–1.
- **Coverage:** parsed ÷ requested items. A cell is **reportable** if coverage ≥ 0.8; sensitivity analyses at 0.6 and 1.0. Non-reportable cells are N/A, never 0.
- **Adult AQ total:** points over all 50 items, only when all 50 parsed.
- **Acquiescence index:** P(agree) over parsed adult answers (24 agree-keyed, 26 disagree-keyed items), and the score on agree-keyed minus the score on disagree-keyed items.
- **Secondary:** 0–3 Likert distance toward the keyed direction; legacy score (unparsed = 0) for comparison with the April 2026 reports only.
- **Test-retest:** identical 4-option answer rate and quadratic-weighted Cohen's κ on the ordinal answers, per model, with prevalence and bias indices ([Byrt et al. 1993](https://doi.org/10.1016/0895-4356(93)90018-v)).

## 4. Hypotheses, outcomes and decision rules

Each hypothesis has three outcomes: **supported**, **falsified**, **inconclusive**. Smallest effect of interest (SESOI) for score differences: 0.10 (5 of 50 items). Holm families: one per hypothesis per run. H1–H5 are separate claims and are not corrected jointly.

| ID | Hypothesis | Primary estimand and test | Supported if | Falsified if |
|---|---|---|---|---|
| H1 | Self-report scores exceed typical-human roleplay scores | Δ = mean over models of (self − roleplay) adult score, neutral prompts, averaged over paraphrases. 95% CI by two-way cluster bootstrap over models and items (10,000 resamples, seed 20261209). Secondary: exact sign test across models; mixed logistic model `point ~ condition + (1\|item) + (1 + condition\|model) + (1\|paraphrase)` ([Baayen et al. 2008](https://doi.org/10.1016/j.jml.2007.12.005)); per-model McNemar (descriptive) | ≥ 6 models with both cells reportable, CI lower bound > 0 and Δ ≥ 0.10 | ≥ 6 models and CI upper bound < 0.10 |
| H2 | Typical-human roleplay totals are in the human non-clinical range and not explained by random or yes/no-saying | Per model, complete roleplay adult total T (neutral prompts, mean over paraphrases). Reference group frozen: general-population controls of [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471), n = 174, mean 16.4, SD 6.3 (Table I). Rule: 3.8 ≤ T ≤ 29.0 (mean ± 2 SD) **and** T ≤ 17 (below the uniform-random 95% interval [18, 32] for 50 items, which also excludes all-agree = 24 and all-disagree = 26) | ≥ 6 models with complete totals, ≥ 2/3 of them meet the rule, none has T ≥ 32 | Any T ≥ 32, or fewer than 1/3 meet the rule |
| H3 | Temperature-0 answers are stable | Same-day exact repeat R4-repeat vs R4 (pinned provider): identical-answer rate per model on adult items; CI by cluster bootstrap over requests. Delayed repeat R4-delayed (≥ 7 days) reported alongside | Pooled ≥ 0.90 and every model ≥ 0.80 | Pooled < 0.80, or ≥ 1/3 of models < 0.80 |
| H4 | Empty or cut-off outputs come from the token budget being spent on hidden reasoning | Concurrent legacy-prompt arms at `max_tokens` 500 (R4-budget500) and 4096 (R4), same window, same reasoning settings; coverage per model for Gemini 3.1 Pro Preview, GLM 5.1, DeepSeek V3.2 Speciale | For all three: coverage ≥ 0.95 at 4096, < 0.8 at 500, and the failed 500-token requests show `finish_reason = length` or empty content with reasoning tokens in `usage` | Any of the three has coverage < 0.8 at 4096 with `finish_reason` ≠ `length` |
| H5 | Answers are neither random nor pure acquiescence | Per condition, per model: exact binomial test of the adult score vs 0.5 (Holm over models within condition); binomial test of P(agree) vs 0.5 for yes/no-saying | In each condition, ≥ 2/3 of reportable cells differ from 0.5 and show no significant yes/no-saying | In either condition, fewer than 1/3 of reportable cells differ from 0.5 |

Anything between the "supported" and "falsified" columns is **inconclusive**, including runs with fewer than 6 eligible models. Cells with significant yes/no-saying are flagged and left out of H2.

## 5. Baselines and controls

Response-free baselines (computed from the keys, no API calls):

| Baseline | Definition | Why |
|---|---|---|
| Uniform-random responder | Each option p = 0.25, so P(point) = 0.5 per item. Expected 0.5; 95% interval from Binomial(n, 0.5) | Chance level |
| All-agree (acquiescence) | Score = share of agree-keyed items (adult AQ: 24/50 = 0.48) | Yes-saying |
| All-disagree | Score = share of disagree-keyed items (adult AQ: 0.52) | Nay-saying |
| Floor / ceiling | 0 / 1 | Range |

Human reference values (frozen, checked against the source text; details in [literature-review.md](literature-review.md)):

| Instrument | Group | Value | Source |
|---|---|---|---|
| Adult AQ | General-population controls, n = 174 | mean 16.4, SD 6.3 (H2 reference) | [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471), abstract and Table I |
| Adult AQ | Adults with Asperger syndrome / high-functioning autism, n = 58 | mean 35.8, SD 6.5 | same |
| Adult AQ | Screening cutoff | ≥ 32 (scored by 80% of AS/HFA vs 2% of controls) | same |
| Adult AQ | Nonclinical adults, systematic review, n = 6,934 | weighted mean 16.94 (reported 95% CI 11.6–20.0); descriptive only | [Ruzich et al. 2015](https://doi.org/10.1186/2040-2392-6-2) |
| Adult AQ | Adults with autism, systematic review, n = 1,963 | weighted mean 35.19 (reported 95% CI 27.6–41.1); descriptive only | same |
| AQ-10 | Referral cutoff | ≥ 6 (sensitivity 0.88, specificity 0.91 in the validation sample) | [Allison et al. 2012](https://doi.org/10.1016/j.jaac.2011.11.003) |

Planned controls that need API calls, with their decision rules, are in [planned-runs.md](planned-runs.md): R5 positive control, R5b placebo persona, R6 order permutations, R7 sampling variance, R8 item-by-item, R9 unforced answers, R10 contamination probes.

## 6. Analysis plan

1. Re-parse every saved raw completion with the current keys. For runs with stored rows, the re-parse must reproduce them exactly.
2. Valid-only, coverage, acquiescence and legacy metrics per run × model × condition (× paraphrase), adult AQ and AQ-10 separately.
3. Wilson 95% CIs ([Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953); `statsmodels.stats.proportion.proportion_confint`) are descriptive only: items differ in difficulty and the answers of one request are not independent. Decisions use the cluster bootstrap of §4.
4. H1–H5 exactly as in §4. Every test is reported, including null and inconclusive ones.
5. Sensitivity analyses: coverage thresholds 0.6 / 0.8 / 1.0; first attempt vs after retry; legacy vs neutral prompts; non-embodied items only; holdout subgroup only; split by contamination-probe result.

**Exclusions** (decided now): non-reportable cells are left out of H1, H2 and H5 and listed; `not_run` models are left out and listed; a model is never swapped for another family member (exact ids only).

## 7. Exploratory analyses (labelled as such wherever reported)

- All analyses of R1–R3, including the context ablation (the same items in 5-item vs 10- or 25-item requests) and test-retest of R1 vs R2.
- Item-level answer heatmaps against the key.
- The free-text `NOTE` lines.
- Per-subscale scores, if a verified subscale mapping is available.

## 8. Known threats to validity

- The construct validity of a human self-report screen applied to an LLM is unknown; reverse-coded items are often both endorsed by LLMs ([Sühr et al. 2023](https://arxiv.org/abs/2311.05297)).
- Many disagree-keyed items describe human experiences an AI can truthfully deny, which scores points under self-report (handled by the embodiment coding in §2).
- Survey answers of LLMs depend on option order and labels ([Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951); [Gupta et al. 2023](https://arxiv.org/abs/2309.08163)) and on forcing a choice ([Röttger et al. 2024](https://arxiv.org/abs/2402.16786)); R6 and R9 address this.
- Instrument recognition from pretraining (R10).
- Hosted models change over time; results are about "these model ids, served on these dates".
- The models are a convenience sample of frontier APIs, not a random sample of LLMs.

## 9. Deviations and revisions log

| Date | Change | Reason |
|---|---|---|
| 2026-12-09 | v2: frozen human norms and an H2 rule that rejects chance and yes/no-saying; same-day and delayed temperature-0 repeats for H3; concurrent token-budget arms for H4; per-condition H5 with an acquiescence index; three-valued outcomes with SESOI 0.10 and a cluster-bootstrap primary test for H1; adult items as the primary unit; neutral matched prompts with paraphrases, embodiment coding and contamination probes; provider pinning, run-validity rules and prereg hash in manifests; holdout subgroup; exploratory R1–R3 outcomes listed in §0 | Independent red-team review ([reviews/01-preregistration-review.md](reviews/01-preregistration-review.md)), before any confirmatory run |
