# A1–A5: offline rescoring, baselines, controls and audit (2026-12-09)

**Data:** `results/tables/`, `results/figures/`, `paper/generated/`. **API calls:** none. **GPU:** none.

## Goal

Turn the three saved runs into numbers that separate the persona effect from format failure, chance, yes-saying and run-to-run noise, without spending credits on new runs. Make every number regenerable with one command.

## What was done

| ID | Analysis | Output |
|---|---|---|
| A1 | Re-parse every raw completion with the corrected key; reconstruct R3's manifest; check R1/R2 re-parses against the stored rows (labels, ids, chunks, raw paths and notes included) | rescored `responses.jsonl`; `reproduce` stops on any mismatch |
| A2 | Valid-only scores, coverage, Wilson 95% intervals, totals for complete instruments | `scores_by_model_condition*.csv` |
| A3 | Response-free baselines (random, all-agree, all-disagree, floor, ceiling) and frozen human norms | `baselines.csv` |
| A4 | Test-retest R1 vs R2 (identical answer, same point, Cohen's κ, quadratic κ), per model and per condition | `test_retest.csv` |
| A5 | Request-context ablation (R1/R2 vs R3; within R3) with the matched-model test-retest baseline | `context_ablation.csv` |
| A6 | Persona tests (sign test, McNemar + Holm), random-responder and yes-saying tests | `condition_contrast.csv`, `sign_tests.csv`, `random_responder_tests.csv` |
| A7 | Output-failure classification per request | `output_failures.csv` |
| A8 | Two red-team reviews (preregistration; code and results) and their fixes | [reports/reviews/](../../reviews/) |

## Results

The README [results section](../../../README.md#results) and [docs/results.md](../../../docs/results.md). `reproduce` run twice in a row gives byte-identical outputs.

Learnings: [learnings.md](learnings.md).
