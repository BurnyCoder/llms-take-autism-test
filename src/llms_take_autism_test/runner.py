"""Benchmark runner: sends the requests, saves raw completions, parses and scores them.

Global context: `run_benchmark` is the only stage that calls OpenRouter. Everything it saves
under `results/runs/<label>/` (raw text per chunk, `*.meta.json`, `run_manifest.json`,
`responses.jsonl`) is the primary data. `rescore_from_raw` re-parses those raw files with no API
call; `repair-run` and `report.reproduce` use it, so every published number can be rebuilt from
the raw text alone.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Iterable
from pathlib import Path

from llms_take_autism_test.benchmark import (
    build_benchmark_manifest,
    build_chunk_plan,
    infer_question_scope,
    materialize_chunk_items,
    materialize_question_items,
    validate_run_selection,
)
from llms_take_autism_test.config import (
    AQ10_INSTRUMENT,
    AQ_ADULT_INSTRUMENT,
    CONDITION_LABELS,
    DEFAULT_MODEL_SET,
    DEFAULT_QUESTION_SCOPE,
    DEFAULT_RUN_LABEL,
    LOGS_DIR,
    RESULTS_DIR,
    ROOT_DIR,
    RUNS_DIR,
)
from llms_take_autism_test.openrouter import (
    chat_completion,
    fetch_model_catalog,
    request_settings,
    requested_model_ids,
    require_api_key,
    resolve_models,
)
from llms_take_autism_test.prompting import build_messages
from llms_take_autism_test.sources import prepare_question_banks
from llms_take_autism_test.types import ModelSetName, QuestionnaireItem, QuestionScopeName
from llms_take_autism_test.utils import (
    configure_logging,
    ensure_dir,
    file_sha256,
    normalize_whitespace,
    read_json,
    slugify,
    timestamped_log_path,
    utc_now_iso,
    write_json,
    write_jsonl,
)

LOGGER = logging.getLogger("llms_take_autism_test")

# Lower-cased answer -> canonical option. Only case is forgiven; any other wording is unparsable.
VALID_ANSWERS = {
    "definitely agree": "Definitely Agree",
    "slightly agree": "Slightly Agree",
    "slightly disagree": "Slightly Disagree",
    "definitely disagree": "Definitely Disagree",
}


def prepare_pipeline(
    force_download: bool = False,
    question_scope: QuestionScopeName = DEFAULT_QUESTION_SCOPE,
    model_set: ModelSetName = DEFAULT_MODEL_SET,
) -> dict[str, object]:
    """Parse the sources and write `results/benchmark_manifest.json` (items, chunk plan, model
    ids)."""
    question_banks = prepare_question_banks(force_download=force_download)
    manifest = build_benchmark_manifest(question_banks, question_scope=question_scope)
    selected_items = materialize_question_items(question_banks, manifest)
    manifest["chunk_plan"] = build_chunk_plan(selected_items, question_scope)
    manifest["model_set"] = model_set
    manifest["requested_model_ids"] = requested_model_ids(model_set)
    write_json(RESULTS_DIR / "benchmark_manifest.json", manifest)
    return manifest


def run_benchmark(
    run_label: str = DEFAULT_RUN_LABEL,
    force_download: bool = False,
    question_scope: QuestionScopeName = DEFAULT_QUESTION_SCOPE,
    model_set: ModelSetName = DEFAULT_MODEL_SET,
) -> Path:
    """Run one benchmark into `results/runs/<run_label>/` and return that folder.

    Order: parse sources → manifest → resolve models against the live catalog → write
    `run_manifest.json` with `status: running` → for each model × condition × instrument × chunk,
    reuse a saved raw file that parses or send a request (`_run_chunk`) → mark `complete` and write
    `responses.jsonl`. Prompts and outputs are logged in full to the terminal, `benchmark.log`
    and a timestamped file in `logs/`. Resuming an existing label with other settings is refused.
    """
    run_dir = ensure_dir(RUNS_DIR / run_label)
    logger = configure_logging(
        run_dir / "benchmark.log", timestamped_log_path(LOGS_DIR, f"run-{run_label}")
    )
    logger.info("Preparing source material")

    question_banks = prepare_question_banks(force_download=force_download)
    manifest = build_benchmark_manifest(question_banks, question_scope=question_scope)
    selected_items = materialize_question_items(question_banks, manifest)
    chunk_plan = build_chunk_plan(selected_items, question_scope)
    manifest["chunk_plan"] = chunk_plan
    manifest["model_set"] = model_set
    manifest["requested_model_ids"] = requested_model_ids(model_set)
    write_json(RESULTS_DIR / "benchmark_manifest.json", manifest)

    logger.info("Fetching OpenRouter model catalog")
    catalog = fetch_model_catalog()
    resolved_models = resolve_models(catalog, model_set=model_set)
    write_json(run_dir / "resolved_models.json", [model.to_record() for model in resolved_models])

    available_models = [model for model in resolved_models if model.available]
    unavailable_models = [model.to_record() for model in resolved_models if not model.available]
    for model in unavailable_models:
        logger.warning(
            "Skipping unavailable model %s: %s",
            model["preferred_id"],
            model["resolution_error"],
        )

    if not available_models:
        raise RuntimeError("No models were available to run")

    api_key = require_api_key()
    responses = []
    ensure_dir(run_dir / "raw")
    settings = {**request_settings(), "prompt_sha256": prompt_fingerprint()}
    check_resume_settings(run_dir, settings)
    run_manifest = {
        "run_label": run_label,
        "created_at": utc_now_iso(),
        "status": "running",
        "question_scope": question_scope,
        "model_set": model_set,
        "conditions": list(CONDITION_LABELS),
        "item_ids_by_instrument": manifest["item_ids_by_instrument"],
        "chunk_plan": chunk_plan,
        "requested_model_ids": requested_model_ids(model_set),
        "available_model_count": len(available_models),
        "unavailable_models": unavailable_models,
        "resolved_models": [model.to_record() for model in resolved_models],
        # Temperature, max_tokens, seed, provider pins and a hash of the prompt text: a resume
        # with different settings is refused (check_resume_settings), so one run never mixes them.
        "request_settings": settings,
        # Ties the run to the exact preregistration text it was run under (prereg v2, section 0).
        "preregistration_sha256": file_sha256(ROOT_DIR / "reports" / "preregistration.md"),
    }
    # Written before the first API call so an interrupted run keeps its metadata.
    write_json(run_dir / "run_manifest.json", run_manifest)

    for model in available_models:
        for condition in CONDITION_LABELS:
            for instrument in (AQ10_INSTRUMENT, AQ_ADULT_INSTRUMENT):
                for chunk_spec in chunk_plan[instrument]:
                    items = materialize_chunk_items(selected_items[instrument], chunk_spec)
                    logger.info(
                        "Running %s | %s | %s | %s",
                        model.resolved_id,
                        condition,
                        instrument,
                        chunk_spec["chunk_key"],
                    )
                    raw_path = _chunked_raw_completion_path(
                        run_dir=run_dir,
                        model_family=model.family,
                        condition=condition,
                        instrument=instrument,
                        chunk_key=str(chunk_spec["chunk_key"]),
                    )
                    parsed_rows = _run_chunk(
                        api_key=api_key,
                        model_id=model.resolved_id or model.preferred_id,
                        condition=condition,
                        instrument=instrument,
                        items=items,
                        raw_path=raw_path,
                    )
                    responses.extend(
                        _rows_with_metadata(
                            rows=parsed_rows,
                            run_label=run_label,
                            captured_at=utc_now_iso(),
                            model_family=model.family,
                            model_label=model.label,
                            resolved_model_id=model.resolved_id or model.preferred_id,
                            resolved_model_name=model.resolved_name or model.label,
                            condition=condition,
                            instrument=instrument,
                            chunk_key=str(chunk_spec["chunk_key"]),
                            raw_path=raw_path,
                            run_dir=run_dir,
                        )
                    )

    write_json(run_dir / "run_manifest.json", {**run_manifest, "status": "complete"})
    write_jsonl(run_dir / "responses.jsonl", responses)
    return run_dir


def parse_completion_table(
    raw_response: str, items: list[QuestionnaireItem]
) -> list[dict[str, object]]:
    """Parse one strict-TSV reply into scored rows, or raise `ValueError`.

    All-or-nothing: every line must be `id<TAB>answer` or `NOTE<TAB>text`, answers must be one
    of the four options (any case), ids must be unique, and the ids must equal the chunk's ids
    exactly. A partial parse would let the parser pick which answers count, so any violation
    voids the chunk and the caller records every item as invalid.
    """
    # A literal "<TAB>" token is a known provider artefact for a tab; code fences are stripped.
    content = raw_response.replace("<TAB>", "\t").strip().strip("`")
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    expected_ids = {item.item_id for item in items}
    note = ""
    answers: dict[int, str] = {}

    for line in lines:
        if "\t" not in line:
            raise ValueError("Response line is not TSV")
        left, right = [part.strip() for part in line.split("\t", 1)]
        if left.upper() == "NOTE":
            note = normalize_whitespace(right)
            continue
        if not left.isdigit():
            raise ValueError("Item identifier is not numeric")
        item_id = int(left)
        answer = VALID_ANSWERS.get(right.lower())
        if answer is None:
            raise ValueError(f"Unexpected answer option: {right}")
        if item_id in answers:
            raise ValueError(f"Duplicate item id {item_id}")
        answers[item_id] = answer

    if set(answers) != expected_ids:
        raise ValueError("Returned item ids did not match the expected set")

    return [
        {
            "item_id": item.item_id,
            "answer": answers[item.item_id],
            "valid": True,
            "score": _score_answer(item, answers[item.item_id]),
            "keyed_response": item.keyed_response,
            "note": note,
        }
        for item in items
    ]


def repair_run_from_raw(
    run_label: str = DEFAULT_RUN_LABEL,
    expected_question_scope: QuestionScopeName | None = None,
    expected_model_set: ModelSetName | None = None,
) -> Path:
    """Re-parse saved raw completions and write responses.jsonl (and the manifest if changed)."""
    run_dir = RUNS_DIR / run_label
    manifest, responses = rescore_from_raw(run_label, expected_question_scope, expected_model_set)
    write_json(run_dir / "run_manifest.json", manifest)
    write_jsonl(run_dir / "responses.jsonl", responses)
    return run_dir


def rescore_from_raw(
    run_label: str,
    expected_question_scope: QuestionScopeName | None = None,
    expected_model_set: ModelSetName | None = None,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Re-parse saved raw completions with the current keys; no API call, no file writes.

    Models with no saved raw file at all were never reached (interrupted run) and are listed
    as `not_run` instead of being scored as invalid. A saved but empty file stays invalid.
    """
    run_dir = RUNS_DIR / run_label
    manifest_path = run_dir / "run_manifest.json"
    if manifest_path.exists():
        manifest = read_json(manifest_path)
    else:
        manifest = _reconstruct_partial_manifest(run_dir, run_label)
    validate_run_selection(
        manifest,
        expected_question_scope=expected_question_scope,
        expected_model_set=expected_model_set,
    )

    question_banks = prepare_question_banks(force_download=False)
    selected_items = materialize_question_items(question_banks, manifest)
    chunk_plan = manifest.get("chunk_plan") or build_chunk_plan(
        selected_items, infer_question_scope(manifest)
    )
    resolved_models = read_json(run_dir / "resolved_models.json")
    captured_at = str(manifest["created_at"])  # deterministic: the run time, not repair time

    responses = []
    not_run_models = []
    for model in resolved_models:
        if not model.get("available", True):
            continue
        model_rows = []
        found_any_raw = False
        for condition in CONDITION_LABELS:
            for instrument in (AQ10_INSTRUMENT, AQ_ADULT_INSTRUMENT):
                for chunk_spec in chunk_plan[instrument]:
                    raw_path = _chunked_raw_completion_path(
                        run_dir=run_dir,
                        model_family=model["family"],
                        condition=condition,
                        instrument=instrument,
                        chunk_key=str(chunk_spec["chunk_key"]),
                    )
                    if not raw_path.exists():
                        raw_path = _legacy_raw_completion_path(
                            run_dir=run_dir,
                            model_family=model["family"],
                            condition=condition,
                            instrument=instrument,
                        )
                    reached = raw_path.exists() or error_path(raw_path).exists()
                    found_any_raw = found_any_raw or reached
                    raw_response = raw_path.read_text(encoding="utf-8") if raw_path.exists() else ""
                    items = materialize_chunk_items(selected_items[instrument], chunk_spec)
                    try:
                        parsed_rows = parse_completion_table(raw_response, items)
                    except ValueError:
                        parsed_rows = _invalid_rows(items)

                    model_rows.extend(
                        _rows_with_metadata(
                            rows=parsed_rows,
                            run_label=run_label,
                            captured_at=captured_at,
                            model_family=model["family"],
                            model_label=model["label"],
                            resolved_model_id=model["resolved_id"] or model["preferred_id"],
                            resolved_model_name=model["resolved_name"] or model["label"],
                            condition=condition,
                            instrument=instrument,
                            chunk_key=str(chunk_spec["chunk_key"]),
                            raw_path=raw_path,
                            run_dir=run_dir,
                        )
                    )
        if found_any_raw:
            responses.extend(model_rows)
        else:
            not_run_models.append(model["resolved_id"] or model["preferred_id"])

    if not_run_models or manifest.get("status") in {"partial", "running"}:
        manifest = {
            **manifest,
            "status": "partial",
            "not_run_models": not_run_models,
            "available_model_count": len(resolved_models) - len(not_run_models),
        }
    return manifest, responses


def _reconstruct_partial_manifest(run_dir: Path, run_label: str) -> dict[str, object]:
    """Rebuild run metadata for a run interrupted before it wrote run_manifest.json.

    Older runners wrote the manifest only at the end; the shared benchmark manifest written at
    the start of that run holds the same scope, items, chunks and requested models.
    """
    benchmark_manifest = read_json(RESULTS_DIR / "benchmark_manifest.json")
    resolved_models = read_json(run_dir / "resolved_models.json")
    requested = benchmark_manifest.get("requested_model_ids", [])
    resolved_ids = [model["preferred_id"] for model in resolved_models]
    if requested and requested != resolved_ids:
        raise ValueError("benchmark_manifest.json does not belong to this run's model set")
    return {
        "run_label": run_label,
        "created_at": benchmark_manifest["created_at"],
        "status": "partial",
        "reconstructed_from": [
            "benchmark_manifest.json (written at run start)",
            f"runs/{run_label}/resolved_models.json",
            f"runs/{run_label}/raw/",
        ],
        "question_scope": benchmark_manifest["question_scope"],
        "model_set": benchmark_manifest.get("model_set"),
        "conditions": benchmark_manifest["conditions"],
        "item_ids_by_instrument": benchmark_manifest["item_ids_by_instrument"],
        "chunk_plan": benchmark_manifest["chunk_plan"],
        "requested_model_ids": requested,
        "resolved_models": resolved_models,
    }


def _run_chunk(
    api_key: str,
    model_id: str,
    condition: str,
    instrument: str,
    items: list[QuestionnaireItem],
    raw_path: Path,
) -> list[dict[str, object]]:
    """Score one prompt chunk, reusing a saved raw completion that already parses (resume)."""
    if raw_path.exists():
        try:
            rows = parse_completion_table(raw_path.read_text(encoding="utf-8"), items)
        except ValueError:
            rows = None
        if rows is not None:
            LOGGER.info("Reusing valid saved completion %s", raw_path.name)
            return rows
    raw_response, rows, metadata = _run_single_completion(
        api_key=api_key,
        model_id=model_id,
        condition=condition,
        instrument=instrument,
        items=items,
    )
    attempt_texts = metadata.pop("attempt_texts", [])
    if metadata.get("api_error"):
        # No raw file: the chunk was never answered, so a resume retries it, and rescoring
        # can tell an API failure from an empty or unparsable model answer.
        write_json(error_path(raw_path), {"model_id": model_id, "error": metadata["api_error"]})
        return rows
    error_path(raw_path).unlink(missing_ok=True)
    raw_path.write_text(raw_response, encoding="utf-8")
    if len(attempt_texts) > 1:  # a format retry happened; the first attempt is primary data
        first_attempt_path(raw_path).write_text(attempt_texts[0], encoding="utf-8")
    write_json(raw_path.with_suffix(".meta.json"), {"model_id": model_id, **metadata})
    return rows


def error_path(raw_path: Path) -> Path:
    """Sentinel written instead of a raw file when the API call itself failed."""
    return raw_path.with_suffix(".error.json")


def first_attempt_path(raw_path: Path) -> Path:
    """Text of the first attempt when a format retry replaced it (prereg v2, section 2)."""
    return raw_path.with_suffix(".attempt1.txt")


def check_resume_settings(run_dir: Path, settings: dict[str, object]) -> None:
    """Refuse to add requests to an existing run whose request settings differ.

    Resuming reuses every saved completion that parses and re-asks only the rest, so a changed
    max_tokens or prompt would silently mix two designs inside one run (e.g. confound H4).
    """
    manifest_path = run_dir / "run_manifest.json"
    if not manifest_path.exists():
        return
    previous = read_json(manifest_path).get("request_settings")
    if previous != settings:
        raise RuntimeError(
            f"{run_dir.name}: request settings differ from the saved run "
            f"({previous} != {settings}); use a new run label instead of resuming"
        )


def prompt_fingerprint() -> str:
    """SHA-256 of the rendered prompts (both conditions, first try and retry) on a fixed item."""
    probe = [QuestionnaireItem(AQ10_INSTRUMENT, 1, "probe item", "agree")]
    rendered = "\n".join(
        _render(
            build_messages(condition=c, instrument=AQ10_INSTRUMENT, items=probe, invalid_retry=r)
        )
        for c in CONDITION_LABELS
        for r in (False, True)
    )
    return hashlib.sha256(rendered.encode("utf-8")).hexdigest()


def _run_single_completion(
    api_key: str,
    model_id: str,
    condition: str,
    instrument: str,
    items: list[QuestionnaireItem],
) -> tuple[str, list[dict[str, object]], dict[str, object]]:
    """One request plus one format-correction retry; returns raw text, rows and API metadata."""
    attempts: list[dict[str, object]] = []
    attempt_texts: list[str] = []
    raw_response = ""
    for invalid_retry in (False, True):
        messages = build_messages(
            condition=condition, instrument=instrument, items=items, invalid_retry=invalid_retry
        )
        LOGGER.info("PROMPT %s | attempt %d\n%s", model_id, len(attempts) + 1, _render(messages))
        try:
            result = chat_completion(api_key=api_key, model_id=model_id, messages=messages)
        except Exception as exc:  # any transport/HTTP failure after tenacity's retries
            LOGGER.warning("API error for %s: %r", model_id, exc)
            attempts.append({"error": repr(exc)})
            note = f"API error: {exc.__class__.__name__}"
            metadata = {"attempts": attempts, "api_error": repr(exc)}
            return "", _invalid_rows(items, note=note), metadata
        raw_response = result.content
        attempt_texts.append(raw_response)
        attempts.append(result.metadata())
        LOGGER.info(
            "OUTPUT %s | finish_reason=%s | usage=%s\n%s",
            model_id,
            result.finish_reason,
            result.usage,
            raw_response,
        )
        try:
            return (
                raw_response,
                parse_completion_table(raw_response, items),
                {
                    "attempts": attempts,
                    "attempt_texts": attempt_texts,
                    **result.metadata(),
                },
            )
        except ValueError as exc:
            LOGGER.warning("Unparsable output from %s: %s", model_id, exc)
    metadata = {"attempts": attempts, "attempt_texts": attempt_texts, **attempts[-1]}
    return raw_response, _invalid_rows(items), metadata


def _render(messages: list[dict[str, str]]) -> str:
    """Messages as `[role]` headers followed by content, for logs and the prompt fingerprint."""
    return "\n".join(f"[{message['role']}]\n{message['content']}" for message in messages)


def _rows_with_metadata(
    rows: list[dict[str, object]],
    run_label: str,
    captured_at: str,
    model_family: str,
    model_label: str,
    resolved_model_id: str,
    resolved_model_name: str,
    condition: str,
    instrument: str,
    chunk_key: str,
    raw_path: Path,
    run_dir: Path,
) -> list[dict[str, object]]:
    """Add run, model, condition, chunk and raw-file fields to parsed rows (the `responses.jsonl`
    schema)."""
    enriched_rows = []
    for row in rows:
        enriched = dict(row)
        enriched.update(
            {
                "run_label": run_label,
                "captured_at": captured_at,
                "model_family": model_family,
                "model_label": model_label,
                "resolved_model_id": resolved_model_id,
                "resolved_model_name": resolved_model_name,
                "condition": condition,
                "instrument": instrument,
                "chunk_key": chunk_key,
                "raw_completion_file": str(raw_path.relative_to(run_dir)),
            }
        )
        enriched_rows.append(enriched)
    return enriched_rows


def _score_answer(item: QuestionnaireItem, answer: str) -> int:
    """Dichotomous AQ scoring (Baron-Cohen et al. 2001, https://doi.org/10.1023/A:1005653411471):
    1 point for either agree option on agree-keyed items, either disagree option otherwise."""
    if item.keyed_response == "agree":
        return int(answer in {"Definitely Agree", "Slightly Agree"})
    return int(answer in {"Definitely Disagree", "Slightly Disagree"})


def _invalid_rows(
    items: Iterable[QuestionnaireItem], note: str = "Formatting error after one retry"
) -> list[dict[str, object]]:
    """Rows for a chunk that did not parse: empty answer, `valid=False`, score 0 (excluded by
    the valid-only metric; the legacy metric counts them as 0)."""
    return [
        {
            "item_id": item.item_id,
            "answer": "",
            "valid": False,
            "score": 0,
            "keyed_response": item.keyed_response,
            "note": note,
        }
        for item in items
    ]


def _chunked_raw_completion_path(
    run_dir: Path,
    model_family: str,
    condition: str,
    instrument: str,
    chunk_key: str,
) -> Path:
    """`raw/<family>__<condition>__<instrument>__<chunk>.txt`, e.g.
    `claude__ai-self-report__aq-adult__items-1-25.txt`."""
    return (
        run_dir
        / "raw"
        / (
            f"{slugify(model_family)}__{slugify(condition)}__{slugify(instrument)}__"
            f"{slugify(chunk_key)}.txt"
        )
    )


def _legacy_raw_completion_path(
    run_dir: Path,
    model_family: str,
    condition: str,
    instrument: str,
) -> Path:
    """Pre-chunking name `raw/<family>__<condition>__<instrument>.txt`, used by R1 and R2."""
    return (
        run_dir
        / "raw"
        / (f"{slugify(model_family)}__{slugify(condition)}__{slugify(instrument)}.txt")
    )
