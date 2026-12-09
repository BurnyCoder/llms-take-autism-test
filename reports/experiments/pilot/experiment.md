# R1 `pilot`: sampled AQ, 8 model families

**Date:** 2026-04-12 (UTC timestamp in the run manifest). **Data:** [`results/runs/pilot/`](../../../results/runs/pilot/). **Status:** complete; exploratory (predates the [preregistration](../../preregistration.md)).

## Goal

Check that the harness works end to end and get a first look at the persona contrast cheaply, before paying for full instruments.

## Setup

| Setting | Value |
|---|---|
| Items | 5 AQ-10 + 5 adult-AQ items, sampled with `config.SAMPLE_SEED`; ids in `run_manifest.json` |
| Models | `pilot` preset: 8 families, each resolved to a preferred OpenRouter id (DeepSeek = `deepseek/deepseek-v3.2`) |
| Conditions | `ai_self_report`, `typical_human_roleplay` |
| Requests | one per model × condition × instrument (5 items each); temperature 0; `max_tokens` 500; no seed; providers unpinned; one format retry |
| Metric | then: legacy score (invalid = 0); now: valid-only score with coverage ([methodology](../../../docs/methodology.md#metrics)) |

## Results

- Per-cell scores: [docs/results.md, R1](../../../docs/results.md#per-run-scores). Figure: [`model_scores.png`](../../../results/runs/pilot/model_scores.png).
- Persona contrast and sign test: [docs/results.md](../../../docs/results.md#self-report-vs-roleplay-h1-exploratory).
- Format failures: Gemini 3.1 Pro Preview (cut-off text) and GLM 5.1 (empty AQ-10 files); counts in the README [data-quality list](../../../README.md#data-quality-negative-results).

Learnings: [learnings.md](learnings.md).
