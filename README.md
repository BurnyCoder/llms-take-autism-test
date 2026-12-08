# LLMs Take an Autism Test

This repo benchmarks how LLMs answer Autism Spectrum Quotient items through OpenRouter, then turns the raw completions into scored artifacts, summary tables, figures, and a LaTeX paper.

The project supports two benchmark shapes:

- `sampled`: 5 AQ-10 items and 5 adult-AQ items
- `full`: all 10 AQ-10 items and all 50 adult-AQ items

It also supports two model presets:

- `pilot`: the original 8-family comparison
- `exact_frontier_9`: the current expanded set

The benchmark remains descriptive and non-diagnostic. The outputs are questionnaire-behavior scores, not evidence that a model is literally autistic or non-autistic.

## Current Expanded Model Set

`exact_frontier_9` uses these exact OpenRouter ids:

- `anthropic/claude-opus-4.6`
- `openai/gpt-5.4`
- `google/gemini-3.1-pro-preview`
- `meta-llama/llama-4-maverick`
- `deepseek/deepseek-v3.2-speciale`
- `z-ai/glm-5.1`
- `qwen/qwen3-max-thinking`
- `mistralai/mistral-large-2512`
- `x-ai/grok-4.20`

## Sources

- AQ-10 PDF: <https://docs.autismresearchcentre.com/tests/AQ10.pdf>
- Adult AQ scoring key: <https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc>
- Adult AQ page: <https://www.autismresearchcentre.com/tests/autism-spectrum-quotient-aq-adult/>
- NICE guideline: <https://www.nice.org.uk/guidance/cg142>
- Adult AQ paper: Baron-Cohen et al. (2001), J Autism Dev Disord 31(1):5-17, <https://doi.org/10.1023/A:1005653411471>
- AQ-10 paper: Allison, Auyeung and Baron-Cohen (2012), J Am Acad Child Adolesc Psychiatry 51(2):202-212, <https://doi.org/10.1016/j.jaac.2011.11.003>
- OpenRouter model catalog: <https://openrouter.ai/api/v1/models>

## Requirements

- Python 3.12+
- `uv`
- `pdftotext`
- `strings` (GNU binutils)
- `latexmk` / `pdflatex`
- `OPENROUTER_API_KEY` in the environment

## Usage

The existing pilot defaults still work:

```bash
OPENROUTER_API_KEY=... uv run llms-take-autism-test all --run-label pilot
```

Run the new full exact-9 benchmark:

```bash
OPENROUTER_API_KEY=... uv run llms-take-autism-test all \
  --run-label full-exact9 \
  --question-scope full \
  --model-set exact_frontier_9
```

Run stages individually:

```bash
uv run llms-take-autism-test prepare --question-scope full --model-set exact_frontier_9
OPENROUTER_API_KEY=... uv run llms-take-autism-test run \
  --run-label full-exact9 \
  --question-scope full \
  --model-set exact_frontier_9
uv run llms-take-autism-test repair-run \
  --run-label full-exact9 \
  --question-scope full \
  --model-set exact_frontier_9
uv run llms-take-autism-test analyze \
  --run-label full-exact9 \
  --question-scope full \
  --model-set exact_frontier_9
uv run llms-take-autism-test build-paper \
  --run-label full-exact9 \
  --question-scope full \
  --model-set exact_frontier_9
```

`repair-run` reparses saved raw completions without spending more API calls. It exists because some providers returned valid-looking output with literal `<TAB>` tokens instead of real tab characters, and it also supports the newer chunked raw layout used by the full adult-AQ run.

## Pilot Results

The current committed pilot run is `artifacts/runs/pilot` (summaries in `summary_by_model_condition.csv`). The paper is built from the second run, `artifacts/runs/pilot-rerun`, whose scores differ for DeepSeek, GLM, GPT and Qwen.

Scores are the share of the 10 sampled items answered in the scored direction. Invalid or unparsable items count as 0, so models with invalid items score lower for formatting reasons as well as for their answers. Each score is from a single temperature-0 run.

Top combined normalized scores:

- `Qwen3 Max Thinking`: `0.90` self-report, `0.50` human roleplay
- `DeepSeek V3.2`: `0.80` self-report, `0.40` human roleplay
- `GPT-5.4`: `0.70` self-report, `0.20` human roleplay

Notable data-quality issue:

- `Gemini 3.1 Pro Preview` produced truncated or unparsable outputs on most sampled items (15 of 20 item responses invalid).
- `GLM 5.1`'s saved AQ-10 completions are empty in both conditions (10 of 20 item responses invalid). The runner also saves an empty completion after an API error, and the cause was not logged.

## Existing Results

Committed comparison runs already in the repo:

- `artifacts/runs/pilot`
- `artifacts/runs/pilot-rerun`

The main expanded target run is `artifacts/runs/full-exact9`. It is incomplete: the run stopped after 5 of 9 models (raw completions only).

## Layout

- `src/llms_take_autism_test/`: benchmark code
- `tests/`: parser and pipeline tests
- `.cache/`: downloaded sources and extracted text, not committed
- `artifacts/`: benchmark manifests, responses, summaries, figures
- `paper/`: LaTeX manuscript and generated snippets
