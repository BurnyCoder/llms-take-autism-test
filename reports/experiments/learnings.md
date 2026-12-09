# Cross-experiment learnings

Per-experiment details: [pilot](pilot/learnings.md), [pilot-rerun](pilot-rerun/learnings.md), [full-exact9-partial](full-exact9-partial/learnings.md), [rescoring-and-baselines](rescoring-and-baselines/learnings.md).

1. **Log everything the API returns.** The April runs saved only the completion text. Without `finish_reason`, `usage`, provider and API errors, empty outputs cannot be explained, and the token-budget explanation stays a hypothesis (H4). The runner now saves all of them.
2. **Separate "did not answer" from "answered low".** Counting unparsable answers as 0 turned format failures into low AQ scores. Coverage and N/A cells are now part of every table and figure.
3. **A repeat is a control, not a replication.** R2 was run to check a new API key; it turned out to be the only measure of run-to-run noise, and it cannot count as independent support for the R1 contrast.
4. **Context matters more than noise.** The same items asked in different requests changed answers more often than repeating the same request did. Item-level results depend on the administration, as [Khadangi et al. 2025](https://arxiv.org/abs/2512.04124) found for AQ totals.
5. **Write state at the start, not the end.** R3's manifest was lost when the run stopped; manifests are now written with `status: running` first, and runs resume from saved raw files.
6. **Do not mix settings in one run.** A resumed run with different settings is refused; R3 cannot be finished under its own label.
7. **Generate every number.** Hand-typed README and paper numbers went stale after rescoring. Every number now comes from `reproduce`.
8. **Preregister before the data.** The preregistration was written after R1–R3, so every analysis of them is exploratory. The confirmatory runs (R4+) are specified before they exist.
