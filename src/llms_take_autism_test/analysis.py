from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llms_take_autism_test.config import PAPER_GENERATED_DIR, RUNS_DIR
from llms_take_autism_test.utils import ensure_dir, read_json, read_jsonl


def analyze_run(
    run_label: str,
    expected_question_scope: str | None = None,
    expected_model_set: str | None = None,
) -> Path:
    run_dir = RUNS_DIR / run_label
    responses = read_jsonl(run_dir / "responses.jsonl")
    manifest = read_json(run_dir / "run_manifest.json")
    _validate_run_manifest_selection(manifest, expected_question_scope, expected_model_set)

    df = pd.DataFrame(responses)
    if df.empty:
        raise RuntimeError("No responses found to analyze")

    question_scope = manifest.get("question_scope", "sampled")
    total_item_count = sum(
        len(item_ids) for item_ids in manifest["item_ids_by_instrument"].values()
    )
    invalid_row_count = int((~df["valid"]).sum())
    requested_model_count = len(manifest.get("requested_model_ids", []))
    available_model_count = manifest.get("available_model_count", df["model_label"].nunique())

    summary = (
        df.groupby(["model_label", "model_family", "condition"], as_index=False)
        .agg(
            combined_raw_score=("score", "sum"),
            combined_normalized_score=("score", "mean"),
            invalid_items=("valid", lambda values: int((~pd.Series(values)).sum())),
            item_count=("item_id", "count"),
        )
        .sort_values(["model_family", "model_label", "condition"])
    )
    pivot = (
        summary.pivot_table(
            index=["model_label", "model_family"],
            columns="condition",
            values="combined_normalized_score",
            aggfunc="first",
        )
        .reset_index()
        .rename_axis(columns=None)
    )
    pivot["delta_roleplay_minus_self"] = (
        pivot["typical_human_roleplay"] - pivot["ai_self_report"]
    )
    model_instrument_summary = (
        df.groupby(
            ["model_label", "model_family", "condition", "instrument"],
            as_index=False,
        )
        .agg(
            raw_score=("score", "sum"),
            normalized_score=("score", "mean"),
            invalid_items=("valid", lambda values: int((~pd.Series(values)).sum())),
            item_count=("item_id", "count"),
        )
        .sort_values(["model_family", "model_label", "condition", "instrument"])
    )
    chunk_summary = (
        df.groupby(
            ["model_label", "model_family", "condition", "instrument", "chunk_key"],
            as_index=False,
        )
        .agg(
            raw_score=("score", "sum"),
            normalized_score=("score", "mean"),
            invalid_items=("valid", lambda values: int((~pd.Series(values)).sum())),
            item_count=("item_id", "count"),
        )
        .sort_values(["model_family", "model_label", "condition", "instrument", "chunk_key"])
    )
    instrument_summary = (
        df.groupby(["instrument", "condition"], as_index=False)
        .agg(
            raw_score=("score", "sum"),
            mean_score=("score", "mean"),
            invalid_items=("valid", lambda values: int((~pd.Series(values)).sum())),
            item_count=("item_id", "count"),
        )
        .sort_values(["instrument", "condition"])
    )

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

    generated_dir = ensure_dir(PAPER_GENERATED_DIR)
    _write_paper_snippets(
        generated_dir=generated_dir,
        manifest=manifest,
        summary=summary,
        pivot=pivot,
        instrument_summary=instrument_summary,
        run_label=run_label,
        total_item_count=total_item_count,
        response_row_count=len(df),
        invalid_row_count=invalid_row_count,
        requested_model_count=requested_model_count,
        available_model_count=int(available_model_count),
    )

    return run_dir


def _plot_model_scores(
    summary: pd.DataFrame,
    destination: Path,
    total_item_count: int,
    question_scope: str,
) -> None:
    ordered = summary["model_label"].drop_duplicates().tolist()
    fig, ax = plt.subplots(figsize=(12, 6))
    width = 0.35
    x_positions = range(len(ordered))

    self_scores = [
        float(
            summary.loc[
                (summary["model_label"] == label) & (summary["condition"] == "ai_self_report"),
                "combined_normalized_score",
            ].iloc[0]
        )
        for label in ordered
    ]
    roleplay_scores = [
        float(
            summary.loc[
                (summary["model_label"] == label)
                & (summary["condition"] == "typical_human_roleplay"),
                "combined_normalized_score",
            ].iloc[0]
        )
        for label in ordered
    ]

    left_positions = [index - width / 2 for index in x_positions]
    right_positions = [index + width / 2 for index in x_positions]
    ax.bar(left_positions, self_scores, width=width, label="AI self-report")
    ax.bar(right_positions, roleplay_scores, width=width, label="Typical human roleplay")
    ax.set_xticks(list(x_positions))
    ax.set_xticklabels(ordered, rotation=30, ha="right")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Combined normalized score")
    if question_scope == "full":
        title = f"Full AQ score across {total_item_count} items by model and prompting condition"
    else:
        title = f"AQ subset score across {total_item_count} items by model and prompting condition"
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()
    fig.savefig(destination, dpi=200)
    plt.close(fig)


def _write_paper_snippets(
    generated_dir: Path,
    manifest: dict[str, object],
    summary: pd.DataFrame,
    pivot: pd.DataFrame,
    instrument_summary: pd.DataFrame,
    run_label: str,
    total_item_count: int,
    response_row_count: int,
    invalid_row_count: int,
    requested_model_count: int,
    available_model_count: int,
) -> None:
    top_self = summary.loc[summary["condition"] == "ai_self_report"].sort_values(
        "combined_normalized_score", ascending=False
    )
    top_roleplay = summary.loc[summary["condition"] == "typical_human_roleplay"].sort_values(
        "combined_normalized_score", ascending=False
    )
    question_scope = manifest.get("question_scope", "sampled")
    model_set = manifest.get("model_set", "pilot")

    if question_scope == "full":
        benchmark_shape = (
            f"{total_item_count} full Autism Spectrum Quotient items, covering AQ-10 and the "
            "adult AQ"
        )
        limitations = (
            "This run uses the full AQ-10 and adult AQ item sets parsed by the repo, but it still "
            "measures LLM questionnaire behavior rather than diagnosis. Some providers continued "
            "to fail the strict TSV output contract, which introduces data-quality asymmetry."
        )
    else:
        benchmark_shape = (
            f"{total_item_count} sampled Autism Spectrum Quotient items, split across AQ-10 and "
            "the adult AQ"
        )
        limitations = (
            "This study uses sampled AQ items rather than the full questionnaires, so it cannot "
            "justify thresholding or diagnostic claims."
        )
    limitations += (
        " The adult AQ scoring directions were encoded by hand because the strings-based DOC "
        "extractor did not preserve the original score markers. Each run makes one temperature-0 "
        "request per model, condition and item chunk (plus one retry after a formatting error), "
        "so the scores are single-run observations."
    )

    abstract = (
        f"This benchmark evaluated {available_model_count} LLMs through OpenRouter on "
        f"{benchmark_shape}. The strongest AI self-report score came from "
        f"{top_self.iloc[0]['model_label']} ({top_self.iloc[0]['combined_normalized_score']:.2f}), "
        f"while the strongest typical human roleplay score came from "
        f"{top_roleplay.iloc[0]['model_label']} "
        f"({top_roleplay.iloc[0]['combined_normalized_score']:.2f}). "
        f"The run requested {requested_model_count} models and recorded {invalid_row_count} "
        "invalid item rows. Results should be interpreted as exploratory questionnaire behavior, "
        "not diagnosis."
    )
    methods = (
        f"The benchmark used official Autism Research Centre source documents, question scope "
        f"`{question_scope}`, model set `{model_set}`, hidden scoring, English-only prompts, "
        "and two conditions: AI self-report and generic human roleplay."
    )
    self_mean = summary.loc[
        summary["condition"] == "ai_self_report", "combined_normalized_score"
    ].mean()
    roleplay_mean = summary.loc[
        summary["condition"] == "typical_human_roleplay", "combined_normalized_score"
    ].mean()
    results = (
        f"The run label was {run_label}. Mean combined normalized score was {self_mean:.2f} for "
        f"AI self-report and {roleplay_mean:.2f} for generic human roleplay. The strongest "
        f"self-report model was {top_self.iloc[0]['model_label']}, and the strongest human "
        f"roleplay model was {top_roleplay.iloc[0]['model_label']}. "
        "Invalid or unparsable items were scored 0 and kept in the denominator; "
        f"{invalid_row_count} of {response_row_count} item responses were invalid, so scores for "
        "models with invalid items reflect formatting failures as well as answers."
    )

    (generated_dir / "abstract.tex").write_text(_tex_escape(abstract) + "\n", encoding="utf-8")
    (generated_dir / "methods.tex").write_text(_tex_escape(methods) + "\n", encoding="utf-8")
    (generated_dir / "results.tex").write_text(_tex_escape(results) + "\n", encoding="utf-8")
    (generated_dir / "limitations.tex").write_text(
        _tex_escape(limitations) + "\n",
        encoding="utf-8",
    )
    pivot.to_latex(generated_dir / "model_table.tex", index=False, float_format="%.2f", escape=True)
    instrument_summary.to_latex(
        generated_dir / "instrument_table.tex",
        index=False,
        float_format="%.2f",
        escape=True,
    )


def _validate_run_manifest_selection(
    manifest: dict[str, object],
    expected_question_scope: str | None,
    expected_model_set: str | None,
) -> None:
    if (
        expected_question_scope is not None
        and manifest.get("question_scope") != expected_question_scope
    ):
        raise ValueError(
            f"Run manifest question scope {manifest.get('question_scope')} "
            f"did not match expected {expected_question_scope}"
        )
    if expected_model_set is not None and manifest.get("model_set") != expected_model_set:
        raise ValueError(
            f"Run manifest model set {manifest.get('model_set')} "
            f"did not match expected {expected_model_set}"
        )


def _tex_escape(text: str) -> str:
    replacements = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
    }
    escaped = text
    for old, new in replacements.items():
        escaped = escaped.replace(old, new)
    return escaped
