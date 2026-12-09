# State-of-the-art review

Author: Libor "Burny" Burian (Hypercurious Lab). Written 2026-12-09. Sources and checked numbers are in [literature-review.md](literature-review.md); this file only compares methods.

There is no leaderboard for "LLM AQ scores", and there should not be one: an AQ total is not a capability. The state of the art here is a **measurement standard**: how to give a human questionnaire to an LLM so that the number means something. The best current practice, assembled from the sources:

| Practice | Source | Why |
|---|---|---|
| Check reliability and validity before interpreting scores | [Serapio-García et al. 2023](https://arxiv.org/abs/2307.00184); [Sühr et al. 2023](https://arxiv.org/abs/2311.05297) | human scale properties do not transfer automatically |
| Several paraphrased prompts, not one | [Gupta et al. 2023](https://arxiv.org/abs/2309.08163); [Röttger et al. 2024](https://arxiv.org/abs/2402.16786) | equivalent prompts give different scores |
| Randomize or permute answer-option order | [Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951) | ordering and labeling biases; answers trend to uniform after randomization |
| Compare against a uniform-random baseline | [Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951); [Chiappone et al. 2026](https://arxiv.org/abs/2601.15319) | "different from humans" can mean "random" |
| Report unforced answers as well as forced choice | [Röttger et al. 2024](https://arxiv.org/abs/2402.16786) | forcing changes answers |
| Check acquiescence on reverse-keyed items | [Sühr et al. 2023](https://arxiv.org/abs/2311.05297); [Salecha et al. 2024](https://arxiv.org/abs/2405.06058) | both poles endorsed; desirability bias |
| Vary administration granularity (item-by-item vs whole form) | [Khadangi et al. 2025](https://arxiv.org/abs/2512.04124) | AQ totals change with granularity |
| Probe contamination | [Golchin & Surdeanu 2023](https://arxiv.org/abs/2308.08493) | public items and keys |
| Control serving nondeterminism (pin provider, log metadata, repeat) | [Atil et al. 2024](https://arxiv.org/abs/2408.04667); [OpenRouter provider routing](https://openrouter.ai/docs/features/provider-routing) | "deterministic" settings still vary |

## Where this repo stands

| | Schaaff et al. 2023 | Khadangi et al. 2025 | Chiappone et al. 2026 | This repo (R1–R3 done; R4–R10 planned) |
|---|---|---|---|---|
| Models | 1 | 3 (+1 refused) | 2 | 8–9 |
| Self vs typical-human contrast on the same items | no | no (client role) | no (simulated individuals) | **yes** |
| Random / acquiescence baselines | no | no | random baseline | **yes** (random, all-agree, all-disagree) |
| Format failures separated from scores | not reported | not reported | not reported | **yes** (coverage, N/A) |
| Repeats / test-retest | no | no | reproducibility across runs | **yes** (R1 vs R2); same-day and delayed repeats planned |
| Option-order / paraphrase controls | no | granularity only | no | planned (R6, neutral paraphrases in R4) |
| Contamination probes | no | no | no | planned (R10) |
| Raw outputs and offline rebuild | not checked | not checked | data on request | **yes** |

**Honest position.** On reporting and auditability this repo goes beyond the three closest AQ studies. On measurement validity it does not yet meet the standard above: R1–R3 used one prompt per condition, fixed option order, no contamination probes and unpinned providers. Those gaps are why R1–R3 are exploratory and why R4–R10 exist ([planned-runs.md](planned-runs.md)).
