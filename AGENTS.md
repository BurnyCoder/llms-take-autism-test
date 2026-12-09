# AGENTS

## Objective
- Reproducible benchmark in which LLMs answer Autism Spectrum Quotient items through OpenRouter, under `ai_self_report` and `typical_human_roleplay`.
- Deliver code, raw completions, logs, analysis tables and figures, generated README/docs/report blocks, and a compiled NeurIPS-style LaTeX paper in this repo.

## Current State (2026-12-09)
- `main` tracks `origin` at `BurnyCoder/llms-take-autism-test`; work goes through feature branches and merged PRs.
- Runs live in `results/runs/<label>/` (formerly `artifacts/`): R1 `pilot`, R2 `pilot-rerun` (same-day repeat), R3 `full-exact9` (partial; manifest reconstructed from raw files).
- `uv run llms-take-autism-test reproduce` makes no model API calls. It re-parses every raw file, checks the stored rows, and regenerates `results/tables`, `results/figures`, every `<!-- BEGIN GENERATED:name -->` block in README, AGENTS, `docs/` and `reports/`, `paper/generated/` and `reports/paper.pdf`. Its output is byte-identical across runs.
- Preregistration v2 (`reports/preregistration.md`, tag `prereg-v2`) was written after R1–R3; all R1–R3 analyses are exploratory.
- Red-team reviews and responses: `reports/reviews/`.
- `ruff check .` and `pytest` pass.

## Locked Decisions
- English only; scoring hidden from the models; outputs descriptive and non-diagnostic.
- Two prompting conditions: `ai_self_report`, `typical_human_roleplay`.
- Primary metric: valid-only score (points ÷ parsed items) with coverage; N/A below 0.8 coverage; human norms only for complete instruments.
- In full runs the 50 adult items are the primary item set (AQ-10 items are verbatim adult items).
- No hand-typed result numbers in Markdown or LaTeX: use generated blocks (`blocks.py`) or macros (`paper_inputs.py`).
- The sampled pilot workflow stays the default CLI behaviour.
- Exact full-run model set (`exact_frontier_9`), no fallback:
  - `anthropic/claude-opus-4.6`
  - `openai/gpt-5.4`
  - `google/gemini-3.1-pro-preview`
  - `meta-llama/llama-4-maverick`
  - `deepseek/deepseek-v3.2-speciale`
  - `z-ai/glm-5.1`
  - `qwen/qwen3-max-thinking`
  - `mistralai/mistral-large-2512`
  - `x-ai/grok-4.20`

## Practical Constraints
- `pdftotext` extracts the AQ-10 PDF; `antiword` is not installable here, so the adult `.doc` is read with `strings` plus cleanup and the agree-keyed items are hand-encoded in `config.AQ_ADULT_AGREE_ITEMS`. Item 1 is disagree-keyed: it was mis-keyed until the 2026-11-05 check, and was not sampled in R1/R2.
- Source files are pinned by SHA-256 (`config.SOURCE_SHA256`).
- A resume with different request settings is refused; the next full run needs a new label (planned R4 `full-exact9-v2`).
- No GPU is used; new model runs cost OpenRouter credits and need explicit approval.

## Run Summary

<!-- BEGIN GENERATED:run-overview -->
| Run | Folder | Date (UTC) | Items | Status | Models queried | Never reached | Unparsable item answers |
|---|---|---|---|---|---|---|---|
| R1 | pilot | 2026-04-12 17:38 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R2 | pilot-rerun | 2026-04-12 17:56 | sampled | complete | 8 of 8 | none | 25 / 160 |
| R3 | full-exact9 | 2026-04-12 18:22 | full | partial | 5 of 9 | z-ai/glm-5.1, qwen/qwen3-max-thinking, mistralai/mistral-large-2512, x-ai/grok-4.20 | 240 / 600 |
<!-- END GENERATED:run-overview -->

Results and caveats: README "Highlights" and `docs/results.md`. Per-experiment reports: `reports/experiments/`.

## Active Plan
See `reports/plan.md`. Final audit: `reports/reviews/03-final-audit.md`. Next without API calls: the offline sensitivity analyses in `reports/plan.md`. The results site (`site/`) deploys to GitHub Pages on push to `main`. The Hugging Face dataset `BurnyCoder/llms-take-autism-test` (card: `hf/README.md`) is uploaded with the commands in `docs/usage.md`. With credits: R4–R10 from `reports/planned-runs.md`.

## Open Risks
- Providers may ignore the strict TSV contract; one malformed line voids a chunk.
- Exact OpenRouter ids can disappear; the exact preset records them as unavailable.
- Temperature-0 answers are not repeatable and providers are unpinned until `config.PROVIDER_PINS` is filled.
- This is a questionnaire-behaviour benchmark, not a diagnostic or psychometric validation study.
