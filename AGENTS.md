# AGENTS

## Objective
- Build a reproducible benchmark in which LLMs answer Autism Spectrum Quotient items through OpenRouter.
- Deliver code, logs, experiment artifacts, analysis outputs, and a compiled LaTeX paper in this repo.

## Current State
- Local git repo is on `main` and connected to `origin` at `BurnyCoder/llms-take-autism-test`.
- The `uv` project scaffold, source ingestion, runner, analysis pipeline, and LaTeX paper build already exist.
- `ruff` passes.
- `pytest` passes.
- Real-source ingestion succeeds for both AQ-10 and adult AQ.
- The pilot benchmark run `artifacts/runs/pilot` completed.
- The validation rerun `artifacts/runs/pilot-rerun` completed.
- Aggregate artifacts and the LaTeX paper were generated successfully.
- A second benchmark validation pass completed with a replacement OpenRouter API key.
- Official source URLs identified:
  - `AQ10.pdf` from the Autism Research Centre.
  - `AQ_Scoring_Key.doc` for the adult AQ.
- Practical extractor constraint:
  - `pdftotext` is available locally.
  - `antiword` is not available and cannot be installed via `apt-get` in this environment due permission errors.
  - Adult AQ extraction will therefore use `strings` plus parser cleanup, with scoring directions hand-encoded in `config.AQ_ADULT_AGREE_ITEMS`. A 2026-11-05 check against the official scoring key found item 1 mis-keyed as agree (now fixed); item 1 was not sampled, so the committed runs are unaffected.
- The existing sampled-item runs `pilot` and `pilot-rerun` remain available for comparison.
- The codebase now supports:
  - `question_scope` values `sampled` and `full`
  - `model_set` values `pilot` and `exact_frontier_9`
  - chunked adult-AQ execution and chunk-aware raw repair

## Locked Decisions
- Use English only.
- Keep two prompting conditions:
  - `ai_self_report`
  - `typical_human_roleplay`
- Keep scoring hidden from the models.
- Keep outputs descriptive and non-diagnostic.
- Preserve the sampled pilot workflow as the default CLI behavior.
- Use this exact full-run model set for the main expanded benchmark:
  - `anthropic/claude-opus-4.6`
  - `openai/gpt-5.4`
  - `google/gemini-3.1-pro-preview`
  - `meta-llama/llama-4-maverick`
  - `deepseek/deepseek-v3.2-speciale`
  - `z-ai/glm-5.1`
  - `qwen/qwen3-max-thinking`
  - `mistralai/mistral-large-2512`
  - `x-ai/grok-4.20`

## Active Plan
1. Run the expanded benchmark with `question_scope=full` and `model_set=exact_frontier_9`.
2. Inspect output quality and repair from raw files if needed.
3. Rebuild analysis artifacts and the paper for the expanded run.
4. Commit and push the implementation plus new results.

## Open Risks
- Some providers may still ignore the strict TSV response contract, causing invalid rows.
- Exact OpenRouter model ids can disappear; this preset records unavailable models explicitly instead of falling back.
- The adult AQ full run is chunked into `1-25` and `26-50`, so failures may localize to one chunk rather than the whole instrument.
- This remains a questionnaire-behavior benchmark, not a diagnostic or psychometric validation study.

## Immediate Next Steps
- Launch `full-exact9`.
- Check `summary_by_model_condition_chunk.csv` for chunk-specific failures.
- Rebuild the paper against the new run artifacts.
- Commit and push once the run is complete.

## Quality Checklist
- [x] Code runs end to end for the sampled pilot path
- [x] Tests pass
- [x] Logging is informative
- [x] README is being updated to match the new CLI and presets
- [x] AGENTS reflects the current implementation state and next phase
- [ ] Expanded full-AQ exact-9 run completed
- [ ] Expanded paper artifacts generated from the new run
- [ ] Expanded results committed and pushed

## Pilot Findings
- Mean combined normalized score:
  - `0.525` for `ai_self_report`
  - `0.19` for `typical_human_roleplay`
- Highest self-report score: `Qwen3 Max Thinking` at `0.90`.
- Highest human-roleplay score: `Qwen3 Max Thinking` at `0.50`.
- Major data-quality caveat:
  - `Gemini 3.1 Pro Preview` was mostly unparsable.
  - `GLM 5.1` has empty saved AQ-10 completions (cause not logged).

## Rerun Findings
- The rerun label is `pilot-rerun`.
- Invalid rows remained `25`, the same as the original pilot run.
- `Gemini 3.1 Pro Preview` remained mostly unparsable.
- `GLM 5.1` remained unstable, with invalid completions shifting from AQ-10-only to both instruments under `ai_self_report`.
- Top rerun scores:
  - `Qwen3 Max Thinking`: `0.80` self-report, `0.50` human roleplay
  - `GPT-5.4`: `0.70` self-report, `0.10` human roleplay
  - `DeepSeek V3.2`: `0.60` self-report, `0.10` human roleplay
## Reference Runs
- `pilot`
  - sampled AQ-10 + sampled adult AQ
  - 8 representative model families
- `pilot-rerun`
  - sampled benchmark rerun with replacement API key
- `full-exact9`
  - target expanded run; partial: stopped at GLM 5.1 after 5 of 9 models (raw completions only)
  - full AQ-10 + full adult AQ
  - exact 9-model frontier set
