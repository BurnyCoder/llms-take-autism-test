"""Which items each run asks, and how they are split into requests (chunks).

Global context: `runner.prepare_pipeline` stores the output of `build_benchmark_manifest` in
`results/benchmark_manifest.json`, so every run of a scope asks the same items. The runner then
sends one request per chunk from `build_chunk_plan`; the chunk key is part of each raw file name.
"""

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
    """Item ids per instrument for a scope.

    `sampled`: `SAMPLE_SIZE` ids per instrument drawn with a seeded `random.Random(SAMPLE_SEED)`
    (https://docs.python.org/3/library/random.html#random.Random.sample), so the draw is the same
    on every machine. `full`: every item in source order. Sampled manifests also keep the seed,
    sample size and the legacy `sampled_item_ids` key that pilot-era code reads.
    """
    if question_scope not in QUESTION_SCOPE_CHOICES:
        raise ValueError(f"Unsupported question scope: {question_scope}")

    item_ids_by_instrument: dict[str, list[int]] = {}
    if question_scope == "sampled":
        sampler = random.Random(
            SAMPLE_SEED
        )  # one generator for both instruments: AQ-10 draw, then adult draw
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
    """The manifest's items as `QuestionnaireItem`s, per instrument, in source order."""
    item_ids_by_instrument = item_ids_from_manifest(manifest)
    materialized = {}
    for instrument, items in question_banks.items():
        wanted_ids = set(item_ids_by_instrument[instrument])
        materialized[instrument] = [item for item in items if item.item_id in wanted_ids]
    return materialized


def build_chunk_plan(
    selected_items: dict[str, list[QuestionnaireItem]],
    question_scope: QuestionScopeName,
) -> dict[str, list[dict[str, object]]]:
    """Requests per instrument as `{"chunk_key", "item_ids"}`.

    The AQ-10 is always one request (`all`). The adult AQ is one request in the sampled scope,
    and in the full scope two requests of `AQ_ADULT_FULL_CHUNK_SIZE` and the remaining items
    (keys such as `items-1-25`), which keeps each reply short. One malformed line voids its
    whole chunk, so chunk size trades request count against how much one failure loses.
    """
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
    """The items of one chunk, in source order."""
    wanted_ids = set(chunk_spec["item_ids"])
    return [item for item in items if item.item_id in wanted_ids]


def infer_question_scope(manifest: dict[str, object]) -> QuestionScopeName:
    """The manifest's scope; manifests written before scopes existed default to `sampled`."""
    question_scope = manifest.get("question_scope", DEFAULT_QUESTION_SCOPE)
    if question_scope not in QUESTION_SCOPE_CHOICES:
        raise ValueError(f"Unsupported question scope in manifest: {question_scope}")
    return question_scope


def item_ids_from_manifest(manifest: dict[str, object]) -> dict[str, list[int]]:
    """Item ids per instrument; pilot-era manifests only stored `sampled_item_ids`."""
    return manifest.get("item_ids_by_instrument") or manifest["sampled_item_ids"]


def validate_run_selection(
    manifest: dict[str, object],
    expected_question_scope: str | None = None,
    expected_model_set: str | None = None,
) -> None:
    """Fail fast when a CLI call names a scope or model set the run was not made with."""
    expectations = {"question_scope": expected_question_scope, "model_set": expected_model_set}
    for key, expected in expectations.items():
        if expected is not None and manifest.get(key) != expected:
            raise ValueError(
                f"Run manifest {key} {manifest.get(key)} did not match expected {expected}"
            )
