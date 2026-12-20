"""Command-line entry point for ``parallelcheck``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TextIO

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
    _render_report(args.file, score, issues, sys.stdout)
    return 1 if issues else 0


def _build_argparser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="parallelcheck",
        description="Detect parallel fifths and octaves in a MusicXML score.",
    )
    parser.add_argument("file", type=Path, help="Path to the MusicXML file to analyze.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"parallelcheck {__version__}",
    )
    return parser


def _render_report(
    path: Path,
    score: ScoreData,
    issues: list[ParallelIssue],
    out: TextIO,
) -> None:
    bars_word = "bar" if score.n_measures == 1 else "bars"
    voices_word = "voice" if len(score.voices) == 1 else "voices"
    out.write(
        f"\nAnalyzing {path.name} "
        f"({score.n_measures} {bars_word}, {len(score.voices)} {voices_word})\n"
    )

    fifths = [i for i in issues if i.kind == "P5"]
    octaves = [i for i in issues if i.kind == "P8"]

    if fifths:
        out.write(f"\nPARALLEL FIFTHS ({len(fifths)}):\n")
        for issue in fifths:
            out.write("  " + _format_issue(issue) + "\n")

    if octaves:
        out.write(f"\nPARALLEL OCTAVES ({len(octaves)}):\n")
        for issue in octaves:
            out.write("  " + _format_issue(issue) + "\n")

    if issues:
        plural = "s" if len(issues) != 1 else ""
        out.write(f"\n{len(issues)} issue{plural} found.\n")
    else:
        out.write("\nNo parallel fifths or octaves found.\n")


def _format_issue(issue: ParallelIssue) -> str:
    return (
        f"m.{issue.measure_from} -> m.{issue.measure_to}   "
        f"{issue.voice_a} {issue.pitch_a_from}->{issue.pitch_a_to}, "
        f"{issue.voice_b} {issue.pitch_b_from}->{issue.pitch_b_to}   "
        f"({issue.interval_from_name} -> {issue.interval_to_name})"
    )


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
