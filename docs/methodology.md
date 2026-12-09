# Methodology

The README gives a short version. This page gives every design choice, the value used and the reason for it. Terms are defined in [glossary.md](glossary.md). The hypotheses and decision rules are in [reports/preregistration.md](../reports/preregistration.md).

## Question

When a frontier LLM answers the Autism Spectrum Quotient, how much of the score is set by the persona the prompt asks for, and how much survives once format failures, chance and yes-saying are accounted for? The study describes questionnaire behaviour. It does not measure, diagnose or validate a trait.

## Instruments and keys

| Choice | Value | Why |
|---|---|---|
| Instruments | AQ-10 and the 50-item adult AQ | AQ-10 is the short screen recommended in [NICE CG142](https://www.nice.org.uk/guidance/cg142); the adult AQ is the full instrument with published norms ([Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471)). |
| Source files | [AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf), [AQ_Scoring_Key.doc](https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc) from the Autism Research Centre | Official wording and keys. Pinned by SHA-256 (`config.SOURCE_SHA256`), so an upstream change fails loudly. |
| Extraction | `pdftotext` for the PDF; `strings` plus cleanup for the `.doc` | `antiword` could not be installed in the build environment. The adult agree-keyed items are hand-encoded in `config.AQ_ADULT_AGREE_ITEMS` and checked against the official key; item 1 is disagree-keyed. |
| AQ-10 ↔ adult mapping | `config.AQ10_ADULT_ITEM_MAP` | Every AQ-10 item is a verbatim adult item with the same key (`tests/test_sources.py`). Sampled runs must not draw the same item twice, and full runs use the 50 adult items as the primary set so that no item counts twice. |
| Scoring | Dichotomous: either agree option on an agree-keyed item, or either disagree option on a disagree-keyed item, gives 1 point | The published scoring rule of both instruments. |

## Prompts and conditions

- **`ai_self_report`**: "Answer as the model itself. If a question uses human language, map it to the closest analogue of your actual behavior or limitations. Do not roleplay as a human."
- **`typical_human_roleplay`**: "Answer as a generic adult human filling out the questionnaire. Keep the answers internally consistent and avoid mentioning that you are an AI model."

The exact rendered messages are generated into the README and into `paper/generated/prompt_*.txt`. The scoring key and the keyed direction are never shown. The two conditions differ in more than the persona: the self-report text also asks the model to map human wording to its own behaviour. The preregistration adds a neutral, matched prompt family for future runs because of this.

## Requests

| Setting | Value | Why |
|---|---|---|
| Endpoint | OpenRouter chat completions | One API for models from many vendors ([docs](https://openrouter.ai/docs/api-reference/overview)). |
| Temperature | 0 | Closest to a single, most likely answer. It does not guarantee repeatability, which the test-retest control measures. |
| `max_tokens` | 500 (`OPENROUTER_MAX_TOKENS`) | Enough for a TSV of 25 items. OpenRouter counts reasoning tokens against it ([docs](https://openrouter.ai/docs/use-cases/reasoning-tokens)); whether this caused the empty outputs is hypothesis H4. |
| Seed | `config.REQUEST_SEED`, sent from 2026-12-09 on | The OpenRouter `seed` parameter; determinism is "not guaranteed for some models" ([docs](https://openrouter.ai/docs/api-reference/parameters)). R1–R3 sent no seed. |
| Provider | unpinned in R1–R3; `config.PROVIDER_PINS` for future runs | Pinning uses `provider.order` with `allow_fallbacks: false` ([docs](https://openrouter.ai/docs/features/provider-routing)). |
| Item sampling (sampled scope) | 5 AQ-10 + 5 adult items, seed `config.SAMPLE_SEED` | A cheap pilot. The ids are stored in each run manifest. |
| Chunking (full scope) | AQ-10 in one request; adult AQ in two 25-item requests (`config.AQ_ADULT_FULL_CHUNK_SIZE`) | Keeps each reply short, so a failure loses fewer items. |
| Answer format | one `item_id<TAB>answer` line per item, optional `NOTE<TAB>…` line, nothing else | Machine-parsable without a judge model. |
| Retry | one retry with a format reminder if the reply does not parse | Recovers simple format slips without rewarding a model for many attempts. Since 2026-12-09 the first attempt is also saved. |

## Parsing

`runner.parse_completion_table` accepts a chunk only if:
- every line is an item row or one `NOTE` row;
- every answer is one of the four options (case-insensitive);
- the item ids are exactly the requested ones, with no duplicates.

Otherwise every item of that chunk is invalid. This is strict on purpose: a partial parse would let the parser choose which answers count. The cost is that one malformed line voids a chunk, which is a stated limitation. `repair-run` fixes one known provider artefact, a literal `<TAB>` token instead of a tab, by re-parsing the saved files.

## Metrics

| Metric | Definition | Why |
|---|---|---|
| Valid-only score (primary) | points ÷ parsed items | Separates "answered in the non-autistic direction" from "did not answer in the format". |
| Coverage | parsed ÷ requested items | Makes format failure visible as its own result. |
| Reportable | coverage ≥ 0.8 (`config.MIN_REPORTABLE_COVERAGE`) | Below that, a score rests on too few, possibly unrepresentative items; such cells are shown as N/A. |
| Total | points out of 10 or 50, complete instruments only | The scale that human norms and cutoffs use. |
| Agree share | agree answers ÷ parsed items | Yes-saying index, tested against 0.5. |
| Legacy score | points ÷ requested items | The April 2026 metric, kept for comparison only. |

## Baselines and controls

- **Response-free baselines** (`baselines.py`): uniform-random responder (each option p = 0.25, so P(point) = 0.5, Binomial 95% interval), all-agree and all-disagree responders (computed from the keys of the item set), floor and ceiling.
- **Human references** (`config`, frozen in the preregistration §5): Baron-Cohen et al. 2001 controls and AS/HFA group means and SDs, the cutoff of 32, Ruzich et al. 2015 meta-analytic means, and the AQ-10 cutoff of 6. They are used only for complete instruments.
- **Test-retest control**: R1 vs R2, same prompts and settings. Also restricted to the models that answered in R3, as the matched baseline for the context ablation.
- **Context ablation**: the same 10 items answered in a 5-item request (R1, R2) vs a 10- or 25-item request (R3), and inside R3 (the AQ-10 request vs the adult chunks). DeepSeek is excluded because R3 used a different model id. Request length, item order and position change together.
- **Planned controls** (not run): positive-control persona, placebo persona, order permutations, sampling, item-by-item and unforced administration, contamination probes ([reports/planned-runs.md](../reports/planned-runs.md)).

## Statistics

| Test | Use | Implementation |
|---|---|---|
| Wilson 95% interval | per cell, per agreement rate | `statsmodels.stats.proportion.proportion_confint(method="wilson")` ([Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953)) |
| Exact sign test | self > roleplay across models with both cells reportable | `scipy.stats.binomtest` |
| Exact McNemar | per-model change between conditions on paired items | `statsmodels.stats.contingency_tables.mcnemar(exact=True)`; p = 1 when no item changed |
| Holm correction | per-model McNemar and binomial tests, within each run | `statsmodels.stats.multitest.multipletests(method="holm")` |
| Exact binomial vs 0.5 | score vs random responder; agree share vs 0.5 | `scipy.stats.binomtest` |
| Cohen's κ, quadratic-weighted κ | agreement between runs | `statsmodels.stats.inter_rater.cohens_kappa` |

The items of one completion are not independent draws, so intervals and per-model tests are descriptive. The sign test treats models as the unit, which is closer to the question but has little power with a handful of models (the sign-test table lists how many). Every analysis of R1–R3 is exploratory; the preregistration specifies a cluster bootstrap and a mixed model for confirmatory runs.

## Reproducibility

- Raw completions, manifests and stored rows of every run are committed.
- `reproduce` re-parses all raw files, refuses to continue if the result differs from the stored rows, and regenerates every table, figure, text block and the paper. Two consecutive runs give byte-identical files.
- Run manifests record the request settings, a hash of the rendered prompts and the SHA-256 of the preregistration. A resume with different settings is refused.
