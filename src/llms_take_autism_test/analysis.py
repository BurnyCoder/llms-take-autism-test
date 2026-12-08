from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llms_take_autism_test.benchmark import item_ids_from_manifest, validate_run_selection
from llms_take_autism_test.config import MIN_REPORTABLE_COVERAGE, PAPER_GENERATED_DIR, RUNS_DIR
from llms_take_autism_test.utils import ensure_dir, read_json, read_jsonl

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


def analyze_run(
    run_label: str,
    expected_question_scope: str | None = None,
    expected_model_set: str | None = None,
) -> Path:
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
    total_item_count = sum(len(ids) for ids in item_ids_from_manifest(manifest).values())
    invalid_row_count = int((~df["valid"].astype(bool)).sum())
    requested = manifest.get("requested_model_ids") or manifest.get("resolved_models") or []
    requested_model_count = len(requested) or df["model_label"].nunique()
    available_model_count = manifest.get("available_model_count", df["model_label"].nunique())

    summary = summarize_scores(df, [*MODEL_KEYS, "condition"])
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
    conditions = (("ai_self_report", "AI self-report", "#1f77b4"),
                  ("typical_human_roleplay", "Typical human roleplay", "#ff7f0e"))
    for offset, (condition, label, color) in zip((-width / 2, width / 2), conditions, strict=True):
        cells = summary.set_index(["model_label", "condition"])
        for index, model in enumerate(ordered):
            row = cells.loc[(model, condition)]
            x = index + offset
            if bool(row["reportable"]):
                ax.bar(x, float(row["valid_normalized_score"]), width=width, color=color,
                       label=label if index == 0 else None)
            else:
                ax.bar(x, 1.0, width=width, color="none", edgecolor="grey", hatch="//",
                       label="N/A: <80% of items parsed" if index == 0 and offset < 0 else None)
                ax.text(x, 0.5, f"N/A\n{int(row['valid_items'])}/{int(row['item_count'])}",
                        ha="center", va="center", fontsize=8, color="dimgrey")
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
