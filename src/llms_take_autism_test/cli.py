from __future__ import annotations

from typing import Annotated

import typer

from llms_take_autism_test.analysis import analyze_run
from llms_take_autism_test.config import (
    DEFAULT_MODEL_SET,
    DEFAULT_QUESTION_SCOPE,
    DEFAULT_RUN_LABEL,
)
from llms_take_autism_test.paper import build_paper
from llms_take_autism_test.runner import prepare_pipeline, repair_run_from_raw, run_benchmark

app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@app.command()
def prepare(
    force_download: Annotated[bool, typer.Option("--force-download")] = False,
    question_scope: Annotated[str, typer.Option("--question-scope")] = DEFAULT_QUESTION_SCOPE,
    model_set: Annotated[str, typer.Option("--model-set")] = DEFAULT_MODEL_SET,
) -> None:
    prepare_pipeline(
        force_download=force_download,
        question_scope=question_scope,
        model_set=model_set,
    )


@app.command()
def run(
    run_label: Annotated[str, typer.Option("--run-label")] = DEFAULT_RUN_LABEL,
    force_download: Annotated[bool, typer.Option("--force-download")] = False,
    question_scope: Annotated[str, typer.Option("--question-scope")] = DEFAULT_QUESTION_SCOPE,
    model_set: Annotated[str, typer.Option("--model-set")] = DEFAULT_MODEL_SET,
) -> None:
    run_benchmark(
        run_label=run_label,
        force_download=force_download,
        question_scope=question_scope,
        model_set=model_set,
    )


@app.command("analyze")
def analyze_command(
    run_label: Annotated[str, typer.Option("--run-label")] = DEFAULT_RUN_LABEL,
    question_scope: Annotated[str | None, typer.Option("--question-scope")] = None,
    model_set: Annotated[str | None, typer.Option("--model-set")] = None,
) -> None:
    analyze_run(
        run_label=run_label,
        expected_question_scope=question_scope,
        expected_model_set=model_set,
    )


@app.command("build-paper")
def build_paper_command(
    run_label: Annotated[str, typer.Option("--run-label")] = DEFAULT_RUN_LABEL,
    question_scope: Annotated[str | None, typer.Option("--question-scope")] = None,
    model_set: Annotated[str | None, typer.Option("--model-set")] = None,
) -> None:
    build_paper(
        run_label=run_label,
        expected_question_scope=question_scope,
        expected_model_set=model_set,
    )


@app.command("repair-run")
def repair_run_command(
    run_label: Annotated[str, typer.Option("--run-label")] = DEFAULT_RUN_LABEL,
    question_scope: Annotated[str | None, typer.Option("--question-scope")] = None,
    model_set: Annotated[str | None, typer.Option("--model-set")] = None,
) -> None:
    repair_run_from_raw(
        run_label=run_label,
        expected_question_scope=question_scope,
        expected_model_set=model_set,
    )


@app.command()
def all(
    run_label: Annotated[str, typer.Option("--run-label")] = DEFAULT_RUN_LABEL,
    force_download: Annotated[bool, typer.Option("--force-download")] = False,
    question_scope: Annotated[str, typer.Option("--question-scope")] = DEFAULT_QUESTION_SCOPE,
    model_set: Annotated[str, typer.Option("--model-set")] = DEFAULT_MODEL_SET,
) -> None:
    run_benchmark(
        run_label=run_label,
        force_download=force_download,
        question_scope=question_scope,
        model_set=model_set,
    )
    analyze_run(
        run_label=run_label,
        expected_question_scope=question_scope,
        expected_model_set=model_set,
    )
    build_paper(
        run_label=run_label,
        expected_question_scope=question_scope,
        expected_model_set=model_set,
    )


def main() -> None:
    app()
