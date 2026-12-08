from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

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
    instrument: str
    item_id: int
    text: str
    keyed_response: KeyedResponse

    def to_record(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class ModelFamilySpec:
    family: str
    vendor: str
    label: str
    preferred_id: str
    fallback_keywords: tuple[str, ...]


@dataclass(slots=True)
class ExactModelSpec:
    family: str
    vendor: str
    label: str
    model_id: str


@dataclass(slots=True)
class ResolvedModel:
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
        return asdict(self)
