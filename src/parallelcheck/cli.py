"""Command-line entry point for ``parallelcheck``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import ModuleType

from parallelcheck import __version__
from parallelcheck.detector import ParallelIssue, find_parallels
from parallelcheck.parser import ScoreData, load_score


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns the process exit code."""
    args = _build_argparser().parse_args(argv)

    if not args.file.exists():
        print(f"error: file not found: {args.file}", file=sys.stderr)
        return 2

    score = load_score(args.file)
    issues = find_parallels(score)
    sys.stdout.write(render_report(args.file.name, score, issues))

    if args.svg or args.pdf:
        _handle_graphical_outputs(args.file, issues, args.svg, args.pdf)

    return 1 if issues else 0


def _build_argparser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="parallelcheck",
        description="Detect parallel fifths and octaves in a MusicXML score.",
    )
    parser.add_argument("file", type=Path, help="Path to the MusicXML file to analyze.")
    parser.add_argument(
        "--svg",
        type=Path,
        metavar="OUTPUT.svg",
        help="Also write an annotated SVG of the score (notes in parallels in red).",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        metavar="OUTPUT.pdf",
        help="Also write an annotated PDF of the score.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"parallelcheck {__version__}",
    )
    return parser


def render_report(
    display_name: str,
    score: ScoreData,
    issues: list[ParallelIssue],
) -> str:
    """Render the analysis report as a plain-text string."""
    bars_word = "bar" if score.n_measures == 1 else "bars"
    voices_word = "voice" if len(score.voices) == 1 else "voices"
    lines: list[str] = []
    lines.append(
        f"\nAnalyzing {display_name} "
        f"({score.n_measures} {bars_word}, {len(score.voices)} {voices_word})"
    )

    fifths = [i for i in issues if i.kind == "P5"]
    octaves = [i for i in issues if i.kind == "P8"]

    if fifths:
        lines.append("")
        lines.append(f"PARALLEL FIFTHS ({len(fifths)}):")
        for issue in fifths:
            lines.append("  " + _format_issue(issue))

    if octaves:
        lines.append("")
        lines.append(f"PARALLEL OCTAVES ({len(octaves)}):")
        for issue in octaves:
            lines.append("  " + _format_issue(issue))

    lines.append("")
    if issues:
        plural = "s" if len(issues) != 1 else ""
        lines.append(f"{len(issues)} issue{plural} found.")
    else:
        lines.append("No parallel fifths or octaves found.")

    return "\n".join(lines) + "\n"


def _format_issue(issue: ParallelIssue) -> str:
    return (
        f"m.{issue.measure_from} -> m.{issue.measure_to}   "
        f"{issue.voice_a} {issue.pitch_a_from}->{issue.pitch_a_to}, "
        f"{issue.voice_b} {issue.pitch_b_from}->{issue.pitch_b_to}   "
        f"({issue.interval_from_name} -> {issue.interval_to_name})"
    )


def _load_renderer() -> ModuleType | None:
    """Return the renderer module if importable, else None.

    Isolated here so tests can monkeypatch it to simulate an environment
    without the optional [render] extra installed.
    """
    try:
        from parallelcheck import renderer  # noqa: PLC0415
    except Exception:
        return None
    return renderer


def _handle_graphical_outputs(
    source: Path,
    issues: list[ParallelIssue],
    svg_out: Path | None,
    pdf_out: Path | None,
) -> None:
    renderer = _load_renderer()
    if renderer is None:
        print(
            "warning: renderer backend not available; "
            "install parallelcheck[render] (verovio, cairosvg).",
            file=sys.stderr,
        )
        return

    if svg_out is not None:
        if renderer.svg_available():
            svg_out.write_text(renderer.render_svg(source, issues), encoding="utf-8")
        else:
            print("warning: Verovio renderer unavailable; skipping --svg.", file=sys.stderr)

    if pdf_out is not None:
        if renderer.pdf_available():
            renderer.render_pdf(source, issues, pdf_out)
        else:
            print(
                "warning: cairosvg renderer unavailable "
                "(install Cairo or install parallelcheck[render]); skipping --pdf.",
                file=sys.stderr,
            )


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
