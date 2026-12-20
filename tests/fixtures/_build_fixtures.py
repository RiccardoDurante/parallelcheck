"""Generate the MusicXML fixtures used by the test suite.

Run once from the repo root:

    python tests/fixtures/_build_fixtures.py

Writes .musicxml files next to this script. Generated files are committed;
this script is only re-run when a fixture needs to change or be added.
"""
from __future__ import annotations

from pathlib import Path

from music21 import meter, note, stream

FIXTURES_DIR = Path(__file__).parent


def _two_voice_score(
    soprano: list[tuple[str, float]],
    bass: list[tuple[str, float]],
    *,
    time_sig: str = "4/4",
    soprano_name: str = "Soprano",
    bass_name: str = "Bass",
) -> stream.Score:
    score = stream.Score()
    for part_name, notes in [(soprano_name, soprano), (bass_name, bass)]:
        part = stream.Part()
        part.partName = part_name
        part.append(meter.TimeSignature(time_sig))
        for pitch_name, ql in notes:
            part.append(note.Note(pitch_name, quarterLength=ql))
        score.insert(0, part)
    return score


def _three_voice_score(
    soprano: list[tuple[str, float]],
    alto: list[tuple[str, float]],
    bass: list[tuple[str, float]],
    *,
    time_sig: str = "4/4",
) -> stream.Score:
    score = stream.Score()
    for part_name, notes in [("Soprano", soprano), ("Alto", alto), ("Bass", bass)]:
        part = stream.Part()
        part.partName = part_name
        part.append(meter.TimeSignature(time_sig))
        for pitch_name, ql in notes:
            part.append(note.Note(pitch_name, quarterLength=ql))
        score.insert(0, part)
    return score


def _write(score: stream.Score, filename: str) -> None:
    path = FIXTURES_DIR / filename
    score.write("musicxml", fp=path)


def main() -> None:
    # 1. Obvious parallel perfect fifths (simple P5).
    _write(
        _two_voice_score(
            soprano=[("G4", 1), ("A4", 1), ("B4", 1), ("C5", 1)],
            bass=[("C4", 1), ("D4", 1), ("E4", 1), ("F4", 1)],
        ),
        "parallel_fifths_basic.musicxml",
    )

    # 2. Obvious parallel perfect octaves.
    _write(
        _two_voice_score(
            soprano=[("C5", 1), ("D5", 1), ("E5", 1), ("F5", 1)],
            bass=[("C4", 1), ("D4", 1), ("E4", 1), ("F4", 1)],
        ),
        "parallel_octaves_basic.musicxml",
    )

    # 3. Clean: moving thirds and sixths, no parallel P5/P8.
    _write(
        _two_voice_score(
            soprano=[("E5", 1), ("F5", 1), ("G5", 1), ("A5", 1)],
            bass=[("G3", 1), ("A3", 1), ("B3", 1), ("C4", 1)],
        ),
        "clean_thirds_sixths.musicxml",
    )

    # 4. Contrary motion — never parallel.
    _write(
        _two_voice_score(
            soprano=[("C5", 1), ("D5", 1), ("E5", 1), ("F5", 1)],
            bass=[("E4", 1), ("D4", 1), ("C4", 1), ("B3", 1)],
        ),
        "contrary_motion.musicxml",
    )

    # 5. Oblique motion — bass stays, soprano moves.
    _write(
        _two_voice_score(
            soprano=[("C5", 1), ("D5", 1), ("E5", 1), ("F5", 1)],
            bass=[("C4", 1), ("C4", 1), ("C4", 1), ("C4", 1)],
        ),
        "oblique_motion.musicxml",
    )

    # 6. Similar motion, different interval sizes — not parallel.
    _write(
        _two_voice_score(
            soprano=[("C5", 1), ("E5", 1), ("G5", 1), ("C6", 1)],
            bass=[("C4", 1), ("D4", 1), ("E4", 1), ("F4", 1)],
        ),
        "similar_motion_no_parallel.musicxml",
    )

    # 7. Compound parallel fifth (P12 -> P12 -> P12).
    _write(
        _two_voice_score(
            soprano=[("G5", 1), ("A5", 1), ("B5", 1)],
            bass=[("C3", 1), ("D3", 1), ("E3", 1)],
        ),
        "parallel_compound_fifths.musicxml",
    )

    # 8. Repeated note in one voice — only one real transition, no parallels.
    _write(
        _two_voice_score(
            soprano=[("E5", 1), ("E5", 1), ("F5", 1), ("G5", 1)],
            bass=[("C4", 1), ("D4", 1), ("D4", 1), ("E4", 1)],
        ),
        "repeated_notes.musicxml",
    )

    # 9. Three voices, parallel octaves between the outer pair only.
    _write(
        _three_voice_score(
            soprano=[("C5", 1), ("D5", 1), ("E5", 1), ("F5", 1)],
            alto=[("E4", 1), ("F4", 1), ("G4", 1), ("A4", 1)],
            bass=[("C4", 1), ("D4", 1), ("E4", 1), ("F4", 1)],
        ),
        "three_voices_outer_octaves.musicxml",
    )

    # 10. d5 -> P5: unequal fifths, NOT forbidden parallels under v0.1 rules.
    #     Deliberately two notes only, so the single transition is d5 -> P5.
    _write(
        _two_voice_score(
            soprano=[("F5", 2), ("E5", 2)],
            bass=[("B3", 2), ("A3", 2)],
        ),
        "d5_to_p5_no_parallel.musicxml",
    )

    # 11. One piece containing both parallel fifths and parallel octaves.
    _write(
        _two_voice_score(
            soprano=[("G4", 1), ("A4", 1), ("A5", 1), ("B5", 1)],
            bass=[("C3", 1), ("D3", 1), ("A3", 1), ("B3", 1)],
        ),
        "mixed_parallels.musicxml",
    )

    # 12. Half-note rhythm: same structural parallel fifths, longer durations
    # so transitions cross the bar line.
    _write(
        _two_voice_score(
            soprano=[("G4", 2), ("A4", 2), ("B4", 2), ("C5", 2)],
            bass=[("C4", 2), ("D4", 2), ("E4", 2), ("F4", 2)],
            time_sig="4/4",
        ),
        "parallel_fifths_half_notes.musicxml",
    )

    print(f"Wrote fixtures to {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
