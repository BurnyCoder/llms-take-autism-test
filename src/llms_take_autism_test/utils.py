"""Small file, JSON, text and logging helpers shared by every pipeline stage.

Global context: runs write their manifests with `write_json`, their item rows with
`write_jsonl`, and their logs through `configure_logging`. `reproduce` reads the same files
back with `read_json` and `read_jsonl`, so these helpers fix the on-disk formats in
`results/runs/<label>/`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path


def ensure_dir(path: Path) -> Path:
    """Create `path` and its parents if missing (no error if it exists); return it for chaining."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def utc_now_iso() -> str:
    """Current UTC time as ISO 8601 with whole seconds, e.g. `2026-04-12T17:38:00+00:00`."""
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def write_json(path: Path, payload: object) -> None:
    """Write `payload` as indented JSON with a trailing newline; key order is kept as given."""
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def read_json(path: Path) -> object:
    """Parse a UTF-8 JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def write_jsonl(path: Path, rows: Iterable[dict[str, object]]) -> None:
    """Write one JSON object per line (JSON Lines, https://jsonlines.org/), replacing the file."""
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=False) + "\n")


def read_jsonl(path: Path) -> list[dict[str, object]]:
    """Read a JSON Lines file, skipping blank lines."""
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def slugify(value: str) -> str:
    """Lower-case `value` and collapse every run of non-alphanumerics to one hyphen.

    Used for raw-file names, e.g. `ai_self_report` -> `ai-self-report`.
    """
    lowered = value.lower().strip()
    lowered = re.sub(r"[^a-z0-9]+", "-", lowered)  # runs of anything else become one "-"
    return lowered.strip("-")  # no leading or trailing hyphen


def normalize_whitespace(value: str) -> str:
    """Collapse all whitespace runs (spaces, tabs, newlines) to single spaces and trim the ends."""
    return re.sub(r"\s+", " ", value).strip()


def timestamped_log_path(log_dir: Path, name: str) -> Path:
    """logs/<UTC timestamp>-<name>.log, one file per invocation."""
    return log_dir / f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{name}.log"


def configure_logging(*log_paths: Path) -> logging.Logger:
    """Log to the terminal and to every given file, with timestamps, in real time."""
    logger = logging.getLogger("llms_take_autism_test")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    for log_path in log_paths:
        ensure_dir(log_path.parent)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def file_sha256(path: Path) -> str | None:
    """SHA-256 hex digest of a file (hashlib docs: https://docs.python.org/3/library/hashlib.html),
    or None when the file does not exist."""
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
