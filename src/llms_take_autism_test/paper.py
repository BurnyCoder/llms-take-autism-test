"""Compile the LaTeX paper (paper/paper.tex) with latexmk.

Global context: paper.tex uses \\input to load tables and number macros from paper/generated/, which
`reproduce` writes from results/ (paper_inputs.py), so the PDF never contains hand-typed numbers.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from llms_take_autism_test.config import PAPER_DIR


def compile_paper() -> Path:
    """Run latexmk (pdflatex + bibtex as needed) in paper/ and return the PDF path."""
    subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"],
        cwd=PAPER_DIR,
        check=True,
    )
    return PAPER_DIR / "paper.pdf"
