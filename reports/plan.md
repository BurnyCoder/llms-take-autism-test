# Plan

Status as of 2026-12-09. The confirmatory design is fixed in [preregistration.md](preregistration.md) (tag `prereg-v2`); the run list is in [planned-runs.md](planned-runs.md).

## Done

- Harness, three exploratory runs (R1–R3) and offline rescoring with baselines, controls and tests.
- Preregistration with red-team review; literature and state-of-the-art reviews.
- Code-and-results red-team review with fixes ([reviews/02-code-results-review.md](reviews/02-code-results-review.md)).
- NeurIPS-style paper ([paper.pdf](paper.pdf)) and README, docs and reports generated from the result tables.
- Interactive results website on GitHub Pages (<https://burnycoder.github.io/llms-take-autism-test/>), drawn from `site/data/results.json`.
- Hugging Face dataset (https://huggingface.co/datasets/BurnyCoder/llms-take-autism-test) with responses, raw completions, manifests, tables and figures, in one collection (https://huggingface.co/collections/BurnyCoder/llms-take-an-autism-test-6b197f535888c954ecad276c).

- Docstrings with local and global context in every module (PR #11) and a final fact, citation and link audit ([reviews/03-final-audit.md](reviews/03-final-audit.md)).

## Next (no API calls)

1. Coverage sensitivity (0.6 and 1.0), lenient-parser sensitivity and a cluster bootstrap over models and items on R1–R3 (exploratory).
2. Choose a licence for the code (the author's decision; see the audit).

## Then (needs OpenRouter credits)

1. Fill `config.PROVIDER_PINS` with one provider per model; implement the neutral paraphrased prompt family, the cluster bootstrap and mixed model, and first-attempt-primary analysis (prereg §2, §6).
2. R4 and R4-budget500 in one window; R4-repeat the same day; R4-delayed a week or more later.
3. Controls: R5 and R5b personas, R6 permutations, R7 sampling, R8 item-by-item, R9 unforced answers, R10 contamination probes.
4. Add each run to `config.RUN_IDS`, regenerate, and report confirmatory results against the preregistered decision rules.
