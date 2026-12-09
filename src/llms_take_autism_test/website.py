"""Data file for the interactive results page (`site/index.html`, deployed to GitHub Pages).

Global context: `report.reproduce` calls `write_site_data` after the tables are built, so the
page shows exactly the numbers in `results/tables/` (no hand-typed numbers). The page itself is
static HTML that fetches `site/data/results.json` and draws it with Plotly.js
(https://plotly.com/javascript/). The JSON is written with sorted keys so that two `reproduce`
runs give byte-identical files.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from llms_take_autism_test.blocks import highlights
from llms_take_autism_test.sources import load_question_banks

# Columns the page needs from each table; everything else stays in results/tables/.
SCORE_COLUMNS = [
    "run_id",
    "model_label",
    "condition",
    "valid_items",
    "item_count",
    "valid_normalized_score",
    "ci_low",
    "ci_high",
    "reportable",
    "combined_normalized_score",
    "agree_answers",
]
ANSWER_COLUMNS = [
    "run_id",
    "model_label",
    "condition",
    "instrument",
    "item_id",
    "answer",
    "valid",
    "score",
    "keyed_response",
]
AGREEMENT_COLUMNS = [
    "comparison",
    "group",
    "items_compared",
    "answer_agreement",
    "ci_low",
    "ci_high",
]


def _records(frame: pd.DataFrame, columns: list[str] | None = None) -> list[dict]:
    """JSON-safe rows: NaN becomes null, numpy scalars become Python numbers."""
    frame = frame[columns] if columns else frame
    return json.loads(frame.to_json(orient="records", double_precision=6))


def site_payload(runs: dict[str, dict], tables: dict[str, pd.DataFrame]) -> dict:
    """Everything the page draws, taken from the run responses and the results tables."""
    texts = {
        (instrument, item.item_id): item.text
        for instrument, items in load_question_banks().items()
        for item in items
    }
    answers = pd.concat(
        [run["responses"].assign(run_id=run["run_id"]) for run in runs.values()],
        ignore_index=True,
    )[ANSWER_COLUMNS]
    answers["text"] = [texts[(r.instrument, r.item_id)] for r in answers.itertuples()]
    retest = tables["test_retest"].assign(comparison="R1 vs R2 (test-retest)")
    agreement = pd.concat([retest, tables["context_ablation"]], ignore_index=True)
    return {
        "generated_by": "uv run llms-take-autism-test reproduce",
        "highlights_markdown": highlights(tables),
        "runs": _records(tables["run_overview"]),
        "scores": _records(tables["scores_by_model_condition"], SCORE_COLUMNS),
        "baselines": _records(tables["baselines"]),
        "answers": _records(answers.sort_values(ANSWER_COLUMNS[:5]), [*ANSWER_COLUMNS, "text"]),
        "agreement": _records(agreement, AGREEMENT_COLUMNS),
        "sign_tests": _records(tables["sign_tests"]),
    }


def write_site_data(runs: dict[str, dict], tables: dict[str, pd.DataFrame], path: Path) -> None:
    """Write the page data deterministically (sorted keys, fixed float precision)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(site_payload(runs, tables), sort_keys=True, ensure_ascii=False, indent=1)
    path.write_text(text + "\n", encoding="utf-8")
