from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llms_take_autism_test.benchmark import item_ids_from_manifest, validate_run_selection
from llms_take_autism_test.config import AQ_ADULT_INSTRUMENT, MIN_REPORTABLE_COVERAGE, RUNS_DIR
from llms_take_autism_test.utils import read_json, read_jsonl

MODEL_KEYS = ["model_label", "model_family"]


def summarize_scores(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Aggregate item rows into AQ scores per group.

    `combined_normalized_score` is the legacy metric (invalid items count as 0 and stay in the
    denominator). `valid_normalized_score` divides by parsed items only, and `reportable` marks
    cells whose parsed share reaches MIN_REPORTABLE_COVERAGE.
    """
    valid = df["valid"].astype(bool)
    grouped = df.assign(valid_flag=valid.astype(int), valid_score=df["score"].where(valid))
    summary = grouped.groupby(keys, as_index=False).agg(
        item_count=("item_id", "count"),
        valid_items=("valid_flag", "sum"),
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
    ids = item_ids_from_manifest(manifest)
    total_item_count = (
        len(ids[AQ_ADULT_INSTRUMENT])
        if question_scope == "full"
        else sum(len(item_ids) for item_ids in ids.values())
    )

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
        destination=run_dir / "model_scores.png",
        total_item_count=total_item_count,
        question_scope=question_scope,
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
    destination: Path,
    total_item_count: int,
    question_scope: str,
) -> None:
    """Grouped bars of valid-only scores; cells below the coverage threshold are hatched N/A."""
    ordered = summary["model_label"].drop_duplicates().tolist()
    fig, ax = plt.subplots(figsize=(12, 6))
    width = 0.35
    conditions = (
        ("ai_self_report", "AI self-report", "#1f77b4"),
        ("typical_human_roleplay", "Typical human roleplay", "#ff7f0e"),
    )
    for offset, (condition, label, color) in zip((-width / 2, width / 2), conditions, strict=True):
        cells = summary.set_index(["model_label", "condition"])
        for index, model in enumerate(ordered):
            row = cells.loc[(model, condition)]
            x = index + offset
            if bool(row["reportable"]):
                ax.bar(
                    x,
                    float(row["valid_normalized_score"]),
                    width=width,
                    color=color,
                    label=label if index == 0 else None,
                )
            else:
                ax.bar(
                    x,
                    1.0,
                    width=width,
                    color="none",
                    edgecolor="grey",
                    hatch="//",
                    label="N/A: <80% of items parsed" if index == 0 and offset < 0 else None,
                )
                ax.text(
                    x,
                    0.5,
                    f"N/A\n{int(row['valid_items'])}/{int(row['item_count'])}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="dimgrey",
                )
    ax.axhline(0.5, color="black", linestyle=":", linewidth=1, label="Uniform-random responder")
    ax.set_xticks(list(range(len(ordered))))
    ax.set_xticklabels(ordered, rotation=30, ha="right")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Valid-only normalized AQ score (share of parsed items in scored direction)")
    scope = "Full AQ" if question_scope == "full" else "AQ subset"
    ax.set_title(f"{scope} score across {total_item_count} items by model and prompting condition")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(destination, dpi=200)
    plt.close(fig)
