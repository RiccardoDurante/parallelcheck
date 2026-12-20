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
