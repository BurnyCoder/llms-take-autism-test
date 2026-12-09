# Usage

All commands run through `uv run llms-take-autism-test <command>`. Install and set-up steps are in the [README](../README.md#install-set-up-and-use).

## Commands

| Command | API calls | What it does | Options |
|---|---|---|---|
| `prepare` | none (one download of the ARC sources) | Downloads and checksums the sources, extracts items and keys, writes the benchmark manifest and chunk plan | `--question-scope sampled\|full`, `--model-set pilot\|exact_frontier_9`, `--force-download` |
| `run` | yes | Queries every model × condition × chunk, saves raw files, parses, writes `responses.jsonl` and `run_manifest.json` | `--run-label`, `--question-scope`, `--model-set`, `--force-download` |
| `repair-run` | none | Re-parses saved raw files of one run (for example after the literal-`<TAB>` artefact) and rewrites its responses | `--run-label`, `--question-scope`, `--model-set` (checked against the manifest) |
| `analyze` | none | Writes one run's summary CSVs and `model_scores.png` | `--run-label`, `--question-scope`, `--model-set` (checked against the manifest) |
| `reproduce` | none | Re-parses the runs in `config.RUN_IDS`, checks them against stored rows, writes `results/tables`, `results/figures`, generated blocks, paper inputs and the PDF | `--no-pdf` |
| `build-paper` | none | Compiles `paper/paper.tex` from the inputs `reproduce` wrote | none |
| `all` | yes | `run`, then `reproduce` | as `run` |

Defaults: `--run-label pilot`, `--question-scope sampled`, `--model-set pilot`.

## Environment

| Variable | Needed by | Meaning |
|---|---|---|
| `OPENROUTER_API_KEY` | `run`, `all` | [OpenRouter key](https://openrouter.ai/keys) |
| `OPENROUTER_MAX_TOKENS` | `run`, `all` | Output-token budget per request; the completed runs used 500 |

Put them in `.env` (copy `.env.example`) and run with `uv run --env-file .env …`, or prefix them on the command line. `.env` is git-ignored.

## Resuming and new runs

- Re-running `run` with the same label reuses every saved raw file that parses and queries only the rest. API failures leave an `.error.json` and no raw file, so they are retried.
- The manifest stores the request settings and a prompt hash. A resume with different settings (another `max_tokens`, seed, provider pins or prompt text) raises an error instead of mixing settings in one run. Start a new label instead.
- `reproduce` covers only the labels in `config.RUN_IDS`. To add a run to the tables, figures and paper, add `"<label>": "R4"` there and extend the paper text if needed.

## Outputs per run (`results/runs/<label>/`)

| File | Content |
|---|---|
| `raw/<model>__<condition>__<instrument>[__<chunk>].txt` | Final completion text, verbatim |
| `raw/….meta.json` | Model id, attempts, `finish_reason`, `usage`, serving provider and model (new runs) |
| `raw/….attempt1.txt` | First attempt when a format retry replaced it (new runs) |
| `raw/….error.json` | API error instead of a raw file (new runs) |
| `run_manifest.json` | Status, scope, model set, item ids, chunk plan, resolved models, request settings, prereg hash |
| `responses.jsonl` | One row per item: answer, validity, point, keyed direction, model, chunk, raw file, note |
| `summary_*.csv`, `model_scores.png` | Per-run summaries written by `analyze` |
| `benchmark.log` | Run log; a timestamped copy is in `logs/` |

## Publishing the dataset

The Hugging Face dataset [BurnyCoder/llms-take-autism-test](https://huggingface.co/datasets/BurnyCoder/llms-take-autism-test) mirrors `results/` without the per-run legacy `model_scores.png`. Its card is `hf/README.md`; run `reproduce` first so its generated blocks are current. Each command needs `hf auth login` and makes one Hub commit.

```bash
hf upload BurnyCoder/llms-take-autism-test hf/README.md README.md --type dataset
```

```bash
hf upload BurnyCoder/llms-take-autism-test results/runs runs --type dataset --exclude "*.png"
```

```bash
hf upload BurnyCoder/llms-take-autism-test results/tables tables --type dataset
```

```bash
hf upload BurnyCoder/llms-take-autism-test results/figures figures --type dataset
```

The AQ item text is not uploaded: rows carry `item_id`, and the items come from the Autism Research Centre ([terms](https://www.autismresearchcentre.com/research/tests/)).

## Tests

```bash
uv run pytest -q
```

```bash
uv run ruff check .
```

The tests use fixtures and mocked HTTP and make no API calls. `tests/test_sources.py` skips its source-text checks when `.cache/` has no downloaded sources.
