# Progress log

Dates are when the work was done; run times are in the run manifests.

| Date | Step | Result |
|---|---|---|
| 2026-04-12 | Scaffold: source ingestion, prompts, OpenRouter runner, analysis, LaTeX paper | `pilot` preset, sampled scope |
| 2026-04-12 | R1 `pilot` and R2 `pilot-rerun` | complete; Gemini and GLM format failures |
| 2026-04-12 | R3 `full-exact9` | stopped partway; raw files only |
| 2026-11-05 | Fact-check round 1 | adult item 1 re-keyed to disagree; invalid-as-0 scoring disclosed; primary citations added |
| 2026-12-09 | Integrated full scope, exact-9 preset, chunking; committed R3 raw files | PR #2 |
| 2026-12-09 | Preregistration v1, red-team review, v2 (tag `prereg-v2`); literature and SOTA reviews | PR #3 |
| 2026-12-09 | Valid-only scoring, coverage, baselines, tests, resumable runner, metadata logging, `reproduce` | PRs #4, #5 |
| 2026-12-09 | Red-team code and results review; fixes (duplicate ids, API-error sentinel, settings guard, Holm ties, context controls, figure and highlight caveats); NeurIPS-style paper from generated macros | PR #6 |
| 2026-12-09 | README in the research format; docs and experiment reports | PR #7 |
| 2026-12-09 | Interactive results website (`site/`, data from `reproduce`) and GitHub Pages workflow | PR #8 |
| 2026-12-09 | Hugging Face dataset with a generated card, in one collection | PR #9 |
| 2026-12-09 | Pages workflow split into build and deploy jobs | PR #10 |
| 2026-12-09 | Docstrings for every module, function and class | PR #11 |
| 2026-12-09 | Final audit: number provenance, review errata, citations and links, README preservation; paper links to code, dataset and site | this change |

Next steps: [plan.md](plan.md).
