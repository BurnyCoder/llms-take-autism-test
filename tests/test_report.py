"""Tests for cross-run table helpers in report.py."""

import pandas as pd

from llms_take_autism_test.report import _with_totals


def test_totals_only_for_complete_full_instruments() -> None:
    # A full AQ-10 with every item parsed has a total; a fully parsed 5-item sample and a
    # 50-item adult AQ with one unparsed item do not, since neither is a full instrument total.
    frame = pd.DataFrame(
        {
            "instrument": ["aq10", "aq10", "aq_adult"],
            "item_count": [10, 5, 50],
            "valid_items": [10, 5, 49],
            "raw_score": [7, 3, 30],
        }
    )
    totals = _with_totals(frame)["total_if_complete"]
    assert totals.iloc[0] == 7
    assert totals.iloc[1:].isna().all()
