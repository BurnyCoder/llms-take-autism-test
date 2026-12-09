import pandas as pd

from llms_take_autism_test.generated_blocks import markdown_table, replace_blocks, update_file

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
