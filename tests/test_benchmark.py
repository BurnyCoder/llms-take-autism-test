from llms_take_autism_test.benchmark import (
    build_benchmark_manifest,
    build_chunk_plan,
    materialize_question_items,
)
from llms_take_autism_test.config import AQ10_INSTRUMENT, AQ_ADULT_INSTRUMENT
from llms_take_autism_test.types import QuestionnaireItem


def _items(instrument: str, count: int) -> list[QuestionnaireItem]:
    return [
        QuestionnaireItem(
            instrument=instrument,
            item_id=item_id,
            text=f"{instrument} item {item_id}",
            keyed_response="agree" if item_id % 2 else "disagree",
        )
        for item_id in range(1, count + 1)
    ]


def test_benchmark_sampling_is_deterministic() -> None:
    question_banks = {
        AQ10_INSTRUMENT: _items(AQ10_INSTRUMENT, 10),
        AQ_ADULT_INSTRUMENT: _items(AQ_ADULT_INSTRUMENT, 50),
    }

    first = build_benchmark_manifest(question_banks)
    second = build_benchmark_manifest(question_banks)

    assert first["sampled_item_ids"] == second["sampled_item_ids"]
    assert len(first["sampled_item_ids"][AQ10_INSTRUMENT]) == 5
    assert len(first["sampled_item_ids"][AQ_ADULT_INSTRUMENT]) == 5


def test_benchmark_full_scope_materializes_all_items_and_chunks_adult_aq() -> None:
    question_banks = {
        AQ10_INSTRUMENT: _items(AQ10_INSTRUMENT, 10),
        AQ_ADULT_INSTRUMENT: _items(AQ_ADULT_INSTRUMENT, 50),
    }

    manifest = build_benchmark_manifest(question_banks, question_scope="full")
    selected_items = materialize_question_items(question_banks, manifest)
    chunk_plan = build_chunk_plan(selected_items, question_scope="full")

    assert manifest["item_ids_by_instrument"][AQ10_INSTRUMENT] == list(range(1, 11))
    assert manifest["item_ids_by_instrument"][AQ_ADULT_INSTRUMENT] == list(range(1, 51))
    assert "sampled_item_ids" not in manifest
    assert [chunk["chunk_key"] for chunk in chunk_plan[AQ_ADULT_INSTRUMENT]] == [
        "items-1-25",
        "items-26-50",
    ]
