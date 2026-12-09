"""All figures, rendered on CPU with matplotlib (Agg) and graphviz from results tables.

Global context: called by report.reproduce() after the tables exist. Design rules (README
"no graph crimes"): y axes start at 0 and span the full 0-1 score range; unparsed cells are shown
as hatched N/A, never as 0; uncertainty is drawn as Wilson 95% intervals; colours come from the
colour-blind-safe Okabe-Ito palette (https://jfly.uni-koeln.de/color/).
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle

from llms_take_autism_test.config import ROOT_DIR
from llms_take_autism_test.stats import wilson_interval

LOGGER = logging.getLogger("llms_take_autism_test")
SELF, ROLE = "ai_self_report", "typical_human_roleplay"
COLORS = {SELF: "#0072B2", ROLE: "#E69F00"}
NAMES = {SELF: "AI self-report", ROLE: "Typical-human roleplay"}
ANSWERS = ["Definitely Agree", "Slightly Agree", "Slightly Disagree", "Definitely Disagree"]
ANSWER_COLORS = ["#B2182B", "#EF8A62", "#67A9CF", "#2166AC"]  # diverging, agree=red side
ARCHITECTURE_DOT = ROOT_DIR / "docs" / "architecture.dot"


def make_all(runs: dict[str, dict], tables: dict[str, pd.DataFrame], out: Path) -> None:
    """Write every figure in `results/figures/` from the rescored runs and the result tables."""
    scores = tables["scores_by_model_condition"]
    not_run = not_run_labels(runs)
    plot_scores(scores, tables["baselines"], out / "scores_by_run.png")
    plot_coverage(scores, not_run, out / "coverage.png")
    full = runs["full-exact9"]["responses"]
    plot_item_answers(full, out / "item_answers_full_aq.png")
    plot_contrast(tables["condition_contrast"], out / "self_vs_roleplay.png")
    plot_agreement(tables["test_retest"], tables["context_ablation"], out / "stability.png")
    render_architecture(out)
    plot_summary_card(scores, tables, out / "summary_card.png")
    plot_poster(scores, tables, full, not_run, out)
    animate_answers(full, out / "answers.gif")
    for path in sorted(out.iterdir()):
        LOGGER.info("Figure %s", path.relative_to(ROOT_DIR))


def _models(frame: pd.DataFrame) -> list[str]:
    """Model labels in alphabetical order, so every figure lists models identically."""
    return sorted(frame["model_label"].unique())


def not_run_labels(runs: dict[str, dict]) -> dict[str, set[str]]:
    """Run id -> labels of models the run requested but never reached (interrupted run)."""
    result = {}
    for run in runs.values():
        manifest = run["manifest"]
        missing = set(manifest.get("not_run_models", []))
        result[run["run_id"]] = {
            model["label"]
            for model in manifest.get("resolved_models", [])
            if (model.get("resolved_id") or model.get("preferred_id")) in missing
        }
    return result


def _score_axis(
    ax, scores: pd.DataFrame, baselines: pd.DataFrame, title: str, fontscale: float = 1.0
) -> None:
    """Grouped valid-only bars with Wilson whiskers, hatched N/A cells, and baseline lines."""
    models = _models(scores)
    cells = scores.set_index(["model_label", "condition"])
    width = 0.38
    for offset, condition in ((-width / 2, SELF), (width / 2, ROLE)):
        for index, model in enumerate(models):
            if (model, condition) not in cells.index:
                continue
            row = cells.loc[(model, condition)]
            x = index + offset
            if bool(row["reportable"]):
                value = float(row["valid_normalized_score"])
                ax.bar(x, value, width, color=COLORS[condition])
                ax.errorbar(
                    x,
                    value,
                    yerr=[[max(value - row["ci_low"], 0)], [max(row["ci_high"] - value, 0)]],
                    color="black",
                    capsize=2,
                    linewidth=0.8,
                )
                if value == 0:  # a true zero, distinct from a missing (N/A) cell
                    ax.text(
                        x,
                        0.012,
                        "0",
                        ha="center",
                        va="bottom",
                        fontsize=7 * fontscale,
                        weight="bold",
                        color=COLORS[condition],
                    )
            else:
                ax.bar(x, 1.0, width, color="none", edgecolor="#888888", hatch="///", linewidth=0.5)
                ax.text(
                    x,
                    0.8,
                    f"N/A\n{int(row['valid_items'])}/{int(row['item_count'])}",
                    ha="center",
                    va="center",
                    fontsize=6.5 * fontscale,
                    color="#333333",
                    zorder=5,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1},
                )
    combined = baselines.loc[baselines["scope"].str.contains(" primary ")]
    agree = combined.loc[combined["baseline"].str.startswith("All-agree"), "expected_score"]
    ax.axhline(0.5, color="black", linestyle=":", linewidth=1, zorder=1)
    if len(agree):
        ax.axhline(float(agree.iloc[0]), color="#CC79A7", linestyle="--", linewidth=1, zorder=1)
    ax.set_xticks(range(len(models)), models, rotation=35, ha="right", fontsize=8 * fontscale)
    ax.tick_params(axis="y", labelsize=8 * fontscale)
    ax.set_ylim(0, 1)
    ax.set_title(title, fontsize=10 * fontscale)


def plot_scores(scores: pd.DataFrame, baselines: pd.DataFrame, path: Path) -> None:
    """`scores_by_run.png`: one panel per run with valid-only scores, Wilson whiskers, hatched N/A
    cells and the random and all-agree baseline lines; all panels share the y axis."""
    run_ids = list(dict.fromkeys(scores["run_id"]))  # run order as in the table, without duplicates
    fig, axes = plt.subplots(1, len(run_ids), figsize=(6 * len(run_ids), 5), sharey=True)
    for ax, run_id in zip(np.atleast_1d(axes), run_ids, strict=True):
        frame = scores.loc[scores["run_id"] == run_id]
        label = frame["run_label"].iloc[0]
        n_items = int(frame["item_count"].max())
        _score_axis(
            ax,
            frame,
            baselines.loc[baselines["run_id"] == run_id],
            f"{run_id} {label}: {n_items} items per cell",
        )
    np.atleast_1d(axes)[0].set_ylabel(
        "Valid-only AQ score\n(share of parsed answers in autistic-trait direction)"
    )
    fig.legend(handles=_score_legend(), loc="lower center", ncol=6, fontsize=8, frameon=False)
    fig.suptitle(
        "AQ answers by model and prompt condition (single temperature-0 sample per cell; "
        "whiskers = Wilson 95% CI over items)",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.95))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _score_legend() -> list:
    """Legend handles shared by the score figures: both conditions and the hatched N/A cell."""
    return [
        Patch(color=COLORS[SELF], label=NAMES[SELF]),
        Patch(color=COLORS[ROLE], label=NAMES[ROLE]),
        Patch(
            facecolor="none",
            edgecolor="#888888",
            hatch="///",
            label="N/A: <80% parsed (label: parsed/requested)",
        ),
        plt.Line2D([], [], color="black", linestyle=":", label="Uniform-random responder (0.5)"),
        plt.Line2D([], [], color="#CC79A7", linestyle="--", label="All-agree (acquiescence)"),
    ]


def _coverage_axis(ax, scores: pd.DataFrame, not_run: dict[str, set[str]], fontsize: float = 8):
    """Coverage grid (models x run/condition). Cells with no data are hatched, never white
    (white means 100%), and say "not run" (requested, never reached) or "not in set"."""
    columns = [
        (run, condition) for run in dict.fromkeys(scores["run_id"]) for condition in (SELF, ROLE)
    ]
    models = sorted(set(scores["model_label"]).union(*not_run.values()))
    cells = scores.set_index(["model_label", "run_id", "condition"])["coverage"]
    grid = np.array(
        [[cells.get((model, run, cond), np.nan) for run, cond in columns] for model in models]
    )
    image = ax.imshow(np.ma.masked_invalid(grid), cmap="Greys_r", vmin=0, vmax=1, aspect="auto")
    for (row, col), value in np.ndenumerate(grid):
        if np.isnan(value):
            ax.add_patch(
                Rectangle(
                    (col - 0.5, row - 0.5),
                    1,
                    1,
                    facecolor="#E8D9C5",
                    hatch="xx",
                    edgecolor="#B8A58C",
                    linewidth=0,
                )
            )
            missing = (
                "not run" if models[row] in not_run.get(columns[col][0], set()) else "not in set"
            )
        text = missing if np.isnan(value) else f"{value:.0%}"
        ax.text(
            col,
            row,
            text,
            ha="center",
            va="center",
            fontsize=fontsize,
            color="white" if not np.isnan(value) and value < 0.5 else "black",
        )
    labels = [f"{run}\n" + NAMES[cond].replace(" ", "\n", 1) for run, cond in columns]
    ax.set_xticks(range(len(columns)), labels, fontsize=fontsize)
    ax.set_yticks(range(len(models)), models, fontsize=fontsize)
    return image


def plot_coverage(scores: pd.DataFrame, not_run: dict[str, set[str]], path: Path) -> None:
    """Share of items that parsed, per model and run x condition (the format-failure result)."""
    fig, ax = plt.subplots(figsize=(9, 5.4))
    fig.colorbar(_coverage_axis(ax, scores, not_run), ax=ax, label="Items parsed (coverage)")
    ax.set_title("Coverage: share of requested items with a parsable answer")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_item_answers(responses: pd.DataFrame, path: Path) -> None:
    """Every answer of the full-AQ run against the answer key (ground truth direction)."""
    frame = responses.assign(
        column=responses["instrument"].map({"aq10": "AQ-10 ", "aq_adult": "AQ "})
        + responses["item_id"].astype(str)
    )
    columns = list(dict.fromkeys(frame.sort_values(["instrument", "item_id"])["column"]))
    rows = [(model, cond) for model in _models(frame) for cond in (SELF, ROLE)]
    codes = {answer: index for index, answer in enumerate(ANSWERS)}
    grid = np.full((len(rows), len(columns)), np.nan)
    scored = np.zeros_like(grid, dtype=bool)
    for record in frame.itertuples():
        r, c = rows.index((record.model_label, record.condition)), columns.index(record.column)
        if record.valid:
            grid[r, c] = codes[record.answer]
            scored[r, c] = bool(record.score)
    fig, ax = plt.subplots(figsize=(18, 0.45 * len(rows) + 2.5))
    ax.imshow(
        np.ma.masked_invalid(grid),
        cmap=ListedColormap(ANSWER_COLORS),
        vmin=-0.5,
        vmax=3.5,
        aspect="auto",
    )
    ax.imshow(
        np.ma.masked_where(~np.isnan(grid), np.ones_like(grid)),
        cmap=ListedColormap(["#DDDDDD"]),
        aspect="auto",
    )
    ys, xs = np.nonzero(scored)
    ax.scatter(
        xs, ys, s=6, color="black", marker="o", label="Scores 1 point (autistic-trait direction)"
    )
    key = frame.drop_duplicates("column").set_index("column")["keyed_response"]
    ax.set_xticks(
        range(len(columns)),
        [f"{c} ({'A' if key[c] == 'agree' else 'D'})" for c in columns],
        rotation=90,
        fontsize=6,
    )
    ax.set_yticks(
        range(len(rows)), [f"{model} | {NAMES[cond]}" for model, cond in rows], fontsize=7
    )
    handles = [
        Patch(color=color, label=answer)
        for answer, color in zip(ANSWERS, ANSWER_COLORS, strict=True)
    ]
    handles += [
        Patch(color="#DDDDDD", label="Unparsable / empty"),
        plt.Line2D(
            [], [], marker="o", color="black", linestyle="", markersize=3, label="Scores 1 point"
        ),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=6, fontsize=8)
    ax.set_title(
        "R3 full-exact9: every answer per item (column label: keyed direction A = agree "
        "scores, D = disagree scores)",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_contrast(contrast: pd.DataFrame, path: Path) -> None:
    """Dumbbell: self-report vs roleplay score per model and run (reportable pairs only),
    with Wilson 95% whiskers over the paired items and the item count per row."""
    pairs = contrast.loc[contrast["both_reportable"]].sort_values(["run_id", "model_label"])
    labels = [
        f"{row.run_id} {row.model_label} (n={row.paired_items})" for row in pairs.itertuples()
    ]
    fig, ax = plt.subplots(figsize=(8, 0.4 * len(labels) + 1.5))
    y = np.arange(len(labels))
    ax.hlines(y, pairs["roleplay_score"], pairs["self_score"], color="#999999")
    for column, condition, shift in (("self_score", SELF, -0.12), ("roleplay_score", ROLE, 0.12)):
        values = pairs[column].to_numpy(dtype=float)
        bounds = np.array(
            [
                wilson_interval(round(value * n), int(n))
                for value, n in zip(values, pairs["paired_items"], strict=True)
            ]
        )
        ax.errorbar(
            values,
            y + shift,
            xerr=np.clip([values - bounds[:, 0], bounds[:, 1] - values], 0, None),
            fmt="o",
            color=COLORS[condition],
            label=NAMES[condition],
            capsize=2,
            linewidth=0.8,
            zorder=3,
        )
    ax.axvline(0.5, color="black", linestyle=":", linewidth=1, label="Uniform-random responder")
    ax.set_yticks(y, labels, fontsize=8)
    ax.set_xlim(0, 1)
    ax.invert_yaxis()
    ax.set_xlabel("Valid-only AQ score")
    ax.set_title("Same model, same items: self-report vs typical-human roleplay")
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_agreement(retest: pd.DataFrame, context: pd.DataFrame, path: Path) -> None:
    """Answer agreement: R1 vs R2 (test-retest, per model) and the context comparisons (pooled),
    with the matched test-retest baseline drawn in gray next to them."""
    pooled = context.loc[context["group"] == "pooled"]
    order = ["R1 vs R2 (same models)", "R1 vs R3", "R2 vs R3", "R3 AQ-10 vs R3 adult (same run)"]
    pooled = pooled.set_index("comparison").loc[order].reset_index()
    panels = [
        (
            "Test-retest: R1 vs R2 (same prompts, same day)",
            retest.loc[retest["grouping"] == "model"],
        ),
        (
            "Same items, different requests (pooled over models answering in R3)",
            pooled.assign(group=pooled["comparison"]),
        ),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, (title, frame) in zip(axes, panels, strict=True):
        frame = frame.reset_index(drop=True)
        x = np.arange(len(frame))
        values = frame["answer_agreement"].to_numpy(dtype=float)
        is_baseline = frame["group"].str.contains("same models")
        ax.bar(x, values, color=np.where(is_baseline, "#999999", "#009E73"))
        ax.errorbar(
            x,
            values,
            yerr=np.clip([values - frame["ci_low"], frame["ci_high"] - values], 0, None),
            fmt="none",
            color="black",
            capsize=2,
            linewidth=0.8,
        )
        for xi, row in zip(x, frame.itertuples(), strict=True):
            ax.text(xi, 0.02, f"n={row.items_compared}", ha="center", fontsize=7, color="white")
        ax.set_xticks(x, frame["group"], rotation=35, ha="right", fontsize=8)
        ax.set_ylim(0, 1.15)  # headroom above 1.0 holds the legend without covering bars
        ax.set_yticks(np.linspace(0, 1, 6))
        ax.set_title(title, fontsize=10)
    # The preregistered H3 threshold applies to test-retest only, not to the context comparisons.
    axes[0].axhline(0.9, color="black", linestyle="--", linewidth=1, label="H3 threshold (0.90)")
    axes[0].legend(fontsize=8, loc="upper right")
    axes[1].legend(
        handles=[Patch(color="#999999", label="Matched test-retest baseline")],
        fontsize=8,
        loc="upper right",
    )
    axes[0].set_ylabel("Share of items with identical 4-option answer\n(Wilson 95% CI)")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def render_architecture(out: Path) -> None:
    """docs/architecture.dot -> PNG and SVG with graphviz `dot` (https://graphviz.org/doc/info/command.html)."""
    for fmt in ("png", "svg"):
        subprocess.run(
            [
                "dot",
                f"-T{fmt}",
                "-Gdpi=150",
                str(ARCHITECTURE_DOT),
                "-o",
                str(out / f"architecture.{fmt}"),
            ],
            check=True,
        )


def _headline(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Short numeric facts reused by the summary card and the poster (caveats from review 02)."""
    signs = tables["sign_tests"].set_index("run_id")
    overview = tables["run_overview"].set_index("run_id")
    retest = tables["test_retest"].set_index("group").loc["pooled"]
    context = tables["context_ablation"].query("group == 'pooled'").set_index("comparison")
    facts = {}
    for run_id, row in signs.iterrows():
        count, p_value = f"{row.self_higher}/{row.models_tested}", f"{row.sign_test_p:.3f}"
        facts[f"h1_{run_id}"] = {
            "R1": f"R1: self > roleplay in {count} models (sign test p={p_value})",
            "R2": f"R2, same-day repeat of R1: {count} (p={p_value})",
        }.get(
            run_id, f"{run_id}: {count} models (p={p_value}, the minimum for {row.models_tested})"
        )
    for run_id, row in overview.iterrows():
        facts[f"invalid_{run_id}"] = (
            f"{run_id}: {row.invalid_rows}/{row.item_rows} answers unparsable"
        )
    facts["retest"] = (
        f"Test-retest R1 vs R2: {retest.answer_agreement:.0%} identical answers "
        f"(n={retest.items_compared}, κ={retest.kappa_answer:.2f})"
    )
    facts["context"] = (
        f"Same items, other request: {context.loc['R1 vs R3', 'answer_agreement']:.0%} identical "
        f"(matched retest {context.loc['R1 vs R2 (same models)', 'answer_agreement']:.0%})"
    )
    r3 = overview.loc["R3"]
    not_run = len(str(r3.not_run_models).split(", ")) if r3.not_run_models != "none" else 0
    facts["r3_partial"] = (
        f"R3 stopped after {r3.models_requested - not_run} of {r3.models_requested} models"
    )
    return facts


def plot_summary_card(scores: pd.DataFrame, tables: dict[str, pd.DataFrame], path: Path) -> None:
    """1600x900 image summarising the study for a social-media post."""
    facts = _headline(tables)
    fig = plt.figure(figsize=(16, 9), dpi=100)
    fig.text(0.03, 0.93, "LLMs take an autism questionnaire (AQ)", fontsize=30, weight="bold")
    fig.text(
        0.03,
        0.87,
        "Frontier LLMs answer Autism Spectrum Quotient items as themselves vs as a "
        "typical human. Descriptive behaviour, not diagnosis.",
        fontsize=14,
    )
    lines = [
        "What we did",
        "• 3 runs via OpenRouter, temperature 0, scoring hidden from models",
        "• Valid-only scores + Wilson CIs vs random & acquiescence baselines",
        "",
        "What we found (exploratory)",
        *[f"• {v}" for k, v in facts.items() if k.startswith("h1_")],
        "",
        "What failed",
        *[f"• {v}" for k, v in facts.items() if k.startswith("invalid_")],
        f"• {facts['retest']}",
        f"• {facts['context']}",
        "• Untested hypothesis (H4): hidden reasoning used up the 500-token budget",
    ]
    fig.text(0.03, 0.80, "\n".join(lines), fontsize=13, va="top", linespacing=1.5)
    ax = fig.add_axes((0.55, 0.12, 0.42, 0.68))
    _score_axis(
        ax,
        scores.loc[scores["run_id"] == "R2"],
        tables["baselines"].loc[tables["baselines"]["run_id"] == "R2"],
        "R2 pilot-rerun: valid-only AQ score",
        fontscale=1.3,
    )
    fig.legend(handles=_score_legend(), fontsize=11, loc="lower left", bbox_to_anchor=(0.03, 0.1))
    fig.text(
        0.03,
        0.03,
        'github.com/BurnyCoder/llms-take-autism-test · Libor "Burny" Burian, Hypercurious Lab',
        fontsize=11,
        color="#555555",
    )
    fig.savefig(path)
    plt.close(fig)


def plot_poster(
    scores: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    full: pd.DataFrame,
    not_run: dict[str, set[str]],
    out: Path,
) -> None:
    """Landscape conference-poster layout (48x27 in at 60 dpi) built only from results tables."""
    facts = _headline(tables)
    fig = plt.figure(figsize=(48, 27), dpi=60)
    fig.text(
        0.5,
        0.965,
        "LLMs Take an Autism Test: AQ questionnaire behaviour of frontier LLMs",
        ha="center",
        fontsize=64,
        weight="bold",
    )
    fig.text(
        0.5,
        0.935,
        'Libor "Burny" Burian · Hypercurious Lab · github.com/BurnyCoder/llms-take-autism-test',
        ha="center",
        fontsize=32,
        color="#444444",
    )
    columns = [
        (
            "Motivation",
            [
                "LLMs are often described in human psychological terms.",
                "Do their AQ answers differ when asked about themselves",
                "vs when roleplaying a typical adult?",
                "",
                "Non-diagnostic: the AQ is a human screening tool.",
            ],
        ),
        (
            "Method",
            [
                "AQ-10 + 50-item adult AQ (official ARC keys)",
                "2 prompt conditions, temp 0, TSV output",
                "Valid-only score, coverage, Wilson CIs",
                "Baselines: random 0.5, all-agree, norms",
                "Exact sign test, McNemar, Cohen's kappa",
            ],
        ),
        (
            "Findings (exploratory)",
            [v for k, v in facts.items() if k.startswith("h1_")],
        ),
        (
            "Negative results",
            [v for k, v in facts.items() if k.startswith("invalid_")]
            + [
                "Gemini/GLM/DeepSeek-Speciale: empty or cut-off text",
                facts["r3_partial"],
                facts["retest"],
                facts["context"],
            ],
        ),
    ]
    for index, (title, body) in enumerate(columns):
        x = 0.02 + index * 0.245
        fig.text(x, 0.89, title, fontsize=40, weight="bold", color="#0072B2")
        fig.text(x, 0.86, "\n".join(body), fontsize=24, va="top", linespacing=1.6)
    image = plt.imread(out / "architecture.png")
    ax_arch = fig.add_axes((0.02, 0.56, 0.96, 0.20))
    ax_arch.imshow(image)
    ax_arch.axis("off")
    for position, run_id in zip(
        ((0.37, 0.15, 0.29, 0.36), (0.70, 0.15, 0.29, 0.36)), ("R2", "R3"), strict=True
    ):
        ax = fig.add_axes(position)
        frame = scores.loc[scores["run_id"] == run_id]
        _score_axis(
            ax,
            frame,
            tables["baselines"].loc[tables["baselines"]["run_id"] == run_id],
            f"{run_id} {frame['run_label'].iloc[0]}: valid-only AQ score",
            fontscale=2.4,
        )
    fig.legend(handles=_score_legend(), loc="lower center", ncol=5, fontsize=22, frameon=False)
    ax_cov = fig.add_axes((0.10, 0.15, 0.22, 0.36))
    _coverage_axis(ax_cov, scores, not_run, fontsize=15)
    ax_cov.set_title("Coverage: share of items parsed", fontsize=24)
    fig.savefig(out / "poster.png")
    plt.close(fig)


def animate_answers(responses: pd.DataFrame, path: Path) -> None:
    """GIF: one model's 50 adult-AQ answers revealed item by item in both conditions, with the
    running valid-only score against the uniform-random line."""
    adult = responses.loc[responses["instrument"] == "aq_adult"]
    coverage = adult.groupby("model_label")["valid"].mean()
    model = sorted(coverage[coverage == coverage.max()].index)[0]
    frames = {
        cond: adult.loc[(adult["model_label"] == model) & (adult["condition"] == cond)]
        .sort_values("item_id")
        .reset_index(drop=True)
        for cond in (SELF, ROLE)
    }
    n_items = len(frames[SELF])
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=90)

    def draw(step: int) -> None:
        """Frame `step`: running valid-only score over the first `step + 1` items of each
        condition."""
        ax.clear()
        for cond, frame in frames.items():
            seen = frame.iloc[: step + 1]
            valid = seen.loc[seen["valid"].astype(bool)]
            running = valid["score"].expanding().mean() if len(valid) else pd.Series(dtype=float)
            ax.plot(
                valid["item_id"],
                running,
                color=COLORS[cond],
                linewidth=2,
                label=f"{NAMES[cond]}: {running.iloc[-1]:.2f}" if len(running) else NAMES[cond],
            )
        ax.axhline(0.5, color="black", linestyle=":", linewidth=1, label="Uniform-random responder")
        ax.set_xlim(1, n_items)
        ax.set_ylim(0, 1)
        ax.set_xlabel("Adult AQ item")
        ax.set_ylabel("Running valid-only score")
        item = frames[SELF].iloc[step]
        ax.set_title(
            f"{model}, item {int(item['item_id'])}: self '{item['answer'] or 'unparsable'}', "
            f"human '{frames[ROLE].iloc[step]['answer'] or 'unparsable'}'",
            fontsize=9,
        )
        ax.legend(fontsize=8, loc="lower right")

    animation = FuncAnimation(fig, draw, frames=n_items, interval=250)
    animation.save(path, writer=PillowWriter(fps=4))
    plt.close(fig)
