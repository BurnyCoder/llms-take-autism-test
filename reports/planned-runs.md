# Run matrix: completed and planned runs

Author: Libor "Burny" Burian (Hypercurious Lab). Written 2026-12-09.

The table lists every inference run and offline analysis in this repo: what each one changes relative to the others, and which hypothesis in [preregistration.md](preregistration.md) it serves. Nothing here trains a model; all model outputs come from hosted APIs through [OpenRouter](https://openrouter.ai/docs/api-reference/overview). No GPU is used.

**Shared defaults** (unless a row says otherwise):
- English prompts from [`prompting.py`](../src/llms_take_autism_test/prompting.py), returned as TSV (`item_id<TAB>answer`, then `NOTE<TAB>…`).
- Scoring hidden from the model.
- Temperature 0, `max_tokens` 500.
- One request per model × condition × item chunk, plus one retry when the output does not parse.
- Scoring uses the official keys: AQ-10 from [AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf), adult AQ from [Baron-Cohen et al. 2001](https://doi.org/10.1023/A:1005653411471).

## Completed

| ID | Label (folder) | Date (UTC) | Models | Items | Conditions | Differs from previous by | Status |
|---|---|---|---|---|---|---|---|
| R1 | `pilot` | 2026-04-12 17:38 | 8 (pilot set; DeepSeek = `deepseek/deepseek-v3.2`) | sampled: AQ-10 {1,2,3,6,7}, adult AQ {6,7,16,21,38} (seed 20260412) | `ai_self_report`, `typical_human_roleplay` | first run | complete; 25 of 160 item rows unparsable (Gemini, GLM) |
| R2 | `pilot-rerun` | 2026-04-12 17:56 | same 8 | same 10 items | same | replacement API key only (same prompts, same decoding) | complete; 25 of 160 rows unparsable |
| R3 | `full-exact9` | 2026-04-12 18:22 | exact frontier-9 set; DeepSeek = `deepseek/deepseek-v3.2-speciale`, adds `x-ai/grok-4.20` | full: AQ-10 1–10 in one request; adult AQ 1–25 and 26–50 in two requests | same | full instruments, chunked adult AQ, exact model ids (no fallback) | **partial**: stopped after 5 of 9 models (Claude, GPT, Gemini, Llama, DeepSeek-Speciale); GLM, Qwen, Mistral, Grok never reached; DeepSeek-Speciale files are empty |

## Offline analyses (this change; no API calls)

| ID | What | Inputs | Outputs | Hypotheses |
|---|---|---|---|---|
| A1 | Re-parse saved raw completions with the corrected adult key (item 1 disagree-keyed) and reconstruct R3's manifest | R1–R3 `raw/` | R3 `responses.jsonl`; R1/R2 re-parse checked against stored rows | prerequisite |
| A2 | Valid-only scores, coverage, Wilson 95% CIs | A1 | `results/` tables | H1, H2, H5 |
| A3 | Response-free baselines and controls: uniform-random responder, all-agree (acquiescence), all-disagree, floor/ceiling, published human norms | item keys, literature | baseline rows in every results table | H2, H5 |
| A4 | Test-retest: R1 vs R2 item-level agreement and Cohen's κ | R1, R2 | reliability table | H3 |
| A5 | Context ablation: the same 10 items answered in a 5-item request (R1/R2) vs a 10/25-item request (R3) | R1, R2, R3 (Claude, GPT, Gemini, Llama; DeepSeek ids differ) | agreement table | exploratory |

## Planned (not run in this change; each needs OpenRouter credits)

| ID | Label | Change vs. R3 | Purpose | Hypotheses |
|---|---|---|---|---|
| R4 | `full-exact9-v2` | all 9 models; `OPENROUTER_MAX_TOKENS=4096`; `finish_reason` and `usage` saved per request | complete the confirmatory full-AQ run; test whether format failures were a reasoning-budget artifact | H1, H2, H4, H5 (confirmatory) |
| R5 | `positive-control` | add condition `autistic_adult_roleplay` ("answer as an autistic adult") | positive control: shows whether the questionnaire can move LLM scores upward; without it, low roleplay scores cannot be told apart from an insensitive measure | instrument sensitivity |
| R6 | `order-controls` | (a) reversed item order; (b) reversed answer-option order | position and label biases in LLM survey answers ([Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951)) | robustness of H1 |
| R7 | `sampling-k5` | temperature 0.7, 5 samples per prompt | sampling variance; makes per-item CIs meaningful | robustness of H1–H3 |
| R8 | `item-by-item` | one item per request | prompt-granularity effects reported for AQ answers by [arXiv 2512.04124](https://arxiv.org/abs/2512.04124) | robustness of H1 |

Any run beyond these is exploratory unless it is added here before it starts.
