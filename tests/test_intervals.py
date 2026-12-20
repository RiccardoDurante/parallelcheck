"""Tests for the interval classification helpers."""
from __future__ import annotations

from music21 import pitch

from parallelcheck.intervals import (
    IntervalInfo,
    classify_interval,
    is_perfect_fifth,
    is_perfect_octave,
)


def _p(name: str) -> pitch.Pitch:
    return pitch.Pitch(name)


def test_perfect_fifth_simple():
    info = classify_interval(_p("C4"), _p("G4"))
    assert isinstance(info, IntervalInfo)
    assert info.name == "P5"
    assert info.quality == "P"
    assert info.generic == 5
    assert info.simple_generic == 5
    assert is_perfect_fifth(info)
    assert not is_perfect_octave(info)


def test_perfect_octave_simple():
    info = classify_interval(_p("C4"), _p("C5"))
    assert info.name == "P8"
    assert info.quality == "P"
    assert info.generic == 8
    assert is_perfect_octave(info)
    assert not is_perfect_fifth(info)


def test_major_third_is_neither():
    info = classify_interval(_p("C4"), _p("E4"))
    assert info.name == "M3"
    assert info.quality == "M"
    assert not is_perfect_fifth(info)
    assert not is_perfect_octave(info)


def test_minor_third_is_neither():
    info = classify_interval(_p("A4"), _p("C5"))
    assert info.name == "m3"
    assert info.quality == "m"
    assert not is_perfect_fifth(info)
    assert not is_perfect_octave(info)


def test_descending_fifth_is_still_perfect_fifth():
    # Order should not matter: G4 above, C4 below is still a P5.
    info = classify_interval(_p("G4"), _p("C4"))
    assert info.quality == "P"
    assert info.generic == 5
    assert is_perfect_fifth(info)


def test_compound_fifth_counts_as_perfect_fifth():
    # C4 to G5 is a twelfth (compound perfect fifth).
    info = classify_interval(_p("C4"), _p("G5"))
    assert info.name == "P12"
    assert info.generic == 12
    assert info.simple_generic == 5
    assert is_perfect_fifth(info)


def test_compound_octave_counts_as_perfect_octave():
    # C4 to C6 is a fifteenth.
    info = classify_interval(_p("C4"), _p("C6"))
    assert info.name == "P15"
    assert info.generic == 15
    assert is_perfect_octave(info)


def test_unison_is_not_perfect_octave():
    info = classify_interval(_p("C4"), _p("C4"))
    assert info.name == "P1"
    assert info.generic == 1
    assert not is_perfect_octave(info)
    assert not is_perfect_fifth(info)


def test_diminished_fifth_is_not_perfect_fifth():
    # B3 to F4 is a tritone written as a diminished fifth.
    info = classify_interval(_p("B3"), _p("F4"))
    assert info.quality == "d"
    assert info.generic == 5
    assert not is_perfect_fifth(info)


def test_augmented_fourth_is_not_perfect_fifth():
    # F4 to B4 is an augmented fourth, not a fifth.
    info = classify_interval(_p("F4"), _p("B4"))
    assert info.quality == "A"
    assert info.generic == 4
    assert not is_perfect_fifth(info)


def test_perfect_fourth_is_not_perfect_fifth():
    info = classify_interval(_p("C4"), _p("F4"))
    assert info.name == "P4"
    assert info.quality == "P"
    assert not is_perfect_fifth(info)
    assert not is_perfect_octave(info)


def test_semitones_are_reported():
    assert classify_interval(_p("C4"), _p("G4")).semitones == 7
    assert classify_interval(_p("C4"), _p("C5")).semitones == 12
    assert classify_interval(_p("C4"), _p("E4")).semitones == 4
