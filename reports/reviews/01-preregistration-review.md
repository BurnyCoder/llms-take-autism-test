# Red-team review: preregistration `docs/preregistration` @ 00340f2

Read: `reports/preregistration.md` and `reports/planned-runs.md` (on that branch); in the working tree, `config.py`, `prompting.py`, `openrouter.py`, `runner.py`, `stats.py`, `baselines.py`, `results/tables/*.csv` and R3 `raw/`. *(expl.)* marks exploratory R1–R3 numbers, taken from the results tables or computed with `scipy`.

**Verdict.** H2 and H3 cannot test what they claim. H1 is confounded by the prompt design, and its rule treats non-significance as falsification. Fix all three before R4.

## Critical

**C1. H2 has no fixed numbers and passes a random responder.** (§4 H2; §5 "Human norms")
- The norm values are said to be in `literature-review.md`. That file is on no branch, and `config.HUMAN_NORMS = []`.
- [Baron-Cohen 2001](https://doi.org/10.1023/A:1005653411471) controls (16.4 ± 6.3) give a ±2 SD band of [3.8, 29.0].
  - A uniform-random responder passes H2 with P = 0.90.
  - All-agree (24) and all-disagree (26) always pass.
- [Ruzich 2015](https://doi.org/10.1186/2040-2392-6-2) gives a mean with a CI, not a population SD, so the SD is a free choice.
- The R3 roleplay totals (5, 6, 6) sit 1.65–1.81 SD below the control mean *(expl.)*, so that choice decides H2 on data already seen.
- **Fix:** freeze one source, group, mean and SD. Require totals to differ from the random, all-agree and all-disagree baselines. Add the competing "hyper-typical" prediction (total < mean − 1 SD).

**C2. H3 has no confirmatory run and is already falsified.** (§4 H3; planned-runs)
- No temperature-0 repeat is planned. R7 uses T = 0.7.
- R1 vs R2 pooled agreement is 0.846, Wilson [0.774, 0.898], which fails both criteria. DeepSeek is at 0.55 (`test_retest.csv`) *(expl.)*.
- A Wilson bound is the decision rule, although §6.3 calls Wilson descriptive.
- Agreement is pooled across models.
- H3 has no exclusion rule: GLM and Gemini cells with 5 of 10 items parsed are in the pool.
- **Fix:** add an exact repeat on the same day with a pinned provider, plus one ≥ 7 days later. Use per-model criteria with a cluster bootstrap over requests. Disclose that R1/R2 contradict H3.

**C3. The prompt reveals the construct.** (§2 "Leakage control")
- The system prompt says "You are completing an **autism** questionnaire benchmark". The user prompt shows `Questionnaire: aq_adult` and `Condition: typical_human_roleplay`.
- The key is public: the repo downloads ARC's `AQ_Scoring_Key.doc`.
- Told "typical" on an autism questionnaire, a model needs only to know which direction is autistic. In R3 roleplay, 0–1 of 32 disagree-keyed items scored per model *(expl.)*.
- **Fix:** use a neutral prompt with no instrument or condition names. Preregister contamination probes: guided completion of item stems ([Golchin & Surdeanu 2023](https://arxiv.org/abs/2308.08493)), and asking for the instrument name and each item's keyed direction. Report H1 and H2 split by probe result.

**C4. H1 is near-guaranteed by design.** (§2; `CONDITION_LABELS`)
- The two conditions differ in at least three ways:
  - self-report says "behavior or **limitations**" and "Do not roleplay as a human";
  - only roleplay says "Keep the answers internally consistent".
- Many disagree-keyed items describe human experiences an AI can truthfully deny (parties, meeting people, childhood pretend play), and each denial scores a point.
- My own post-hoc coding of 18 such items gives R3 self-report 43/54 = 0.80 on them vs 0.60 on the rest. This is an illustration, not evidence.
- **Fix:**
  - Use templates that differ only in the persona slot.
  - Use ≥ 3 paraphrases per condition as a random effect ([Röttger 2024](https://arxiv.org/abs/2402.16786): answers are not paraphrase-robust).
  - Have items coded blind for embodiment before R4, and test H1 on the non-embodied subset.
  - Add a no-persona condition.
  - Add a control questionnaire with the same embodiment load and no autism content (predicted Δ ≈ 0).

**C5. "Not significant" counts as "falsified", and the test is underpowered.** (§4 H1)
- Exact two-sided sign test:
  - n ≤ 5 models cannot reach p < 0.05 (R3: n = 3, p ≥ 0.25);
  - n = 6–8 needs unanimity;
  - n = 9 needs ≥ 8/9 (7/9 gives p = 0.18).
- If each model's true P(Δ > 0) is 0.8, power at n = 9 is 0.44.
- If H4 fails for ≥ 4 models, H1 is "falsified" automatically.
- The models are a correlated convenience sample.
- **Fix:**
  - Use three outcomes: supported, falsified, inconclusive.
  - Falsify only if the CI excludes a stated smallest effect of interest; call n < 6 inconclusive.
  - Name the target as "these model ids on date D".
  - Make the primary analysis a GLMM: `point ~ condition + (1|item) + (1+condition|model) + (1|prompt)` ([Baayen et al. 2008](https://doi.org/10.1016/j.jml.2007.12.005)). Keep the sign test as secondary.

## Major

**M1. The 60-item cell counts 10 items twice.** (§3 "optionally × instrument")
- All AQ-10 items are verbatim adult items (5, 20, 27, 28, 31, 32, 36, 37, 41, 45) with the same keys; I checked against `.cache/sources/parsed`.
- The R3 scores, McNemar and the H5 binomials therefore count them twice.
- **Fix:** make the 50 adult items primary and drop "optionally". Analyse the AQ-10 separately; its duplicates give a free consistency check.

**M2. Item-level tests treat answers from one completion as independent.** (§4; §6.4)
- Each chunk is one generation, so R3's 60 pairs per model come from 3 requests per condition. McNemar p ≈ 10⁻⁹ overstates the evidence.
- H5's binomial test is valid against an iid random null, but that is a trivial bar.
- **Fix:** keep McNemar descriptive. Define the Holm families: one per hypothesis per run (H1: k models; H5: 2k adult cells). State whether H1–H5 are corrected jointly or gatekept.

**M3. H5 cannot detect acquiescence.** (§4 H5; §5)
- On the adult AQ, all-agree scores 0.48 and all-disagree 0.52 (`baselines.csv`), so ≈0.5 fits random, yes-saying and nay-saying alike.
- "Distance to all-agree" has no threshold.
- The roleplay cells (p ≈ 10⁻¹⁰) secure H5 on their own, while Llama self-report has p = 0.37 *(expl.)*.
- **Fix:** test per condition. Add an acquiescence index (P(agree); agree-keyed minus disagree-keyed score) and negated-item pairs. Reverse-coding reduces but does not remove desirability bias ([Salecha et al. 2024](https://arxiv.org/abs/2405.06058)).

**M4. H4 has an escape hatch and confounds.**
- R3 saved no `finish_reason`: Gemini output stops after 3 rows and DeepSeek files are 0 bytes.
- GLM never ran in R3.
- R4 also differs from R3 by about 8 months and by provider routing.
- Coverage in [0.8, 0.95) has no outcome, and `length` at 4096 tokens never falsifies.
- **Fix:** run concurrent 500- and 4096-token arms. Fix the `reasoning` settings. Give an outcome rule for every coverage range.

**M5. Serving nondeterminism is not controlled.** (§8)
- `openrouter.py` sends `temperature: 0` with no provider pin and no seed, and does not log the serving provider.
- By default OpenRouter picks a provider at random for each request, weighted by price, latency and reliability ([provider routing](https://openrouter.ai/docs/features/provider-routing)).
- Its own [parameters page](https://openrouter.ai/docs/api-reference/parameters) says "Determinism is not guaranteed for some models".
- [Atil et al. 2024](https://arxiv.org/abs/2408.04667) report up to 15% accuracy swings across runs under "deterministic" settings.
- **Fix:** set `provider.order` with `allow_fallbacks: false`. Log the provider, seed and parameters.

**M6. Researcher degrees of freedom are still open.**
- It is unspecified whether a partial R4 may be resumed or rerun.
- The format retry changes the prompt, and its output is kept as data.
- The 0.8, 0.90/0.80 and 0.95 thresholds and the "1 in 9" rule were set after seeing the data. "1 in 9" is undefined when fewer than 9 models are reportable.
- R5–R8 have no predictions or decision rules.
- **Fix:**
  - Write a run-validity rule: retries for transport errors only, one 48-hour window.
  - Run sensitivity analyses at coverage 0.6, 0.8 and 1.0.
  - R5 passes if the adult total is ≥ 32 in ≥ 8/9 models.
  - R6/R8 pass if the sign of Δ is preserved.

**M7. The honesty statement does not prevent HARKing ([Kerr 1998](https://doi.org/10.1207/s15327957pspr0203_4)).** (§0)
- §0 does not say what R1–R3 showed: H1 held in 6/6, 6/6 and 3/3 models, H2 in 3/3, H5 held, and H3 failed.
- R4 mostly replicates the same prompts on overlapping models, so success there is a low-severity test.
- The branch is not pushed (origin has only `main`), and git dates are set by the author.
- **Fix:**
  - List the exploratory outcome for each hypothesis.
  - Pre-specify GLM, Qwen, Mistral and Grok (never run at full scope) as a holdout subgroup.
  - Push, tag and register (OSF), and put the prereg hash in every run manifest.
- See [Lones 2021](https://arxiv.org/abs/2108.02497) §2.3 "Don't look at all your data" and §4.3 "Do avoid sequential overfitting".

## Minor

- **m1. κ:** use weighted κ for the ordinal 4-point answers. Binary κ with roleplay points at about 0.1 hits the high-agreement-low-κ paradox ([Feinstein & Cicchetti 1990](https://doi.org/10.1016/0895-4356(90)90158-L)), and it is already NaN for GLM and Gemini. Report agreement with bias and prevalence indices ([Byrt et al. 1993](https://doi.org/10.1016/0895-4356(93)90018-v)), per model.
- **m2.** Dichotomising discards the 4-point information. Add a 0–3 Likert score as a secondary metric.
- **m3. R6:** use ≥ 5 seeded permutations instead of one reversal, randomise chunk membership, and separate position bias from label bias ([Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951): models favour "A", and answers trend toward uniform once order is randomised).
- **m4.** Forced choice forces made-up answers on embodied items, and models answer differently when not forced (Röttger et al.). Add an unforced arm that logs refusals.
- **m5.** R5 measures stereotype knowledge. Add a placebo-persona negative control to calibrate H1's false-positive rate.
- **m6.** The R8 citation [arXiv 2512.04124](https://arxiv.org/abs/2512.04124) is correct (AQ totals differ between item-by-item and whole-questionnaire formats). Salecha et al. add that LLMs infer they are being evaluated from the number of questions.

## Required before confirmatory runs (in priority order)

1. Freeze the H2 norms, and make H2 reject the random and acquiescent baselines (C1).
2. Add a temperature-0 repeat arm with per-model H3 criteria (C2).
3. Neutral, matched, paraphrased prompts; blind embodiment coding; contamination probes (C3, C4).
4. Supported / falsified / inconclusive outcomes with a minimum n; GLMM primary (C5, M2).
5. The 50 adult items as the primary unit; acquiescence index; H5 per condition (M1, M3).
6. Pin the provider, log metadata, and run concurrent token-budget arms (M4, M5).
7. Run-validity rules and decision rules for R5–R8 (M6).
8. Exploratory outcomes in §0; push, tag and register; hash in manifests (M7).

## Response (author, 2026-12-09, before any confirmatory run)

All eight required changes were adopted in preregistration version 2 (§9 of [preregistration.md](../preregistration.md)):

| Issue | Action |
|---|---|
| C1 H2 norms and chance baselines | Frozen to Baron-Cohen et al. 2001 controls (16.4, SD 6.3); rule now also requires T ≤ 17, outside the random interval [18, 32], which excludes all-agree (24) and all-disagree (26) |
| C2 H3 has no confirmatory run | Added R4-repeat (same day, pinned provider) and R4-delayed (≥ 7 days); per-model criteria; R1/R2 failure disclosed in §0 |
| C3 construct revealed by the prompt | Neutral prompt family without instrument, condition or "autism"; contamination probes R10; H1/H2 split by probe result |
| C4 H1 near-guaranteed | Persona-slot-only templates, 3 paraphrases, no-persona condition, embodiment coding with H1 on non-embodied items |
| C5 non-significance as falsification | Three outcomes, SESOI 0.10, cluster-bootstrap primary test, n ≥ 6 models else inconclusive; mixed model as secondary |
| M1 double-counted AQ-10 items | Adult 50 items are the primary unit; AQ-10 analysed separately. The exploratory R3 tables will be changed the same way |
| M2 non-independent items | McNemar and Wilson are descriptive; Holm families defined per hypothesis per run |
| M3 acquiescence | Per-condition H5 with an acquiescence index and P(agree) test |
| M4 H4 escape hatch | Concurrent 500 vs 4096 arms with outcome rules |
| M5 serving nondeterminism | Provider pinning, seed, logging of provider and metadata |
| M6 degrees of freedom | Run-validity rule, first attempt as primary, coverage sensitivity analyses, decision rules for R5–R10 |
| M7 HARKing | Exploratory outcomes listed in §0, holdout subgroup, `prereg-v2` tag, prereg hash in manifests |
| m1–m6 | Weighted κ with prevalence/bias indices; Likert 0–3 secondary metric; seeded permutations (R6); unforced arm (R9); placebo persona (R5b); R8 citation kept |

Not adopted: OSF registration (the git tag and public GitHub history serve as the timestamp; OSF can be added later).

## Errata (final audit, 2026-12-09)

The final audit re-checked the quoted numbers above against the current `results/tables/`; the review text is kept as written.

| Claim above | Correction | Source |
|---|---|---|
| "0–1 of 32 disagree-keyed items scored per model" | The adult AQ has 26 disagree-keyed items; R3 roleplay scored 0–1 of those 26 per model | `config.AQ_ADULT_AGREE_ITEMS` (24 agree-keyed), `results/runs/full-exact9/responses.jsonl` |
| "Llama self-report has p = 0.37" | p = 0.32 (exact binomial vs 0.5, 29/50) | `random_responder_tests.csv` |
| "The roleplay cells (p ≈ 10⁻¹⁰)" | p between 4×10⁻⁹ and 3×10⁻⁸ (5–6 points of 50) | `random_responder_tests.csv` |

Checked and unchanged: pooled R1 vs R2 agreement 0.846 [0.774, 0.898], DeepSeek 0.55, the GLM and Gemini 5-of-10 cells, sign-test p-values for 7/9, 5/5 and 3/3 models (0.18, 0.0625, 0.25), and power 0.44 at n = 9 with P = 0.8.
