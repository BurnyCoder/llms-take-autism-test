"""One offline command that regenerates every results table, figure and generated text block.

Global context: `llms-take-autism-test reproduce` calls `reproduce()`. It never calls an API:
1. rescore each run from its saved raw completions (runner.rescore_from_raw); runs that already
   have responses.jsonl must match the re-parse exactly, runs without one get it written;
2. per-run summaries (analysis.analyze_run);
3. cross-run tables in results/tables/ (scores + Wilson CIs, baselines, H1/H3/H5 tests,
   context ablation, run overview);
4. figures in results/figures/ (figures.make_all);
5. generated blocks in README.md, docs/ and reports/ (blocks.build_blocks);
6. LaTeX inputs for the paper, and optionally the PDF.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import pandas as pd

from llms_take_autism_test import blocks, figures, paper_inputs, website
from llms_take_autism_test.analysis import analyze_run
from llms_take_autism_test.baselines import human_norm_rows, item_keys, response_free_baselines
from llms_take_autism_test.config import (
    AQ10_ADULT_ITEM_MAP,
    AQ10_INSTRUMENT,
    AQ_ADULT_INSTRUMENT,
    INSTRUMENT_ITEM_COUNTS,
    LOGS_DIR,
    RESULTS_DIR,
    ROOT_DIR,
    RUN_IDS,
    RUNS_DIR,
)
from llms_take_autism_test.generated_blocks import update_file
from llms_take_autism_test.paper import compile_paper
from llms_take_autism_test.runner import error_path, rescore_from_raw
from llms_take_autism_test.stats import (
    add_wilson,
    answer_agreement,
    condition_contrast,
    random_responder_tests,
)
from llms_take_autism_test.utils import (
    configure_logging,
    ensure_dir,
    read_json,
    read_jsonl,
    timestamped_log_path,
    write_json,
    write_jsonl,
)

LOGGER = logging.getLogger("llms_take_autism_test")
TABLES_DIR = RESULTS_DIR / "tables"
FIGURES_DIR = RESULTS_DIR / "figures"
COMPARE_FIELDS = [
    "answer",
    "valid",
    "score",
    "keyed_response",
    "model_label",
    "resolved_model_id",
    "chunk_key",  # absent from R1/R2 rows, which predate chunking
    "raw_completion_file",
    "note",  # compared on parsed rows only: it is the model's own NOTE line there
]
ROW_KEY = ["model_family", "condition", "instrument", "item_id"]


def reproduce(build_pdf: bool = True) -> None:
    """Regenerate every published artefact from the saved runs, offline (the steps in the module
    docstring).

    Writes `results/tables/*.csv`, `results/figures/*`, every generated Markdown block,
    `paper/generated/*`, `site/data/results.json` and, unless `build_pdf=False`, the paper PDF.
    The output is byte-identical across runs; a Markdown file naming an unknown block raises.
    """
    configure_logging(timestamped_log_path(LOGS_DIR, "reproduce"))
    LOGGER.info("Reproducing all tables, figures and generated text offline (no API calls)")
    runs = {label: load_run(label) for label in RUN_IDS}
    tables = build_tables(runs)
    ensure_dir(TABLES_DIR)
    for name, frame in tables.items():
        frame.to_csv(TABLES_DIR / f"{name}.csv", index=False)
        LOGGER.info("Wrote results/tables/%s.csv (%d rows)", name, len(frame))
    figures.make_all(runs, tables, ensure_dir(FIGURES_DIR))
    generated = blocks.build_blocks(runs, tables)
    for path in _block_files():
        unknown = update_file(path, generated)
        if unknown:  # a typo or removed block would otherwise keep stale numbers forever
            raise RuntimeError(f"{path} has unknown generated blocks: {unknown}")
    paper_inputs.write_all(runs, tables)
    website.write_site_data(runs, tables, ROOT_DIR / "site" / "data" / "results.json")
    LOGGER.info("Wrote site/data/results.json for the results website")
    if build_pdf:
        pdf = compile_paper()
        shutil.copy2(pdf, ensure_dir(ROOT_DIR / "reports") / "paper.pdf")
        LOGGER.info("Built paper/paper.pdf and copied it to reports/paper.pdf")
    LOGGER.info("Reproduce finished")


def load_run(label: str) -> dict[str, object]:
    """Rescore a run from raw files, check or write responses.jsonl, then summarise it."""
    run_dir = RUNS_DIR / label
    manifest, rescored = rescore_from_raw(label)
    responses_path = run_dir / "responses.jsonl"
    if responses_path.exists():
        mismatches = compare_rows(read_jsonl(responses_path), rescored)
        if mismatches:
            raise RuntimeError(f"{label}: {len(mismatches)} stored rows differ: {mismatches[:3]}")
        LOGGER.info("%s: re-parse of %d raw rows matches stored responses", label, len(rescored))
    else:
        write_json(run_dir / "run_manifest.json", manifest)
        write_jsonl(responses_path, rescored)
        LOGGER.info("%s: wrote %d rescored rows (no stored responses)", label, len(rescored))
    summaries = analyze_run(label)
    return {
        "label": label,
        "run_id": RUN_IDS[label],
        "manifest": read_json(run_dir / "run_manifest.json"),
        **summaries,
    }


def compare_rows(stored: list[dict], rescored: list[dict]) -> list[tuple]:
    """Rows whose COMPARE_FIELDS (those present in both files) differ."""
    left, right = pd.DataFrame(stored), pd.DataFrame(rescored)
    fields = [field for field in COMPARE_FIELDS if field in left and field in right]
    left, right = _comparable(left, fields), _comparable(right, fields)
    if set(left.index) != set(right.index):
        return [("row sets differ", len(left), len(right))]
    right = right.loc[left.index]
    differs = (left.fillna("") != right.fillna("")).any(axis=1)
    return [(key, left.loc[key].to_dict(), right.loc[key].to_dict()) for key in left.index[differs]]


def build_tables(runs: dict[str, dict]) -> dict[str, pd.DataFrame]:
    """All cross-run tables by name (each becomes `results/tables/<name>.csv`): scores with Wilson
    CIs, totals, baselines, condition contrasts and sign tests, random-responder tests,
    test-retest and context agreement, output failures, and the run overview."""
    tagged = {label: _tag(run) for label, run in runs.items()}
    tables: dict[str, pd.DataFrame] = {
        "scores_by_model_condition": pd.concat(
            [
                add_wilson(run["by_model_condition"]).assign(**tag)
                for run, tag in _pairs(runs, tagged)
            ]
        ),
        "scores_by_model_condition_instrument": pd.concat(
            [
                _with_totals(add_wilson(run["by_model_condition_instrument"])).assign(**tag)
                for run, tag in _pairs(runs, tagged)
            ]
        ),
        "baselines": pd.concat([_baselines(run) for run in runs.values()]),
        "run_overview": pd.DataFrame([_overview(run) for run in runs.values()]),
    }
    contrasts, signs, randoms = [], [], []
    for run, tag in _pairs(runs, tagged):
        contrast, sign = condition_contrast(run["primary_responses"], run["by_model_condition"])
        contrasts.append(contrast.assign(**tag))
        signs.append({**tag, **sign})
        randoms.append(random_responder_tests(run["by_model_condition"]).assign(**tag))
    tables["condition_contrast"] = pd.concat(contrasts)
    tables["sign_tests"] = pd.DataFrame(signs)
    tables["random_responder_tests"] = pd.concat(randoms)
    pilot, rerun, full = (runs[label]["responses"] for label in RUN_IDS)
    tables["test_retest"] = pd.concat(
        [
            answer_agreement(pilot, rerun, by=by).assign(grouping=name)
            for name, by in (("model", ["model_label"]), ("condition", ["condition"]))
        ]
    ).drop_duplicates(subset=["group"])
    tables["context_ablation"] = _context_ablation(pilot, rerun, full)
    tables["output_failures"] = pd.concat([output_failures(run) for run in runs.values()])
    return tables


def _comparable(frame: pd.DataFrame, fields: list[str]) -> pd.DataFrame:
    """`fields` indexed by ROW_KEY; invalid rows' notes are our own labels, so blank them."""
    frame = frame.assign(note=frame["note"].where(frame["valid"].astype(bool), ""))
    return frame.set_index(ROW_KEY)[fields]


def _context_ablation(pilot: pd.DataFrame, rerun: pd.DataFrame, full: pd.DataFrame) -> pd.DataFrame:
    """Same items in different requests, with the controls the review asked for.

    - R1/R2 vs R3: 5-item sampled requests vs the 10-item AQ-10 or 25-item adult chunk.
    - R1 vs R2 restricted to the models in that comparison: the matched test-retest baseline.
    - R3 AQ-10 vs R3 adult: the same 10 items asked twice inside one run (within-run control).
    """
    frames = [
        answer_agreement(first, full, by=["model_label"]).assign(comparison=name)
        for name, first in (("R1 vs R3", pilot), ("R2 vs R3", rerun))
    ]
    matched = full["model_label"].isin(pilot["model_label"]) & full["valid"].astype(bool)
    models = set(full.loc[matched, "model_label"])
    frames.append(
        answer_agreement(
            pilot.loc[pilot["model_label"].isin(models)],
            rerun.loc[rerun["model_label"].isin(models)],
            by=["model_label"],
        ).assign(comparison="R1 vs R2 (same models)")
    )
    aq10 = full.loc[full["instrument"] == AQ10_INSTRUMENT]
    as_adult = aq10.assign(
        instrument=AQ_ADULT_INSTRUMENT, item_id=aq10["item_id"].map(AQ10_ADULT_ITEM_MAP)
    )
    adult = full.loc[full["instrument"] == AQ_ADULT_INSTRUMENT]
    frames.append(
        answer_agreement(as_adult, adult, by=["model_label"]).assign(
            comparison="R3 AQ-10 vs R3 adult (same run)"
        )
    )
    return pd.concat(frames)


def output_failures(run: dict) -> pd.DataFrame:
    """One row per requested chunk: parsed, or why not (API error, empty, unparsable, missing).

    Parsing is all-or-nothing per chunk, so a chunk is either fully parsed or fully invalid.
    R1-R3 predate the API-error sentinel, so their empty files may be API errors or empty
    content; the cause was not logged.
    """
    run_dir = RUNS_DIR / run["label"]
    cells = (
        run["responses"]
        .groupby(
            ["model_label", "condition", "instrument", "chunk_key", "raw_completion_file"],
            as_index=False,
        )
        .agg(items=("item_id", "count"), parsed=("valid", "sum"))
    )
    cells["kind"] = [
        _failure_kind(run_dir / path, parsed == items)
        for path, parsed, items in zip(
            cells["raw_completion_file"], cells["parsed"], cells["items"], strict=True
        )
    ]
    return cells.assign(run_id=run["run_id"], run_label=run["label"])


def _failure_kind(raw_path: Path, parsed: bool) -> str:
    """Why a chunk has no valid answers: `api_error` (error sentinel, no raw file), `missing`,
    `empty` (saved but blank text), or `unparsable` (text broke the TSV contract)."""
    if parsed:
        return "parsed"
    if not raw_path.exists():
        return "api_error" if error_path(raw_path).exists() else "missing"
    if not raw_path.read_text(encoding="utf-8").strip():
        return "empty"
    return "unparsable"


def _tag(run: dict) -> dict[str, str]:
    """Columns that identify a run in every cross-run table (`run_id` R1–R3, `run_label` folder)."""
    return {"run_id": run["run_id"], "run_label": run["label"]}


def _pairs(runs: dict, tagged: dict) -> list[tuple[dict, dict]]:
    """(run, tag) pairs in run order, for building one table per run and concatenating them."""
    return [(runs[label], tagged[label]) for label in runs]


def _with_totals(frame: pd.DataFrame) -> pd.DataFrame:
    """Raw instrument totals, defined only when the full instrument was asked and all parsed."""
    full_length = frame["instrument"].map(INSTRUMENT_ITEM_COUNTS)
    complete = (frame["item_count"] == full_length) & (frame["valid_items"] == full_length)
    return frame.assign(total_if_complete=frame["raw_score"].where(complete))


def _baselines(run: dict) -> pd.DataFrame:
    """Response-free baselines for the run's primary item set, plus each instrument in full runs."""
    scope = run["manifest"].get("question_scope", "sampled")
    primary = item_keys(run["primary_responses"])
    frames = [response_free_baselines(primary, f"{run['run_id']} primary {len(primary)} items")]
    if scope == "full":
        keys = item_keys(run["responses"])
        frames += [  # the adult AQ is the primary item set already; add the AQ-10 separately
            response_free_baselines(group, f"{run['run_id']} {instrument}")
            for instrument, group in keys.groupby("instrument")
            if instrument != AQ_ADULT_INSTRUMENT
        ]
        norms = human_norm_rows(keys.groupby("instrument").size().to_dict())
        if not norms.empty:
            frames.append(norms.assign(scope=run["run_id"] + " " + norms["scope"]))
    return pd.concat(frames).assign(run_id=run["run_id"])


def _overview(run: dict) -> dict[str, object]:
    """One `run_overview` row: date, scope, status, models requested / answered / never reached,
    invalid rows."""
    manifest, responses = run["manifest"], run["responses"]
    requested = manifest.get("requested_model_ids") or [
        model["resolved_id"] for model in manifest["resolved_models"]
    ]
    return {
        "run_id": run["run_id"],
        "run_label": run["label"],
        "created_at": manifest["created_at"],
        "status": manifest.get("status", "complete"),
        "question_scope": manifest.get("question_scope", "sampled"),
        "models_requested": len(requested),
        "models_with_responses": responses["model_label"].nunique(),
        "not_run_models": ", ".join(manifest.get("not_run_models", [])) or "none",
        "item_rows": len(responses),
        "invalid_rows": int((~responses["valid"].astype(bool)).sum()),
    }


def _block_files() -> list:
    """Markdown files whose generated blocks `reproduce` fills: README, AGENTS, docs/, reports/,
    hf/."""
    files = [ROOT_DIR / "README.md", ROOT_DIR / "AGENTS.md"]
    for folder in ("docs", "reports", "hf"):  # hf/README.md is the Hugging Face dataset card
        files += sorted((ROOT_DIR / folder).rglob("*.md")) if (ROOT_DIR / folder).exists() else []
    return files
