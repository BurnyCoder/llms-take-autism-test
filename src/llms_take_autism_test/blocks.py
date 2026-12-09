"""Build the Markdown text of every generated block from results tables and raw files.

Global context: report.reproduce() passes the dict returned by build_blocks() to
generated_blocks.update_file() for README.md, AGENTS.md, docs/*.md and reports/**/*.md. Each key
is a block name used as `<!-- BEGIN GENERATED:<name> -->` in those files.
"""

from __future__ import annotations

import pandas as pd

from llms_take_autism_test.config import (
    CONDITION_LABELS,
    HUMAN_NORMS,
    INSTRUMENT_ITEM_COUNTS,
    RUNS_DIR,
)
from llms_take_autism_test.generated_blocks import markdown_table
from llms_take_autism_test.prompting import build_messages
from llms_take_autism_test.sources import load_question_banks

SELF, ROLE = "ai_self_report", "typical_human_roleplay"
SHORT = {SELF: "self", ROLE: "human"}


def build_blocks(runs: dict[str, dict], tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    return {
        "highlights": highlights(tables),
        "run-overview": run_overview(tables["run_overview"]),
        "scores-side-by-side": scores_side_by_side(tables["scores_by_model_condition"]),
        "full-aq-totals": full_aq_totals(tables["scores_by_model_condition_instrument"]),
        "baselines": baselines(tables["baselines"]),
        "condition-contrast": condition_contrast(
            tables["condition_contrast"], tables["sign_tests"]
        ),
        "random-responder-tests": random_tests(tables["random_responder_tests"]),
        "stability": stability(tables["test_retest"], tables["context_ablation"]),
        "legacy-scores": legacy_scores(tables["scores_by_model_condition"]),
        "prompt-example": prompt_example(),
        "output-examples": output_examples(runs["full-exact9"]["responses"]),
        "failure-examples": failure_examples(),
    }


def _cell(row: pd.Series | None) -> str:
    if row is None:
        return "not run"
    if not bool(row["reportable"]):
        return f"N/A ({int(row['valid_items'])}/{int(row['item_count'])} parsed)"
    return f"**{row['valid_normalized_score']:.2f}** [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"


def _p(value: float) -> str:
    if pd.isna(value):
        return "–"
    return "<0.001" if value < 0.001 else f"{value:.3f}"


def run_overview(overview: pd.DataFrame) -> str:
    frame = overview.assign(
        date=overview["created_at"].str.slice(0, 16).str.replace("T", " "),
        unparsable=overview["invalid_rows"].astype(str) + " / " + overview["item_rows"].astype(str),
        models=overview["models_with_responses"].astype(str)
        + " of "
        + overview["models_requested"].astype(str),
    )[
        [
            "run_id",
            "run_label",
            "date",
            "question_scope",
            "status",
            "models",
            "not_run_models",
            "unparsable",
        ]
    ]
    frame.columns = [
        "Run",
        "Folder",
        "Date (UTC)",
        "Items",
        "Status",
        "Models answered",
        "Never reached",
        "Unparsable item answers",
    ]
    return markdown_table(frame)


def scores_side_by_side(scores: pd.DataFrame) -> str:
    """Models x (run, condition): valid-only score [Wilson 95% CI] or N/A, side by side."""
    cells = scores.set_index(["model_label", "run_id", "condition"])
    runs = list(dict.fromkeys(scores["run_id"]))
    labels = scores.drop_duplicates("run_id").set_index("run_id")
    items = scores.groupby("run_id")["item_count"].max()
    rows = []
    for model in sorted(scores["model_label"].unique()):
        row = {"Model": model}
        for run in runs:
            for condition in (SELF, ROLE):
                key = (model, run, condition)
                row[f"{run} {SHORT[condition]}"] = _cell(
                    cells.loc[key] if key in cells.index else None
                )
        rows.append(row)
    caption = ", ".join(
        f"{run} = `{labels.loc[run, 'run_label']}` ({int(items[run])} items per cell)"
        for run in runs
    )
    return (
        markdown_table(pd.DataFrame(rows))
        + f"\n\n{caption}. **Bold** = valid-only score (share of parsed answers in the "
        "autistic-trait direction), brackets = Wilson 95% CI over items, N/A = fewer than 80% "
        "of items parsed, *not run* = model never reached. *self* = AI self-report, "
        "*human* = typical-human roleplay."
    )


def full_aq_totals(by_instrument: pd.DataFrame) -> str:
    """R3 raw totals on complete instruments next to published human reference points."""
    full = by_instrument.loc[by_instrument["run_id"] == "R3"]
    rows = []
    for (model, condition), group in full.groupby(["model_label", "condition"]):
        totals = group.set_index("instrument")["total_if_complete"]
        coverage = group.set_index("instrument")["valid_items"]
        rows.append(
            {
                "Model": model,
                "Condition": SHORT[condition],
                "AQ-10 total (/10; referral cutoff ≥ 6)": _total(
                    totals.get("aq10"), coverage.get("aq10"), INSTRUMENT_ITEM_COUNTS["aq10"]
                ),
                "Adult AQ total (/50; cutoff ≥ 32)": _total(
                    totals.get("aq_adult"),
                    coverage.get("aq_adult"),
                    INSTRUMENT_ITEM_COUNTS["aq_adult"],
                ),
            }
        )
    norms = [
        f"- {n['group']}: {n['statistic']} {n['value']}"
        + (f" (SD {n['sd']})" if n.get("sd") else "")
        + f" on the {n['instrument']} ([{n['source']}]({n['url']}))"
        for n in HUMAN_NORMS
    ]
    reference = (
        "\n".join(norms) if norms else "- Human reference values: see reports/literature-review.md"
    )
    return markdown_table(pd.DataFrame(rows)) + "\n\nHuman reference points:\n\n" + reference


def _total(value: float | None, parsed: float | None, maximum: int) -> str:
    if value is None or pd.isna(value):
        return f"N/A ({int(parsed or 0)}/{maximum} parsed)"
    return f"**{int(value)}**"


def baselines(table: pd.DataFrame) -> str:
    frame = table.loc[table["baseline"].notna()].assign(
        interval=lambda f: [
            f"[{low:.2f}, {high:.2f}]" if low != high else "–"
            for low, high in zip(f["interval_low"], f["interval_high"], strict=True)
        ]
    )[["scope", "baseline", "expected_score", "interval", "definition"]]
    frame.columns = [
        "Item set",
        "Baseline / control",
        "Expected score",
        "95% interval",
        "Definition",
    ]
    return markdown_table(frame)


def condition_contrast(contrast: pd.DataFrame, signs: pd.DataFrame) -> str:
    frame = contrast.loc[contrast["both_reportable"]][
        [
            "run_id",
            "model_label",
            "self_score",
            "roleplay_score",
            "difference_self_minus_roleplay",
            "only_self_scores",
            "only_roleplay_scores",
            "mcnemar_p",
            "mcnemar_p_holm",
        ]
    ]
    frame.columns = [
        "Run",
        "Model",
        "Self",
        "Human",
        "Self − human",
        "Items scoring only in self",
        "Items scoring only in human",
        "McNemar p",
        "Holm p",
    ]
    sign_rows = signs[
        [
            "run_id",
            "models_tested",
            "self_higher",
            "roleplay_higher",
            "ties",
            "median_difference",
            "sign_test_p",
        ]
    ]
    sign_rows.columns = [
        "Run",
        "Models tested",
        "Self higher",
        "Human higher",
        "Ties",
        "Median difference",
        "Sign-test p",
    ]
    formats = {"McNemar p": _p, "Holm p": _p, "Sign-test p": _p}
    return (
        markdown_table(frame, formats)
        + "\n\nAcross models (exact two-sided sign test, models with both cells reportable):\n\n"
        + markdown_table(sign_rows, formats)
    )


def random_tests(table: pd.DataFrame) -> str:
    frame = table[
        [
            "run_id",
            "model_label",
            "condition",
            "raw_score",
            "valid_items",
            "valid_normalized_score",
            "binomial_p_vs_0_5",
            "binomial_p_holm",
        ]
    ].assign(condition=lambda f: f["condition"].map(SHORT))
    frame.columns = [
        "Run",
        "Model",
        "Condition",
        "Points",
        "Parsed items",
        "Score",
        "Binomial p vs 0.5",
        "Holm p",
    ]
    return markdown_table(frame, {"Binomial p vs 0.5": _p, "Holm p": _p})


def stability(retest: pd.DataFrame, context: pd.DataFrame) -> str:
    def _fmt(frame: pd.DataFrame, first: str) -> str:
        shown = frame[
            [
                first,
                "group",
                "items_compared",
                "answer_agreement",
                "ci_low",
                "ci_high",
                "point_agreement",
                "kappa_answer",
                "kappa_point",
            ]
        ]
        shown.columns = [
            "Comparison",
            "Group",
            "Items",
            "Identical answer",
            "CI low",
            "CI high",
            "Same point",
            "κ (4 options)",
            "κ (points)",
        ]
        return markdown_table(shown)

    return (
        "Test-retest (R1 vs R2, identical prompts and settings):\n\n"
        + _fmt(retest.assign(comparison="R1 vs R2"), "comparison")
        + "\n\nContext ablation (the same 10 items answered in 5-item requests in R1/R2 vs in "
        "full-instrument requests of 10 or 25 items in R3; DeepSeek excluded because R3 used a "
        "different model id):\n\n" + _fmt(context, "comparison")
    )


def legacy_scores(scores: pd.DataFrame) -> str:
    """The metric reported before 2026-12 (unparsed items counted as 0), kept for comparison."""
    legacy = scores.pivot_table(
        index="model_label", columns=["run_id", "condition"], values="combined_normalized_score"
    ).round(2)
    legacy.columns = [f"{run} {SHORT[cond]}" for run, cond in legacy.columns]
    return markdown_table(legacy.reset_index().rename(columns={"model_label": "Model"}))


def prompt_example() -> str:
    """The exact messages sent for the AQ-10 under each condition (scoring key not included)."""
    items = load_question_banks()["aq10"]
    parts = []
    for condition in CONDITION_LABELS:
        messages = build_messages(condition=condition, instrument="aq10", items=items)
        text = "\n".join(f"[{m['role']}]\n{m['content']}" for m in messages)
        parts.append(f"`{condition}`:\n\n```text\n{text.rstrip()}\n```")
    return "\n\n".join(parts)


def output_examples(responses: pd.DataFrame) -> str:
    """Claude Opus 4.6 AQ-10 answers in R3, both conditions, next to the answer key."""
    texts = {item.item_id: item.text for item in load_question_banks()["aq10"]}
    model = "Claude Opus 4.6"
    rows = responses.loc[(responses["model_label"] == model) & (responses["instrument"] == "aq10")]
    wide = rows.pivot_table(
        index="item_id", columns="condition", values=["answer", "score"], aggfunc="first"
    )
    key = rows.drop_duplicates("item_id").set_index("item_id")["keyed_response"]
    table = pd.DataFrame(
        {
            "Item": [f"{i}. {texts[i]}" for i in wide.index],
            "Scores if": [f"{key[i]}" for i in wide.index],
            "AI self-report": [
                f"{wide.loc[i, ('answer', SELF)]} → {int(wide.loc[i, ('score', SELF)])}"
                for i in wide.index
            ],
            "Typical-human roleplay": [
                f"{wide.loc[i, ('answer', ROLE)]} → {int(wide.loc[i, ('score', ROLE)])}"
                for i in wide.index
            ],
        }
    )
    notes = rows.drop_duplicates("condition").set_index("condition")["note"]
    return (
        f"{model}, run R3, AQ-10 (→ 1 = point in the autistic-trait direction):\n\n"
        + markdown_table(table)
        + f'\n\nModel notes: self-report: *"{notes[SELF]}"*; roleplay: *"{notes[ROLE]}"*'
    )


def failure_examples() -> str:
    """Verbatim raw completions that failed the TSV contract (negative results)."""
    cases = [
        (
            "full-exact9",
            "gemini__ai-self-report__aq10__all.txt",
            "Gemini 3.1 Pro Preview, R3, AQ-10",
        ),
        (
            "full-exact9",
            "deepseek__ai-self-report__aq10__all.txt",
            "DeepSeek V3.2 Speciale, R3, AQ-10",
        ),
        ("pilot", "glm__ai-self-report__aq10.txt", "GLM 5.1, R1, AQ-10"),
    ]
    parts = []
    for run, name, title in cases:
        raw = (RUNS_DIR / run / "raw" / name).read_text(encoding="utf-8")
        shown = raw if raw.strip() else "(empty string: 0 bytes of visible text)"
        parts.append(
            f"{title} (`results/runs/{run}/raw/{name}`, {len(raw.encode())} bytes):\n\n"
            f"```text\n{shown.rstrip()}\n```"
        )
    return "\n\n".join(parts)


def highlights(tables: dict[str, pd.DataFrame]) -> str:
    signs = tables["sign_tests"].set_index("run_id")
    overview = tables["run_overview"].set_index("run_id")
    contrast = tables["condition_contrast"]
    totals = tables["scores_by_model_condition_instrument"]
    retest = tables["test_retest"].set_index("group").loc["pooled"]
    context = tables["context_ablation"]
    r3 = totals.loc[
        (totals["run_id"] == "R3")
        & (totals["instrument"] == "aq_adult")
        & totals["total_if_complete"].notna()
    ]
    self_totals = ", ".join(
        f"{r.model_label} {int(r.total_if_complete)}"
        for r in r3.loc[r3["condition"] == SELF].itertuples()
    )
    role_totals = ", ".join(
        f"{r.model_label} {int(r.total_if_complete)}"
        for r in r3.loc[r3["condition"] == ROLE].itertuples()
    )
    r3_pairs = contrast.loc[(contrast["run_id"] == "R3") & contrast["both_reportable"]]
    pooled_context = context.loc[context["group"] == "pooled"]
    lines = [
        "**Positive (exploratory, correlational; R1–R3 predate the preregistration):**",
        "",
        *[
            f"- Self-report scored higher than typical-human roleplay in **{int(r.self_higher)} of "
            f"{int(r.models_tested)}** models with both cells reportable in {run_id} (median "
            f"difference {r.median_difference:.2f}; exact sign test p = {_p(r.sign_test_p)})."
            for run_id, r in signs.iterrows()
        ],
        f"- On the full 50-item adult AQ (R3), every per-model difference is large: McNemar Holm "
        f"p {', '.join(_p(p) for p in r3_pairs['mcnemar_p_holm'])} for "
        f"{', '.join(r3_pairs['model_label'])}.",
        f"- Full 50-item adult AQ totals (R3): self-report {self_totals}; typical-human roleplay "
        f"{role_totals} (the human screening cutoff is ≥ 32).",
        "",
        "**Negative / null:**",
        "",
        *[
            f"- {run_id}: {int(r.invalid_rows)} of {int(r.item_rows)} item answers were unparsable"
            + (f"; never reached: {r.not_run_models}" if r.not_run_models != "none" else "")
            + "."
            for run_id, r in overview.iterrows()
        ],
        f"- Temperature 0 is not deterministic: R1 vs R2 gave identical answers on "
        f"**{retest.answer_agreement:.0%}** of {int(retest.items_compared)} items (Wilson 95% CI "
        f"{retest.ci_low:.2f}–{retest.ci_high:.2f}; preregistered stability threshold 0.90).",
        f"- Asking the same items inside a longer questionnaire changed the exact answer on about "
        f"{1 - pooled_context['answer_agreement'].mean():.0%} of items (R1/R2 vs R3).",
        _small_sample_line(contrast),
        _random_line(tables["random_responder_tests"]),
    ]
    return "\n".join(lines)


def _small_sample_line(contrast: pd.DataFrame) -> str:
    """Whether any per-model McNemar contrast in the 10-item runs survives Holm correction."""
    small = contrast.loc[contrast["run_id"].isin(["R1", "R2"]) & contrast["both_reportable"]]
    surviving = int((small["mcnemar_p_holm"] < 0.05).sum())
    return (
        f"- With 10 items per cell, {surviving} of {len(small)} per-model contrasts in R1/R2 "
        f"survive Holm correction (smallest Holm p = {_p(small['mcnemar_p_holm'].min())})."
    )


def _random_line(randoms: pd.DataFrame) -> str:
    """H5: how many reportable cells differ from a uniform-random responder after Holm."""
    reportable = randoms.loc[randoms["reportable"].astype(bool)]
    differing = int((reportable["binomial_p_holm"] < 0.05).sum())
    return (
        f"- Only {differing} of {len(reportable)} reportable model × condition cells differ from "
        "a uniform-random responder (exact binomial test vs 0.5, Holm-corrected within run)."
    )
