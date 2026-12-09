"""LLMs Take an Autism Test: a reproducible AQ questionnaire benchmark for LLMs via OpenRouter.

Global context: the console script `llms-take-autism-test` (declared in pyproject.toml) calls
`main`, which dispatches to the subcommands in `cli.py`: `prepare` (sources and prompts), `run`
(OpenRouter requests), `analyze`, `repair-run`, `build-paper`, `all` (run, then reproduce), and
`reproduce` (offline regeneration of every table, figure, generated text block, site data file
and the paper).
"""

from llms_take_autism_test.cli import main

__all__ = ["main"]
