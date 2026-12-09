"""Typed records passed between pipeline stages.

Global context: `sources.py` produces `QuestionnaireItem`s; `config.py` declares the model
sets as `ModelFamilySpec` (pilot preset, keyword fallback allowed) and `ExactModelSpec`
(exact preset, no fallback); `openrouter.resolve_models` turns either into `ResolvedModel`,
which the runner stores in `resolved_models.json` and the run manifest.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

# The four AQ answer options, verbatim from the instrument; any other text is unparsable.
ResponseOption = Literal[
    "Definitely Agree",
    "Slightly Agree",
    "Slightly Disagree",
    "Definitely Disagree",
]
KeyedResponse = Literal["agree", "disagree"]
ConditionName = Literal["ai_self_report", "typical_human_roleplay"]
QuestionScopeName = Literal["sampled", "full"]
ModelSetName = Literal["pilot", "exact_frontier_9"]


@dataclass(slots=True)
class QuestionnaireItem:
    """One AQ item: instrument (`aq10` or `aq_adult`), official number, wording, and the
    answer direction (`agree` or `disagree`) that scores a point. The key is never sent to
    models."""

    instrument: str
    item_id: int
    text: str
    keyed_response: KeyedResponse

    def to_record(self) -> dict[str, object]:
        """Plain dict for JSON (the parsed-source cache and prompt files)."""
        return asdict(self)


@dataclass(slots=True)
class ModelFamilySpec:
    """Pilot-preset model: try `preferred_id`; if the catalog lacks it, take the newest model of
    the same `vendor` whose id contains every `fallback_keywords` entry, else the vendor's newest
    text model (see `openrouter._resolve_fallback`)."""

    family: str
    vendor: str
    label: str
    preferred_id: str
    fallback_keywords: tuple[str, ...]


@dataclass(slots=True)
class ExactModelSpec:
    """Exact-preset model: `model_id` must exist in the OpenRouter catalog; there is no fallback,
    so a missing id is recorded as unavailable instead of being swapped for another model."""

    family: str
    vendor: str
    label: str
    model_id: str


@dataclass(slots=True)
class ResolvedModel:
    """The model actually queried: requested id, resolved id and name, and context length, or
    `available=False` with the reason in `resolution_error`."""

    family: str
    vendor: str
    label: str
    preferred_id: str
    resolved_id: str | None
    resolved_name: str | None
    context_length: int | None
    available: bool = True
    resolution_error: str | None = None

    def to_record(self) -> dict[str, object]:
        """Plain dict for `resolved_models.json` and the run manifest."""
        return asdict(self)
