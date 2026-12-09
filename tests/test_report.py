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


def test_paper_macros_are_valid_latex_names() -> None:
    # LaTeX command names may only contain letters; every macro must also have a value.
    import re

    from llms_take_autism_test.paper_inputs import numbers
    from llms_take_autism_test.report import TABLES_DIR

    tables = {path.stem: pd.read_csv(path) for path in TABLES_DIR.glob("*.csv")}
    lines = numbers(tables).splitlines()[1:]
    assert lines
    for line in lines:
        assert re.fullmatch(r"\\newcommand\{\\[A-Za-z]+\}\{[^{}]+\}", line), line
