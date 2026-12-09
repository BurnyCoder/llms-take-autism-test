# Final audit (2026-12-09)

Scope: README, AGENTS, `docs/`, `reports/`, the paper, the results site and the Hugging Face dataset card, after the research-format restructure (PRs #6–#11). It checked four things: where every number comes from, citations and links, whether anything from the earlier README was lost, and whether the outputs are reproducible. No model API calls were made.

## Method and outcome

| Check | How | Outcome |
|---|---|---|
| Hand-typed result numbers | Scanned every Markdown file outside `<!-- BEGIN GENERATED -->` blocks and code fences for decimals, percentages and "k of n" counts; classified each hit | The remaining numbers are design constants (coverage 0.8, chance 0.5, 95% intervals, the 0.90 H3 threshold, temperature 0.7 for R7), values quoted from the cited literature, or text in dated records. The dated records are the frozen preregistration (tag `prereg-v2`, hashed into future run manifests) and the red-team reviews. Result numbers in README, docs, reports, site and dataset card come from `reproduce`; the paper uses `paper/generated/numbers.tex`. |
| Numbers quoted in dated reviews | Re-computed the quoted values from `results/tables/` and with `scipy.stats` | Three quotations in `01-preregistration-review.md` were wrong or stale. They are corrected in its new "Errata" section, and the original text is kept. All other checkable values matched, including the sign-test and power arithmetic. |
| Citations | Every DOI checked against the DOI handle API (`https://doi.org/api/handles/<doi>`); other links fetched | All links resolve. Some publishers (Taylor & Francis, SAGE) return 403 to automated requests, but their DOIs are registered. The only non-page URL is the OpenRouter API base in `config.py`. |
| Relative links and anchors | Resolved every relative Markdown link and `#anchor` against the files and GitHub heading slugs | None broken. |
| Nothing important removed | Compared against the README before the restructure (`66cb093^`): headings, every command, source links, the pilot results and the data-quality notes | Every command and source link is still present (API key setup in README "Install" and `docs/usage.md`). The old pilot numbers are in the generated legacy-scores block. The Gemini and GLM failure counts are in the data-quality block. The "cause was not logged" caveat is kept. The earlier README had no images, GIFs or videos; the current one has nine figures, including the animated per-item GIF. |
| Determinism | `reproduce` twice, SHA-256 of all generated files | Byte-identical. |
| Code documentation | AST scan of `src/` | Every module, function and class has a docstring with local and global context (PR #11). Writing them surfaced and fixed three wrong doc statements. |
| Paper | Rebuilt with `reproduce`; checked the LaTeX log | 13 pages, no undefined references or overfull boxes. Author block and AI statement are present. Links to the code, dataset and site were added in Reproducibility. |
| Site and dataset | Live fetch of the page, data and PDF; headless Chrome at 1280 px and 390 px; datasets-server validity | All return HTTP 200, with no console errors and no horizontal scroll. The dataset viewer validates all four configs. |

## Open items (not fixed here)

- **No `LICENSE` file in the repository.** The dataset card uses `license: other` (non-commercial research use), following the Autism Research Centre's terms for the questionnaires ([tests page](https://www.autismresearchcentre.com/research/tests/)). Choosing a code licence is the author's decision.
- **The site shows AQ item text** on hover, with an ARC acknowledgement and citations. The ARC permits non-commercial research use with acknowledgement but does not address re-hosting items. The dataset leaves the text out.
- **The preregistration and reviews keep their dated wording** (for example "5 of 9 models" in the preregistration). They are records, not generated text.
- **New runs need OpenRouter credits.** R4–R10 in [planned-runs.md](../planned-runs.md) stay unrun. The offline analyses from the README to-do list (coverage sensitivity, cluster bootstrap, lenient-parser sensitivity) need no credits.
