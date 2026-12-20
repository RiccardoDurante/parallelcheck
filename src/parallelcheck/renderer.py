"""Optional SVG/PDF renderer for annotated scores.

Given a MusicXML file and the list of :class:`ParallelIssue` produced by the
detector, this module highlights the notes involved in each parallel in red
and re-renders the score as SVG (via Verovio) or PDF (SVG → PDF via cairosvg).

Coloring strategy — "paint the MusicXML, then render"
-----------------------------------------------------
The simplest, format-stable way to get a red note out of Verovio is to mark
the corresponding note red in the MusicXML itself: MusicXML's ``color``
attribute on ``<note>`` is passed straight through to Verovio's SVG output.
We therefore:

1. Re-parse the score with ``music21``.
2. For every issue, find the matching ``Note`` objects in both voices at
   both the *from* and *to* positions and set ``.style.color = "#FF0000"``.
3. Serialize the mutated score to a MusicXML string.
4. Feed that string to Verovio to obtain SVG.

Post-processing the SVG would also work, but Verovio's XML IDs vary between
versions; writing the color in the MusicXML is both more robust and much
less code. Trade-off: we re-parse the file once more instead of reusing
:class:`parallelcheck.parser.ScoreData` — negligible for v0.3's scope.

Optional dependencies
---------------------
``verovio`` (SVG) and ``cairosvg`` (PDF) are declared under the
``[render]`` extra. :func:`svg_available` and :func:`pdf_available` probe
each backend at runtime; callers should check them before invoking
:func:`render_svg` / :func:`render_pdf`, which otherwise raise
:class:`RendererUnavailable`.
"""
from __future__ import annotations

from pathlib import Path

from parallelcheck.detector import ParallelIssue

_RED = "#FF0000"


class RendererUnavailable(RuntimeError):
    """Raised when a renderer backend is requested but not installed."""


# ---- Availability probes -------------------------------------------------

def svg_available() -> bool:
    """True iff Verovio can be imported and a toolkit instantiated."""
    try:
        import verovio  # noqa: PLC0415

        verovio.toolkit()
    except Exception:
        return False
    return True


def pdf_available() -> bool:
    """True iff cairosvg can actually convert an SVG to PDF on this host.

    cairosvg installs cleanly on Windows but needs the native Cairo DLL at
    runtime; the probe runs a one-byte conversion to catch that case.
    """
    try:
        import cairosvg  # noqa: PLC0415

        cairosvg.svg2pdf(
            bytestring=b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
        )
    except Exception:
        return False
    return svg_available()


# ---- Public rendering API -----------------------------------------------

def render_svg(musicxml_path: str | Path, issues: list[ParallelIssue]) -> str:
    """Render ``musicxml_path`` to SVG with issue notes colored red."""
    if not svg_available():
        raise RendererUnavailable("Verovio is not installed (pip install parallelcheck[render])")

    import verovio  # noqa: PLC0415

    annotated = _annotated_musicxml(musicxml_path, issues)
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 2100, "pageHeight": 2970, "scale": 40, "adjustPageHeight": True})
    tk.loadData(annotated)
    page_count = tk.getPageCount() or 1
    return "\n".join(tk.renderToSVG(i) for i in range(1, page_count + 1))


def render_pdf(
    musicxml_path: str | Path,
    issues: list[ParallelIssue],
    output_path: str | Path,
) -> Path:
    """Render to PDF by going through SVG via cairosvg. Returns the path written."""
    if not pdf_available():
        raise RendererUnavailable(
            "cairosvg is not installed or its Cairo backend is missing "
            "(pip install parallelcheck[render])"
        )
    import cairosvg  # noqa: PLC0415

    svg = render_svg(musicxml_path, issues)
    output_path = Path(output_path)
    cairosvg.svg2pdf(bytestring=svg.encode("utf-8"), write_to=str(output_path))
    return output_path


# ---- Internals ----------------------------------------------------------

def _annotated_musicxml(musicxml_path: str | Path, issues: list[ParallelIssue]) -> str:
    """Return the MusicXML of the score with issue notes painted red."""
    from music21 import converter, stream  # noqa: PLC0415
    from music21.musicxml import m21ToXml  # noqa: PLC0415

    parsed = converter.parse(Path(musicxml_path))
    score = parsed if isinstance(parsed, stream.Score) else _wrap_as_score(parsed)

    targets = _targets_by_voice(issues)
    for index, part in enumerate(score.parts):
        voice_name = _part_name(part, index)
        wanted = targets.get(voice_name)
        if not wanted:
            continue
        for note in part.flatten().notes:
            measure = note.measureNumber or 1
            offset = float(note.offset)
            pitch_name = _top_pitch_name(note)
            if (measure, offset, pitch_name) in wanted:
                note.style.color = _RED

    return m21ToXml.GeneralObjectExporter(score).parse().decode("utf-8")


def _wrap_as_score(parsed):
    from music21 import stream  # noqa: PLC0415

    score = stream.Score()
    score.insert(0, parsed)
    return score


def _part_name(part, index: int) -> str:
    name = (part.partName or part.id or f"Voice {index + 1}").strip()
    return name or f"Voice {index + 1}"


def _top_pitch_name(note) -> str:
    if getattr(note, "isChord", False):
        return max(note.pitches, key=lambda p: p.ps).nameWithOctave
    return note.pitch.nameWithOctave


def _targets_by_voice(
    issues: list[ParallelIssue],
) -> dict[str, set[tuple[int, float, str]]]:
    """Index issues by voice → set of (measure, onset, pitch_nameWithOctave) triples."""
    out: dict[str, set[tuple[int, float, str]]] = {}
    for issue in issues:
        out.setdefault(issue.voice_a, set()).update(
            {
                (issue.measure_from, issue.onset_from, issue.pitch_a_from),
                (issue.measure_to, issue.onset_to, issue.pitch_a_to),
            }
        )
        out.setdefault(issue.voice_b, set()).update(
            {
                (issue.measure_from, issue.onset_from, issue.pitch_b_from),
                (issue.measure_to, issue.onset_to, issue.pitch_b_to),
            }
        )
    return out
