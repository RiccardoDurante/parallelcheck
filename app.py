"""Gradio web demo for ParallelCheck.

A minimal single-file web UI, designed to be deployed on HuggingFace Spaces.
It calls the exact same analysis pipeline as the CLI and renders the same
plain-text report.

Run locally::

    pip install -r requirements.txt
    python app.py
"""
from __future__ import annotations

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
    "its voices. Same engine as the CLI; see the "
    "[repository](https://github.com/riccardodurante/parallelcheck) for details."
)


def analyze(file_path: str | None) -> str:
    """Analyze a MusicXML file and return a plain-text report.

    ``file_path`` is the path supplied by Gradio's ``File`` component, or
    ``None`` if the user has not uploaded anything yet.
    """
    if not file_path:
        return "Please upload a MusicXML file to analyze."

    path = Path(file_path)
    try:
        score = load_score(path)
    except Exception as exc:  # music21 raises various types on malformed input
        return f"Could not parse {path.name}: {exc}"

    issues = find_parallels(score)
    return render_report(path.name, score, issues)


def build_interface():
    """Build the Gradio Interface. Imported lazily so tests don't need Gradio."""
    import gradio as gr  # noqa: PLC0415

    return gr.Interface(
        fn=analyze,
        inputs=gr.File(
            label="MusicXML file",
            file_types=[".musicxml", ".xml"],
            type="filepath",
        ),
        outputs=gr.Textbox(label="Report", lines=20, show_copy_button=True),
        examples=[[EXAMPLE_FILE]],
        title=TITLE,
        description=DESCRIPTION,
        allow_flagging="never",
    )


if __name__ == "__main__":
    build_interface().launch()
