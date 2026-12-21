"""Tests for the MusicXML parser."""
from __future__ import annotations

from pathlib import Path

from parallelcheck.parser import load_score

FIXTURES = Path(__file__).parent / "fixtures"


def test_loads_two_voice_score():
    score = load_score(FIXTURES / "parallel_fifths_basic.musicxml")
    assert len(score.voices) == 2
    names = [v.name for v in score.voices]
    assert names == ["Soprano", "Bass"]


def test_extracts_note_events_in_order():
    score = load_score(FIXTURES / "parallel_fifths_basic.musicxml")
    soprano = score.voices[0]
    assert [e.pitch.nameWithOctave for e in soprano.events] == ["G4", "A4", "B4", "C5"]
    assert [e.onset for e in soprano.events] == [0.0, 1.0, 2.0, 3.0]


def test_three_voice_score():
    score = load_score(FIXTURES / "three_voices_outer_octaves.musicxml")
    assert len(score.voices) == 3
    assert [v.name for v in score.voices] == ["Soprano", "Alto", "Bass"]


def test_measure_numbers_span_multiple_bars():
    score = load_score(FIXTURES / "parallel_fifths_half_notes.musicxml")
    soprano = score.voices[0]
    measures = {e.measure for e in soprano.events}
    assert measures == {1, 2}
    assert score.n_measures == 2


def test_voices_share_onsets_when_rhythms_match():
    score = load_score(FIXTURES / "contrary_motion.musicxml")
    v1_onsets = [e.onset for e in score.voices[0].events]
    v2_onsets = [e.onset for e in score.voices[1].events]
    assert v1_onsets == v2_onsets


# ---- Piano-score SATB: chord explosion ------------------------------------

def test_piano_score_two_parts_explodes_chords_into_four_voices():
    """Two "Piano" parts, each a chord-per-measure, expand to 4 voices.

    Colliding base names ("Piano", "Piano") are disambiguated by suffixing
    the part index. Each part becomes two slots labelled top / bottom,
    where "top" / "bottom" are assigned by actual pitch at each onset:
    in m.3 of the bass staff the fixture has T=F3 under B=G3 (voice
    crossing), so the top slot there holds G3 and the bottom holds F3.
    """
    score = load_score(FIXTURES / "piano_score_satb_two_parts.musicxml")
    assert len(score.voices) == 4
    assert [v.name for v in score.voices] == [
        "Piano 1 (top)",
        "Piano 1 (bottom)",
        "Piano 2 (top)",
        "Piano 2 (bottom)",
    ]
    assert [e.pitch.nameWithOctave for e in score.voices[0].events] == ["C5", "D5", "F5"]
    assert [e.pitch.nameWithOctave for e in score.voices[1].events] == ["E4", "G4", "A4"]
    assert [e.pitch.nameWithOctave for e in score.voices[2].events] == ["G3", "A3", "G3"]
    assert [e.pitch.nameWithOctave for e in score.voices[3].events] == ["C3", "D3", "F3"]


def test_piano_score_single_part_two_staves_explodes_chords_into_four_voices():
    """Dorico-style piano score (one part, <staves>2</staves>) still yields 4 voices.

    music21 splits the single part into one part per staff on parse, after
    which the regular chord-explosion path produces the same four voices as
    the two-separate-parts variant.
    """
    score = load_score(FIXTURES / "piano_score_satb_single_part.musicxml")
    assert len(score.voices) == 4
    assert [e.pitch.nameWithOctave for e in score.voices[0].events] == ["C5", "D5", "F5"]
    assert [e.pitch.nameWithOctave for e in score.voices[1].events] == ["E4", "G4", "A4"]
    assert [e.pitch.nameWithOctave for e in score.voices[2].events] == ["G3", "A3", "G3"]
    assert [e.pitch.nameWithOctave for e in score.voices[3].events] == ["C3", "D3", "F3"]


def test_piano_score_voices_share_onsets_and_measure_numbers():
    """The four exploded voices align bar-by-bar on the same onsets."""
    score = load_score(FIXTURES / "piano_score_satb_two_parts.musicxml")
    onsets = [[e.onset for e in v.events] for v in score.voices]
    measures = [[e.measure for e in v.events] for v in score.voices]
    assert all(row == onsets[0] for row in onsets[1:])
    assert all(row == measures[0] for row in measures[1:])
    assert measures[0] == [1, 2, 3]


def test_three_note_chord_part_explodes_to_three_voices():
    """A 3-note chord part splits into 3 voices named (1) / (2) / (3), top-first."""
    score = load_score(FIXTURES / "piano_score_three_note_chords.musicxml")
    assert len(score.voices) == 3
    assert [v.name for v in score.voices] == ["Piano (1)", "Piano (2)", "Piano (3)"]
    assert [e.pitch.nameWithOctave for e in score.voices[0].events] == ["C5", "D5", "E5"]
    assert [e.pitch.nameWithOctave for e in score.voices[1].events] == ["E4", "F4", "G4"]
    assert [e.pitch.nameWithOctave for e in score.voices[2].events] == ["C4", "D4", "E4"]
