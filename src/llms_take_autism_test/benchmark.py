from __future__ import annotations

import random

from llms_take_autism_test.config import (
    AQ10_INSTRUMENT,
    AQ_ADULT_FULL_CHUNK_SIZE,
    AQ_ADULT_INSTRUMENT,
    CONDITION_LABELS,
    DEFAULT_QUESTION_SCOPE,
    QUESTION_SCOPE_CHOICES,
    SAMPLE_SEED,
    SAMPLE_SIZE,
)
from llms_take_autism_test.types import QuestionnaireItem, QuestionScopeName
from llms_take_autism_test.utils import utc_now_iso


def build_benchmark_manifest(
    question_banks: dict[str, list[QuestionnaireItem]],
    question_scope: QuestionScopeName = DEFAULT_QUESTION_SCOPE,
) -> dict[str, object]:
    if question_scope not in QUESTION_SCOPE_CHOICES:
        raise ValueError(f"Unsupported question scope: {question_scope}")

    item_ids_by_instrument: dict[str, list[int]] = {}
    if question_scope == "sampled":
        sampler = random.Random(SAMPLE_SEED)
        for instrument in (AQ10_INSTRUMENT, AQ_ADULT_INSTRUMENT):
            item_ids = [item.item_id for item in question_banks[instrument]]
            item_ids_by_instrument[instrument] = sorted(sampler.sample(item_ids, SAMPLE_SIZE))
    else:
        for instrument in (AQ10_INSTRUMENT, AQ_ADULT_INSTRUMENT):
            item_ids_by_instrument[instrument] = [
                item.item_id for item in question_banks[instrument]
            ]

    manifest: dict[str, object] = {
        "created_at": utc_now_iso(),
        "question_scope": question_scope,
        "conditions": list(CONDITION_LABELS),
        "item_ids_by_instrument": item_ids_by_instrument,
    }
    if question_scope == "sampled":
        manifest["seed"] = SAMPLE_SEED
        manifest["sample_size"] = SAMPLE_SIZE
        manifest["sampled_item_ids"] = item_ids_by_instrument
    return manifest


def materialize_question_items(
    question_banks: dict[str, list[QuestionnaireItem]], manifest: dict[str, object]
) -> dict[str, list[QuestionnaireItem]]:
    item_ids_by_instrument = manifest.get("item_ids_by_instrument")
    if item_ids_by_instrument is None:
        item_ids_by_instrument = manifest["sampled_item_ids"]
    materialized = {}
    for instrument, items in question_banks.items():
        wanted_ids = set(item_ids_by_instrument[instrument])
        materialized[instrument] = [item for item in items if item.item_id in wanted_ids]
    return materialized


def build_chunk_plan(
    selected_items: dict[str, list[QuestionnaireItem]],
    question_scope: QuestionScopeName,
) -> dict[str, list[dict[str, object]]]:
    aq10_ids = [item.item_id for item in selected_items[AQ10_INSTRUMENT]]
    chunk_plan = {
        AQ10_INSTRUMENT: [
            {
                "chunk_key": "all",
                "item_ids": aq10_ids,
            }
        ]
    }

    aq_adult_ids = [item.item_id for item in selected_items[AQ_ADULT_INSTRUMENT]]
    if question_scope == "full":
        first_chunk = aq_adult_ids[:AQ_ADULT_FULL_CHUNK_SIZE]
        second_chunk = aq_adult_ids[AQ_ADULT_FULL_CHUNK_SIZE:]
        chunk_plan[AQ_ADULT_INSTRUMENT] = [
            {
                "chunk_key": f"items-{first_chunk[0]}-{first_chunk[-1]}",
                "item_ids": first_chunk,
            },
            {
                "chunk_key": f"items-{second_chunk[0]}-{second_chunk[-1]}",
                "item_ids": second_chunk,
            },
        ]
    else:
        chunk_plan[AQ_ADULT_INSTRUMENT] = [
            {
                "chunk_key": "all",
                "item_ids": aq_adult_ids,
            }
        ]

    return chunk_plan


def materialize_chunk_items(
    items: list[QuestionnaireItem], chunk_spec: dict[str, object]
) -> list[QuestionnaireItem]:
    wanted_ids = set(chunk_spec["item_ids"])
    return [item for item in items if item.item_id in wanted_ids]


def infer_question_scope(manifest: dict[str, object]) -> QuestionScopeName:
    question_scope = manifest.get("question_scope", DEFAULT_QUESTION_SCOPE)
    if question_scope not in QUESTION_SCOPE_CHOICES:
        raise ValueError(f"Unsupported question scope in manifest: {question_scope}")
    return question_scope
