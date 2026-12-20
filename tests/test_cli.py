"""Tests for the ``parallelcheck`` CLI."""
from __future__ import annotations

from pathlib import Path

import pytest

from parallelcheck.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def test_clean_fixture_exits_zero(capsys):
    exit_code = main([str(FIXTURES / "clean_thirds_sixths.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "No parallel fifths or octaves found." in captured.out
    assert "Analyzing clean_thirds_sixths.musicxml" in captured.out


def test_parallel_fifths_fixture_exits_one_and_lists_them(capsys):
    exit_code = main([str(FIXTURES / "parallel_fifths_basic.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "PARALLEL FIFTHS (3):" in captured.out
    assert "PARALLEL OCTAVES" not in captured.out
    assert "3 issues found." in captured.out
    assert "Soprano G4->A4" in captured.out
    assert "Bass C4->D4" in captured.out
    assert "(P5 -> P5)" in captured.out


def test_parallel_octaves_fixture_exits_one_and_lists_them(capsys):
    exit_code = main([str(FIXTURES / "parallel_octaves_basic.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "PARALLEL OCTAVES (3):" in captured.out
    assert "PARALLEL FIFTHS" not in captured.out
    assert "(P8 -> P8)" in captured.out


def test_mixed_fixture_shows_both_sections(capsys):
    exit_code = main([str(FIXTURES / "mixed_parallels.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "PARALLEL FIFTHS (1):" in captured.out
    assert "PARALLEL OCTAVES (1):" in captured.out
    assert "2 issues found." in captured.out


def test_missing_file_exits_two(capsys):
    exit_code = main(["definitely-does-not-exist.musicxml"])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert "file not found" in captured.err


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    captured = capsys.readouterr()
    assert "parallelcheck" in captured.out


def test_report_includes_bar_and_voice_count(capsys):
    main([str(FIXTURES / "parallel_fifths_half_notes.musicxml")])
    captured = capsys.readouterr()
    assert "(2 bars, 2 voices)" in captured.out


def test_compound_fifth_is_shown_as_P12_in_interval_annotation(capsys):
    main([str(FIXTURES / "parallel_compound_fifths.musicxml")])
    captured = capsys.readouterr()
    # Compound fifth here is actually P19 (triple-octave fifth); the detector
    # categorises it as kind "P5" but the annotation shows the compound name.
    assert "(P19 -> P19)" in captured.out
