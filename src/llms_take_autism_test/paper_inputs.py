"""LaTeX inputs for paper/paper.tex, generated from the results tables (no hand-typed numbers).

Global context: report.reproduce() calls write_all() after the tables exist. paper.tex only
\\input{}s the files written here and uses the macros of numbers.tex, so rerunning `reproduce`
updates every number in the PDF. Tables use booktabs rules from pandas `DataFrame.to_latex`
(https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_latex.html).
"""

from __future__ import annotations

import pandas as pd
from scipy.stats import binom

from llms_take_autism_test.blocks import (
    EXAMPLE_MODEL,
    ROLE,
    SELF,
    SHORT,
    _detectable_points,
    _p,
    output_example_frame,
    prompt_text,
)
from llms_take_autism_test.config import (
    AQ_ADULT_AGREE_ITEMS,
    AQ_ADULT_FULL_CHUNK_SIZE,
    CONDITION_LABELS,
    DEFAULT_MAX_TOKENS,
    HUMAN_NORMS,
    INSTRUMENT_ITEM_COUNTS,
    MIN_REPORTABLE_COVERAGE,
    ROOT_DIR,
    SAMPLE_SEED,
    SAMPLE_SIZE,
)
from llms_take_autism_test.utils import ensure_dir

GENERATED_DIR = ROOT_DIR / "paper" / "generated"
# LaTeX command names may contain letters only, so run ids R1..R3 become Rone..Rthree.
RUN_WORDS = {"R1": "Rone", "R2": "Rtwo", "R3": "Rthree"}
# Macro stems for the comparisons in results/tables/context_ablation.csv.
CONTEXT_WORDS = {
    "R1 vs R3": "RoneRthree",
    "R2 vs R3": "RtwoRthree",
    "R1 vs R2 (same models)": "MatchedRetest",
    "R3 AQ-10 vs R3 adult (same run)": "WithinRun",
}


def write_all(runs: dict[str, dict], tables: dict[str, pd.DataFrame]) -> None:
    """Write the macros, tables and prompt files that `paper/paper.tex` inputs from
    `paper/generated/`."""
    out = ensure_dir(GENERATED_DIR)
    files = {
        "numbers.tex": numbers(tables),
        "scores_table.tex": scores_table(tables["scores_by_model_condition"]),
        "totals_table.tex": totals_table(tables["scores_by_model_condition_instrument"]),
        "baselines_table.tex": baselines_table(tables["baselines"]),
        "tests_table.tex": tests_table(tables["sign_tests"], tables["condition_contrast"]),
        "stability_table.tex": stability_table(tables["test_retest"], tables["context_ablation"]),
        "runs_table.tex": runs_table(tables["run_overview"]),
        "output_example_table.tex": output_example_table(runs["full-exact9"]["responses"]),
    }
    files |= {f"prompt_{condition}.txt": prompt_text(condition) for condition in CONDITION_LABELS}
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")


def _latex(frame: pd.DataFrame, align: str) -> str:
    """LaTeX tabular via `DataFrame.to_latex` (needs jinja2;
    https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_latex.html), special characters
    escaped."""
    return frame.to_latex(index=False, escape=True, column_format=align)


def numbers(tables: dict[str, pd.DataFrame]) -> str:
    """\\newcommand macros for every number quoted in the paper text."""
    values: dict[str, str] = {}
    for row in tables["run_overview"].itertuples():
        word = RUN_WORDS[row.run_id]
        values[f"{word}Invalid"] = str(row.invalid_rows)
        values[f"{word}Rows"] = str(row.item_rows)
        values[f"{word}ModelsAnswered"] = str(row.models_with_responses)
        values[f"{word}ModelsRequested"] = str(row.models_requested)
    for row in tables["sign_tests"].itertuples():
        word = RUN_WORDS[row.run_id]
        values[f"{word}SignModels"] = str(row.models_tested)
        values[f"{word}SelfHigher"] = str(row.self_higher)
        values[f"{word}SignP"] = f"{row.sign_test_p:.3f}"
        values[f"{word}MedianDiff"] = f"{row.median_difference:.2f}"
    retest = tables["test_retest"].set_index("group").loc["pooled"]
    values |= {
        "RetestN": str(retest.items_compared),
        "RetestAgree": f"{retest.answer_agreement:.3f}",
        "RetestLow": f"{retest.ci_low:.3f}",
        "RetestHigh": f"{retest.ci_high:.3f}",
        "RetestKappa": f"{retest.kappa_answer:.2f}",
        "RetestPointAgree": f"{retest.point_agreement:.3f}",
        "RetestKappaQuadratic": f"{retest.kappa_answer_quadratic:.2f}",
    }
    context_all = tables["context_ablation"]
    matched = context_all.loc[context_all["comparison"] == "R1 vs R2 (same models)", "group"]
    values["ContextModels"] = str(int((matched != "pooled").sum()))
    context = context_all.query("group == 'pooled'").set_index("comparison")
    for comparison, row in context.iterrows():
        word = CONTEXT_WORDS[comparison]
        values[f"Context{word}Agree"] = f"{row.answer_agreement:.3f}"
        values[f"Context{word}N"] = str(row.items_compared)
    contrast = tables["condition_contrast"]
    r3 = contrast.loc[(contrast["run_id"] == "R3") & contrast["both_reportable"]]
    values["RthreeMaxMcnemarHolm"] = _p(r3["mcnemar_p_holm"].max())
    randoms = tables["random_responder_tests"].query("reportable")
    values["RandomCells"] = str(len(randoms))
    values["RandomSignificant"] = str(int((randoms["binomial_p_holm"] < 0.05).sum()))
    values["AcquiescentCells"] = str(int((randoms["agree_p_holm"] < 0.05).sum()))
    for run_id, cells in randoms.groupby("run_id"):
        word = RUN_WORDS[run_id]
        values[f"{word}RandomCells"] = str(len(cells))
        values[f"{word}RandomSignificant"] = str(int((cells["binomial_p_holm"] < 0.05).sum()))
    sampled = randoms.loc[randoms["run_id"] == "R1"]
    detectable = _detectable_points(int(sampled["valid_items"].max()), len(sampled))
    values["SampledDetectable"] = detectable.replace("≤", "$\\leq$").replace("≥", "$\\geq$")
    failures = tables["output_failures"]
    for run_id, cells in failures.groupby("run_id"):
        word = RUN_WORDS[run_id]
        kinds = cells["kind"].value_counts()
        values[f"{word}Chunks"] = str(len(cells))
        for kind in ("empty", "unparsable", "api_error"):
            values[f"{word}{kind.title().replace('_', '')}Chunks"] = str(int(kinds.get(kind, 0)))
    baselines = tables["baselines"]
    agree = baselines.loc[
        baselines["scope"].str.startswith("R3 primary")
        & baselines["baseline"].str.startswith("All-agree")
    ]
    values["AdultAllAgree"] = f"{float(agree['expected_score'].iloc[0]):.2f}"
    values["AdultItems"] = str(INSTRUMENT_ITEM_COUNTS["aq_adult"])
    values |= {
        "MaxTokens": str(DEFAULT_MAX_TOKENS),
        "MinCoverage": f"{MIN_REPORTABLE_COVERAGE}",
        "SampleSize": str(SAMPLE_SIZE),
        "SampleSeed": str(SAMPLE_SEED),
        "ChunkSize": str(AQ_ADULT_FULL_CHUNK_SIZE),
        "AdultAgreeItems": str(len(AQ_ADULT_AGREE_ITEMS)),
        "AqTenItems": str(INSTRUMENT_ITEM_COUNTS["aq10"]),
        "SampledItems": str(2 * SAMPLE_SIZE),  # SAMPLE_SIZE items from each of the two instruments
        "RunDate": str(tables["run_overview"]["created_at"].str.slice(0, 10).iloc[0]),
    }
    values |= _r3_facts(tables)
    values |= _norm_facts(tables)
    lines = [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in values.items()]
    header = "% Generated by llms_take_autism_test.paper_inputs; do not edit."
    return "\n".join([header, *lines]) + "\n"


def _join(items: list[str]) -> str:
    """Comma-separated list, or `none` when empty."""
    return ", ".join(items) if items else "none"


def _r3_facts(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Text macros about R3: complete adult totals, unreportable models, chance-level cells."""
    totals = tables["scores_by_model_condition_instrument"]
    adult = totals.loc[
        (totals["run_id"] == "R3")
        & (totals["instrument"] == "aq_adult")
        & totals["total_if_complete"].notna()
    ]
    facts = {
        f"Rthree{name}Totals": _join(
            [
                f"{row.model_label} {int(row.total_if_complete)}"
                for row in adult.loc[adult["condition"] == condition].itertuples()
            ]
        )
        for name, condition in (("Self", SELF), ("Role", ROLE))
    }
    scores = tables["scores_by_model_condition"]
    r3 = scores.loc[scores["run_id"] == "R3"]
    facts["RthreeNotReportable"] = _join(
        sorted(r3.loc[~r3["reportable"].astype(bool), "model_label"].unique())
    )
    overview = tables["run_overview"].set_index("run_id").loc["R3"]
    facts["RthreeNotRun"] = str(overview["not_run_models"])
    randoms = tables["random_responder_tests"]
    chance = randoms.loc[
        (randoms["run_id"] == "R3")
        & randoms["reportable"].astype(bool)
        & (randoms["binomial_p_holm"] >= 0.05)
    ]
    facts["RthreeChanceCells"] = _join(
        [
            f"{row.model_label} {SHORT[row.condition]} (Holm p = {_p(row.binomial_p_holm)})"
            for row in chance.itertuples()
        ]
    )
    retest = tables["test_retest"]
    models = retest.loc[(retest["grouping"] == "model") & (retest["group"] != "pooled")]
    lowest = models.loc[models["items_compared"] >= 10].nsmallest(1, "answer_agreement").iloc[0]
    facts["RetestMinModel"] = f"{lowest['group']} ({lowest['answer_agreement']:.2f})"
    contrast = tables["condition_contrast"]
    small = contrast.loc[contrast["run_id"].isin(["R1", "R2"]) & contrast["both_reportable"]]
    facts["PilotMinHolm"] = _p(small["mcnemar_p_holm"].min())
    r3 = contrast.loc[(contrast["run_id"] == "R3") & contrast["both_reportable"]]
    facts["RthreeDiscordant"] = _join(
        [
            f"{row.model_label} {row.only_self_scores + row.only_roleplay_scores}"
            f"/{row.paired_items}"
            for row in r3.itertuples()  # items whose point differs between the two conditions
        ]
    )
    return facts


def _norm_facts(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Human reference values and the exploratory check of the preregistered H2 rule on R3."""
    reference = next(n for n in HUMAN_NORMS if "H2 reference" in n["group"])
    autistic = next(n for n in HUMAN_NORMS if n["group"].startswith("adults with Asperger"))
    cutoff = next(
        n for n in HUMAN_NORMS if n["instrument"] == "aq_adult" and n["statistic"] == "cutoff"
    )
    low = reference["value"] - 2 * reference["sd"]
    high = reference["value"] + 2 * reference["sd"]
    items = INSTRUMENT_ITEM_COUNTS["aq_adult"]
    random_low, random_high = (int(v) for v in binom.interval(0.95, items, 0.5))
    totals = tables["scores_by_model_condition_instrument"]
    adult = totals.loc[
        (totals["run_id"] == "R3")
        & (totals["instrument"] == "aq_adult")
        & totals["total_if_complete"].notna()
    ]
    role = adult.loc[adult["condition"] == ROLE, "total_if_complete"]
    own = adult.loc[adult["condition"] == SELF, "total_if_complete"]
    meets = int(((role >= low) & (role <= high) & (role < random_low)).sum())
    hypertypical = reference["value"] - reference["sd"]  # more than 1 SD below the control mean
    return {
        "ControlMean": f"{reference['value']}",
        "ControlSD": f"{reference['sd']}",
        "AutisticMean": f"{autistic['value']}",
        "AdultCutoff": f"{cutoff['value']}",
        "HtwoLow": f"{low:.1f}",
        "HtwoHigh": f"{high:.1f}",
        "RandomTotalLow": str(random_low),
        "RandomTotalHigh": str(random_high),
        "RthreeRoleMeetsHtwo": f"{meets} of {len(role)}",
        "RthreeSelfAboveCutoff": f"{int((own >= cutoff['value']).sum())} of {len(own)}",
        "HypertypicalBound": f"{hypertypical:.1f}",
        "RthreeRoleHypertypical": f"{int((role < hypertypical).sum())} of {len(role)}",
    }


def runs_table(overview: pd.DataFrame) -> str:
    """Paper table of runs: date, scope, status, models reached / requested, unparsable answers."""
    frame = overview.assign(
        date=overview["created_at"].str.slice(0, 10),
        models=overview["models_with_responses"].astype(str)
        + "/"
        + overview["models_requested"].astype(str),
        unparsable=overview["invalid_rows"].astype(str) + "/" + overview["item_rows"].astype(str),
    )[["run_id", "run_label", "date", "question_scope", "status", "models", "unparsable"]]
    frame.columns = ["Run", "Folder", "Date", "Items", "Status", "Models queried", "Unparsable"]
    return _latex(frame, "lllllrr")


def output_example_table(responses: pd.DataFrame) -> str:
    """The README output example as a LaTeX table: R3 AQ-10 answers of one model vs the key."""
    frame, _ = output_example_frame(responses)
    table = pd.DataFrame(
        {
            "Item": frame["item"],
            "Scores if": frame["key"],
            "AI self-report": frame["self_answer"] + " (" + frame["self_score"].astype(str) + ")",
            "Typical-human roleplay": frame["role_answer"]
            + " ("
            + frame["role_score"].astype(str)
            + ")",
        }
    )
    return f"% {EXAMPLE_MODEL}, run R3, AQ-10\n" + _latex(table, "p{5.6cm}lll")


def scores_table(scores: pd.DataFrame) -> str:
    """Valid-only score [Wilson 95% CI] and coverage per run x model x condition."""

    def cell(row: pd.Series) -> str:
        """`score [CI]`, or `N/A (parsed/asked)` below the coverage threshold."""
        if not bool(row["reportable"]):
            return f"N/A ({int(row['valid_items'])}/{int(row['item_count'])})"
        return f"{row['valid_normalized_score']:.2f} [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"

    frame = scores.assign(cell=scores.apply(cell, axis=1))
    wide = frame.pivot_table(
        index=["run_id", "model_label"], columns="condition", values="cell", aggfunc="first"
    ).reset_index()
    wide = wide[["run_id", "model_label", SELF, ROLE]]
    wide.columns = ["Run", "Model", "AI self-report", "Typical-human roleplay"]
    return _latex(wide, "llcc")


def totals_table(by_instrument: pd.DataFrame) -> str:
    """R3 raw totals on complete instruments (AQ-10 out of 10, adult AQ out of 50)."""
    r3 = by_instrument.loc[by_instrument["run_id"] == "R3"].copy()
    r3["total"] = r3.apply(
        lambda row: (
            f"{int(row['total_if_complete'])}"
            if pd.notna(row["total_if_complete"])
            else f"N/A ({int(row['valid_items'])}/{int(row['item_count'])})"
        ),
        axis=1,
    )
    wide = r3.pivot_table(
        index=["model_label", "condition"], columns="instrument", values="total", aggfunc="first"
    ).reset_index()
    wide["condition"] = wide["condition"].map(SHORT)
    wide = wide[["model_label", "condition", "aq10", "aq_adult"]]
    wide.columns = ["Model", "Condition", "AQ-10 (/10)", "Adult AQ (/50)"]
    return _latex(wide, "llcc")


def baselines_table(baselines: pd.DataFrame) -> str:
    """Paper table of response-free baselines and human references (`exact` when there is no
    interval)."""
    frame = baselines.assign(
        interval=baselines.apply(
            lambda row: (
                f"[{row['interval_low']:.2f}, {row['interval_high']:.2f}]"
                if row["interval_low"] != row["interval_high"]
                else "exact"
            ),
            axis=1,
        ),
        expected=baselines["expected_score"].map(lambda value: f"{value:.2f}"),
    )[["scope", "n_items", "baseline", "expected", "interval"]]
    frame.columns = ["Item set", "Items", "Baseline", "Expected score", "95% interval"]
    return _latex(frame, "lrlcc")


def tests_table(signs: pd.DataFrame, contrast: pd.DataFrame) -> str:
    """H1 per run: sign test across models and the per-model Holm-corrected McNemar p-values."""
    rows = []
    for sign in signs.itertuples():
        pairs = contrast.loc[(contrast["run_id"] == sign.run_id) & contrast["both_reportable"]]
        mcnemar = ", ".join(
            f"{row.model_label} {_p(row.mcnemar_p_holm)}" for row in pairs.itertuples()
        )
        rows.append(
            {
                "Run": sign.run_id,
                "Models": sign.models_tested,
                "Self > roleplay": sign.self_higher,
                "Median diff.": f"{sign.median_difference:.2f}",
                "Sign test p": _p(sign.sign_test_p),
                "McNemar p (Holm)": mcnemar,
            }
        )
    return _latex(pd.DataFrame(rows), "lrrrrp{6.5cm}")


def stability_table(retest: pd.DataFrame, context: pd.DataFrame) -> str:
    """Pooled answer agreement for test-retest (R1 vs R2) and the context ablation."""
    pooled_retest = retest.query("group == 'pooled'").assign(comparison="R1 vs R2 (test-retest)")
    pooled_context = context.query("group == 'pooled'").assign(
        comparison=lambda frame: frame["comparison"].where(
            frame["comparison"].str.contains("(", regex=False), frame["comparison"] + " (context)"
        )
    )
    frame = pd.concat([pooled_retest, pooled_context])
    frame = frame.assign(
        agreement=frame.apply(
            lambda row: (
                f"{row['answer_agreement']:.2f} [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"
            ),
            axis=1,
        ),
        point=frame["point_agreement"].map(lambda value: f"{value:.2f}"),
        kappa=frame["kappa_answer"].map(lambda value: f"{value:.2f}"),
    )[["comparison", "items_compared", "agreement", "point", "kappa"]]
    frame.columns = ["Comparison", "Items", "Identical answer [95% CI]", "Same point", "kappa"]
    return _latex(frame, "lrccc")
