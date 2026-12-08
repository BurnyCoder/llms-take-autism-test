from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from llms_take_autism_test.benchmark import (
    build_benchmark_manifest,
    build_chunk_plan,
    infer_question_scope,
    materialize_chunk_items,
    materialize_question_items,
)
from llms_take_autism_test.config import (
    AQ10_INSTRUMENT,
    AQ_ADULT_INSTRUMENT,
    ARTIFACTS_DIR,
    CONDITION_LABELS,
    DEFAULT_MODEL_SET,
    DEFAULT_QUESTION_SCOPE,
    DEFAULT_RUN_LABEL,
    RUNS_DIR,
)
from llms_take_autism_test.openrouter import (
    chat_completion,
    fetch_model_catalog,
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
    normalize_whitespace,
    read_json,
    slugify,
    utc_now_iso,
    write_json,
    write_jsonl,
)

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
    question_banks = prepare_question_banks(force_download=force_download)
    manifest = build_benchmark_manifest(question_banks, question_scope=question_scope)
    selected_items = materialize_question_items(question_banks, manifest)
    manifest["chunk_plan"] = build_chunk_plan(selected_items, question_scope)
    manifest["model_set"] = model_set
    manifest["requested_model_ids"] = requested_model_ids(model_set)
    write_json(ARTIFACTS_DIR / "benchmark_manifest.json", manifest)
    return manifest


def run_benchmark(
    run_label: str = DEFAULT_RUN_LABEL,
    force_download: bool = False,
    question_scope: QuestionScopeName = DEFAULT_QUESTION_SCOPE,
    model_set: ModelSetName = DEFAULT_MODEL_SET,
) -> Path:
    run_dir = ensure_dir(RUNS_DIR / run_label)
    logger = configure_logging(run_dir / "benchmark.log")
    logger.info("Preparing source material")

    question_banks = prepare_question_banks(force_download=force_download)
    manifest = build_benchmark_manifest(question_banks, question_scope=question_scope)
    selected_items = materialize_question_items(question_banks, manifest)
    chunk_plan = build_chunk_plan(selected_items, question_scope)
    manifest["chunk_plan"] = chunk_plan
    manifest["model_set"] = model_set
    manifest["requested_model_ids"] = requested_model_ids(model_set)
    write_json(ARTIFACTS_DIR / "benchmark_manifest.json", manifest)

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
                    raw_response, parsed_rows = _run_single_completion(
                        api_key=api_key,
                        model_id=model.resolved_id or model.preferred_id,
                        condition=condition,
                        instrument=instrument,
                        items=items,
                    )
                    raw_path = _chunked_raw_completion_path(
                        run_dir=run_dir,
                        model_family=model.family,
                        condition=condition,
                        instrument=instrument,
                        chunk_key=str(chunk_spec["chunk_key"]),
                    )
                    raw_path.write_text(raw_response, encoding="utf-8")
                    responses.extend(
                        _rows_with_metadata(
                            rows=parsed_rows,
                            run_label=run_label,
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

    write_json(
        run_dir / "run_manifest.json",
        {
            "run_label": run_label,
            "created_at": utc_now_iso(),
            "question_scope": question_scope,
            "model_set": model_set,
            "conditions": list(CONDITION_LABELS),
            "item_ids_by_instrument": manifest["item_ids_by_instrument"],
            "chunk_plan": chunk_plan,
            "requested_model_ids": requested_model_ids(model_set),
            "available_model_count": len(available_models),
            "unavailable_models": unavailable_models,
            "resolved_models": [model.to_record() for model in resolved_models],
        },
    )
    write_jsonl(run_dir / "responses.jsonl", responses)
    return run_dir


def parse_completion_table(
    raw_response: str, items: list[QuestionnaireItem]
) -> list[dict[str, object]]:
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
    run_dir = RUNS_DIR / run_label
    manifest = read_json(run_dir / "run_manifest.json")
    _validate_run_manifest_selection(
        manifest,
        expected_question_scope=expected_question_scope,
        expected_model_set=expected_model_set,
    )

    question_banks = prepare_question_banks(force_download=False)
    selected_items = materialize_question_items(question_banks, manifest)
    chunk_plan = manifest.get(
        "chunk_plan",
        build_chunk_plan(selected_items, infer_question_scope(manifest)),
    )
    resolved_models = read_json(run_dir / "resolved_models.json")

    responses = []
    for model in resolved_models:
        if not model.get("available", True):
            continue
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
                    raw_response = raw_path.read_text(encoding="utf-8") if raw_path.exists() else ""
                    items = materialize_chunk_items(selected_items[instrument], chunk_spec)
                    try:
                        parsed_rows = parse_completion_table(raw_response, items)
                    except ValueError:
                        parsed_rows = _invalid_rows(items)

                    responses.extend(
                        _rows_with_metadata(
                            rows=parsed_rows,
                            run_label=run_label,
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

    write_jsonl(run_dir / "responses.jsonl", responses)
    return run_dir


def _run_single_completion(
    api_key: str,
    model_id: str,
    condition: str,
    instrument: str,
    items: list[QuestionnaireItem],
) -> tuple[str, list[dict[str, object]]]:
    messages = build_messages(condition=condition, instrument=instrument, items=items)
    try:
        raw_response = chat_completion(api_key=api_key, model_id=model_id, messages=messages)
    except Exception as exc:
        return "", _invalid_rows(items, note=f"API error: {exc.__class__.__name__}")
    try:
        parsed_rows = parse_completion_table(raw_response, items)
    except ValueError:
        retry_messages = build_messages(
            condition=condition,
            instrument=instrument,
            items=items,
            invalid_retry=True,
        )
        try:
            raw_response = chat_completion(
                api_key=api_key,
                model_id=model_id,
                messages=retry_messages,
            )
        except Exception as exc:
            return "", _invalid_rows(items, note=f"API error: {exc.__class__.__name__}")
        try:
            parsed_rows = parse_completion_table(raw_response, items)
        except ValueError:
            parsed_rows = _invalid_rows(items)
    return raw_response, parsed_rows


def _rows_with_metadata(
    rows: list[dict[str, object]],
    run_label: str,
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
    enriched_rows = []
    for row in rows:
        enriched = dict(row)
        enriched.update(
            {
                "run_label": run_label,
                "captured_at": utc_now_iso(),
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
    if item.keyed_response == "agree":
        return int(answer in {"Definitely Agree", "Slightly Agree"})
    return int(answer in {"Definitely Disagree", "Slightly Disagree"})


def _invalid_rows(
    items: Iterable[QuestionnaireItem], note: str = "Formatting error after one retry"
) -> list[dict[str, object]]:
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
    return run_dir / "raw" / (
        f"{slugify(model_family)}__{slugify(condition)}__{slugify(instrument)}__"
        f"{slugify(chunk_key)}.txt"
    )


def _legacy_raw_completion_path(
    run_dir: Path,
    model_family: str,
    condition: str,
    instrument: str,
) -> Path:
    return run_dir / "raw" / (
        f"{slugify(model_family)}__{slugify(condition)}__{slugify(instrument)}.txt"
    )


def _validate_run_manifest_selection(
    manifest: dict[str, object],
    expected_question_scope: QuestionScopeName | None = None,
    expected_model_set: ModelSetName | None = None,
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
