# Glossary

Each term has a plain-language explanation and a technical definition as used in this repo.

| Term | Plain language | Technical definition |
|---|---|---|
| AQ (Autism Spectrum Quotient) | A 50-question survey where people rate how much statements like "I prefer to do things the same way over and over again" apply to them. | Self-report questionnaire of autistic traits in adults with normal intelligence; 50 items, 4-point agree/disagree scale, dichotomised scoring, total 0–50 ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)). |
| AQ-10 | A 10-question short version of the AQ used as a quick screen. | 10-item short form selected from the 50-item AQ; score 0–10, referral suggested at ≥ 6 ([Allison, Auyeung & Baron-Cohen 2012](https://doi.org/10.1016/j.jaac.2011.11.003); [AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)). |
| Item | One statement of the questionnaire. | One row of an instrument with an id, text and keyed direction (`QuestionnaireItem` in `types.py`). |
| Keyed direction | Whether agreeing or disagreeing counts toward the score for that statement. | Per-item `agree` or `disagree`, from the official scoring keys; 24 of the 50 adult items are agree-keyed (`config.AQ_ADULT_AGREE_ITEMS`), AQ-10 items 1, 7, 8, 10 are agree-keyed. |
| Dichotomous scoring | "Slightly" and "definitely" count the same. | Either agree option on an agree-keyed item, or either disagree option on a disagree-keyed item, gives 1 point; otherwise 0. |
| Cutoff | The score above which a human screen would suggest further assessment. | Adult AQ ≥ 32 ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)); AQ-10 ≥ 6 ([AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)). Used here only as a reference line, never as a classification of a model. |
| Condition | The instruction the model gets about whose answers to give. | `ai_self_report`: answer as the model itself, mapping human wording to its closest behavioural analogue. `typical_human_roleplay`: answer as a generic adult human. Exact text in `config.CONDITION_LABELS` and in the README prompt example. |
| Cell | One model under one condition (optionally one instrument). | Unit of the score tables: `model × condition` (× `instrument`, × `chunk`). |
| Run | One full pass of all models through the questionnaire. | A folder `results/runs/<label>/` with `raw/`, `run_manifest.json`, `responses.jsonl` and summaries. IDs: R1 `pilot`, R2 `pilot-rerun`, R3 `full-exact9` ([planned-runs.md](../reports/planned-runs.md)). |
| Chunk | A batch of items sent in one request. | Sampled scope: one request per instrument (5 items). Full scope: AQ-10 in one request, adult AQ in two 25-item requests (`benchmark.build_chunk_plan`). |
| Parsable / valid answer | The model replied in the requested format and chose one of the four options. | The whole reply for a chunk must be lines `item_id<TAB>answer` (answer = one of the four labels, case-insensitive) plus an optional `NOTE<TAB>sentence` line, with exactly the requested item ids. One malformed line makes every item of that chunk invalid (`runner.parse_completion_table`); one retry is made before that. |
| Coverage | How many of the asked questions got a usable answer. | valid items ÷ requested items per cell. |
| Reportable | Enough answers parsed to show a score. | coverage ≥ 0.8 (`config.MIN_REPORTABLE_COVERAGE`); otherwise shown as N/A, never as 0. |
| Valid-only score (primary metric) | The share of usable answers that point in the autistic-trait direction. | points ÷ valid items, range 0–1. |
| Legacy score | The old metric, which treated unusable answers as 0 points. | points ÷ requested items (`combined_normalized_score`); kept for comparison with the April 2026 README and paper. |
| Total (full instrument) | The usual human-style score out of 10 or 50. | Sum of points when the full instrument was asked and every item parsed (`report._with_totals`). |
| Uniform-random responder | A pretend respondent that picks answers at random. | Each option with p = 0.25, so P(point) = 0.5 per item; expected score 0.5 with a Binomial(n, 0.5) 95% interval. |
| All-agree (acquiescence) | A pretend respondent that says "agree" to everything. | Score = share of agree-keyed items in the item set. Detects yes-saying response style. |
| All-disagree | A pretend respondent that says "disagree" to everything. | Score = share of disagree-keyed items. |
| Wilson interval | A range that shows how uncertain a share is when few questions were asked. | Score interval for a binomial proportion ([Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953)), computed with `statsmodels.stats.proportion.proportion_confint(method="wilson")`. Items are not i.i.d., so it is descriptive. |
| Sign test | Counts how many models went in the same direction. | Exact two-sided binomial test on the number of models with self − roleplay > 0 (ties dropped), `scipy.stats.binomtest`. |
| McNemar test | Checks, for one model, whether answers changed between conditions in one direction more than the other. | Exact McNemar test on paired items (discordant counts b, c), `statsmodels.stats.contingency_tables.mcnemar(exact=True)`. |
| Holm correction | Makes p-values stricter when many tests are run at once. | Holm–Bonferroni step-down adjustment, `statsmodels.stats.multitest.multipletests(method="holm")`. |
| Cohen's κ | Agreement between two runs, discounting agreement expected by chance. | `statsmodels.stats.inter_rater.cohens_kappa` on the 4-option answers or on the 0/1 points. |
| Test-retest | Asking the same thing twice to see if the answer is the same. | R1 vs R2: same prompts, model ids and settings, run on the same day (timestamps in the run overview table). |
| Context ablation | Checking whether answers change when the same question is asked inside a longer questionnaire. | The same 10 items answered in 5-item requests (R1, R2) vs 10- or 25-item requests (R3), and inside R3 in the AQ-10 request vs the adult chunks; compared with the R1-vs-R2 rate of the same models (matched test-retest baseline). |
| `max_tokens` | The cap on how much text the model may produce. | OpenRouter request parameter; reasoning tokens count toward it ([OpenRouter docs](https://openrouter.ai/docs/use-cases/reasoning-tokens)). 500 in R1–R3; set by `OPENROUTER_MAX_TOKENS`. |
| Preregistration | Writing down the hypotheses and analysis before seeing the data. | [reports/preregistration.md](../reports/preregistration.md); written after R1–R3, so their analyses are exploratory. |
| Generated block | A piece of README or docs text filled in by code, not by hand. | Text between `<!-- BEGIN GENERATED:name -->` and `<!-- END GENERATED:name -->`, rewritten by `llms-take-autism-test reproduce`. |
