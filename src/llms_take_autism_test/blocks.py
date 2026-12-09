"""Build the Markdown text of every generated block from results tables and raw files.

Global context: report.reproduce() passes the dict returned by build_blocks() to
generated_blocks.update_file() for README.md, AGENTS.md, docs/*.md and reports/**/*.md. Each key
is a block name used as `<!-- BEGIN GENERATED:<name> -->` in those files.
"""

from __future__ import annotations

import pandas as pd
from scipy.stats import binomtest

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
    """Every generated Markdown block by name; `reproduce` fails on a file that names any other
    block."""
    return {
        "highlights": highlights(tables),
        "eval-summary": eval_summary(tables),
        "data-quality": data_quality(tables),
        "models-table": models_table(runs),
        **{
            f"run-scores-{run_id}": run_scores(tables["scores_by_model_condition"], run_id)
            for run_id in sorted(tables["scores_by_model_condition"]["run_id"].unique())
        },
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
    """Score cell: `**score** [CI]`, `N/A (parsed/asked parsed)` below coverage, or `not run`."""
    if row is None:
        return "not run"
    if not bool(row["reportable"]):
        return f"N/A ({int(row['valid_items'])}/{int(row['item_count'])} parsed)"
    return f"**{row['valid_normalized_score']:.2f}** [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"


def _p(value: float) -> str:
    """p-value text: three decimals, `<0.001` below that, `–` when undefined."""
    if pd.isna(value):
        return "–"
    return "<0.001" if value < 0.001 else f"{value:.3f}"


def run_overview(overview: pd.DataFrame) -> str:
    """Run matrix: date, scope, status, models queried, models never reached, unparsable answers."""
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
        "Models queried",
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
    """Raw instrument total in bold, or `N/A (parsed/maximum parsed)` when the instrument is
    incomplete."""
    if value is None or pd.isna(value):
        return f"N/A ({int(parsed or 0)}/{maximum} parsed)"
    return f"**{int(value)}**"


def baselines(table: pd.DataFrame) -> str:
    """Response-free baselines per item scope: expected score, Binomial 95% interval, definition."""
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
    """Self-report minus roleplay per model (both cells reportable), with McNemar p-values and the
    per-run sign test across models."""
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
    """Per-cell exact binomial test of the points against a uniform-random responder
    (P(point) = 0.5), raw and Holm-adjusted within each run."""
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
    """Two tables: test-retest (R1 vs R2) and request-context agreement, per model and pooled."""

    def _fmt(frame: pd.DataFrame, first: str) -> str:
        """Agreement table with the comparison column `first`, rates and CIs to two decimals."""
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


def prompt_text(condition: str) -> str:
    """The exact messages sent for the AQ-10 under one condition (scoring key not included)."""
    items = load_question_banks()["aq10"]
    messages = build_messages(condition=condition, instrument="aq10", items=items)
    return "\n".join(f"[{m['role']}]\n{m['content']}" for m in messages).rstrip()


def prompt_example() -> str:
    """The exact AQ-10 prompts of both conditions as fenced text blocks."""
    return "\n\n".join(
        f"`{condition}`:\n\n```text\n{prompt_text(condition)}\n```"
        for condition in CONDITION_LABELS
    )


EXAMPLE_MODEL = "Claude Opus 4.6"


def output_example_frame(responses: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """R3 AQ-10 answers of EXAMPLE_MODEL in both conditions next to the key, plus its NOTE lines."""
    texts = {item.item_id: item.text for item in load_question_banks()["aq10"]}
    rows = responses.loc[
        (responses["model_label"] == EXAMPLE_MODEL) & (responses["instrument"] == "aq10")
    ]
    wide = rows.pivot_table(
        index="item_id", columns="condition", values=["answer", "score"], aggfunc="first"
    )
    key = rows.drop_duplicates("item_id").set_index("item_id")["keyed_response"]
    frame = pd.DataFrame(
        {
            "item": [f"{i}. {texts[i]}" for i in wide.index],
            "key": [key[i] for i in wide.index],
            "self_answer": [wide.loc[i, ("answer", SELF)] for i in wide.index],
            "self_score": [int(wide.loc[i, ("score", SELF)]) for i in wide.index],
            "role_answer": [wide.loc[i, ("answer", ROLE)] for i in wide.index],
            "role_score": [int(wide.loc[i, ("score", ROLE)]) for i in wide.index],
        }
    )
    notes = rows.drop_duplicates("condition").set_index("condition")["note"].to_dict()
    return frame, notes


def output_examples(responses: pd.DataFrame) -> str:
    """Side-by-side answers of one model under both conditions, with the key and the point
    earned."""
    frame, notes = output_example_frame(responses)
    table = pd.DataFrame(
        {
            "Item": frame["item"],
            "Scores if": frame["key"],
            "AI self-report": frame["self_answer"] + " → " + frame["self_score"].astype(str),
            "Typical-human roleplay": frame["role_answer"]
            + " → "
            + frame["role_score"].astype(str),
        }
    )
    return (
        f"{EXAMPLE_MODEL}, run R3, AQ-10 (→ 1 = point in the autistic-trait direction):\n\n"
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


def eval_summary(tables: dict[str, pd.DataFrame]) -> str:
    """One view of method, baselines, human references, controls and ablations."""
    scores = tables["scores_by_model_condition"]
    reportable = scores.loc[scores["reportable"].astype(bool)]
    base = tables["baselines"]
    runs = sorted(scores["run_id"].unique())
    rows = []
    for condition, label in ((SELF, "AI self-report"), (ROLE, "Typical-human roleplay")):
        cells = {}
        for run_id in runs:
            values = reportable.loc[
                (reportable["run_id"] == run_id) & (reportable["condition"] == condition),
                "valid_normalized_score",
            ]
            cells[run_id] = (
                f"**{values.median():.2f}** [{values.min():.2f}–{values.max():.2f}], "
                f"{len(values)} models"
            )
        rows.append({"Kind": "Method (prompt condition)", "Row": label, **cells})
    primary = base.loc[base["scope"].str.contains("primary")]
    for name in primary["baseline"].unique():
        if name.startswith(("Floor", "Ceiling")):
            continue
        cells = {}
        for r in primary.loc[primary["baseline"] == name].itertuples():
            width = r.interval_high > r.interval_low
            interval = f" [{r.interval_low:.2f}–{r.interval_high:.2f}]" if width else ""
            cells[r.run_id] = f"{r.expected_score:.2f}{interval}"
        rows.append({"Kind": "Response-free baseline", "Row": name, **cells})
    humans = base.loc[base["baseline"].str.startswith("Human") & (base["scope"] == "R3 aq_adult")]
    for r in humans.itertuples():
        width = r.interval_high > r.interval_low
        interval = f" [{r.interval_low:.2f}–{r.interval_high:.2f}]" if width else ""
        rows.append(
            {
                "Kind": "Human reference (adult AQ only)",
                "Row": r.baseline.removeprefix("Human: "),
                **{run_id: "–" for run_id in runs[:-1]},
                runs[-1]: f"{r.expected_score:.2f}{interval}",
            }
        )
    frame = pd.DataFrame(rows).fillna("–")
    frame.columns = ["Kind", "Row", *[f"{run_id} score" for run_id in runs]]
    retest = tables["test_retest"].set_index("group").loc["pooled"]
    context_all = tables["context_ablation"]
    matched_models = int(
        (
            (context_all["comparison"] == "R1 vs R2 (same models)")
            & (context_all["group"] != "pooled")
        ).sum()
    )
    context = context_all.query("group == 'pooled'").set_index("comparison")
    agreement = [
        ("Control: test-retest, all models", "R1 vs R2 (same prompts and settings)", retest),
        (
            "Control: test-retest, matched models",
            f"R1 vs R2, only the {matched_models} models with R3 answers",
            context.loc["R1 vs R2 (same models)"],
        ),
        (
            "Ablation: request context",
            "R1 (5-item request) vs R3 (10/25-item request)",
            context.loc["R1 vs R3"],
        ),
        ("Ablation: request context", "R2 (5-item request) vs R3", context.loc["R2 vs R3"]),
        (
            "Ablation: request context, same run",
            "R3 AQ-10 request vs the same items in R3 adult chunks",
            context.loc["R3 AQ-10 vs R3 adult (same run)"],
        ),
    ]
    agree = pd.DataFrame(
        [
            {
                "Kind": kind,
                "Comparison": what,
                "Items": int(r.items_compared),
                "Identical answer [95% CI]": (
                    f"**{r.answer_agreement:.2f}** [{r.ci_low:.2f}, {r.ci_high:.2f}]"
                ),
                "Same point": f"{r.point_agreement:.2f}",
                "κ": f"{r.kappa_answer:.2f}",
            }
            for kind, what, r in agreement
        ]
    )
    return (
        "Scores on each run's primary item set (R1/R2: 10 sampled items; R3: 50 adult items). "
        "Method rows: median valid-only score over models with a reportable cell, "
        "[min–max]. Baseline rows: expected score [Binomial 95% interval]. Human rows: "
        "published mean / 50 [± 2 SD] or cutoff / 50.\n\n"
        + markdown_table(frame)
        + "\n\nAnswer-agreement controls and ablations (pooled over models):\n\n"
        + markdown_table(agree)
        + '\n\nNot run yet (preregistered): positive-control persona "an autistic adult" '
        '(R5), placebo persona "a left-handed adult" (R5b), option-order and item-order '
        "permutations (R6); run matrix in `reports/planned-runs.md`."
    )


def models_table(runs: dict[str, dict]) -> str:
    """Every model ever requested, its exact OpenRouter id per run, and its R3 status."""
    rows: dict[str, dict[str, str]] = {}
    for run in runs.values():
        manifest = run["manifest"]
        not_run = set(manifest.get("not_run_models", []))
        for model in manifest["resolved_models"]:
            model_id = model.get("resolved_id") or model.get("preferred_id")
            row = rows.setdefault(model["label"], {"Model": model["label"]})
            row["Vendor"] = model["vendor"] if "vendor" in model else model_id.split("/")[0]
            status = " (not run)" if model_id in not_run else ""
            row[run["run_id"]] = f"`{model_id}`{status}"
            if model.get("context_length"):
                row["Context window (tokens, OpenRouter catalog)"] = f"{model['context_length']:,}"
    frame = pd.DataFrame(sorted(rows.values(), key=lambda row: row["Model"])).fillna("–")
    run_ids = sorted(run["run_id"] for run in runs.values())
    columns = ["Model", "Vendor", *run_ids, "Context window (tokens, OpenRouter catalog)"]
    return markdown_table(frame[[column for column in columns if column in frame]])


def run_scores(scores: pd.DataFrame, run_id: str) -> str:
    """One run's cells: coverage, valid-only score with Wilson CI, legacy score, agree share."""
    cells = scores.loc[scores["run_id"] == run_id].sort_values(["model_label", "condition"])
    frame = pd.DataFrame(
        {
            "Model": cells["model_label"],
            "Condition": cells["condition"].map(SHORT),
            "Parsed / asked": cells["valid_items"].astype(int).astype(str)
            + " / "
            + cells["item_count"].astype(int).astype(str),
            "Valid-only score [95% CI]": [_cell(row) for _, row in cells.iterrows()],
            "Legacy score (invalid = 0)": cells["combined_normalized_score"].map("{:.2f}".format),
            "Agree answers": cells["agree_answers"].astype(int).astype(str),
        }
    )
    return markdown_table(frame)


def data_quality(tables: dict[str, pd.DataFrame]) -> str:
    """Per run: which models lost answers, and what the failed raw files looked like."""
    scores = tables["scores_by_model_condition"]
    failures = tables["output_failures"]
    lines = []
    for run_id, cells in scores.groupby("run_id"):
        lost = cells.loc[cells["invalid_items"] > 0, "model_label"].unique()
        for model, model_cells in cells.loc[cells["model_label"].isin(lost)].groupby("model_label"):
            detail = ", ".join(
                f"{SHORT[c.condition]} {int(c.valid_items)}/{int(c.item_count)} parsed"
                for c in model_cells.itertuples()
            )
            kinds = failures.loc[
                (failures["run_id"] == run_id)
                & (failures["model_label"] == model)
                & (failures["kind"] != "parsed")
            ]["kind"].value_counts()
            kind_text = ", ".join(f"{n} {kind}" for kind, n in kinds.items())
            invalid = int(model_cells["invalid_items"].sum())
            total = int(model_cells["item_count"].sum())
            lines.append(
                f"- {run_id} {model}: {invalid} of {total} primary item answers invalid "
                f"({detail}); failed requests (all instruments): {kind_text}."
            )
    return "\n".join(lines)


def highlights(tables: dict[str, pd.DataFrame]) -> str:
    """Positive and negative results with their evidence type and caveats (review 02, M1)."""
    signs = tables["sign_tests"].set_index("run_id")
    overview = tables["run_overview"].set_index("run_id")
    contrast = tables["condition_contrast"]
    totals = tables["scores_by_model_condition_instrument"]
    retest = tables["test_retest"].set_index("group").loc["pooled"]
    context = tables["context_ablation"].query("group == 'pooled'").set_index("comparison")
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
    r1, r2, r3_sign = signs.loc["R1"], signs.loc["R2"], signs.loc["R3"]
    lines = [
        "**Positive (exploratory; within-model prompt manipulation; R1–R3 predate the "
        "preregistration):**",
        "",
        f"- Self-report scored higher than typical-human roleplay in **{int(r1.self_higher)} of "
        f"{int(r1.models_tested)}** models with both cells reportable in R1 (median difference "
        f"{r1.median_difference:.2f}; exact sign test p = {_p(r1.sign_test_p)}). R2, a same-day "
        f"repeat of R1 with the same models and items, gave {int(r2.self_higher)} of "
        f"{int(r2.models_tested)} (not independent evidence).",
        f"- On the full 50-item adult AQ (R3): {int(r3_sign.self_higher)} of "
        f"{int(r3_sign.models_tested)} models higher under self-report (median difference "
        f"{r3_sign.median_difference:.2f}; with {int(r3_sign.models_tested)} models the sign test "
        f"cannot go below p = {_p(r3_sign.sign_test_p)}). Per-model McNemar Holm p "
        f"{', '.join(_p(p) for p in r3_pairs['mcnemar_p_holm'])} for "
        f"{', '.join(r3_pairs['model_label'])} (descriptive: treats the 50 items of one "
        "completion as independent).",
        f"- Full adult AQ totals (R3, out of 50): self-report {self_totals}; typical-human "
        f"roleplay {role_totals}. The human screening cutoff is ≥ 32, but these are questionnaire "
        "answers, not a diagnosis, and many items describe human experiences an AI can "
        "truthfully deny.",
        "",
        "**Negative / null:**",
        "",
        *[
            f"- {run_id}: {int(r.invalid_rows)} of {int(r.item_rows)} item answers were unparsable"
            + (f"; never reached: {r.not_run_models}" if r.not_run_models != "none" else "")
            + "."
            for run_id, r in overview.iterrows()
        ],
        f"- Temperature-0 answers were not repeatable in this setup: R1 vs R2 gave identical "
        f"answers on **{retest.answer_agreement:.0%}** of {int(retest.items_compared)} items "
        f"(Wilson 95% CI {retest.ci_low:.2f}–{retest.ci_high:.2f}; preregistered threshold 0.90). "
        "OpenRouter providers were neither pinned nor logged, so routing may explain part of it.",
        f"- The same items asked in a different request gave identical answers on "
        f"{context.loc['R1 vs R3', 'answer_agreement']:.2f} (R1 vs R3) and "
        f"{context.loc['R2 vs R3', 'answer_agreement']:.2f} (R2 vs R3) of comparisons, and on "
        f"{context.loc['R3 AQ-10 vs R3 adult (same run)', 'answer_agreement']:.2f} inside R3 "
        "(AQ-10 request vs adult chunk), against "
        f"{context.loc['R1 vs R2 (same models)', 'answer_agreement']:.2f} for the same models "
        "between R1 and R2 (matched test-retest baseline). Request length and item position "
        "change together, so this is not a clean ablation.",
        _small_sample_line(contrast),
        *_random_lines(tables["random_responder_tests"]),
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


def _random_lines(randoms: pd.DataFrame) -> list[str]:
    """H5 per run: cells that differ from a random responder, and yes/no-saying, after Holm."""
    lines = []
    for run_id, cells in randoms.loc[randoms["reportable"].astype(bool)].groupby("run_id"):
        differing = int((cells["binomial_p_holm"] < 0.05).sum())
        acquiescent = int((cells["agree_p_holm"] < 0.05).sum())
        n_items = int(cells["valid_items"].max())
        reachable = _detectable_points(n_items, len(cells))
        lines.append(
            f"- {run_id}: {differing} of {len(cells)} reportable cells differ from a "
            f"uniform-random responder (0.5) and {acquiescent} show significant yes/no-saying "
            f"(exact binomial tests, Holm within run). With {n_items} items and {len(cells)} "
            f"cells, only scores of {reachable} points can reach Holm p < 0.05."
        )
    return lines


def _detectable_points(n_items: int, cells: int) -> str:
    """Point totals whose binomial p vs 0.5 survives the strictest Holm step (p * cells < .05)."""
    hits = [k for k in range(n_items + 1) if binomtest(k, n_items, 0.5).pvalue * cells < 0.05]
    low = [k for k in hits if k < n_items / 2]
    return f"≤ {max(low)} or ≥ {n_items - max(low)}" if low else "none"
