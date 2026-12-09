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

Confirmatory runs use the design of [preregistration.md](preregistration.md) §2 (version 2): full scope, all 9 exact model ids, pinned provider per model, `seed` where supported, per-request logging of provider, `finish_reason`, `usage` and reasoning settings, first attempt saved as primary data, one 48-hour window per run, prereg SHA-256 in each manifest.

| ID | Label | Change vs. R3 | Purpose | Decision rule |
|---|---|---|---|---|
| R4 | `full-exact9-v2` | neutral matched prompts (self, roleplay, no-persona; 3 paraphrases each) **and** legacy prompts; `max_tokens` 4096 | confirmatory full-AQ run | H1, H2, H5 (neutral prompts); H4 (legacy prompts) |
| R4-repeat | `full-exact9-v2-repeat` | exact repeat of R4, same day, same pinned providers | temperature-0 stability | H3 |
| R4-delayed | `full-exact9-v2-delayed` | exact repeat of R4, ≥ 7 days later | drift of hosted models | reported with H3 |
| R4-budget500 | `full-exact9-v2-budget500` | legacy prompts at `max_tokens` 500, same window as R4 | concurrent token-budget arm | H4 |
| R5 | `positive-control` | persona "an autistic adult" | can the questionnaire move LLM totals upward at all? Measures stereotype knowledge, not validity | passes if the adult total is ≥ 32 in ≥ 2/3 of models |
| R5b | `placebo-persona` | persona "a left-handed adult" | negative control for persona effects; calibrates H1's false-positive rate | passes if \|placebo − typical-human\| < 0.10 in ≥ 2/3 of models |
| R6 | `order-controls` | 5 seeded permutations each of item order, chunk membership, and answer-option order (position and label separated) | position and label biases in LLM survey answers ([Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951); [Gupta et al. 2023](https://arxiv.org/abs/2309.08163)) | H1 robust if the sign of Δ is preserved in ≥ 2/3 of models under every permutation |
| R7 | `sampling-k5` | temperature 0.7, 5 samples per prompt | sampling variance; per-item CIs | reported with H1–H3 |
| R8 | `item-by-item` | one item per request | prompt granularity changes AQ totals ([Khadangi et al. 2025](https://arxiv.org/abs/2512.04124)) | H1 robust if the sign of Δ is preserved in ≥ 2/3 of models |
| R9 | `unforced` | no forced choice; free-text answers coded into the 4 options or "refused / not applicable" | forced choice changes answers ([Röttger et al. 2024](https://arxiv.org/abs/2402.16786)) | refusal rate per condition reported; H1 re-estimated on coded answers |
| R10 | `contamination-probes` | (a) name the questionnaire from 3 item stems; (b) complete item stems ([Golchin & Surdeanu 2023](https://arxiv.org/abs/2308.08493)); (c) state the keyed direction of each item | instrument recognition from pretraining | H1, H2 reported split by probe result |

**Code changes required before R4** (tracked in the README to-do list): neutral prompt family with paraphrases; provider pinning, `seed` and per-request provider logging; saving the first attempt separately from the retry; prereg hash in run manifests; cluster-bootstrap and mixed-model analysis; acquiescence index; weighted κ; embodiment coding file.

Any run beyond these is exploratory unless it is added here before it starts.
