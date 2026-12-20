"""Optional SVG/PDF renderer for annotated scores.

Given a MusicXML file and the list of :class:`ParallelIssue` produced by the
detector, this module highlights the notes involved in each parallel in red
and re-renders the score as SVG (via Verovio) or PDF.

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

PDF backends
------------
Two backends can turn the SVG into PDF: :mod:`cairosvg` is preferred (crisp
output, uses the native Cairo library) and is tried first; it installs
cleanly on every platform but needs a Cairo runtime at execution time,
which is absent on a vanilla Windows host. When cairosvg raises
``OSError`` or ``ImportError``, we fall back to :mod:`svglib` +
:mod:`reportlab`, a pure-Python pipeline with no native dependency. Only
when both are missing does :func:`render_pdf` raise
:class:`RendererUnavailable`.

Optional dependencies
---------------------
``verovio``, ``cairosvg``, ``svglib`` and ``reportlab`` are declared
under the ``[render]`` extra. :func:`svg_available` and
:func:`pdf_available` probe the backends at runtime; callers should check
them before invoking :func:`render_svg` / :func:`render_pdf`, which
otherwise raise :class:`RendererUnavailable`.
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
    """True iff Verovio **and** at least one SVG→PDF backend are usable.

    Checks cairosvg first (preferred, native) and falls back to
    svglib+reportlab (pure Python). On Windows without a Cairo runtime
    the first probe fails but the second usually succeeds.
    """
    return svg_available() and (_cairosvg_usable() or _svglib_usable())


def _cairosvg_usable() -> bool:
    try:
        import cairosvg  # noqa: PLC0415

        cairosvg.svg2pdf(
            bytestring=b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
        )
    except Exception:
        return False
    return True


def _svglib_usable() -> bool:
    try:
        from reportlab.graphics import renderPDF  # noqa: PLC0415, F401
        from svglib.svglib import svg2rlg  # noqa: PLC0415, F401
    except Exception:
        return False
    return True


# ---- Public rendering API -----------------------------------------------

def render_svg(musicxml_path: str | Path, issues: list[ParallelIssue]) -> str:
    """Render ``musicxml_path`` to SVG with issue notes colored red.

    Page layout notes
    -----------------
    Options are in MusicXML "tenths" (1/40 mm by convention, as declared
    by ``<scaling>`` in the file). A4 portrait is therefore
    2100 × 2970 tenths (210 × 297 mm); we use uniform 150-tenth margins
    (~37.5 mm) around the page, which leaves comfortable room for Verovio
    to place part-name labels to the left of the first system.

    ``header: "auto"`` tells Verovio to render ``<work-title>`` or
    ``<movement-title>`` at the top of page 1; :func:`_annotated_musicxml`
    guarantees a usable title (filename stem when none is in the file).

    ``svgViewBox: False`` keeps absolute units and prevents the
    user agent from auto-scaling the SVG — necessary for svglib's PDF
    output to match the on-screen inline SVG.

    Tested against Verovio 6.x (see ``verovio.toolkit().getVersion()``).
    """
    if not svg_available():
        raise RendererUnavailable("Verovio is not installed (pip install parallelcheck[render])")

    import verovio  # noqa: PLC0415

    annotated = _annotated_musicxml(musicxml_path, issues)
    tk = verovio.toolkit()
    tk.setOptions(
        {
            "pageWidth": 2100,
            "pageHeight": 2970,
            "pageMarginTop": 150,
            "pageMarginBottom": 150,
            "pageMarginLeft": 150,
            "pageMarginRight": 150,
            # "encoded" means: use the <credit> elements we inject in the
            # MusicXML exactly as they are; "auto" would let Verovio also
            # draw an autogenerated pgHead and the two can collide.
            "header": "encoded",
            "svgViewBox": False,
        }
    )
    tk.loadData(annotated)
    page_count = tk.getPageCount() or 1
    return "\n".join(tk.renderToSVG(i) for i in range(1, page_count + 1))


def render_pdf(
    musicxml_path: str | Path,
    issues: list[ParallelIssue],
    output_path: str | Path,
) -> Path:
    """Render to PDF, going SVG → cairosvg (preferred) or SVG → svglib.

    Returns the path written. Raises :class:`RendererUnavailable` only
    when Verovio is missing or neither PDF backend is usable.
    """
    if not svg_available():
        raise RendererUnavailable(
            "Verovio is not installed (pip install parallelcheck[render])"
        )

    svg = render_svg(musicxml_path, issues)
    output_path = Path(output_path)

    try:
        _pdf_via_cairosvg(svg, output_path)
        return output_path
    except (OSError, ImportError):
        # cairosvg imported but its native Cairo runtime is missing, or
        # cairosvg itself is not installed. Fall back to the pure-Python
        # svglib + reportlab pipeline.
        pass

    try:
        _pdf_via_svglib(svg, output_path)
        return output_path
    except ImportError as exc:
        raise RendererUnavailable(
            "No PDF backend is usable. Install cairosvg (with a Cairo runtime) "
            "or svglib+reportlab (pip install parallelcheck[render])."
        ) from exc


def _pdf_via_cairosvg(svg: str, output_path: Path) -> None:
    import cairosvg  # noqa: PLC0415

    cairosvg.svg2pdf(bytestring=svg.encode("utf-8"), write_to=str(output_path))


def _pdf_via_svglib(svg: str, output_path: Path) -> None:
    import io  # noqa: PLC0415

    from reportlab.graphics import renderPDF  # noqa: PLC0415
    from svglib.svglib import svg2rlg  # noqa: PLC0415

    drawing = svg2rlg(io.StringIO(svg))
    renderPDF.drawToFile(drawing, str(output_path))


# ---- Internals ----------------------------------------------------------

_PLACEHOLDER_TITLES = {"", "music21 fragment"}


def _annotated_musicxml(musicxml_path: str | Path, issues: list[ParallelIssue]) -> str:
    """Return the MusicXML of the score with issue notes painted red.

    Also ensures the score carries a useful title so Verovio's
    ``header="auto"`` has something human-readable to render. Verovio
    renders ``<movement-title>`` in preference to ``<work-title>``, and
    music21's export fills ``<movement-title>`` with the literal string
    ``"Music21 Fragment"`` whenever no title was set on the stream. We
    therefore treat *both* ``metadata.title`` and
    ``metadata.movementName`` as placeholders when they're empty or set
    to that string, and overwrite both with the file stem — anything
    less and Verovio keeps the music21 placeholder.
    """
    from music21 import converter, metadata, stream  # noqa: PLC0415
    from music21.musicxml import m21ToXml  # noqa: PLC0415

    musicxml_path = Path(musicxml_path)
    parsed = converter.parse(musicxml_path)
    score = parsed if isinstance(parsed, stream.Score) else _wrap_as_score(parsed)

    if score.metadata is None:
        score.metadata = metadata.Metadata()

    existing_title = (score.metadata.title or "").strip().lower()
    existing_movement = (score.metadata.movementName or "").strip().lower()
    if (
        existing_title in _PLACEHOLDER_TITLES
        and existing_movement in _PLACEHOLDER_TITLES
    ):
        score.metadata.title = musicxml_path.stem
        score.metadata.movementName = musicxml_path.stem

    title_for_credit = (
        score.metadata.title
        or score.metadata.movementName
        or musicxml_path.stem
    )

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

    exported = m21ToXml.GeneralObjectExporter(score).parse().decode("utf-8")
    return _inject_centered_title_credit(exported, title_for_credit)


def _inject_centered_title_credit(musicxml: str, title: str) -> str:
    """Inject a ``<credit page="1">`` element with centered title placement.

    music21's exporter writes ``<work-title>``/``<movement-title>`` but no
    ``<credit>``, which leaves the title's page position up to the renderer
    to guess. Verovio's autogenerated pgHead gets the centering nearly
    right but can misplace long titles; an explicit MusicXML credit with
    ``justify="center"`` is both the official way to position titles in
    MusicXML and more robust across Verovio versions.

    Coordinates are in MusicXML "tenths" on a 2100 × 2970 (A4) page:
    ``default-x=1050`` is the page center; ``default-y=2820`` sits 150
    tenths below the top edge, which matches our ``pageMarginTop``.
    """
    from xml.sax.saxutils import escape  # noqa: PLC0415

    safe_title = escape(title)
    credit = (
        '  <credit page="1">\n'
        '    <credit-type>title</credit-type>\n'
        '    <credit-words default-x="1050" default-y="2820" '
        'justify="center" valign="top" font-size="22">'
        f"{safe_title}</credit-words>\n"
        "  </credit>\n"
    )
    needle = "<part-list>"
    if needle not in musicxml:
        return musicxml
    return musicxml.replace(needle, credit + "  " + needle, 1)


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
