"""Fill marker-delimited blocks in Markdown files with content computed from results files.

Global context: README.md, docs/ and reports/ quote numbers only inside blocks of the form

    <!-- BEGIN GENERATED:name -->
    ...replaced on every `llms-take-autism-test reproduce`...
    <!-- END GENERATED:name -->

so every number in them comes from a script that reads results/ (no hand-typed numbers).
Text outside the markers is never touched.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from pathlib import Path

import pandas as pd

BLOCK_PATTERN = re.compile(
    r"(<!-- BEGIN GENERATED:(?P<name>[\w-]+) -->\n)(?P<body>.*?)(<!-- END GENERATED:(?P=name) -->)",
    re.DOTALL,
)


def replace_blocks(text: str, blocks: Mapping[str, str]) -> tuple[str, list[str]]:
    """Replace the body of every known block; return new text and names of unknown blocks."""
    unknown: list[str] = []

    def _swap(match: re.Match[str]) -> str:
        """Keep both markers and replace only the text between them; record unknown names."""
        name = match.group("name")
        if name not in blocks:
            unknown.append(name)
            return match.group(0)
        return f"{match.group(1)}{blocks[name].rstrip()}\n{match.group(4)}"

    return BLOCK_PATTERN.sub(_swap, text), unknown


def update_file(path: Path, blocks: Mapping[str, str]) -> list[str]:
    """Rewrite one file's blocks in place; returns unknown block names (left unchanged)."""
    text = path.read_text(encoding="utf-8")
    new_text, unknown = replace_blocks(text, blocks)
    if new_text != text:
        path.write_text(new_text, encoding="utf-8")
    return unknown


def markdown_table(
    frame: pd.DataFrame,
    formats: Mapping[str, Callable[[object], str]] | None = None,
) -> str:
    """GitHub-flavoured Markdown table; `formats` maps column name -> value formatter."""
    formats = formats or {}
    header = "| " + " | ".join(frame.columns) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    lines = [header, rule]
    for _, row in frame.iterrows():
        cells = [formats.get(column, _default)(row[column]) for column in frame.columns]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _default(value: object) -> str:
    """Cell text: floats to two decimals (`–` for NaN); `|` escaped so it cannot split a column."""
    if isinstance(value, float):
        return "–" if pd.isna(value) else f"{value:.2f}"
    return str(value).replace("|", "\\|")
