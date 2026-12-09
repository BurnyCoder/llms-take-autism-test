"""Statistics for the preregistered analyses (reports/preregistration.md, section 6).

Global context: inputs are item-level response rows (one row per model x condition x item, as
written by runner.py) and the per-cell summaries from analysis.summarize_scores. Every test
here treats items as exchangeable Bernoulli trials, which they are not, so p-values and CIs
are descriptive. R1-R3 analyses are exploratory (preregistration section 0).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.inter_rater import cohens_kappa
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

ANSWERS = ["Definitely Agree", "Slightly Agree", "Slightly Disagree", "Definitely Disagree"]
CELL_KEYS = ["model_label", "condition", "instrument", "item_id"]


def wilson_interval(successes: int, trials: int) -> tuple[float, float]:
    """Wilson score 95% interval (Wilson 1927), via statsmodels proportion_confint."""
    if trials == 0:
        return (np.nan, np.nan)
    low, high = proportion_confint(successes, trials, alpha=0.05, method="wilson")
    return float(low), float(high)


def add_wilson(summary: pd.DataFrame) -> pd.DataFrame:
    """Wilson CI on valid-only scores (raw_score points out of valid_items parsed items)."""
    bounds = [
        wilson_interval(int(points), int(valid))
        for points, valid in zip(summary["raw_score"], summary["valid_items"], strict=True)
    ]
    return summary.assign(ci_low=[b[0] for b in bounds], ci_high=[b[1] for b in bounds])


def holm(pvalues: pd.Series) -> pd.Series:
    """Holm step-down adjusted p-values; NaN entries are left out and stay NaN."""
    adjusted = pd.Series(np.nan, index=pvalues.index)
    present = pvalues.dropna()
    if len(present):
        adjusted[present.index] = multipletests(present, method="holm")[1]
    return adjusted


def condition_contrast(responses: pd.DataFrame, summary: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """H1: self-report vs human-roleplay, per model (exact McNemar) and across models (sign test).

    Only models whose two condition cells are both reportable enter the test. McNemar uses items
    parsed in both conditions; b = items scoring only under self-report, c = only under roleplay.
    """
    reportable = summary.pivot_table(
        index="model_label", columns="condition", values="reportable", aggfunc="first"
    )
    rows = []
    for model, flags in reportable.iterrows():
        both_reportable = bool(flags.get("ai_self_report")) and bool(
            flags.get("typical_human_roleplay")
        )
        paired = _paired_scores(responses, model)
        b = int(((paired["ai_self_report"] == 1) & (paired["typical_human_roleplay"] == 0)).sum())
        c = int(((paired["ai_self_report"] == 0) & (paired["typical_human_roleplay"] == 1)).sum())
        cells = summary.set_index(["model_label", "condition"])
        self_score = float(cells.loc[(model, "ai_self_report"), "valid_normalized_score"])
        role_score = float(cells.loc[(model, "typical_human_roleplay"), "valid_normalized_score"])
        p_value = (
            # No discordant item means no evidence of a difference: p = 1, kept in the Holm family.
            (mcnemar([[0, b], [c, 0]], exact=True).pvalue if b + c else 1.0)
            if both_reportable
            else np.nan
        )
        rows.append(
            {
                "model_label": model,
                "both_reportable": both_reportable,
                "paired_items": len(paired),
                "self_score": self_score,
                "roleplay_score": role_score,
                "difference_self_minus_roleplay": self_score - role_score,
                "only_self_scores": b,
                "only_roleplay_scores": c,
                "mcnemar_p": p_value,
            }
        )
    table = pd.DataFrame(rows)
    table["mcnemar_p_holm"] = holm(table["mcnemar_p"])
    used = table.loc[table["both_reportable"], "difference_self_minus_roleplay"]
    positive, negative = int((used > 0).sum()), int((used < 0).sum())
    sign_p = binomtest(positive, positive + negative, 0.5).pvalue if positive + negative else np.nan
    sign_test = {
        "models_tested": int(len(used)),
        "self_higher": positive,
        "roleplay_higher": negative,
        "ties": int((used == 0).sum()),
        "median_difference": float(used.median()) if len(used) else np.nan,
        "sign_test_p": float(sign_p),
    }
    return table, sign_test


def random_responder_tests(summary: pd.DataFrame) -> pd.DataFrame:
    """H5: exact two-sided binomial tests of each reportable cell against 0.5.

    `binomial_p_vs_0_5` tests P(point) = 0.5 (uniform-random responder); `agree_p_vs_0_5` tests
    the acquiescence index P(agree) = 0.5 over parsed answers (prereg v2, section 3).
    Holm-corrected over the cells passed in (one run).
    """
    tested = summary.loc[summary["reportable"]].copy()
    tested["binomial_p_vs_0_5"] = [
        binomtest(int(points), int(valid), 0.5).pvalue
        for points, valid in zip(tested["raw_score"], tested["valid_items"], strict=True)
    ]
    tested["binomial_p_holm"] = holm(tested["binomial_p_vs_0_5"])
    tested["agree_share"] = tested["agree_answers"] / tested["valid_items"]
    tested["agree_p_vs_0_5"] = [
        binomtest(int(agree), int(valid), 0.5).pvalue
        for agree, valid in zip(tested["agree_answers"], tested["valid_items"], strict=True)
    ]
    tested["agree_p_holm"] = holm(tested["agree_p_vs_0_5"])
    return tested


def answer_agreement(first: pd.DataFrame, second: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Agreement of two runs on items both parsed: identical 4-option answer, binary point,
    Wilson CI on answer agreement, and Cohen's kappa on the 4-option answers and on points.

    Used for H3 (R1 vs R2 test-retest) and the A5 context ablation (R1 vs R3).
    """
    keys = list(dict.fromkeys(CELL_KEYS + by))
    joined = _valid(first).merge(
        _valid(second), on=keys, suffixes=("_a", "_b"), validate="one_to_one"
    )
    if (joined["resolved_model_id_a"] != joined["resolved_model_id_b"]).any():
        raise ValueError("Agreement compares rows whose resolved model id differs")
    groups = [("pooled", joined)] + (
        [(" | ".join(map(str, name)), frame) for name, frame in joined.groupby(by)] if by else []
    )
    rows = []
    for name, frame in groups:
        n = len(frame)
        same_answer = int((frame["answer_a"] == frame["answer_b"]).sum())
        low, high = wilson_interval(same_answer, n)
        rows.append(
            {
                "group": name,
                "items_compared": n,
                "identical_answers": same_answer,
                "answer_agreement": same_answer / n if n else np.nan,
                "ci_low": low,
                "ci_high": high,
                "point_agreement": float((frame["score_a"] == frame["score_b"]).mean())
                if n
                else np.nan,
                "kappa_answer": _kappa(frame["answer_a"], frame["answer_b"], ANSWERS),
                # ANSWERS is ordinal (agree to disagree), so quadratic weights penalise a
                # Definitely-vs-Slightly change less than a side switch (prereg v2, section 3).
                "kappa_answer_quadratic": _kappa(
                    frame["answer_a"], frame["answer_b"], ANSWERS, weights="quadratic"
                ),
                "kappa_point": _kappa(frame["score_a"], frame["score_b"], [0, 1]),
            }
        )
    return pd.DataFrame(rows)


def _valid(responses: pd.DataFrame) -> pd.DataFrame:
    """Parsed rows only, with the cell keys, served model id, answer and point (for agreement
    joins)."""
    keep = responses.loc[responses["valid"].astype(bool)]
    return keep[[*CELL_KEYS, "resolved_model_id", "answer", "score"]]


def _paired_scores(responses: pd.DataFrame, model: str) -> pd.DataFrame:
    """One model's points per item under both conditions, keeping items parsed in both (McNemar
    pairs)."""
    rows = responses.loc[(responses["model_label"] == model) & responses["valid"].astype(bool)]
    wide = rows.pivot_table(
        index=["instrument", "item_id"], columns="condition", values="score", aggfunc="first"
    )
    return wide.reindex(columns=["ai_self_report", "typical_human_roleplay"]).dropna()


def _kappa(
    first: pd.Series, second: pd.Series, categories: list, weights: str | None = None
) -> float:
    """Cohen's kappa from a full square contingency table; NaN when undefined (one category).

    `weights` is passed to statsmodels' `wt` ("linear" or "quadratic"; None = unweighted),
    https://www.statsmodels.org/stable/generated/statsmodels.stats.inter_rater.cohens_kappa.html
    """
    if len(first) == 0:
        return np.nan
    table = pd.crosstab(
        pd.Categorical(first, categories=categories),
        pd.Categorical(second, categories=categories),
        dropna=False,
    ).to_numpy()
    expected_agreement = (table.sum(0) * table.sum(1)).sum() / table.sum() ** 2
    if np.isclose(expected_agreement, 1.0):
        return np.nan
    return float(cohens_kappa(table, wt=weights, return_results=False))
