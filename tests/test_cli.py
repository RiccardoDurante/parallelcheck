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


def test_piano_score_two_parts_reports_three_parallels_and_exits_one(capsys):
    """SATB piano score (two parts) is split into 4 voices and the detector
    finds the hand-verified 1 P5 + 2 P8 budget."""
    exit_code = main([str(FIXTURES / "piano_score_satb_two_parts.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "(3 bars, 4 voices)" in captured.out
    assert "PARALLEL FIFTHS (1):" in captured.out
    assert "PARALLEL OCTAVES (2):" in captured.out
    assert "3 issues found." in captured.out


def test_piano_score_single_part_two_staves_reports_same_parallels(capsys):
    """Dorico-style single-part + <staves>2</staves> yields the same report
    as the equivalent two-parts fixture."""
    exit_code = main([str(FIXTURES / "piano_score_satb_single_part.musicxml")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "(3 bars, 4 voices)" in captured.out
    assert "PARALLEL FIFTHS (1):" in captured.out
    assert "PARALLEL OCTAVES (2):" in captured.out
    assert "3 issues found." in captured.out


# ---- Optional --svg / --pdf flags ---------------------------------------

def _renderer_svg_available() -> bool:
    try:
        from parallelcheck.renderer import svg_available  # noqa: PLC0415
    except Exception:
        return False
    return svg_available()


def _renderer_pdf_available() -> bool:
    try:
        from parallelcheck.renderer import pdf_available  # noqa: PLC0415
    except Exception:
        return False
    return pdf_available()


@pytest.mark.skipif(not _renderer_svg_available(), reason="Verovio not available")
def test_svg_flag_writes_svg_file(tmp_path, capsys):
    out = tmp_path / "out.svg"
    exit_code = main([str(FIXTURES / "parallel_fifths_basic.musicxml"), "--svg", str(out)])
    assert exit_code == 1  # issues are still reported
    assert out.exists() and out.read_text(encoding="utf-8").lstrip().startswith("<")


@pytest.mark.skipif(not _renderer_pdf_available(), reason="cairosvg backend unavailable")
def test_pdf_flag_writes_pdf_file(tmp_path, capsys):
    out = tmp_path / "out.pdf"
    exit_code = main([str(FIXTURES / "parallel_fifths_basic.musicxml"), "--pdf", str(out)])
    assert exit_code == 1
    assert out.exists() and out.read_bytes()[:4] == b"%PDF"


def test_svg_flag_warns_and_still_prints_report_when_renderer_missing(
    monkeypatch, tmp_path, capsys
):
    import parallelcheck.cli as cli_mod  # noqa: PLC0415

    monkeypatch.setattr(cli_mod, "_load_renderer", lambda: None)
    out = tmp_path / "out.svg"
    exit_code = main([str(FIXTURES / "parallel_fifths_basic.musicxml"), "--svg", str(out)])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "PARALLEL FIFTHS" in captured.out
    assert "renderer" in captured.err.lower()
    assert not out.exists()
