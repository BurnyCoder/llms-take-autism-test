"""Per-run scoring summaries: points, coverage and the valid-only score per model × condition.

Global context: `analyze_run` (CLI `analyze`) writes the `summary_*.csv` files and
`model_scores.png` inside each run folder; `report.reproduce` re-runs it on every rescored run and
builds the cross-run tables in `results/tables/` from its summaries. Cells below
`MIN_REPORTABLE_COVERAGE` parsed items are marked not reportable instead of scored as low.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use(
    "Agg"
)  # file-only backend: no display needed (https://matplotlib.org/stable/users/explain/figure/backends.html)
import matplotlib.pyplot as plt

from llms_take_autism_test.baselines import item_keys, response_free_baselines
from llms_take_autism_test.benchmark import validate_run_selection
from llms_take_autism_test.config import (
    AQ10_ADULT_ITEM_MAP,
    AQ10_INSTRUMENT,
    AQ_ADULT_INSTRUMENT,
    MIN_REPORTABLE_COVERAGE,
    RUNS_DIR,
)
from llms_take_autism_test.stats import add_wilson
from llms_take_autism_test.utils import read_json, read_jsonl

MODEL_KEYS = ["model_label", "model_family"]


def summarize_scores(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Aggregate item rows into AQ scores per group.

    `combined_normalized_score` is the legacy metric (invalid items count as 0 and stay in the
    denominator). `valid_normalized_score` divides by parsed items only, and `reportable` marks
    cells whose parsed share reaches MIN_REPORTABLE_COVERAGE.
    """
    valid = df["valid"].astype(bool)
    answers = df["answer"] if "answer" in df else pd.Series("", index=df.index)
    agree = valid & answers.isin(["Definitely Agree", "Slightly Agree"])
    grouped = df.assign(
        valid_flag=valid.astype(int),
        valid_score=df["score"].where(valid),
        agree_flag=agree.astype(int),  # for the acquiescence index P(agree)
    )
    summary = grouped.groupby(keys, as_index=False).agg(
        item_count=("item_id", "count"),
        valid_items=("valid_flag", "sum"),
        agree_answers=("agree_flag", "sum"),
        raw_score=("score", "sum"),
        combined_normalized_score=("score", "mean"),
        valid_normalized_score=("valid_score", "mean"),
    )
    summary["invalid_items"] = summary["item_count"] - summary["valid_items"]
    summary["coverage"] = summary["valid_items"] / summary["item_count"]
    summary["reportable"] = summary["coverage"] >= MIN_REPORTABLE_COVERAGE
    return summary.sort_values(keys).reset_index(drop=True)


def primary_items(df: pd.DataFrame, question_scope: str) -> pd.DataFrame:
    """Item rows of the primary analysis unit (preregistration v2, section 2).

    Full-scope runs ask the AQ-10 and the adult AQ, and all 10 AQ-10 items are verbatim adult
    items, so pooling them would count those items twice: the primary unit is the 50 adult items
    and the AQ-10 is analysed separately. Sampled runs keep both instruments, whose sampled items
    do not overlap.
    """
    if question_scope == "full":
        return df.loc[df["instrument"] == AQ_ADULT_INSTRUMENT]
    sampled_aq10 = df.loc[df["instrument"] == AQ10_INSTRUMENT, "item_id"].map(AQ10_ADULT_ITEM_MAP)
    sampled_adult = df.loc[df["instrument"] == AQ_ADULT_INSTRUMENT, "item_id"]
    overlap = set(sampled_aq10) & set(sampled_adult)
    if overlap:  # holds for seed 20260412; another seed could sample the same item twice
        raise ValueError(f"Sampled AQ-10 items duplicate sampled adult items {sorted(overlap)}")
    return df


def analyze_run(
    run_label: str,
    expected_question_scope: str | None = None,
    expected_model_set: str | None = None,
) -> dict[str, pd.DataFrame]:
    """Write per-run summary CSVs and the per-run figure; return the summaries."""
    run_dir = RUNS_DIR / run_label
    responses = read_jsonl(run_dir / "responses.jsonl")
    manifest = read_json(run_dir / "run_manifest.json")
    validate_run_selection(manifest, expected_question_scope, expected_model_set)

    df = pd.DataFrame(responses)
    if df.empty:
        raise RuntimeError("No responses found to analyze")
    if "chunk_key" not in df:
        df["chunk_key"] = "all"  # pilot-era runs sent each instrument as one chunk

    question_scope = manifest.get("question_scope", "sampled")

    primary = primary_items(df, question_scope)
    summary = summarize_scores(primary, [*MODEL_KEYS, "condition"])
    pivot = _condition_pivot(summary)
    model_instrument_summary = summarize_scores(df, [*MODEL_KEYS, "condition", "instrument"])
    chunk_summary = summarize_scores(df, [*MODEL_KEYS, "condition", "instrument", "chunk_key"])
    instrument_summary = summarize_scores(df, ["instrument", "condition"])

    summary.to_csv(run_dir / "summary_by_model_condition.csv", index=False)
    pivot.to_csv(run_dir / "summary_by_model.csv", index=False)
    model_instrument_summary.to_csv(
        run_dir / "summary_by_model_condition_instrument.csv",
        index=False,
    )
    chunk_summary.to_csv(run_dir / "summary_by_model_condition_chunk.csv", index=False)
    instrument_summary.to_csv(run_dir / "summary_by_instrument.csv", index=False)

    _plot_model_scores(
        summary=summary,
        primary=primary,
        destination=run_dir / "model_scores.png",
        run_label=run_label,
    )

    return {
        "responses": df,
        "primary_responses": primary,
        "by_model_condition": summary,
        "by_model": pivot,
        "by_model_condition_instrument": model_instrument_summary,
        "by_model_condition_chunk": chunk_summary,
        "by_instrument": instrument_summary,
    }


def _condition_pivot(summary: pd.DataFrame) -> pd.DataFrame:
    """One row per model: legacy and valid-only scores side by side for both conditions."""
    frames = []
    for metric, suffix in (("combined_normalized_score", ""), ("valid_normalized_score", "_valid")):
        wide = summary.pivot_table(
            index=MODEL_KEYS, columns="condition", values=metric, aggfunc="first", dropna=False
        ).rename_axis(columns=None)
        wide["delta_roleplay_minus_self"] = wide["typical_human_roleplay"] - wide["ai_self_report"]
        frames.append(wide.add_suffix(suffix))
    return pd.concat(frames, axis=1).reset_index()


def _plot_model_scores(
    summary: pd.DataFrame,
    primary: pd.DataFrame,
    destination: Path,
    run_label: str,
) -> None:
    """Per-run copy of the scores figure, drawn by the same axis code as scores_by_run.png."""
    from llms_take_autism_test import figures  # local: figures is the plotting layer above us

    items = item_keys(primary)
    baselines = response_free_baselines(items, f"{run_label} primary items")
    fig, ax = plt.subplots(figsize=(12, 6))
    title = (
        f"{run_label}: valid-only AQ score per model and condition ({len(items)} items per cell)"
    )
    figures._score_axis(ax, add_wilson(summary), baselines, title=title)
    ax.set_ylabel("Valid-only AQ score (share of parsed items in the keyed direction)")
    ax.legend(handles=figures._score_legend(), fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(destination, dpi=200)
    plt.close(fig)
