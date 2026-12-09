import json

import pandas as pd
import pytest

from llms_take_autism_test import analysis
from llms_take_autism_test.analysis import primary_items, summarize_scores


def _rows(valid_scores: list[int | None]) -> pd.DataFrame:
    # None marks an invalid (unparsable) item, which the runner stores as score 0, valid False.
    return pd.DataFrame(
        [
            {
                "model_label": "M",
                "condition": "ai_self_report",
                "item_id": index,
                "valid": score is not None,
                "score": 0 if score is None else score,
            }
            for index, score in enumerate(valid_scores, start=1)
        ]
    )


def test_summarize_scores_reports_valid_only_score_and_coverage() -> None:
    summary = summarize_scores(_rows([1, 1, 0, None, None]), ["model_label", "condition"])
    row = summary.iloc[0]

    assert row["item_count"] == 5
    assert row["valid_items"] == 3
    assert row["invalid_items"] == 2
    assert row["raw_score"] == 2
    assert row["combined_normalized_score"] == 2 / 5  # legacy metric: invalid counted as 0
    assert row["valid_normalized_score"] == 2 / 3
    assert row["coverage"] == 3 / 5
    assert not bool(row["reportable"])  # coverage below the 0.8 threshold


def test_summarize_scores_marks_all_invalid_cell_as_missing() -> None:
    row = summarize_scores(_rows([None, None]), ["model_label", "condition"]).iloc[0]

    assert pd.isna(row["valid_normalized_score"])
    assert row["coverage"] == 0
    assert not bool(row["reportable"])


def test_analyze_run_accepts_legacy_pilot_layout(tmp_path, monkeypatch) -> None:
    # Pilot runs predate item_ids_by_instrument and chunk_key; analysis must still work.
    run_dir = tmp_path / "runs" / "legacy"
    run_dir.mkdir(parents=True)
    (run_dir / "run_manifest.json").write_text(
        json.dumps({"run_label": "legacy", "sampled_item_ids": {"aq10": [1], "aq_adult": [2]}}),
        encoding="utf-8",
    )
    rows = []
    for condition in ("ai_self_report", "typical_human_roleplay"):
        for instrument, item_id in (("aq10", 1), ("aq_adult", 2)):
            rows.append(
                {
                    "model_label": "M",
                    "model_family": "m",
                    "condition": condition,
                    "instrument": instrument,
                    "item_id": item_id,
                    "valid": True,
                    "score": 1,
                    "answer": "Definitely Agree",
                    "keyed_response": "agree",
                }
            )
    (run_dir / "responses.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8"
    )
    monkeypatch.setattr(analysis, "RUNS_DIR", tmp_path / "runs")

    analysis.analyze_run("legacy")

    chunk_summary = pd.read_csv(run_dir / "summary_by_model_condition_chunk.csv")
    assert set(chunk_summary["chunk_key"]) == {"all"}
    by_condition = pd.read_csv(run_dir / "summary_by_model_condition.csv")
    assert set(by_condition["valid_normalized_score"]) == {1.0}


def test_primary_items_exclude_aq10_duplicates_in_full_runs() -> None:
    # In full runs the AQ-10 items are verbatim adult items, so the primary cell uses the
    # 50 adult items only; sampled runs keep both instruments (their items do not overlap).
    frame = pd.DataFrame(
        [
            {"instrument": "aq10", "item_id": 1, "score": 1},
            {"instrument": "aq_adult", "item_id": 5, "score": 1},
            {"instrument": "aq_adult", "item_id": 6, "score": 0},
        ]
    )
    full = analysis.primary_items(frame, "full")
    assert list(full["instrument"]) == ["aq_adult", "aq_adult"]
    sampled = frame.assign(item_id=[2, 5, 6])  # AQ-10 item 2 is adult item 28: no overlap
    assert len(analysis.primary_items(sampled, "sampled")) == 3


def test_primary_items_reject_overlapping_samples() -> None:
    # AQ-10 item 1 is adult item 5; sampling both would count one item twice.
    df = pd.DataFrame(
        [
            {"instrument": "aq10", "item_id": 1},
            {"instrument": "aq_adult", "item_id": 5},
        ]
    )
    with pytest.raises(ValueError, match="duplicate"):
        primary_items(df, "sampled")
