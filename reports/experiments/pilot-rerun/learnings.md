# R2 `pilot-rerun`: learnings

| What happened | Why | How it was found | What was done |
|---|---|---|---|
| Temperature-0 answers were not identical to R1 for several models (DeepSeek V3.2 most). | Hosted models vary at "deterministic" settings ([Atil et al. 2024](https://arxiv.org/abs/2408.04667)); OpenRouter may route to different providers ([docs](https://openrouter.ai/docs/features/provider-routing)). Which cause applies here cannot be told: providers were not logged. | Item-level comparison of R1 and R2 (`results/tables/test_retest.csv`). | Test-retest became hypothesis H3 with a 0.90 threshold. New runs send a seed, log the serving provider and can pin providers. The preregistration adds same-day and delayed repeats (R4-repeat, R4-delayed). |
| The number of unparsable answers matched R1, but GLM 5.1's failures moved: self-report lost both instruments, roleplay parsed fully. | Unknown (same logging gap as R1). | Coverage figure. | Recorded as a data-quality result; failure kinds are now classified per request (`output_failures.csv`). |
| Counting R2 as a second confirmation of the persona contrast would double-count one design. | R2 repeats R1 with the same models and items. | Red-team review 02 (M1). | Highlights, poster and paper label R2 as a repeat. |
