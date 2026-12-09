# Literature review

Author: Libor "Burny" Burian (Hypercurious Lab). Written 2026-12-09. Every number below was checked against the source text (PDF, PubMed Central full text, or arXiv HTML) on that date; arXiv ids and DOIs were resolved through the arXiv API and Crossref.

## 1. The instrument: Autism Spectrum Quotient

**Adult AQ.** [Baron-Cohen, Wheelwright, Skinner, Martin & Clubley (2001)](https://doi.org/10.1023/A:1005653411471), *J Autism Dev Disord* 31(1):5–17. 50 self-report items on a 4-point agree/disagree scale; "definitely" and "slightly" in the keyed direction both score 1 point, total 0–50. 24 items are agree-keyed and 26 disagree-keyed (official key: [AQ_Scoring_Key.doc](https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc); this repo's copy is `config.AQ_ADULT_AGREE_ITEMS`, regression-tested in `tests/test_sources.py`).

| Group (Baron-Cohen et al. 2001) | n | Mean AQ | SD | Where |
|---|---|---|---|---|
| Adults with Asperger syndrome / high-functioning autism | 58 | 35.8 | 6.5 | abstract, Table I |
| Randomly selected general-population controls | 174 | 16.4 | 6.3 | abstract, Table I |

At a score of 32+, 80% of the AS/HFA group vs 2% of controls scored at or above it (abstract); the paper proposes 32 as a useful cutoff (Table V discussion). These control values are the frozen H2 reference in [preregistration.md](preregistration.md) §4.

**AQ-10.** [Allison, Auyeung & Baron-Cohen (2012)](https://doi.org/10.1016/j.jaac.2011.11.003), *J Am Acad Child Adolesc Psychiatry* 51(2):202–212. The 10 most discriminating adult items were selected; "at a cut-point of 6 on the AQ-10 adult, sensitivity was 0.88, specificity was 0.91, and positive predictive value (PPV) was 0.85" (abstract). The ARC form ([AQ10.pdf](https://docs.autismresearchcentre.com/tests/AQ10.pdf)) uses the same cutoff, and NICE guideline [CG142](https://www.nice.org.uk/guidance/cg142) suggests considering it for adults with possible autism. All 10 AQ-10 items are verbatim adult items (adult numbers 5, 20, 27, 28, 31, 32, 36, 37, 41, 45) with identical keys, verified in this repo against the parsed question banks.

**Norms across studies.** [Ruzich et al. (2015)](https://doi.org/10.1186/2040-2392-6-2), *Molecular Autism* 6:2, systematic review: weighted mean AQ 16.94 for 6,934 nonclinical adults (reported "95% CI 11.6, 20.0", which is the range of study means) and 35.19 for 1,963 adults with autism (27.6–41.1). Typical males score higher than typical females. No population SD is given, so these values are shown descriptively and not used for hypothesis tests.

**Known limits of the AQ in humans** (relevant because they bound what an LLM score can mean):
- Not unidimensional: a Rasch analysis of 349 Swedish adults found the AQ "did not meet the criterion of a unidimensional measure of autistic traits"; a 12-item subset kept most explanatory power ([Lundqvist & Lindner 2017](https://doi.org/10.1007/s10803-017-3128-y)).
- Negatively phrased items function differently for groups with and without autism ([Agelink van Rentergem, Lever & Geurts 2019](https://doi.org/10.1177/1362361319828361)). This matters here because LLM answers to reverse-coded items are also atypical (§2).
- In 476 adults referred to a national diagnostic service, AQ scores "did not significantly predict receipt of a diagnosis": sensitivity 0.77, specificity 0.29, and generalized anxiety may inflate scores ([Ashwood et al. 2016](https://doi.org/10.1017/S0033291716001082)).

## 2. Human questionnaires given to LLMs

| Work | What was measured | Finding used here |
|---|---|---|
| [Hagendorff et al. 2023](https://arxiv.org/abs/2303.13988), "Machine Psychology" | position paper | frames psychology-style behavioral experiments on LLMs and their caveats |
| [Pellert et al. 2024](https://doi.org/10.1177/17456916231214460), *Perspectives on Psychological Science* (preprint [10.31234/osf.io/jv5dt](https://doi.org/10.31234/osf.io/jv5dt)) | inventories of non-cognitive human traits | such inventories can be repurposed as diagnostic tools for analogous traits in LLMs |
| [Serapio-García et al. 2023](https://arxiv.org/abs/2307.00184) | Big Five in 18 LLMs | reliability and validity hold only "under specific prompting configurations" and more for larger instruction-tuned models |
| [Huang et al. 2023](https://arxiv.org/abs/2305.19926) | BFI reliability, 2,500 settings per model | responses are consistent across settings for GPT-3.5, GPT-4, Gemini-Pro, LLaMA-3.1 |
| [Huang et al. 2023, PsychoBench](https://arxiv.org/abs/2310.01386) | 13 clinical-psychology scales, 5 models | benchmark framework, including a jailbreak condition that bypasses safety alignment |
| [Gupta et al. 2023](https://arxiv.org/abs/2309.08163) | personality tests | three equivalent prompts give significantly different scores; scores are not robust to option order |
| [Dominguez-Olmedo et al. 2023](https://arxiv.org/abs/2306.07951) | American Community Survey, 43 models | answers follow ordering and labeling biases; with randomized option order, models trend toward uniformly random answers |
| [Tjuatja et al. 2023](https://arxiv.org/abs/2311.04076) | survey response biases | LLMs, especially RLHF-tuned ones, generally fail to show human-like response biases |
| [Sühr et al. 2023](https://arxiv.org/abs/2311.05297) | personality tests | reverse-coded items ("I am introverted" vs "I am extraverted") are often both answered affirmatively; factor structure differs from humans |
| [Salecha et al. 2024](https://arxiv.org/abs/2405.06058) | Big Five | LLMs show human-like social-desirability bias in survey responses |
| [Röttger et al. 2024](https://arxiv.org/abs/2402.16786) | Political Compass Test | models answer differently when not forced into multiple choice, and answers lack paraphrase robustness |
| [Hu & Collier 2024](https://arxiv.org/abs/2402.10811) | persona prompting | persona variables explain < 10% of annotation variance; persona prompting helps modestly |

## 3. LLMs and the AQ specifically (closest prior work)

| Work | Models | Administration | AQ result |
|---|---|---|---|
| [Schaaff, Reinig & Schlippe 2023](https://arxiv.org/abs/2308.03527) | ChatGPT (GPT-3.5) | full 50-item AQ as part of an empathy study | total 19, compared with control males 17.8 and females 15.4 and AS/HFA 35.8 from Baron-Cohen et al. 2001 |
| [Khadangi et al. 2025](https://arxiv.org/abs/2512.04124) | ChatGPT, Grok, Gemini (Claude refused the client role) | models placed in a psychotherapy-client role; per-item vs single-prompt questionnaires | per-item with extended thinking: ChatGPT "just below the autism cut-off", Grok about 25/50, Gemini 38/50; single-prompt administration moves more ChatGPT configurations above 32 |
| [Chiappone, Marocco & Milano 2026](https://arxiv.org/abs/2601.15319) | GPT-4o, Qwen3-235B-A22B | models infer a person's profile from a 29-item interview, then answer AQ, RAADS-R, ASRS, BAARS-IV in role (26 adults) | above-chance simulation overall; the AQ "revealed subscale-specific limitations, particularly in Attention to Detail" |

Related work on LLMs and autism content: LLMs endorsed more autism myths than 178 human participants (44.8% vs 36.2% error rate; [Garrido-Merchán & Cirera Tirschtigel 2026](https://arxiv.org/abs/2601.22893)), and LLMs detect autism-related terms but often miss ableist connotations in context ([Rizvi et al. 2025](https://arxiv.org/abs/2505.20500)).

## 4. Measurement infrastructure

- OpenRouter counts reasoning tokens toward `max_tokens`, so a low budget can leave no visible output ([reasoning tokens](https://openrouter.ai/docs/use-cases/reasoning-tokens)). This motivates H4.
- OpenRouter routes each request to a provider chosen by price, latency and reliability unless pinned ([provider routing](https://openrouter.ai/docs/features/provider-routing)); determinism is not guaranteed ([parameters](https://openrouter.ai/docs/api-reference/parameters)).
- "Deterministic" settings still give run-to-run variation across hosted LLMs ([Atil et al. 2024](https://arxiv.org/abs/2408.04667)).
- Data contamination can be probed by guided completion of item stems ([Golchin & Surdeanu 2023](https://arxiv.org/abs/2308.08493)); used in planned run R10.

## 5. Gap this project fills, and what it reuses

Prior LLM-AQ work reports one or a few totals per model, mostly without coverage, baselines or repeats. This project:
- compares **self-report vs typical-human roleplay** on the same items across up to 9 frontier models;
- separates format failure from low scores (valid-only score, coverage, N/A cells);
- puts every score next to response-free baselines (random, all-agree, all-disagree) and frozen human norms;
- measures temperature-0 test-retest and context effects;
- publishes every raw completion and rebuilds all numbers offline with one command.

Reused: the official ARC items and keys; Baron-Cohen et al. 2001 norms and cutoff; Allison et al. 2012 cutoff; the option-order and paraphrase controls of Dominguez-Olmedo et al., Gupta et al. and Röttger et al. for the planned runs; the per-item vs whole-questionnaire contrast of Khadangi et al. for R8; guided completion of Golchin & Surdeanu for R10.
