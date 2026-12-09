# Architecture

The README shows the data flow: prepare → run → score → reproduce. That diagram is [`architecture.dot`](architecture.dot), rendered to `results/figures/architecture.png` by `figures.render_architecture`, and the README also has a Mermaid version. This page shows how the modules depend on each other and which files each stage reads and writes.

## Module dependencies

Arrows point from a module to the modules it imports (from the `import` lines in `src/llms_take_autism_test/`).

```mermaid
flowchart TD
  cli["cli.py: commands"] --> runner & analysis & report & paper
  report["report.py: reproduce"] --> runner & analysis & baselines & stats & figures & blocks & paper_inputs & generated_blocks & paper & website
  website["website.py: site data"] --> blocks & sources
  runner["runner.py: run, parse, resume, repair"] --> benchmark & openrouter & prompting & sources
  analysis["analysis.py: per-run summaries"] --> baselines & benchmark & stats & figures
  figures["figures.py: PNG, GIF, poster"] --> stats
  paper_inputs["paper_inputs.py: LaTeX macros and tables"] --> blocks
  blocks["blocks.py: Markdown blocks"] --> generated_blocks & prompting & sources
  benchmark["benchmark.py: sampling, chunk plan"]
  openrouter["openrouter.py: API client"]
  prompting["prompting.py: messages"]
  sources["sources.py: download, checksum, extract"]
  baselines["baselines.py: response-free baselines"]
  stats["stats.py: CIs and tests"]
  generated_blocks["generated_blocks.py: marker replacement"]
  paper["paper.py: latexmk"]
```

`config.py` (paths, constants, item text, keys, model presets, human norms), `types.py` (dataclasses) and `utils.py` (JSON and logging helpers) are imported by most modules and left out of the graph.

## Stages, inputs and outputs

| Stage | Module | Reads | Writes |
|---|---|---|---|
| Sources | `sources.py` | ARC URLs (`config.AQ10_SOURCE_URL`, `config.AQ_ADULT_SCORING_URL`) | `.cache/sources/{raw,extracted,parsed}/` |
| Plan | `benchmark.py` | parsed item banks | `results/benchmark_manifest.json` (item ids, chunk plan) |
| Prompts | `prompting.py` | items, condition | chat messages (system + user) |
| Requests | `openrouter.py` | messages, `.env` | `CompletionResult` (text, `finish_reason`, `usage`, provider, served model) |
| Run | `runner.py` | the above | `results/runs/<label>/raw/*`, `responses.jsonl`, `run_manifest.json`, `benchmark.log`, `logs/<timestamp>-run-<label>.log` |
| Per-run analysis | `analysis.py` | `responses.jsonl` | `summary_*.csv`, `model_scores.png` |
| Reproduce | `report.py` | `raw/` and stored rows of every run in `config.RUN_IDS` | `results/tables/*.csv` |
| Figures | `figures.py` | tables | `results/figures/*.png`, `answers.gif`, `architecture.{png,svg}` |
| Text blocks | `blocks.py`, `generated_blocks.py` | tables | `<!-- BEGIN GENERATED:name -->` blocks in README, AGENTS, `docs/`, `reports/` |
| Paper | `paper_inputs.py`, `paper.py` | tables | `paper/generated/*.tex`, prompt files, `paper/paper.pdf`, `reports/paper.pdf` |
| Website data | `website.py` | run responses, tables, item texts | `site/data/results.json`, drawn by `site/index.html` (Plotly.js) and deployed by `.github/workflows/pages.yml` |

## Design rules

- **One source of numbers.** Results text is written only by code. Markdown numbers live in generated blocks, and LaTeX numbers are macros in `paper/generated/numbers.tex`.
- **Raw first.** Every score can be recomputed from committed raw completions; `reproduce` refuses to continue if a re-parse disagrees with the stored rows.
- **No silent fallbacks.** Exact model ids are not replaced; unavailable or unreached models are recorded as such; changed source files or request settings stop the run.
