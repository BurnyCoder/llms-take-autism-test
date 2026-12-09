# R3 `full-exact9`: full instruments, exact 9-model set (interrupted)

**Date:** 2026-04-12 (UTC timestamp in the run manifest); raw files committed 2026-12-09. **Data:** [`results/runs/full-exact9/`](../../../results/runs/full-exact9/). **Status:** partial; exploratory.

## Goal

Ask the complete AQ-10 and 50-item adult AQ of a fixed, exact set of 9 frontier models, so that totals can be compared with human norms.

## Setup

| Setting | Value |
|---|---|
| Items | all 10 AQ-10 items in one request; adult AQ items 1–25 and 26–50 in two requests |
| Models | `exact_frontier_9` preset: exact OpenRouter ids, no fallback (DeepSeek V3.2 Speciale replaces DeepSeek V3.2; Grok 4.20 added) |
| Other settings | as R1 (temperature 0, `max_tokens` 500, no seed, unpinned providers, one format retry) |
| Primary item set | the 50 adult items; the AQ-10 is reported separately because its items repeat adult items |

## What happened

The run log ends at `z-ai/glm-5.1 | ai_self_report | aq10`. Claude, GPT, Gemini, Llama and DeepSeek V3.2 Speciale were reached; GLM, Qwen, Mistral and Grok never were. The runner wrote `run_manifest.json` and `responses.jsonl` only at the end, so both were missing. On 2026-12-09 they were reconstructed from the raw files (`status: partial`, `reconstructed_from`), with the unreached models marked `not_run` and excluded rather than scored. DeepSeek V3.2 Speciale's files are empty, and Gemini's are cut off, so only Claude, GPT and Llama have reportable cells.

## Results

- Per-cell scores and totals vs human norms: [docs/results.md, R3](../../../docs/results.md#per-run-scores), README [totals](../../../README.md#full-instrument-totals-vs-human-norms-r3).
- Every answer: README [item heatmap and animation](../../../README.md#what-the-model-answered).
- Request-context ablation against R1/R2: [docs/results.md](../../../docs/results.md#stability-test-retest-and-request-context-h3-exploratory).

Learnings: [learnings.md](learnings.md).
