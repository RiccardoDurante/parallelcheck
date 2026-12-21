"""Gradio web demo for ParallelCheck.

A single-column, student-friendly UI designed to be understood in five
seconds and tried in ten. Keep this file self-contained: the
``parallelcheck`` package must stay free of any web dependency.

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
EXAMPLE_FILE = str(
    REPO_ROOT / "tests" / "fixtures" / "piano_score_satb_two_parts.musicxml"
)

TITLE = "ParallelCheck"
SUBTITLE = "Find parallel fifths and octaves in your harmony exercises"
INTRO = "Upload a 4-voice harmony MusicXML and get a highlighted PDF back."
GITHUB_URL = "https://github.com/RiccardoDurante/parallelcheck"


# ---- Pure analysis helpers (stable API for tests) ------------------------

def analyze(file_path: str | None) -> str:
    """Analyze a MusicXML file and return the plain-text report.

    Stable entry point for tests and scripts — no web dependency.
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
    """Return ``(report, svg_html, pdf_path)`` for programmatic callers.

    Contract: for any parseable file, the SVG and PDF slots are populated
    regardless of whether the score has issues. Only parsing failures or
    a missing renderer backend leave them empty / ``None``.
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
    """Try to render SVG and PDF; return empty / ``None`` when unavailable."""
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
            if tmp_name and Path(tmp_name).exists():
                with contextlib.suppress(OSError):
                    Path(tmp_name).unlink()
            pdf_path = None

    return (svg_html, pdf_path)


def _embed_svg_as_image(svg: str) -> str:
    """Base64 the Verovio SVG into an ``<img>`` tag — one DOM node, robust
    across Gradio builds (inline SVG past ~50 KB is sometimes dropped)."""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        '<div style="overflow-x:auto; max-width:100%; '
        'background:#fff; padding:8px; border-radius:6px;">'
        f'<img alt="Annotated score" '
        f'src="data:image/svg+xml;base64,{b64}" '
        'style="display:block; max-width:100%; height:auto;" />'
        "</div>"
    )


# ---- Web UI helpers ------------------------------------------------------

def _summary_banner(report: str, issue_count: int) -> str:
    """Green "clean" banner, orange "N issues found" banner, or a neutral
    error banner when parsing failed."""
    if report.startswith("Could not parse"):
        return (
            '<div class="pc-banner pc-err">'
            "Could not read that file. Make sure it is a MusicXML score."
            "</div>"
        )
    if issue_count == 0:
        return (
            '<div class="pc-banner pc-ok">'
            "No parallel fifths or octaves found. Well done!"
            "</div>"
        )
    plural = "issue" if issue_count == 1 else "issues"
    return (
        f'<div class="pc-banner pc-warn">'
        f"<strong>{issue_count}</strong> {plural} found"
        "</div>"
    )


def _pdf_as_embed(pdf_path: str | None) -> str:
    """Embed the annotated PDF with a slim custom toolbar on top.

    The toolbar carries:

    - **Open full page** — opens the same data URL in a new tab, where
      the browser's native PDF viewer gives the student every tool (zoom,
      fit, rotate, print, page nav, outline) without us reimplementing
      one.
    - **Download** — saves the PDF locally, same file as the CLI output.

    The browser's own in-iframe PDF toolbar (fit / zoom / page / print /
    download) appears inside the frame itself on Chrome and Edge, so the
    student already has those controls one click away; the top toolbar
    makes the two most common actions obvious.

    A missing PDF collapses to an empty slot.
    """
    if not pdf_path:
        return ""
    data = Path(pdf_path).read_bytes()
    b64 = base64.b64encode(data).decode("ascii")
    name = Path(pdf_path).name
    data_url = f"data:application/pdf;base64,{b64}"
    return (
        '<div class="pc-pdf-wrap">'
        '<div class="pc-pdf-toolbar">'
        '<span class="pc-pdf-label">Annotated score</span>'
        '<div class="pc-pdf-actions">'
        f'<a href="{data_url}" target="_blank" rel="noopener" '
        'class="pc-pdf-action">Open full page</a>'
        f'<a href="{data_url}" download="{name}" '
        'class="pc-pdf-action pc-pdf-action-primary">Download</a>'
        "</div>"
        "</div>"
        f'<iframe src="{data_url}" class="pc-pdf" '
        'title="Highlighted score"></iframe>'
        "</div>"
    )


def _meta_line(file_path: str, score) -> str:
    """Single discreet line above the banner: filename · N bars · N voices."""
    name = Path(file_path).name
    try:
        bars = score.n_measures
        voices = len(score.voices)
        return (
            '<div class="pc-meta">'
            f'<span class="pc-meta-file">{name}</span>'
            f'<span class="pc-meta-dot"> · </span>'
            f'<span>{bars} bar{"s" if bars != 1 else ""}</span>'
            f'<span class="pc-meta-dot"> · </span>'
            f'<span>{voices} voice{"s" if voices != 1 else ""}</span>'
            "</div>"
        )
    except Exception:
        return f'<div class="pc-meta"><span class="pc-meta-file">{name}</span></div>'


def _analyze_for_ui(file_path: str | None):
    """Run the full pipeline and return Gradio updates for the result area.

    Order of returned values matches the ``outputs`` list in
    :func:`build_interface`.
    """
    import gradio as gr  # noqa: PLC0415

    if not file_path:
        return (
            gr.update(visible=False),  # result card
            "",                        # meta line
            "",                        # summary banner
            "",                        # pdf embed (toolbar + iframe)
            "",                        # report text
        )

    report, _svg_html, pdf_path = analyze_full(file_path)
    try:
        score = load_score(file_path)
        issues = find_parallels(score)
        issue_count = len(issues)
        meta_html = _meta_line(file_path, score)
    except Exception:
        issue_count = 0
        meta_html = _meta_line(file_path, None)

    return (
        gr.update(visible=True),
        meta_html,
        _summary_banner(report, issue_count),
        _pdf_as_embed(pdf_path),
        report,
    )


# ---- Gradio interface ----------------------------------------------------

_SYSTEM_FONT = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', "
    "'Segoe UI', Arial, sans-serif"
)

_CSS = f"""
/* Full-page Apple-ish aesthetic: light neutrals, generous spacing, soft
   shadows, pill buttons, no heavy borders. */
body, .gradio-container {{
    background: #FBFBFD !important;
    font-family: {_SYSTEM_FONT} !important;
    color: #1D1D1F !important;
}}
.gradio-container * {{ font-family: {_SYSTEM_FONT} !important; }}

#pc-container {{
    max-width: 980px;
    margin: 0 auto;
    padding: 96px 24px 48px 24px;
}}

#pc-header {{ margin-bottom: 72px; }}
#pc-header h1 {{
    text-align: center;
    font-size: 64px;
    font-weight: 600;
    letter-spacing: -0.02em;
    line-height: 1.05;
    margin: 0 0 20px 0;
    color: #1D1D1F;
}}
#pc-header .pc-subtitle {{
    text-align: center;
    font-size: 24px;
    font-weight: 500;
    letter-spacing: -0.01em;
    color: #1D1D1F;
    margin: 0 0 12px 0;
}}
#pc-header .pc-intro {{
    text-align: center;
    font-size: 18px;
    font-weight: 400;
    line-height: 1.5;
    color: #6E6E73;
    margin: 0 auto;
    max-width: 640px;
}}

/* Upload card */
#pc-upload {{
    background: #F5F5F7;
    border-radius: 20px;
    padding: 40px 32px;
    margin-bottom: 48px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.04);
}}
#pc-upload .file-preview, #pc-upload .upload-container {{ background: transparent !important; }}

/* CTA pill button (Apple blue) */
.pc-cta {{ margin-top: 20px; display: flex; justify-content: center; }}
.pc-cta button {{
    background: #0071E3 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 980px !important;
    padding: 14px 32px !important;
    font-size: 17px !important;
    font-weight: 500 !important;
    letter-spacing: -0.01em !important;
    box-shadow: 0 2px 8px rgba(0,113,227,0.18) !important;
    transition: background 0.15s ease, transform 0.08s ease !important;
}}
.pc-cta button:hover {{ background: #0077ED !important; }}
.pc-cta button:active {{ transform: scale(0.98); }}

/* Result card: the whole post-analysis area lives inside one white
   "document" card. Generous padding, soft shadow, hairline dividers. */
#pc-result {{
    background: #FFFFFF;
    border-radius: 20px;
    padding: 48px 48px 40px 48px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.06);
    margin-bottom: 48px;
}}

/* Meta line: filename · bars · voices, discreet under a short label. */
.pc-meta {{
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #6E6E73;
    margin: 0 0 20px 0;
    text-align: center;
}}
.pc-meta-file {{ color: #1D1D1F; }}
.pc-meta-dot {{ opacity: 0.4; }}

/* Summary banner */
.pc-banner {{
    text-align: center;
    padding: 20px 28px;
    border-radius: 14px;
    font-size: 19px;
    font-weight: 500;
    letter-spacing: -0.01em;
    margin: 0 0 32px 0;
}}
.pc-banner strong {{ font-size: 24px; font-weight: 600; }}
.pc-ok   {{ background: #E8F5E9; color: #1B5E20; }}
.pc-warn {{ background: #FFF4E5; color: #7A4F01; }}
.pc-err  {{ background: #F5F5F7; color: #1D1D1F; }}

/* Hairline divider between card sections. */
.pc-divider {{
    height: 1px;
    background: #D2D2D7;
    margin: 32px 0;
    border: none;
}}

/* PDF viewer: slim toolbar on top, framed iframe below. The toolbar
   gives the student the two obvious actions (open / download); the
   iframe still exposes the browser's own zoom/fit/print/page toolbar. */
.pc-pdf-wrap {{
    border: 1px solid #D2D2D7;
    border-radius: 12px;
    overflow: hidden;
    background: #FFFFFF;
}}
.pc-pdf-toolbar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 16px;
    background: #F5F5F7;
    border-bottom: 1px solid #D2D2D7;
    gap: 16px;
}}
.pc-pdf-label {{
    font-size: 13px;
    font-weight: 500;
    color: #6E6E73;
    letter-spacing: 0.02em;
}}
.pc-pdf-actions {{
    display: flex;
    gap: 8px;
    align-items: center;
}}
.pc-pdf-action {{
    display: inline-flex;
    align-items: center;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 500;
    letter-spacing: -0.01em;
    text-decoration: none !important;
    color: #0071E3;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 980px;
    transition: background 0.15s ease, color 0.15s ease;
}}
.pc-pdf-action:hover {{ background: rgba(0,113,227,0.08); }}
.pc-pdf-action-primary {{
    background: #0071E3;
    color: #FFFFFF !important;
    box-shadow: 0 1px 4px rgba(0,113,227,0.18);
}}
.pc-pdf-action-primary:hover {{ background: #0077ED; }}
.pc-pdf {{
    width: 100%;
    height: 820px;
    border: none;
    background: #FFFFFF;
    display: block;
}}

/* Report accordion: subtle, lives under a divider. */
.pc-accordion {{
    background: transparent !important;
    border: none !important;
    border-top: 1px solid #D2D2D7 !important;
    border-radius: 0 !important;
    padding: 8px 0 0 0 !important;
    margin-top: 32px !important;
}}
.pc-accordion > button, .pc-accordion label {{
    font-size: 15px !important;
    font-weight: 500 !important;
    color: #0071E3 !important;
}}

/* Footer */
.pc-footer {{
    text-align: center;
    margin: 96px 0 24px 0;
    color: #6E6E73;
    font-size: 14px;
    font-weight: 400;
}}
.pc-footer a {{ color: #0071E3; text-decoration: none; }}
.pc-footer a:hover {{ text-decoration: underline; }}

/* Scroll-reveal: blocks fade up as they enter the viewport. Staggered
   delays give the header, upload card and result column the layered feel
   of an Apple product page. */
.pc-reveal {{
    opacity: 0;
    transform: translateY(24px);
    transition:
        opacity 0.8s cubic-bezier(0.2, 0.8, 0.2, 1),
        transform 0.8s cubic-bezier(0.2, 0.8, 0.2, 1);
    will-change: opacity, transform;
}}
.pc-reveal.pc-visible {{ opacity: 1; transform: translateY(0); }}
.pc-delay-1 {{ transition-delay: 0.08s; }}
.pc-delay-2 {{ transition-delay: 0.16s; }}
.pc-delay-3 {{ transition-delay: 0.24s; }}

/* Hero title: tiny parallax-y drift as the user scrolls past it. */
#pc-header h1 {{
    transition: transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1);
}}

/* Respect accessibility preferences. */
@media (prefers-reduced-motion: reduce) {{
    .pc-reveal, #pc-header h1 {{
        opacity: 1 !important;
        transform: none !important;
        transition: none !important;
    }}
}}
"""


_SCROLL_JS = """
<script>
(function () {
    function markVisible(el) { el.classList.add('pc-visible'); }

    function wireReveals() {
        var reveals = document.querySelectorAll('.pc-reveal:not(.pc-wired)');
        if (!reveals.length) return;
        if (!('IntersectionObserver' in window)) {
            reveals.forEach(function (el) { el.classList.add('pc-wired'); markVisible(el); });
            return;
        }
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    markVisible(entry.target);
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
        reveals.forEach(function (el) { el.classList.add('pc-wired'); io.observe(el); });
    }

    function wireParallax() {
        var hero = document.querySelector('#pc-header h1');
        if (!hero || hero.dataset.pcParallax === '1') return;
        hero.dataset.pcParallax = '1';
        var onScroll = function () {
            var y = window.scrollY || 0;
            // Subtle: title drifts up and fades slightly as you scroll past.
            var offset = Math.max(-40, -y * 0.18);
            var opacity = Math.max(0.35, 1 - y / 480);
            hero.style.transform = 'translateY(' + offset + 'px)';
            hero.style.opacity = opacity.toFixed(3);
        };
        window.addEventListener('scroll', onScroll, { passive: true });
        onScroll();
    }

    function run() { wireReveals(); wireParallax(); }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', run);
    } else {
        run();
    }

    // Gradio re-renders parts of the DOM after each interaction; re-wire
    // any freshly added .pc-reveal node without touching the ones already
    // observed (the .pc-wired marker makes this idempotent).
    var mo = new MutationObserver(function () { run(); });
    mo.observe(document.body, { childList: true, subtree: true });
})();
</script>
"""


def _build_theme():
    """Apple-ish neutral theme passed to :meth:`Blocks.launch`.

    The palette and spacing come from the Blocks-level CSS; this theme
    just makes sure the base Gradio widgets (file drop, accordion,
    textboxes) pick up the same neutral surface and the same button
    colour, so the whole page reads as one surface instead of a gradient
    sampler.
    """
    import gradio as gr  # noqa: PLC0415

    return gr.themes.Soft(
        primary_hue="blue",
        neutral_hue="slate",
    ).set(
        body_background_fill="#FBFBFD",
        body_text_color="#1D1D1F",
        background_fill_primary="#FBFBFD",
        background_fill_secondary="#F5F5F7",
        border_color_primary="#D2D2D7",
        button_primary_background_fill="#0071E3",
        button_primary_background_fill_hover="#0077ED",
        button_primary_text_color="#FFFFFF",
        block_background_fill="#F5F5F7",
        block_border_width="0px",
        block_radius="16px",
    )


def build_interface():
    """Build the Gradio Blocks UI. Imported lazily so tests don't need Gradio."""
    import gradio as gr  # noqa: PLC0415

    # Gradio 6 does not execute <script> tags inserted via gr.HTML; the
    # scroll-reveal observer and the tiny hero parallax live in the page
    # <head> instead — injected via launch(head=...), see __main__ below.
    with gr.Blocks(title=TITLE) as demo:
        with gr.Column(elem_id="pc-container"):
            gr.HTML(
                '<div id="pc-header" class="pc-reveal">'
                f"<h1>{TITLE}</h1>"
                f'<div class="pc-subtitle">{SUBTITLE}</div>'
                f'<div class="pc-intro">{INTRO}</div>'
                "</div>"
            )

            with gr.Column(elem_id="pc-upload", elem_classes=["pc-reveal", "pc-delay-1"]):
                file_input = gr.File(
                    label="Your MusicXML file",
                    file_types=[".musicxml", ".xml"],
                    type="filepath",
                )
                with gr.Row(elem_classes=["pc-cta"]):
                    example_btn = gr.Button(
                        "Try with an example",
                        variant="primary",
                    )

            with gr.Column(
                visible=False,
                elem_id="pc-result",
                elem_classes=["pc-reveal", "pc-delay-2"],
            ) as result_col:
                meta_html = gr.HTML()
                summary_html = gr.HTML()
                pdf_embed_html = gr.HTML()
                with gr.Accordion(
                    "Show text report",
                    open=False,
                    elem_classes=["pc-accordion"],
                ):
                    report_code = gr.Code(
                        language=None,
                        interactive=False,
                        show_label=False,
                    )

            gr.HTML(
                '<div class="pc-footer pc-reveal pc-delay-3">Open source · '
                f'<a href="{GITHUB_URL}" target="_blank" rel="noopener">'
                f'{GITHUB_URL.removeprefix("https://")}</a></div>'
            )

        outputs = [
            result_col,
            meta_html,
            summary_html,
            pdf_embed_html,
            report_code,
        ]
        file_input.change(fn=_analyze_for_ui, inputs=file_input, outputs=outputs)
        example_btn.click(
            fn=lambda: _analyze_for_ui(EXAMPLE_FILE),
            inputs=None,
            outputs=outputs,
        )

    return demo


if __name__ == "__main__":
    build_interface().launch(theme=_build_theme(), css=_CSS, head=_SCROLL_JS)
