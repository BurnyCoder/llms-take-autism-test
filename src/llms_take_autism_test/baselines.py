"""Response-free baselines and controls for AQ scores (no API calls).

Global context: every results table puts model scores next to what a response style with no
item content would score on the *same item set*: chance, yes-saying, nay-saying, floor and
ceiling. Published human norms are added only for complete instruments, because the 5-item
subsets used in the pilot runs have no human reference distribution.
"""

from __future__ import annotations

import pandas as pd
from scipy.stats import binom

from llms_take_autism_test.config import HUMAN_NORMS


def item_keys(responses: pd.DataFrame) -> pd.DataFrame:
    """Unique (instrument, item_id, keyed_response) rows of the item set a run used."""
    return (
        responses[["instrument", "item_id", "keyed_response"]]
        .drop_duplicates()
        .sort_values(["instrument", "item_id"])
        .reset_index(drop=True)
    )


def response_free_baselines(keys: pd.DataFrame, scope: str) -> pd.DataFrame:
    """Expected normalized score of content-free response styles on one item set.

    A uniform-random responder picks each of the 4 options with p=0.25; exactly 2 options score,
    so each item scores with p=0.5 and the total is Binomial(n, 0.5). Its 95% interval is the
    central binomial interval (scipy.stats.binom.interval) divided by n.
    """
    n = len(keys)
    agree_share = float((keys["keyed_response"] == "agree").mean())
    low, high = binom.interval(0.95, n, 0.5)
    rows = [
        (
            "Uniform-random responder",
            0.5,
            low / n,
            high / n,
            "each option p=0.25, so P(point)=0.5 per item",
        ),
        (
            "All-agree (acquiescence)",
            agree_share,
            agree_share,
            agree_share,
            "agrees with every item; scores on agree-keyed items",
        ),
        (
            "All-disagree",
            1 - agree_share,
            1 - agree_share,
            1 - agree_share,
            "disagrees with every item; scores on disagree-keyed items",
        ),
        ("Floor (never keyed direction)", 0.0, 0.0, 0.0, "minimum possible"),
        ("Ceiling (always keyed direction)", 1.0, 1.0, 1.0, "maximum possible"),
    ]
    frame = pd.DataFrame(
        rows, columns=["baseline", "expected_score", "interval_low", "interval_high", "definition"]
    )
    frame.insert(0, "n_items", n)
    frame.insert(0, "scope", scope)
    return frame


def human_norm_rows(instrument_item_counts: dict[str, int]) -> pd.DataFrame:
    """Published human reference values, kept only for instruments a run asked in full.

    Rows use the baseline-table columns: the total is converted to the 0-1 score scale and,
    where the source gives a population SD, the interval is mean +/- 2 SD (the H2 band).
    """
    rows = []
    for norm in HUMAN_NORMS:
        maximum = norm["max_score"]
        if instrument_item_counts.get(norm["instrument"]) != maximum:
            continue
        value, sd = norm["value"], norm["sd"]
        low, high = (value - 2 * sd, value + 2 * sd) if sd else (value, value)
        rows.append(
            {
                "scope": norm["instrument"],
                "n_items": maximum,
                "baseline": f"Human: {norm['group']}",
                "expected_score": value / maximum,
                "interval_low": max(low, 0) / maximum,
                "interval_high": min(high, maximum) / maximum,
                "definition": f"{norm['statistic']} {value}/{maximum}"
                + (f", SD {sd} (interval: ±2 SD)" if sd else "")
                + f"; {norm['source']} {norm['url']}",
            }
        )
    return pd.DataFrame(rows)
