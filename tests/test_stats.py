import numpy as np
import pandas as pd
import pytest

from llms_take_autism_test.analysis import summarize_scores
from llms_take_autism_test.baselines import response_free_baselines
from llms_take_autism_test.stats import (
    answer_agreement,
    condition_contrast,
    random_responder_tests,
    wilson_interval,
)


def _row(model, condition, item_id, answer, score, valid=True):
    return {
        "model_label": model,
        "model_family": model.lower(),
        "resolved_model_id": f"v/{model.lower()}",
        "condition": condition,
        "instrument": "aq_adult",
        "item_id": item_id,
        "answer": answer,
        "score": score,
        "valid": valid,
    }


def test_wilson_interval_matches_closed_form() -> None:
    # Wilson (1927) score interval for 8/10 at 95%: centre (p + z^2/2n)/(1 + z^2/n).
    z = 1.959963984540054
    n, p = 10, 0.8
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(centre - half)
    assert high == pytest.approx(centre + half)


def test_random_and_acquiescence_baselines_follow_the_key() -> None:
    keys = pd.DataFrame(
        {
            "instrument": "aq_adult",
            "item_id": [1, 2, 3, 4],
            "keyed_response": ["agree"] + ["disagree"] * 3,
        }
    )
    table = response_free_baselines(keys, scope="toy").set_index("baseline")
    assert table.loc["Uniform-random responder", "expected_score"] == 0.5
    assert table.loc["All-agree (acquiescence)", "expected_score"] == 0.25
    assert table.loc["All-disagree", "expected_score"] == 0.75


def test_condition_contrast_counts_discordant_items_and_sign_test() -> None:
    rows = []
    for model in ("A", "B", "C"):
        for item in range(1, 11):
            rows.append(_row(model, "ai_self_report", item, "Definitely Agree", 1))
            rows.append(
                _row(
                    model,
                    "typical_human_roleplay",
                    item,
                    "Definitely Disagree",
                    1 if item <= 2 else 0,
                )
            )
    df = pd.DataFrame(rows)
    summary = summarize_scores(df, ["model_label", "model_family", "condition"])

    table, sign = condition_contrast(df, summary)

    first = table.set_index("model_label").loc["A"]
    assert first["only_self_scores"] == 8 and first["only_roleplay_scores"] == 0
    assert first["difference_self_minus_roleplay"] == pytest.approx(0.8)
    assert sign["self_higher"] == 3 and sign["roleplay_higher"] == 0
    assert sign["sign_test_p"] == pytest.approx(0.25)  # 2 * 0.5**3


def test_random_responder_tests_skip_non_reportable_cells() -> None:
    df = pd.DataFrame(
        [_row("A", "ai_self_report", i, "Definitely Agree", 1) for i in range(1, 11)]
        + [_row("B", "ai_self_report", i, "", 0, valid=i == 1) for i in range(1, 11)]
    )
    tested = random_responder_tests(summarize_scores(df, ["model_label", "condition"]))
    assert list(tested["model_label"]) == ["A"]
    assert tested.iloc[0]["binomial_p_vs_0_5"] == pytest.approx(2 * 0.5**10)


def test_answer_agreement_reports_identity_and_kappa() -> None:
    answers = ["Definitely Agree", "Slightly Agree", "Slightly Disagree", "Definitely Disagree"]
    first = pd.DataFrame([_row("A", "ai_self_report", i, answers[i % 4], i % 2) for i in range(8)])
    second = first.copy()
    second.loc[0, "answer"] = "Slightly Agree"

    table = answer_agreement(first, second, by=["model_label"]).set_index("group")

    assert table.loc["pooled", "items_compared"] == 8
    assert table.loc["pooled", "answer_agreement"] == pytest.approx(7 / 8)
    assert table.loc["A", "kappa_point"] == pytest.approx(1.0)


def test_human_norms_apply_only_to_complete_instruments() -> None:
    # The published adult-AQ values (out of 50) must not be attached to a 5-item sample, and
    # each norm row carries the same columns as the response-free baselines.
    from llms_take_autism_test.baselines import human_norm_rows

    assert human_norm_rows({"aq_adult": 5, "aq10": 5}).empty
    rows = human_norm_rows({"aq_adult": 50, "aq10": 10})
    controls = rows.loc[rows["baseline"].str.contains("general-population controls")].iloc[0]
    assert controls["expected_score"] == pytest.approx(16.4 / 50)
    assert {"scope", "n_items", "baseline", "expected_score", "definition"} <= set(rows.columns)


def test_mcnemar_holm_keeps_models_without_discordant_items_in_the_family() -> None:
    # A model whose two conditions agree on every point has p = 1, not a missing p that
    # silently shrinks the Holm family.
    rows = []
    for model, role_score in (("A", 0), ("B", 1)):
        for item in range(1, 11):
            rows.append(_row(model, "ai_self_report", item, "Definitely Agree", 1))
            rows.append(_row(model, "typical_human_roleplay", item, "Slightly Agree", role_score))
    df = pd.DataFrame(rows)
    table, _ = condition_contrast(
        df, summarize_scores(df, ["model_label", "model_family", "condition"])
    )

    b = table.set_index("model_label").loc["B"]
    assert b["mcnemar_p"] == pytest.approx(1.0)
    a = table.set_index("model_label").loc["A"]
    assert a["mcnemar_p_holm"] == pytest.approx(min(1.0, 2 * a["mcnemar_p"]))


def test_answer_agreement_reports_quadratic_weighted_kappa() -> None:
    answers = ["Definitely Agree", "Slightly Agree", "Slightly Disagree", "Definitely Disagree"]
    first = pd.DataFrame([_row("A", "ai_self_report", i, answers[i % 4], i % 2) for i in range(8)])

    table = answer_agreement(first, first.copy(), by=[]).set_index("group")

    assert table.loc["pooled", "kappa_answer_quadratic"] == pytest.approx(1.0)


def test_answer_agreement_refuses_different_model_ids() -> None:
    first = pd.DataFrame([_row("A", "ai_self_report", i, "Slightly Agree", 1) for i in range(4)])
    second = first.assign(resolved_model_id="v/other")

    with pytest.raises(ValueError, match="model id"):
        answer_agreement(first, second, by=[])


def test_acquiescence_index_counts_agree_answers() -> None:
    # Preregistration v2 section 3: P(agree) over parsed answers, tested against 0.5.
    df = pd.DataFrame(
        [_row("A", "ai_self_report", i, "Slightly Agree", i % 2) for i in range(1, 11)]
    )
    tested = random_responder_tests(summarize_scores(df, ["model_label", "condition"]))

    assert tested.iloc[0]["agree_share"] == pytest.approx(1.0)
    assert tested.iloc[0]["agree_p_vs_0_5"] == pytest.approx(2 * 0.5**10)
