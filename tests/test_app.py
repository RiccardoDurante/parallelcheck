"""Tests for the Gradio web demo (``app.py``).

Only the pure ``analyze`` function is exercised here; the Gradio Interface
itself is not launched in tests. The web layer must stay out of the
``parallelcheck`` package, so we import it from the repo root.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"


@pytest.fixture(scope="module")
def app_module():
    sys.path.insert(0, str(REPO_ROOT))
    try:
        import app  # noqa: PLC0415
    finally:
        sys.path.pop(0)
    return app


def test_analyze_none_returns_hint(app_module):
    assert "upload" in app_module.analyze(None).lower()


def test_analyze_parallel_fifths_fixture_reports_them(app_module):
    out = app_module.analyze(str(FIXTURES / "parallel_fifths_basic.musicxml"))
    assert "PARALLEL FIFTHS" in out
    assert "issue" in out


def test_analyze_clean_fixture_reports_no_issues(app_module):
    out = app_module.analyze(str(FIXTURES / "clean_thirds_sixths.musicxml"))
    assert "No parallel fifths or octaves found." in out


def test_example_file_exists(app_module):
    example = Path(app_module.EXAMPLE_FILE)
    assert example.exists(), f"preloaded example missing: {example}"
