"""Generate the MusicXML fixtures used by the test suite.

Run once from the repo root:

    python tests/fixtures/_build_fixtures.py

Writes .musicxml files next to this script. Generated files are committed;
this script is only re-run when a fixture needs to change or be added.
"""
from __future__ import annotations

from pathlib import Path

from music21 import chord, meter, note, stream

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


def _satb_score(
    soprano: list[str],
    alto: list[str],
    tenor: list[str],
    bass: list[str],
    *,
    time_sig: str = "4/4",
) -> stream.Score:
    """Build a SATB score with one chord per measure (whole notes, 4/4)."""
    assert len({len(soprano), len(alto), len(tenor), len(bass)}) == 1, (
        "SATB voices must all have the same number of chords"
    )
    score = stream.Score()
    for part_name, pitches in [
        ("Soprano", soprano),
        ("Alto", alto),
        ("Tenor", tenor),
        ("Bass", bass),
    ]:
        part = stream.Part()
        part.partName = part_name
        part.append(meter.TimeSignature(time_sig))
        for pitch_name in pitches:
            part.append(note.Note(pitch_name, quarterLength=4.0))  # one whole note / bar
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

    _write_satb_fixtures()
    _write_piano_score_fixtures()

    print(f"Wrote fixtures to {FIXTURES_DIR}")


def _piano_score_two_parts(
    treble: list[tuple[str, str]],
    bass: list[tuple[str, str]],
) -> stream.Score:
    """Build a piano-score SATB as two separate parts (Finale/MuseScore style).

    Each part is named "Piano" and contains one 2-note whole-note chord per
    measure. ``treble`` holds (soprano, alto) pairs; ``bass`` holds
    (tenor, bass) pairs.
    """
    assert len(treble) == len(bass), "Treble and bass must have the same bar count"
    score = stream.Score()
    for part_name, pairs in [("Piano", treble), ("Piano", bass)]:
        part = stream.Part()
        part.partName = part_name
        part.append(meter.TimeSignature("4/4"))
        for top, bottom in pairs:
            part.append(chord.Chord([top, bottom], quarterLength=4.0))
        score.insert(0, part)
    return score


def _piano_score_three_note_chords(progression: list[tuple[str, str, str]]) -> stream.Score:
    """Build a single-part piano-score with 3-note whole-note chords.

    Used to exercise the parser's n-slot explosion beyond the SATB case.
    """
    score = stream.Score()
    part = stream.Part()
    part.partName = "Piano"
    part.append(meter.TimeSignature("4/4"))
    for top, mid, bottom in progression:
        part.append(chord.Chord([top, mid, bottom], quarterLength=4.0))
    score.insert(0, part)
    return score


def _write_piano_score_fixtures() -> None:
    """Piano-score SATB (two staves, chords per staff).

    Error budget verified against the actual detector output:

    - `piano_score_satb_two_parts` (3 bars):
        S: C5 D5 F5    A: E4 G4 A4
        T: G3 A3 F3    B: C3 D3 G3
      Note: in m.3 the bass-staff chord is {F3, G3}, so slot-wise the
      "top" of the bass staff is G3 (B) and the "bottom" is F3 (T) —
      a voice crossing. Hence "Piano 2 (bottom)" = C3 D3 F3 and the
      m.2->m.3 P8 is reported on the F3 line, not G3.

      m1->m2  T-B  G3 C3 -> A3 D3   (P5 -> P5)    parallel P5
      m1->m2  S-B  C5 C3 -> D5 D3   (P15 -> P15)  parallel P8
      m2->m3  S-B  D5 D3 -> F5 F3   (P15 -> P15)  parallel P8
      Total: 1 P5 + 2 P8 = 3 issues.
    """
    # 17. Piano-score SATB as two separate parts (Finale / MuseScore style).
    _write(
        _piano_score_two_parts(
            treble=[("C5", "E4"), ("D5", "G4"), ("F5", "A4")],
            bass=[("G3", "C3"), ("A3", "D3"), ("F3", "G3")],
        ),
        "piano_score_satb_two_parts.musicxml",
    )

    # 18. Three-note chord progression in a single part — used to verify
    #     n-slot explosion (top / middle / bottom) beyond the SATB case.
    _write(
        _piano_score_three_note_chords(
            progression=[("C5", "E4", "C4"), ("D5", "F4", "D4"), ("E5", "G4", "E4")],
        ),
        "piano_score_three_note_chords.musicxml",
    )


def _write_satb_fixtures() -> None:
    """Realistic SATB exercises: one chord per bar (whole notes), 4/4.

    All four fixtures share the same chord progression:
    I - IV - V - I - vi - ii - V - I in C major, with voicings in the
    standard ranges (S F4-G5, A C4-D5, T G3-A4, B E2-E4). Errors in the
    "parallel*" variants are listed above each builder.
    """

    # 13. Clean 8-bar SATB: no parallels.
    _write(
        _satb_score(
            soprano=["C5", "C5", "B4", "C5", "C5", "D5", "D5", "C5"],
            alto=["G4", "A4", "G4", "G4", "A4", "A4", "G4", "G4"],
            tenor=["E4", "F4", "D4", "E4", "E4", "F4", "D4", "E4"],
            bass=["C3", "F3", "G3", "C3", "A2", "D3", "G2", "C3"],
        ),
        "harmony_4voices_8bars_clean.musicxml",
    )

    # 14. Three parallel perfect fifths across three different voice pairs:
    #   m1 -> m2  Alto-Bass      G4 C5 / C3 F3     (compound P5, P12)
    #   m3 -> m4  Tenor-Bass     D4 G3 / G3 C3     (simple P5)
    #   m5 -> m6  Soprano-Tenor  C5 D5 / F4 G4     (simple P5)
    _write(
        _satb_score(
            soprano=["C5", "C5", "B4", "C5", "C5", "D5", "D5", "C5"],
            alto=["G4", "C5", "G4", "G4", "A4", "A4", "G4", "G4"],
            tenor=["E4", "F4", "D4", "G3", "F4", "G4", "D4", "E4"],
            bass=["C3", "F3", "G3", "C3", "A2", "D3", "G2", "C3"],
        ),
        "harmony_4voices_8bars_parallel5.musicxml",
    )

    # 15. Two parallel perfect octaves between tenor and bass:
    #   m1 -> m2  Tenor-Bass     C4 F4 / C3 F3     (P8)
    #   m4 -> m5  Tenor-Bass     C4 A3 / C3 A2     (P8)
    _write(
        _satb_score(
            soprano=["C5", "C5", "B4", "C5", "C5", "D5", "D5", "C5"],
            alto=["G4", "A4", "G4", "G4", "A4", "A4", "G4", "G4"],
            tenor=["C4", "F4", "D4", "C4", "A3", "F4", "D4", "E4"],
            bass=["C3", "F3", "G3", "C3", "A2", "D3", "G2", "C3"],
        ),
        "harmony_4voices_8bars_parallel8.musicxml",
    )

    # 16. 32-bar mixed. The 8-chord progression is played four times;
    # five voice-leading errors are salted across the piece (one P8,
    # four P5s), involving three different voice pairs:
    #   m1  -> m2   Alto-Bass       P5
    #   m9  -> m10  Tenor-Bass      P8
    #   m19 -> m20  Tenor-Bass      P5
    #   m25 -> m26  Alto-Bass       P5
    #   m29 -> m30  Soprano-Tenor   P5
    # Tenor at m21 is nudged off P12-above-bass so the m20->m21
    # transition does NOT itself become another parallel.
    sop = ["C5", "C5", "B4", "C5", "C5", "D5", "D5", "C5"] * 4
    alt = ["G4", "A4", "G4", "G4", "A4", "A4", "G4", "G4"] * 4
    ten = ["E4", "F4", "D4", "E4", "E4", "F4", "D4", "E4"] * 4
    bas = ["C3", "F3", "G3", "C3", "A2", "D3", "G2", "C3"] * 4
    alt[1] = "C5"    # m2  A-B  P5
    ten[8] = "C4"    # m9  T-B  P8
    ten[19] = "G3"   # m20 T-B  P5
    ten[20] = "C4"   # m21 preserve vi chord but break the P12 side-effect
    alt[25] = "C5"   # m26 A-B  P5
    ten[28] = "F4"   # m29 S-T  P5
    ten[29] = "G4"   # m30 S-T  P5
    _write(
        _satb_score(soprano=sop, alto=alt, tenor=ten, bass=bas),
        "harmony_4voices_32bars_mixed.musicxml",
    )


if __name__ == "__main__":
    main()
