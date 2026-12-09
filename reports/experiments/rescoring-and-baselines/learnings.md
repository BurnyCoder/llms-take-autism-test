# A1–A8: learnings

| Issue | How it was found | Fix, and why this one |
|---|---|---|
| The legacy metric mixed format failure with low scores. | Figures showed 0.0 bars for models that had not answered. | Valid-only score + coverage + N/A. Imputing answers was rejected: there is no defensible imputation for a model that returned nothing. |
| A score near 0.5 can mean random answering, and a score near the agree-key share can mean yes-saying. | Literature: answers drift toward uniform after randomization ([Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951)); both poles of reverse-keyed items get endorsed ([Sühr et al. 2023](https://arxiv.org/abs/2311.05297)). | Random, all-agree and all-disagree baselines in every table and figure; binomial tests of the score and of the agree share against 0.5. |
| Human norms only make sense for complete instruments. | The 10-item samples are not the AQ. | Norms and totals only for the full adult AQ and AQ-10 with every item parsed. |
| Holm correction silently dropped models whose answers never changed between conditions. | Review 02. | Such models get McNemar p = 1 and stay in the family. |
| The parser kept the last answer when an item id appeared twice. | Review 02. | Duplicate ids invalidate the chunk. |
| The context ablation had no matched baseline, so run-to-run noise and context could not be separated. | Review 02. | Added the R1-vs-R2 rate for the same models and a within-R3 comparison. |
| Highlights overclaimed: R2 counted as independent, McNemar p read as inferential, "temperature 0 is not deterministic" stated without the routing caveat. | Review 02 (M1). | Generated highlights, poster, summary card and paper rewritten with these caveats; per-run power stated for H5. |
| Hand-typed numbers in the README and paper went stale after rescoring. | Diffing the old README against the new tables. | Every number is now a generated block or a LaTeX macro written from the tables. |
