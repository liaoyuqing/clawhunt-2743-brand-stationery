"""Shared pytest fixtures: import the check module and make sure the kit exists."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

REQUIRED = (
    "out/letterhead_a4_print.pdf",
    "out/envelope_dl_print.pdf",
    "out/envelope_c4_print.pdf",
    "out/letterhead_template.docx",
    "out/sample_letter.docx",
    "out/assets/wordmark-600dpi.png",
)


@pytest.fixture(scope="session")
def root() -> Path:
    """Repository root with the generated artefacts present."""
    if not all((ROOT / name).exists() for name in REQUIRED):
        subprocess.run(
            [sys.executable, str(SCRIPTS / "build_all.py"), "--skip-export"],
            cwd=ROOT,
            check=True,
        )
    return ROOT