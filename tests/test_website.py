import json

import pandas as pd

from llms_take_autism_test import website
from llms_take_autism_test.types import QuestionnaireItem


def _tables() -> dict[str, pd.DataFrame]:
    score = {column: [0] for column in website.SCORE_COLUMNS}
    agreement = {column: [0] for column in website.AGREEMENT_COLUMNS if column != "comparison"}
    return {
        "run_overview": pd.DataFrame({"run_id": ["R1"]}),
        "scores_by_model_condition": pd.DataFrame({**score, "ci_low": [float("nan")]}),
        "baselines": pd.DataFrame({"run_id": ["R1"]}),
        "test_retest": pd.DataFrame(agreement),
        "context_ablation": pd.DataFrame({**agreement, "comparison": ["R1 vs R3"]}),
        "sign_tests": pd.DataFrame({"run_id": ["R1"]}),
    }


def test_site_data_has_item_text_null_for_nan_and_is_deterministic(tmp_path, monkeypatch) -> None:
    item = QuestionnaireItem(instrument="aq10", item_id=1, text="Item one", keyed_response="agree")
    monkeypatch.setattr(website, "load_question_banks", lambda: {"aq10": [item]})
    monkeypatch.setattr(website, "highlights", lambda tables: "- text")
    responses = pd.DataFrame(
        [{column: 0 for column in website.ANSWER_COLUMNS if column != "run_id"}]
    ).assign(instrument="aq10", item_id=1)
    runs = {"pilot": {"run_id": "R1", "responses": responses}}
    path = tmp_path / "data" / "results.json"

    website.write_site_data(runs, _tables(), path)
    first = path.read_text(encoding="utf-8")
    website.write_site_data(runs, _tables(), path)
    data = json.loads(first)

    assert path.read_text(encoding="utf-8") == first
    assert data["answers"][0]["text"] == "Item one"
    assert data["scores"][0]["ci_low"] is None
    assert {row["comparison"] for row in data["agreement"]} == {
        "R1 vs R2 (test-retest)",
        "R1 vs R3",
    }
