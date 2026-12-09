# R2 `pilot-rerun`: same-day repeat of R1

**Date:** 2026-04-12, shortly after R1 (UTC timestamps in the README run overview). **Data:** [`results/runs/pilot-rerun/`](../../../results/runs/pilot-rerun/). **Status:** complete; exploratory.

## Goal

Validate the harness with a replacement OpenRouter API key. In hindsight this run is the only repeat of a run, so it became the test-retest control.

## Setup

Identical to [R1](../pilot/experiment.md): the same items, models, prompts and settings. Only the API key changed.

## Results

- Per-cell scores: [docs/results.md, R2](../../../docs/results.md#per-run-scores).
- Test-retest agreement with R1, pooled and per model: [docs/results.md](../../../docs/results.md#stability-test-retest-and-request-context-h3-exploratory) and the README [repeatability figure](../../../README.md#repeatability-and-request-context).
- The persona contrast repeats R1, so R2 is not independent evidence for it.

Learnings: [learnings.md](learnings.md).
