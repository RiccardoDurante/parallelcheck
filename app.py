"""Gradio web demo for ParallelCheck.

A minimal single-file web UI, designed to be deployed on HuggingFace Spaces.
It runs the same analysis pipeline as the CLI, shows the plain-text report,
and (when the optional ``[render]`` extra is available) renders the score
as inline SVG with note heads in parallels painted red and offers the same
annotated page as a downloadable PDF.

Run locally::

    pip install -r requirements.txt
    python app.py
"""
from __future__ import annotations

import base64
import contextlib
import tempfile
from pathlib import Path

from parallelcheck.cli import render_report
from parallelcheck.detector import find_parallels
from parallelcheck.parser import load_score

REPO_ROOT = Path(__file__).resolve().parent
EXAMPLE_FILE = str(REPO_ROOT / "tests" / "fixtures" / "parallel_fifths_basic.musicxml")

TITLE = "ParallelCheck"
DESCRIPTION = (
    "Upload a **MusicXML** score and ParallelCheck will report any "
    "**parallel perfect fifths** or **parallel perfect octaves** between "
    "its voices, with the offending notes painted red on the score. "
    "Same engine as the CLI; see the "
    "[repository](https://github.com/riccardodurante/parallelcheck) for details."
)


def analyze(file_path: str | None) -> str:
    """Analyze a MusicXML file and return just the plain-text report.

    Kept as a stable, dependency-free entry point for tests and for anyone
    scripting the demo; see :func:`analyze_full` for the full web response.
    """
    if not file_path:
        return "Please upload a MusicXML file to analyze."

    path = Path(file_path)
    try:
        score = load_score(path)
    except Exception as exc:
        return f"Could not parse {path.name}: {exc}"

    issues = find_parallels(score)
    return render_report(path.name, score, issues)


def analyze_full(file_path: str | None) -> tuple[str, str, str | None]:
    """Return ``(report, svg_html, pdf_path)`` for the Gradio interface.

    Design contract: for any MusicXML file that the detector can parse,
    the SVG and PDF slots must come back populated regardless of whether
    the score contains any issues — the user wants the rendered score
    even as a mere confirmation that the tool read the file.
    ``svg_html`` is only ever empty, and ``pdf_path`` only ever None,
    when the renderer backend is unavailable, when no file was uploaded,
    or when parsing failed (the text report carries that context).
    """
    if not file_path:
        return ("Please upload a MusicXML file to analyze.", "", None)

    path = Path(file_path)
    try:
        score = load_score(path)
    except Exception as exc:
        return (f"Could not parse {path.name}: {exc}", "", None)

    issues = find_parallels(score)
    report = render_report(path.name, score, issues)

    svg_html, pdf_path = _render_outputs(path, issues)
    return (report, svg_html, pdf_path)


def _render_outputs(path: Path, issues) -> tuple[str, str | None]:
    """Try to render SVG and PDF; return empty/None when any backend is absent.

    The ``issues`` list is passed through to the renderer unchanged —
    including when it is empty. An empty list means "no notes to paint
    red" and the score is still drawn in full; nothing in this function
    short-circuits on ``not issues``.
    """
    try:
        from parallelcheck import renderer  # noqa: PLC0415
    except Exception:
        return ("", None)

    svg_html = ""
    if renderer.svg_available():
        try:
            svg_html = _embed_svg_as_image(renderer.render_svg(path, issues))
        except Exception as exc:
            svg_html = f"<p><em>SVG rendering failed: {exc}</em></p>"

    pdf_path: str | None = None
    if renderer.pdf_available():
        tmp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="parallelcheck_", suffix=".pdf", delete=False
            ) as tmp:
                tmp_name = tmp.name
            renderer.render_pdf(path, issues, tmp_name)
            pdf_path = tmp_name
        except Exception:
            # Clean up a half-written temp file if the renderer raised
            # mid-way, so the Gradio temp dir doesn't accumulate junk.
            if tmp_name and Path(tmp_name).exists():
                with contextlib.suppress(OSError):
                    Path(tmp_name).unlink()
            pdf_path = None

    return (svg_html, pdf_path)


def _embed_svg_as_image(svg: str) -> str:
    """Embed the Verovio SVG as a base64 ``<img>`` data URI.

    Inline SVG inside ``gr.HTML`` renders fine for small scores, but for
    a full A4 page the ~50 KB of markup can be ignored or truncated by
    some browsers / Gradio frontend builds (the symptom is "nothing
    shown" when the score has no issues to colour and happens to be a
    longer piece). Encoding the SVG as a data URI inside an ``<img>``
    tag makes the browser treat it as a regular image — one DOM node
    to lay out, no sanitisation surprises — and is rendered reliably
    across Gradio versions.
    """
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        '<div style="overflow-x:auto; max-width:100%; '
        'background:#fff; padding:8px; border-radius:6px;">'
        f'<img alt="Annotated score" '
        f'src="data:image/svg+xml;base64,{b64}" '
        'style="display:block; max-width:100%; height:auto;" />'
        "</div>"
    )


def build_interface():
    """Build the Gradio Interface. Imported lazily so tests don't need Gradio."""
    import gradio as gr  # noqa: PLC0415

    return gr.Interface(
        fn=analyze_full,
        inputs=gr.File(
            label="MusicXML file",
            file_types=[".musicxml", ".xml"],
            type="filepath",
        ),
        outputs=[
            gr.Textbox(label="Report", lines=16),
            gr.HTML(label="Score (notes in parallels in red)"),
            gr.File(label="Download annotated PDF"),
        ],
        examples=[[EXAMPLE_FILE]],
        title=TITLE,
        description=DESCRIPTION,
        flagging_mode="never",
    )


if __name__ == "__main__":
    build_interface().launch()
