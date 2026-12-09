import pandas as pd

from llms_take_autism_test.config import ROOT_DIR
from llms_take_autism_test.generated_blocks import (
    BLOCK_PATTERN,
    markdown_table,
    replace_blocks,
    update_file,
)

TEXT = """# Title
hand-written 1
<!-- BEGIN GENERATED:table -->
old
<!-- END GENERATED:table -->
hand-written 2
<!-- BEGIN GENERATED:other -->
keep
<!-- END GENERATED:other -->
"""


def test_replace_blocks_only_touches_known_blocks() -> None:
    new_text, unknown = replace_blocks(TEXT, {"table": "new\nlines"})

    assert "old" not in new_text
    assert "<!-- BEGIN GENERATED:table -->\nnew\nlines\n<!-- END GENERATED:table -->" in new_text
    assert "keep" in new_text and "hand-written 1" in new_text and "hand-written 2" in new_text
    assert unknown == ["other"]


def test_update_file_is_idempotent(tmp_path) -> None:
    path = tmp_path / "doc.md"
    path.write_text(TEXT, encoding="utf-8")

    update_file(path, {"table": "x"})
    once = path.read_text(encoding="utf-8")
    update_file(path, {"table": "x"})

    assert path.read_text(encoding="utf-8") == once


def test_markdown_table_formats_missing_values() -> None:
    table = markdown_table(pd.DataFrame({"a": ["x|y"], "b": [float("nan")]}))

    assert table.splitlines() == ["| a | b |", "|---|---|", "| x\\|y | – |"]


# README sections whose numbers must come from `reproduce` (review 02, C1). If one is deleted or
# left empty, the README would show stale or no results.
README_BLOCKS = {
    "highlights",
    "eval-summary",
    "scores-side-by-side",
    "full-aq-totals",
    "data-quality",
    "legacy-scores",
    "prompt-example",
    "output-examples",
    "failure-examples",
    "models-table",
    "run-overview",
}


def test_committed_readme_has_every_generated_block_filled() -> None:
    readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    bodies = {match["name"]: match["body"] for match in BLOCK_PATTERN.finditer(readme)}

    assert README_BLOCKS <= set(bodies), README_BLOCKS - set(bodies)
    assert all(bodies[name].strip() for name in README_BLOCKS)


def test_committed_markdown_blocks_are_never_left_empty() -> None:
    files = [ROOT_DIR / "README.md", ROOT_DIR / "AGENTS.md"]
    files += [*(ROOT_DIR / "docs").rglob("*.md"), *(ROOT_DIR / "reports").rglob("*.md")]
    empty = [
        (path.name, match["name"])
        for path in files
        for match in BLOCK_PATTERN.finditer(path.read_text(encoding="utf-8"))
        if not match["body"].strip()
    ]

    assert not empty
