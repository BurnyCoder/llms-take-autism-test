import json

import httpx
import pytest

from llms_take_autism_test.runner import _invalid_rows, parse_completion_table
from llms_take_autism_test.types import QuestionnaireItem


def test_parse_completion_table_accepts_valid_tsv() -> None:
    items = [
        QuestionnaireItem("aq10", 1, "Question 1", "agree"),
        QuestionnaireItem("aq10", 2, "Question 2", "disagree"),
    ]
    raw = "1\tDefinitely Agree\n2\tSlightly Disagree\nNOTE\tShort note\n"

    parsed = parse_completion_table(raw, items)

    assert [row["item_id"] for row in parsed] == [1, 2]
    assert parsed[0]["score"] == 1
    assert parsed[1]["score"] == 1
    assert parsed[0]["note"] == "Short note"


def test_parse_completion_table_accepts_literal_tab_tokens() -> None:
    items = [
        QuestionnaireItem("aq10", 1, "Question 1", "agree"),
        QuestionnaireItem("aq10", 2, "Question 2", "disagree"),
    ]
    raw = "1<TAB>Definitely Agree\n2<TAB>Slightly Disagree\nNOTE<TAB>Short note\n"

    parsed = parse_completion_table(raw, items)

    assert [row["score"] for row in parsed] == [1, 1]


def test_parse_completion_table_rejects_missing_rows() -> None:
    items = [
        QuestionnaireItem("aq10", 1, "Question 1", "agree"),
        QuestionnaireItem("aq10", 2, "Question 2", "disagree"),
    ]
    raw = "1\tDefinitely Agree\nNOTE\tShort note\n"

    try:
        parse_completion_table(raw, items)
    except ValueError as exc:
        assert "expected set" in str(exc)
    else:
        raise AssertionError("Expected parser to reject missing item rows")


def test_invalid_rows_carry_custom_note() -> None:
    items = [QuestionnaireItem("aq10", 1, "Question 1", "agree")]

    rows = _invalid_rows(items, note="API error: RuntimeError")

    assert rows[0]["valid"] is False
    assert rows[0]["note"] == "API error: RuntimeError"


def _two_items() -> list[QuestionnaireItem]:
    return [
        QuestionnaireItem("aq10", 1, "Question 1", "agree"),
        QuestionnaireItem("aq10", 2, "Question 2", "disagree"),
    ]


def test_run_chunk_reuses_existing_valid_raw_file_without_api_call(tmp_path, monkeypatch) -> None:
    from llms_take_autism_test import runner

    raw_path = tmp_path / "raw" / "m__ai-self-report__aq10__all.txt"
    raw_path.parent.mkdir()
    raw_path.write_text("1\tDefinitely Agree\n2\tDefinitely Agree\nNOTE\tok\n", encoding="utf-8")

    def _fail(**_: object) -> None:
        raise AssertionError("API must not be called when a valid raw file exists")

    monkeypatch.setattr(runner, "_run_single_completion", _fail)

    rows = runner._run_chunk(
        api_key="k",
        model_id="m/x",
        condition="ai_self_report",
        instrument="aq10",
        items=_two_items(),
        raw_path=raw_path,
    )

    assert [row["score"] for row in rows] == [1, 0]


def test_run_chunk_calls_api_and_saves_raw_and_metadata(tmp_path, monkeypatch) -> None:
    from llms_take_autism_test import runner

    raw_path = tmp_path / "raw" / "m__ai-self-report__aq10__all.txt"
    raw_path.parent.mkdir()
    monkeypatch.setattr(
        runner,
        "_run_single_completion",
        lambda **_: (
            "1\tSlightly Agree\n2\tSlightly Agree\nNOTE\tok\n",
            runner.parse_completion_table(
                "1\tSlightly Agree\n2\tSlightly Agree\nNOTE\tok\n", _two_items()
            ),
            {"finish_reason": "stop", "usage": {"completion_tokens": 12}},
        ),
    )

    rows = runner._run_chunk(
        api_key="k",
        model_id="m/x",
        condition="ai_self_report",
        instrument="aq10",
        items=_two_items(),
        raw_path=raw_path,
    )

    assert raw_path.read_text(encoding="utf-8").startswith("1\tSlightly Agree")
    meta = json.loads(raw_path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert meta["finish_reason"] == "stop"
    assert [row["valid"] for row in rows] == [True, True]


def _write_partial_run(tmp_path) -> None:
    # A run interrupted after model "a": no run_manifest.json, no responses.jsonl.
    run_dir = tmp_path / "runs" / "partial"
    (run_dir / "raw").mkdir(parents=True)
    resolved = [
        {
            "family": family,
            "vendor": "v",
            "label": family.upper(),
            "preferred_id": f"v/{family}",
            "resolved_id": f"v/{family}",
            "resolved_name": family,
            "context_length": 1,
            "available": True,
            "resolution_error": None,
        }
        for family in ("a", "b")
    ]
    (run_dir / "resolved_models.json").write_text(json.dumps(resolved), encoding="utf-8")
    chunk_plan = {"aq10": [{"chunk_key": "all", "item_ids": [1, 2]}], "aq_adult": []}
    (tmp_path / "benchmark_manifest.json").write_text(
        json.dumps(
            {
                "created_at": "2026-04-12T18:22:18+00:00",
                "question_scope": "full",
                "model_set": "exact_frontier_9",
                "conditions": ["ai_self_report", "typical_human_roleplay"],
                "item_ids_by_instrument": {"aq10": [1, 2], "aq_adult": []},
                "chunk_plan": chunk_plan,
                "requested_model_ids": ["v/a", "v/b"],
            }
        ),
        encoding="utf-8",
    )
    for condition in ("ai-self-report", "typical-human-roleplay"):
        (run_dir / "raw" / f"a__{condition}__aq10__all.txt").write_text(
            "1\tDefinitely Agree\n2\tDefinitely Disagree\nNOTE\tok\n", encoding="utf-8"
        )


def test_repair_reconstructs_partial_manifest_and_skips_models_never_run(
    tmp_path, monkeypatch
) -> None:
    from llms_take_autism_test import runner

    _write_partial_run(tmp_path)
    monkeypatch.setattr(runner, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(
        runner,
        "prepare_question_banks",
        lambda force_download=False: {"aq10": _two_items(), "aq_adult": []},
    )

    run_dir = runner.repair_run_from_raw(
        "partial", expected_question_scope="full", expected_model_set="exact_frontier_9"
    )

    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "partial"
    assert manifest["not_run_models"] == ["v/b"]
    assert manifest["available_model_count"] == 1
    assert "reconstructed_from" in manifest
    responses = [
        json.loads(line)
        for line in (run_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert {row["model_family"] for row in responses} == {"a"}
    assert [row["score"] for row in responses] == [1, 1, 1, 1]
    assert {row["captured_at"] for row in responses} == {"2026-04-12T18:22:18+00:00"}


def test_repair_treats_empty_raw_file_as_invalid_not_missing(tmp_path, monkeypatch) -> None:
    from llms_take_autism_test import runner

    _write_partial_run(tmp_path)
    (tmp_path / "runs" / "partial" / "raw" / "b__ai-self-report__aq10__all.txt").write_text(
        "", encoding="utf-8"
    )
    monkeypatch.setattr(runner, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(
        runner,
        "prepare_question_banks",
        lambda force_download=False: {"aq10": _two_items(), "aq_adult": []},
    )

    run_dir = runner.repair_run_from_raw("partial")

    responses = [
        json.loads(line)
        for line in (run_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    b_rows = [row for row in responses if row["model_family"] == "b"]
    assert len(b_rows) == 4 and not any(row["valid"] for row in b_rows)


def test_parse_completion_table_rejects_duplicate_item_ids() -> None:
    # A reply that answers item 1 twice contradicts itself; the last answer must not win.
    raw = "1\tDefinitely Disagree\n1\tDefinitely Agree\n2\tSlightly Agree\nNOTE\tok\n"

    with pytest.raises(ValueError, match="Duplicate"):
        parse_completion_table(raw, _two_items())


def test_api_error_writes_error_sentinel_not_an_empty_raw_file(tmp_path, monkeypatch) -> None:
    # An API failure is not a model answer: no raw file (so a resume retries it), and an
    # .error.json sentinel that rescoring reports separately from unparsable output.
    from llms_take_autism_test import runner

    raw_path = tmp_path / "m__ai-self-report__aq10__all.txt"

    def _boom(**_: object) -> None:
        raise httpx.ConnectError("down")

    monkeypatch.setattr(runner, "chat_completion", _boom)
    rows = runner._run_chunk(
        api_key="k",
        model_id="m/x",
        condition="ai_self_report",
        instrument="aq10",
        items=_two_items(),
        raw_path=raw_path,
    )

    assert not raw_path.exists()
    error = json.loads(runner.error_path(raw_path).read_text(encoding="utf-8"))
    assert "ConnectError" in error["error"]
    assert {row["valid"] for row in rows} == {False}
    assert rows[0]["note"].startswith("API error")


def test_retry_keeps_the_first_attempt_text(tmp_path, monkeypatch) -> None:
    # Preregistration v2 section 2: both attempts are saved; the first one is primary data.
    from llms_take_autism_test import runner
    from llms_take_autism_test.openrouter import CompletionResult

    outputs = iter(["not tsv at all", "1\tSlightly Agree\n2\tSlightly Agree\nNOTE\tok\n"])
    monkeypatch.setattr(
        runner, "chat_completion", lambda **_: CompletionResult(content=next(outputs))
    )
    raw_path = tmp_path / "m__ai-self-report__aq10__all.txt"
    runner._run_chunk(
        api_key="k",
        model_id="m/x",
        condition="ai_self_report",
        instrument="aq10",
        items=_two_items(),
        raw_path=raw_path,
    )

    assert runner.first_attempt_path(raw_path).read_text(encoding="utf-8") == "not tsv at all"
    meta = json.loads(raw_path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert len(meta["attempts"]) == 2


def test_resume_refuses_different_request_settings(tmp_path) -> None:
    from llms_take_autism_test import runner

    (tmp_path / "run_manifest.json").write_text(
        json.dumps({"request_settings": {"temperature": 0, "max_tokens": 500}}), encoding="utf-8"
    )

    with pytest.raises(RuntimeError, match="request settings"):
        runner.check_resume_settings(tmp_path, {"temperature": 0, "max_tokens": 4096})
    runner.check_resume_settings(tmp_path, {"temperature": 0, "max_tokens": 500})
    runner.check_resume_settings(tmp_path / "fresh", {"temperature": 0, "max_tokens": 4096})
