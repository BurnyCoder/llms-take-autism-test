# 02 — Adversarial code and results review (HEAD `53c2eaa`, = `main`)

**Method.** I read all modules in `src/`, the tables, and every figure. Commands: `uv run pytest -q` passed 32 tests. `uv run ruff check .` gives 1 E501 error, but that line exists only in the uncommitted working-tree `paper_inputs.py:202`. To test determinism I ran `reproduce --no-pdf` on a `git archive HEAD` export plus `.cache/sources`, not in the repo itself. During the review another process was editing the working tree (`paper.tex`, `blocks.py`, `paper_inputs.py`, `numbers.tex` modified; new untracked `paper/generated/*.tex`, `neurips.sty`, `references.bib`, and `logs/20261209T152423Z-reproduce.log`, which is not mine). Running in place would have mixed that uncommitted code into the run, and restoring afterwards could have overwritten those edits. Scratch probes are in this scratchpad (`parse_probe.py`, `raw_scan.py`).

**Verified correct.**
- The adult key in `config.AQ_ADULT_AGREE_ITEMS` matches the published ARC key, and all 50 parsed item texts are in the official order.
- The AQ-10 key {1,7,8,10} is parsed from the PDF. All 10 AQ-10 items map to adult items 5/28/32/37/27/31/20/41/36/45 with the same keyed direction (I checked this with a script; no test covers it).
- Dichotomisation (`runner._score_answer`) is correct.
- The scoring key never reaches the prompt: `prompting.build_messages` uses only `item_id` and `text`.
- Truncated outputs (Gemini) are always rejected, because no answer option is a prefix of another.
- Statistical methods behave as documented: Wilson intervals; McNemar `[[0,b],[c,0]]` with b/c oriented correctly; the two-sided sign test excludes ties and reports them; the binomial central interval; human norms at mean ± 2 SD.
- R1 and R2 resolved to the same model ids, so joining on `model_label` was safe for the current data.
- `reproduce` is deterministic: the export showed no tracked-file diff, PNG/GIF included.
- No secrets found in the git history; `pretty_exceptions_show_locals=False`.

---

## Critical

**C1. The paper and README do not use the pipeline's outputs; they contain stale, hand-typed, legacy-metric numbers.**
- `paper/paper.tex:17-50` `\input`s only `abstract/methods/results/limitations/model_table/instrument_table.tex` and `model_scores.png`. All of these were last generated on 2026-11-05 and cover R2 only, with "invalid items scored 0".
- The six files that `paper_inputs.write_all` actually produces (`numbers`, `scores_table`, `totals_table`, `baselines_table`, `tests_table`, `stability_table.tex`) are never `\input`. The docstring at `paper_inputs.py:3-5` claims the opposite.
- The committed `paper.pdf` abstract reads "Qwen3 Max Thinking (0.80)", contains no R3 results, and its figure draws Gemini and GLM format failures as 0-height bars with no error bars.
- No `README.md`, `AGENTS.md`, `docs/*.md` or `reports/*.md` file contains a `<!-- BEGIN GENERATED -->` marker (`git grep` finds only the glossary and tests). So every `blocks.build_blocks` output is discarded.
- `README.md` "Pilot Results" and `AGENTS.md:79-90` instead hand-type legacy combined scores (0.90/0.50, 0.525/0.19), reference `artifacts/` paths that no longer exist, and give a command that fails (`build-paper --run-label …` → "No such option").

*Fix:* put block markers in README/AGENTS/docs, rewrite `paper.tex` to input only `paper_inputs` outputs, delete the stale `paper/generated` files, and add a test that fails if a stale input is referenced or a block is missing.

**C2. Duplicate item ids are silently accepted and the last one wins** (`runner.py:206`). Probe: `"1\tDefinitely Disagree\n1\tDefinitely Agree\n2\tSlightly Agree"` is parsed as valid, with item 1 = Agree scoring 1. This contradicts the glossary's "exactly the requested item ids". My scan found no duplicates in any saved raw file, so R1–R3 are unaffected, but R4 would score such self-contradicting output. *Fix:* raise on `item_id in answers`, and add a test.

## Major

**M1. The highlights text overclaims** (`blocks.py:391-442`).
- (a) Sign tests for R1, R2 and R3 are listed as three positive results (`:394-398`). R1 and R2 are the same 6 models on the same 10 items, run 18 minutes apart, so they are one observation counted twice.
- (b) "every per-model difference is large: McNemar Holm p <0.001" (`:400-402`). Those p-values treat 50 items from 2 completions per condition as independent pairs, which they are not. The text never repeats the "descriptive only" caveat from `stats.py:5` and prereg §6.
- (c) "Temperature 0 is not deterministic" (`:414`). Providers were neither pinned nor logged (`openrouter.py:205-219`), so the 15% disagreement could be provider routing rather than sampling.
- (d) "Asking the same items inside a longer questionnaire changed the exact answer on ~39%" (`:417`) is a causal claim from comparing two runs. It averages the overlapping R1-vs-R3 and R2-vs-R3 comparisons and covers only Claude, GPT and Llama. The matched baseline is missing: R1-vs-R2 agreement for those same 3 models is 0.917 (point agreement 0.983), so the context effect is about 30 points, not 39. A cleaner within-run control exists: R3's AQ-10 answers vs the same items answered in the adult-AQ chunk agree on 0.683 (60 pairs, my computation).
- (e) "Only 8 of 31 cells differ from a uniform-random responder" (`:435-442`) pools 25 ten-item cells, where after Holm only 0/10 or 10/10 can reach p < .05, with the 50-item cells, 5 of 6 of which differ. Failing to reject is not "random-like": Mistral's 0.5 comes with 100% test-retest agreement.
- (f) Totals are printed beside "the human screening cutoff is ≥ 32" (`:403-404`; Claude 35, GPT 37) with no caveat on the same line about diagnosis or construct validity.

*Fix:* drop the R2 sign test or label it a repeat; tag every p-value and CI as descriptive; reword (c) and (d) and report them against the matched-model retest baseline; report H5 per run with the minimum detectable effect; put the non-diagnostic caveat inline.

**M2. API failures cannot be told apart from model output failures.** `runner.py:405-411` catches every `Exception`, writes `""` as the raw file, and rescoring treats that as an invalid model answer. `.meta.json` is never read by the analysis. R1–R3 have no metadata at all, so the empty GLM (R1/R2) and DeepSeek-Speciale (R3) files are labelled "Output-format validity" failures (`figures.py:189`; coverage table). *Fix:* write an error sentinel or an `api_error` flag, carry it into `responses.jsonl`, and report it separately from parse failures.

**M3. Resuming a run can mix settings, and the manifest cannot show it.** `run_manifest` (`runner.py:116-131`) records neither `max_tokens`, git SHA, nor a prompt hash. `_run_chunk` (`:370-377`) reuses saved raw files that parse and re-requests the ones that do not. The plan in `AGENTS.md` ("Launch `full-exact9`") would therefore keep the valid 500-token completions and re-query exactly the failed Gemini and DeepSeek chunks at whatever budget is set. That confounds H4. It would also overwrite R3's reconstructed manifest (`:133`). *Fix:* store the request settings per chunk and in the manifest; refuse to resume when they differ.

**M4. The code contradicts preregistration v2 on items it promises.**
- Provider pinning, `seed` and logging of the serving provider (prereg §2 "Serving controls") are absent from `openrouter.py:197-211`.
- Kappa is unweighted (`stats.py:171`, statsmodels default `wt=None`), but prereg :60 specifies quadratic-weighted κ plus prevalence and bias indices. On R1 vs R2 that is 0.793 vs 0.818.
- The cluster bootstrap and mixed model for H1 (prereg :68, :104), the acquiescence index for H5, and coverage sensitivity at 0.6 and 1.0 are not implemented.
- The "first attempt vs after retry" sensitivity analysis (prereg :106) cannot be computed: only the final attempt's text is saved (`runner.py:412-432`).

*Fix:* implement these before R4, or amend the prereg.

**M5. `reproduce` is not offline or self-contained.** `.cache/` is gitignored, so on a fresh clone `rescore_from_raw` → `prepare_question_banks` (`runner.py:259`) downloads the ARC files over HTTP (`sources.py:35-42`) without checksum pinning, and needs `pdftotext`, `strings` and graphviz `dot` (`figures.py:320`; `dot` is missing from the README requirements). A changed upstream PDF would change the parsed AQ-10 key. The `compare_rows` key check would at least fail loudly. *Fix:* commit the parsed JSON (or the source files plus SHA-256), verify the hashes, and list `dot` as a requirement.

## Minor

1. **Stability statistics.**
   - The pooled test-retest includes non-reportable GLM and Gemini cells (5 items each).
   - Pooled κ concatenates heterogeneous models, so between-model marginal differences inflate it.
   - Holm drops models with b+c = 0 from the family (`stats.py:70,86`).
   - `merge` has no `validate="one_to_one"`, and nothing asserts `resolved_model_id_a == _b` (`stats.py:119`).
2. **Unsafe item-set assumptions.** `primary_items` (`analysis.py:45-46`) assumes sampled AQ-10 and adult items never overlap; that holds only for seed 20260412, so assert it. A model reached partway through an interrupted run gets its missing chunks scored invalid rather than "not run" (`runner.py:284-297`).
3. **Weak stored-row check.** `compare_rows` (`report.py:55,105`) ignores `model_label`, `resolved_model_id`, `chunk_key` and `note`, yet the analysis reads the stored file.
4. **Coverage figure:** "not run" cells are masked and render white, the same colour as 100% (`figures.py:167`). Grok never appears, and "not in model set" (DeepSeek V3.2 in R3) is merged with "never reached".
5. **`stability.png`:** the H3 0.90 line is also drawn on the context-ablation panel (`figures.py:306`). The R1-vs-R3 and R2-vs-R3 bars are not independent.
6. **Missing uncertainty:**
   - `self_vs_roleplay.png` has no intervals and no n, and mixes 10-item and 50-item rows on one axis.
   - The per-run `model_scores.png` has no error bars, and its N/A legend entry only appears if the first model's self-report cell is N/A (`analysis.py:149,159`); the R3 plot has none.
   - Wilson whiskers leave out run-to-run variance (DeepSeek roleplay 0.4 → 0.1, R1 → R2) and are labelled as if they were the full uncertainty.
7. **Mislabels.** The context-ablation caption mentions only DeepSeek as excluded; Gemini also drops out silently. "Models answered 5 of 9" counts DeepSeek, which returned nothing. "Correlational" mislabels a prompt manipulation (`blocks.py:392`).
8. **Overly strict parser.** A `NOTE` line without a tab invalidates the whole chunk (probe confirmed). This is defensible, but should be reported as a sensitivity analysis.

---

## Response (2026-12-09)

Fixes are on branch `review/code-results`. Each code change has a test, and `reproduce` stays byte-identical across two runs. Numbers below come from the regenerated tables in `results/tables/`.

| Finding | Status | What changed |
|---|---|---|
| C1 stale paper and README | Fixed in paper; README in the next PR | `paper/paper.tex` rewritten. It `\input`s only `paper_inputs` outputs (macros, tables, prompt files), and the stale `paper/generated/*.tex` and `model_scores.png` were deleted. README, AGENTS and docs get generated-block markers in the README restructure that follows. |
| C2 duplicate item ids | Fixed | `runner.parse_completion_table` raises on a repeated id (`test_parse_completion_table_rejects_duplicate_item_ids`). |
| M1 overclaiming highlights | Fixed | `blocks.highlights`: R2 labelled as a non-independent repeat; McNemar p-values tagged as descriptive; temperature-0 wording names provider routing as a possible cause; the context result is reported next to the matched baseline (same three models, R1 vs R2: 0.917) and the within-run control (R3 AQ-10 vs adult chunk: 0.683, as the reviewer computed); H5 is reported per run with the point totals that can reach Holm p < 0.05; the non-diagnostic caveat sits on the totals line. The same changes are in the paper. |
| M2 API errors look like model failures | Fixed for future runs | An API failure now writes `<raw>.error.json` and no raw file, so a resume retries it (`test_api_error_writes_error_sentinel_not_an_empty_raw_file`). New table `output_failures.csv` classifies every chunk as parsed / empty / unparsable / api_error / missing. R1–R3 predate the sentinel, so their empty files are labelled "empty (cause not logged)". |
| M3 resume can mix settings | Fixed | The manifest stores `request_settings` (temperature, max_tokens, seed, provider pins, prompt SHA-256), and `check_resume_settings` refuses a resume with different settings (`test_resume_refuses_different_request_settings`). R3's reconstructed manifest has no settings, so finishing `full-exact9` is refused; R4 must use a new label. |
| M4 code vs preregistration v2 | Partly fixed | Done: `seed` is sent (OpenRouter `seed` parameter); serving `provider` and `served_model` are logged per request; `PROVIDER_PINS` sends `provider.order` with `allow_fallbacks: false` when filled; the first attempt is saved as `<raw>.attempt1.txt`; quadratic-weighted κ is reported (R1 vs R2: 0.82); the acquiescence index P(agree) has a binomial test (0 of 31 reportable cells significant). Still open before R4: choosing one provider per model, the H1 cluster bootstrap and mixed model, prevalence and bias indices, coverage sensitivity at 0.6 and 1.0, and making the first attempt the primary data in the analysis. These are listed in the README to-do list. |
| M5 reproduce not self-contained | Fixed | ARC source files are checked against pinned SHA-256 hashes (`config.SOURCE_SHA256`, `test_downloaded_sources_must_match_pinned_sha256`). Graphviz `dot`, `pdftotext` and `strings` are listed as requirements in the README. The paper says "no model API calls" rather than "offline". |
| Minor 1 stability statistics | Partly fixed | Holm keeps models with b + c = 0 as p = 1 (`test_mcnemar_holm_keeps_models_without_discordant_items_in_the_family`). Agreement merges use `validate="one_to_one"` and refuse different resolved model ids (`test_answer_agreement_refuses_different_model_ids`). Kept, but documented: pooled test-retest uses every item parsed in both runs, including items from non-reportable cells, because item-level agreement does not need a reportable score. |
| Minor 2 item-set assumptions | Fixed / documented | `primary_items` raises if sampled AQ-10 and adult items overlap, through the new `AQ10_ADULT_ITEM_MAP`. That map is checked against the parsed ARC sources (`test_aq10_items_are_verbatim_adult_items_with_the_same_key`). In R3, every model that was reached has raw files for all its chunks, so no model is part-scored. |
| Minor 3 weak stored-row check | Fixed | `compare_rows` also compares model label, resolved id, chunk key (where stored), raw file path and the NOTE text of parsed rows; R1–R3 still match. |
| Minor 4 coverage figure | Fixed | Missing cells are hatched, never white, and say "not run" or "not in set"; Grok appears. |
| Minor 5 stability figure | Fixed | The H3 line is drawn on the test-retest panel only. The context panel shows pooled comparisons next to the gray matched baseline. |
| Minor 6 missing uncertainty | Fixed | Dumbbell plot has Wilson whiskers and n per row. Per-run `model_scores.png` now uses the same axis code as `scores_by_run.png` (whiskers, N/A legend, baselines). Run-to-run variance is stated as a limitation. |
| Minor 7 mislabels | Fixed | "Models queried" replaces "Models answered"; "correlational" became "within-model prompt manipulation"; captions name the models included. |
| Minor 8 strict parser | Documented | Listed as a limitation in the paper (one malformed line voids a chunk); a lenient-parser sensitivity analysis is on the to-do list. |
