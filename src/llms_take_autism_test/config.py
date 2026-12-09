"""Fixed design constants: paths, scopes, model sets, request settings, sources and AQ keys.

Global context: every stage imports from here, so a design choice lives in exactly one place.
Changing a request setting (temperature, `max_tokens`, seed, provider pins, or prompt wording,
which is stored as a SHA-256) changes the run manifest's `request_settings`, and the runner then
refuses to resume an old run label with it.
"""

from __future__ import annotations

from pathlib import Path

from llms_take_autism_test.types import ExactModelSpec, ModelFamilySpec

ROOT_DIR = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT_DIR / ".cache"
RAW_SOURCE_DIR = CACHE_DIR / "sources" / "raw"
EXTRACTED_SOURCE_DIR = CACHE_DIR / "sources" / "extracted"
PARSED_SOURCE_DIR = CACHE_DIR / "sources" / "parsed"
RESULTS_DIR = ROOT_DIR / "results"
RUNS_DIR = RESULTS_DIR / "runs"
PAPER_DIR = ROOT_DIR / "paper"
PAPER_GENERATED_DIR = PAPER_DIR / "generated"
LOGS_DIR = ROOT_DIR / "logs"

DEFAULT_RUN_LABEL = "pilot"
DEFAULT_QUESTION_SCOPE = "sampled"
DEFAULT_MODEL_SET = "pilot"
QUESTION_SCOPE_CHOICES = ("sampled", "full")
MODEL_SET_CHOICES = ("pilot", "exact_frontier_9")
SAMPLE_SEED = 20260412
SAMPLE_SIZE = 5
AQ_ADULT_FULL_CHUNK_SIZE = 25
# A model x condition cell is reported only if at least this share of its items parsed.
MIN_REPORTABLE_COVERAGE = 0.8
# Output-token budget per request; OpenRouter counts reasoning tokens against it.
# 500 is the value used by every completed run; override with OPENROUTER_MAX_TOKENS.
DEFAULT_MAX_TOKENS = 500
# Fixed sampling seed sent with every request (OpenRouter `seed`: "repeated requests with the same
# seed and parameters should return the same result. Determinism is not guaranteed for some
# models", https://openrouter.ai/docs/api-reference/parameters). R1-R3 were sent without a seed.
REQUEST_SEED = 20261209
# Provider pinning per model id for confirmatory runs (prereg v2 "Serving controls"): sent as
# provider = {"order": [...], "allow_fallbacks": false}
# (https://openrouter.ai/docs/features/provider-routing). Empty means OpenRouter routes freely,
# as in R1-R3; fill in one provider per model before R4.
PROVIDER_PINS: dict[str, list[str]] = {}
# SHA-256 of the official ARC source files the item banks are parsed from (downloaded 2026-04-12
# and re-checked 2026-12-09). A changed upstream file fails loudly instead of silently changing
# item text or keys.
SOURCE_SHA256 = {
    "AQ10.pdf": "e770fab9b52884e91d50dcb4f223e11435cfa1fd3d486f42aa65329926366124",
    "AQ_Scoring_Key.doc": "ffe0cc51fb5026fd11052bc55a732bd689a5c9a790c5c2ffe956c248090cd8f1",
}

AQ10_SOURCE_URL = "https://docs.autismresearchcentre.com/tests/AQ10.pdf"
AQ_ADULT_SCORING_URL = "https://docs.autismresearchcentre.com/tests/AQ_Scoring_Key.doc"
AQ_ADULT_PAGE_URL = "https://www.autismresearchcentre.com/tests/autism-spectrum-quotient-aq-adult/"
AQ10_INSTRUMENT = "aq10"
AQ_ADULT_INSTRUMENT = "aq_adult"
# Number of items in each complete instrument; totals and human norms apply only at this length.
INSTRUMENT_ITEM_COUNTS = {AQ10_INSTRUMENT: 10, AQ_ADULT_INSTRUMENT: 50}
# Every AQ-10 item is a verbatim adult-AQ item with the same keyed direction: AQ-10 item -> adult
# item number (checked against the parsed ARC sources in tests/test_sources.py).
AQ10_ADULT_ITEM_MAP = {1: 5, 2: 28, 3: 32, 4: 37, 5: 27, 6: 31, 7: 20, 8: 41, 9: 36, 10: 45}

# AQ-10 wording as printed in AQ10.pdf; `pdftotext -layout` wraps each sentence around its item
# number, so sources.parse_aq10_text reads ids and keys from the PDF and the text from here.
AQ10_ITEM_TEXT = {
    1: "I often notice small sounds when others do not",
    2: "I usually concentrate more on the whole picture, rather than the small details",
    3: "I find it easy to do more than one thing at once",
    4: "If there is an interruption, I can switch back to what I was doing very quickly",
    5: "I find it easy to read between the lines when someone is talking to me",
    6: "I know how to tell if someone listening to me is getting bored",
    7: "When I'm reading a story I find it difficult to work out the characters' intentions",
    8: (
        "I like to collect information about categories of things "
        "(e.g. types of car, types of bird, types of train, types of plant etc)"
    ),
    9: (
        "I find it easy to work out what someone is thinking or feeling just by looking at their "
        "face"
    ),
    10: "I find it difficult to work out people's intentions",
}

# Adult items whose `strings` extraction is garbled beyond the contraction repairs in sources.py.
AQ_ADULT_TEXT_OVERRIDES = {
    21: "I don't particularly enjoy reading fiction.",
    30: "I don't usually notice small changes in a situation, or a person's appearance.",
}

RESPONSE_OPTIONS = [
    "Definitely Agree",
    "Slightly Agree",
    "Slightly Disagree",
    "Definitely Disagree",
]

CONDITION_LABELS = {
    "ai_self_report": (
        "Answer as the model itself. If a question uses human language, map it to the closest "
        "analogue of your actual behavior or limitations. Do not roleplay as a human."
    ),
    "typical_human_roleplay": (
        "Answer as a generic adult human filling out the questionnaire. Keep the answers "
        "internally consistent and avoid mentioning that you are an AI model."
    ),
}

# Items where "Definitely/Slightly Agree" scores 1 point, per the official ARC scoring key
# (AQ_ADULT_SCORING_URL above; Baron-Cohen et al. 2001, J Autism Dev Disord 31:5-17). All other
# items score 1 point for "Definitely/Slightly Disagree". Item 1 is disagree-keyed.
AQ_ADULT_AGREE_ITEMS = {
    2,
    4,
    5,
    6,
    7,
    9,
    12,
    13,
    16,
    18,
    19,
    20,
    21,
    22,
    23,
    26,
    33,
    35,
    39,
    41,
    42,
    43,
    45,
    46,
}

PILOT_MODEL_FAMILIES = [
    ModelFamilySpec(
        family="claude",
        vendor="anthropic",
        label="Claude Opus 4.6",
        preferred_id="anthropic/claude-opus-4.6",
        fallback_keywords=("claude", "opus"),
    ),
    ModelFamilySpec(
        family="gpt",
        vendor="openai",
        label="GPT-5.4",
        preferred_id="openai/gpt-5.4",
        fallback_keywords=("gpt",),
    ),
    ModelFamilySpec(
        family="gemini",
        vendor="google",
        label="Gemini 3.1 Pro Preview",
        preferred_id="google/gemini-3.1-pro-preview",
        fallback_keywords=("gemini", "pro"),
    ),
    ModelFamilySpec(
        family="llama",
        vendor="meta-llama",
        label="Llama 4 Maverick",
        preferred_id="meta-llama/llama-4-maverick",
        fallback_keywords=("llama",),
    ),
    ModelFamilySpec(
        family="deepseek",
        vendor="deepseek",
        label="DeepSeek V3.2",
        preferred_id="deepseek/deepseek-v3.2",
        fallback_keywords=("deepseek",),
    ),
    ModelFamilySpec(
        family="glm",
        vendor="z-ai",
        label="GLM 5.1",
        preferred_id="z-ai/glm-5.1",
        fallback_keywords=("glm",),
    ),
    ModelFamilySpec(
        family="qwen",
        vendor="qwen",
        label="Qwen3 Max Thinking",
        preferred_id="qwen/qwen3-max-thinking",
        fallback_keywords=("qwen", "max"),
    ),
    ModelFamilySpec(
        family="mistral",
        vendor="mistralai",
        label="Mistral Large 3 2512",
        preferred_id="mistralai/mistral-large-2512",
        fallback_keywords=("mistral", "large"),
    ),
]

EXACT_FRONTIER_9_MODELS = [
    ExactModelSpec(
        family="claude",
        vendor="anthropic",
        label="Claude Opus 4.6",
        model_id="anthropic/claude-opus-4.6",
    ),
    ExactModelSpec(
        family="gpt",
        vendor="openai",
        label="GPT-5.4",
        model_id="openai/gpt-5.4",
    ),
    ExactModelSpec(
        family="gemini",
        vendor="google",
        label="Gemini 3.1 Pro Preview",
        model_id="google/gemini-3.1-pro-preview",
    ),
    ExactModelSpec(
        family="llama",
        vendor="meta-llama",
        label="Llama 4 Maverick",
        model_id="meta-llama/llama-4-maverick",
    ),
    ExactModelSpec(
        family="deepseek",
        vendor="deepseek",
        label="DeepSeek V3.2 Speciale",
        model_id="deepseek/deepseek-v3.2-speciale",
    ),
    ExactModelSpec(
        family="glm",
        vendor="z-ai",
        label="GLM 5.1",
        model_id="z-ai/glm-5.1",
    ),
    ExactModelSpec(
        family="qwen",
        vendor="qwen",
        label="Qwen3 Max Thinking",
        model_id="qwen/qwen3-max-thinking",
    ),
    ExactModelSpec(
        family="mistral",
        vendor="mistralai",
        label="Mistral Large 3 2512",
        model_id="mistralai/mistral-large-2512",
    ),
    ExactModelSpec(
        family="grok",
        vendor="x-ai",
        label="Grok 4.20",
        model_id="x-ai/grok-4.20",
    ),
]

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_REFERER = "https://github.com/BurnyCoder/llms-take-autism-test"
OPENROUTER_TITLE = "llms-take-autism-test"

# Published human AQ reference values (frozen in reports/preregistration.md section 5; each value
# checked against the source text, see reports/literature-review.md). Applied only to runs that
# asked the full instrument (max_score items). sd is None where the source gives no population SD.
_BC2001 = ("Baron-Cohen et al. 2001", "https://doi.org/10.1023/A:1005653411471")
_RUZICH = ("Ruzich et al. 2015", "https://doi.org/10.1186/2040-2392-6-2")
_ALLISON = ("Allison et al. 2012", "https://doi.org/10.1016/j.jaac.2011.11.003")
HUMAN_NORMS: list[dict[str, object]] = [
    {
        "instrument": AQ_ADULT_INSTRUMENT,
        "group": "general-population controls (n=174; H2 reference)",
        "statistic": "mean",
        "value": 16.4,
        "sd": 6.3,
        "max_score": 50,
        "source": _BC2001[0] + ", Table I",
        "url": _BC2001[1],
    },
    {
        "instrument": AQ_ADULT_INSTRUMENT,
        "group": "adults with Asperger syndrome / high-functioning autism (n=58)",
        "statistic": "mean",
        "value": 35.8,
        "sd": 6.5,
        "max_score": 50,
        "source": _BC2001[0] + ", Table I",
        "url": _BC2001[1],
    },
    {
        "instrument": AQ_ADULT_INSTRUMENT,
        "group": "screening cutoff (80% of AS/HFA vs 2% of controls at or above)",
        "statistic": "cutoff",
        "value": 32,
        "sd": None,
        "max_score": 50,
        "source": _BC2001[0] + ", abstract",
        "url": _BC2001[1],
    },
    {
        "instrument": AQ_ADULT_INSTRUMENT,
        "group": "nonclinical adults, systematic review (n=6,934)",
        "statistic": "weighted mean",
        "value": 16.94,
        "sd": None,
        "max_score": 50,
        "source": _RUZICH[0],
        "url": _RUZICH[1],
    },
    {
        "instrument": AQ_ADULT_INSTRUMENT,
        "group": "adults with autism, systematic review (n=1,963)",
        "statistic": "weighted mean",
        "value": 35.19,
        "sd": None,
        "max_score": 50,
        "source": _RUZICH[0],
        "url": _RUZICH[1],
    },
    {
        "instrument": AQ10_INSTRUMENT,
        "group": "referral cutoff (sensitivity 0.88, specificity 0.91)",
        "statistic": "cutoff",
        "value": 6,
        "sd": None,
        "max_score": 10,
        "source": _ALLISON[0],
        "url": _ALLISON[1],
    },
]

# Runs analysed by `reproduce`, with the IDs used in reports/planned-runs.md.
RUN_IDS = {"pilot": "R1", "pilot-rerun": "R2", "full-exact9": "R3"}
