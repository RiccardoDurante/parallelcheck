"""Tests for the optional SVG/PDF renderer.

The renderer depends on Verovio (for SVG) and cairosvg (for PDF). Both are
declared as an optional ``[render]`` extra, so these tests are skipped when
the backends are not present on the host.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from parallelcheck.detector import find_parallels
from parallelcheck.parser import load_score

FIXTURES = Path(__file__).parent / "fixtures"

renderer = pytest.importorskip("parallelcheck.renderer")


# ---- SVG tests -----------------------------------------------------------

@pytest.fixture(scope="module")
def svg_backend():
    if not renderer.svg_available():
        pytest.skip("Verovio not available")


def _count_red_notes(svg: str) -> int:
    """Count SVG groups rendered in red.

    Verovio translates a MusicXML ``color="#FF0000"`` on a note into inline
    ``color="#FF0000"`` or ``fill="#FF0000"`` on the generated <g class="note">.
    We match either spelling, case-insensitive.
    """
    note_groups = re.findall(r'<g\b[^>]*class="[^"]*\bnote\b[^"]*"[^>]*>', svg)
    return sum(
        1 for g in note_groups
        if re.search(r'(?:color|fill)\s*=\s*"#(?:ff0000|FF0000)"', g, re.IGNORECASE)
    )


def test_render_svg_colors_three_parallel_fifth_pairs(svg_backend):
    score = load_score(FIXTURES / "parallel_fifths_basic.musicxml")
    issues = find_parallels(score)
    svg = renderer.render_svg(FIXTURES / "parallel_fifths_basic.musicxml", issues)
    assert svg.lstrip().startswith("<"), "expected SVG markup"
    # 3 consecutive parallel fifths involve a run of 4 notes in each voice
    # (G4-A4-B4-C5 and C4-D4-E4-F4 here), so 8 unique note attacks are
    # colored — adjacent pairs share their middle notes.
    assert _count_red_notes(svg) == 8


def test_render_svg_colors_nothing_on_clean_fixture(svg_backend):
    score = load_score(FIXTURES / "clean_thirds_sixths.musicxml")
    issues = find_parallels(score)
    assert issues == []
    svg = renderer.render_svg(FIXTURES / "clean_thirds_sixths.musicxml", issues)
    assert _count_red_notes(svg) == 0


def test_render_svg_piano_score_uses_satb_labels_left_of_first_barline(svg_backend):
    """Regression for the label-overlap bug: a piano-score SATB must render
    with four short labels (S, A, T, B) sitting to the left of the first
    barline — not the full virtual-voice names overlapping the staves."""
    fixture = FIXTURES / "piano_score_satb_two_parts.musicxml"
    score = load_score(fixture)
    issues = find_parallels(score)
    svg = renderer.render_svg(fixture, issues)

    # Every label is short (1 char) for SATB.
    short_labels = {
        t.strip()
        for t in re.findall(r"<tspan[^>]*>([^<]+)</tspan>", svg)
        if 0 < len(t.strip()) < 5
    }
    assert {"S", "A", "T", "B"}.issubset(short_labels), (
        f"expected S/A/T/B labels in SVG, found {short_labels!r}"
    )

    # Every label occurs before the first barline in the SVG source order:
    # Verovio emits labels at the system head and barlines after the first
    # measure, so a label-overlap bug would push label markup past the first
    # <g class="barLine"...> group.
    first_barline = re.search(r'<g\b[^>]*class="[^"]*\bbarLine\b', svg)
    assert first_barline is not None, "expected at least one barLine in the SVG"
    for label in ("S", "A", "T", "B"):
        m = re.search(rf"<tspan[^>]*>{label}</tspan>", svg)
        assert m is not None, f"label {label!r} missing from SVG"
        assert m.start() < first_barline.start(), (
            f"label {label!r} appears after the first barline — it would "
            "overlap the staves"
        )


def test_render_svg_colors_piano_score_virtual_voices(svg_backend):
    """Regression for the chord-aware colouring: when a parallel is reported
    on a virtual ``(top)``/``(bottom)`` voice, the matching pitch *inside*
    the chord must end up red in the SVG — not the whole chord, and not
    nothing at all."""
    fixture = FIXTURES / "piano_score_satb_two_parts.musicxml"
    score = load_score(fixture)
    issues = find_parallels(score)
    assert len(issues) == 3, "fixture must still report the known 1 P5 + 2 P8 budget"
    svg = renderer.render_svg(fixture, issues)
    # 3 issues span 2 contiguous transitions on each of 2 voice pairs.
    # The attacks that get painted are (top): C5 D5 F5 (soprano, 3 notes)
    # and (bottom-of-bass-staff): C3 D3 F3 (bass, 3 notes), plus the
    # T-B pair on m1->m2 (G3, A3 from bass-staff "top", 2 notes). Red-note
    # count is therefore 3 + 3 + 2 = 8.
    assert _count_red_notes(svg) == 8


# ---- PDF tests -----------------------------------------------------------

@pytest.fixture(scope="module")
def pdf_backend():
    if not renderer.pdf_available():
        pytest.skip("no PDF backend available (need cairosvg+Cairo or svglib+reportlab)")


def test_render_pdf_writes_a_nontrivial_pdf(tmp_path, pdf_backend):
    """Whichever backend runs, the produced PDF must look like a real PDF.

    Either cairosvg (preferred, native) or svglib+reportlab (pure Python)
    is enough: on Windows without a Cairo runtime the latter takes over.
    """
    score = load_score(FIXTURES / "parallel_fifths_basic.musicxml")
    issues = find_parallels(score)
    out = tmp_path / "out.pdf"
    renderer.render_pdf(FIXTURES / "parallel_fifths_basic.musicxml", issues, out)
    assert out.exists()
    assert out.read_bytes()[:4] == b"%PDF"
    assert out.stat().st_size > 1024  # a trivially empty PDF would be under 1 KiB


def _pdf_page_count(path) -> int:
    """Count ``/Type /Page`` object headers in a PDF; cheap, no library needed."""
    raw = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page[^s]", raw))


def test_render_pdf_paginates_long_scores(tmp_path, pdf_backend):
    """A 32-bar SATB score doesn't fit on one A4 page — the PDF must
    carry at least two ``/Type /Page`` objects."""
    fixture = FIXTURES / "harmony_4voices_32bars_mixed.musicxml"
    score = load_score(fixture)
    issues = find_parallels(score)
    out = tmp_path / "long.pdf"
    renderer.render_pdf(fixture, issues, out)
    assert out.read_bytes()[:4] == b"%PDF"
    assert _pdf_page_count(out) >= 2, (
        "32-bar SATB score should paginate to at least 2 pages on A4"
    )


# ---- Availability flags are safe to call unconditionally ----------------

def test_availability_flags_are_booleans():
    assert isinstance(renderer.svg_available(), bool)
    assert isinstance(renderer.pdf_available(), bool)
