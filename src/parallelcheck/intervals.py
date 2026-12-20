"""Classify the harmonic interval between two pitches.

Thin layer over ``music21.interval.Interval`` that exposes just the data
the detector needs, in an order-independent form.
"""
from __future__ import annotations

from dataclasses import dataclass

from music21 import interval as m21interval
from music21 import pitch as m21pitch

_QUALITY_ABBR = {
    "PERFECT": "P",
    "MAJOR": "M",
    "MINOR": "m",
    "AUGMENTED": "A",
    "DIMINISHED": "d",
    "DOUBLY_AUGMENTED": "AA",
    "DOUBLY_DIMINISHED": "dd",
    "TRIPLY_AUGMENTED": "AAA",
    "TRIPLY_DIMINISHED": "ddd",
}


@dataclass(frozen=True)
class IntervalInfo:
    """Undirected summary of the interval between two pitches."""

    name: str            # e.g. "P5", "M3", "P12", "P15"
    quality: str         # "P", "M", "m", "A", "d", ...
    generic: int         # compound-aware generic number: 5, 8, 12, 15, ...
    simple_generic: int  # reduced to 1..7
    semitones: int       # always >= 0


def classify_interval(a: m21pitch.Pitch, b: m21pitch.Pitch) -> IntervalInfo:
    """Return an :class:`IntervalInfo` for the interval between ``a`` and ``b``.

    The result is order-independent: swapping ``a`` and ``b`` yields the same
    :class:`IntervalInfo`.
    """
    iv = m21interval.Interval(a, b)
    quality = _QUALITY_ABBR.get(iv.specifier.name, iv.specifier.name)
    return IntervalInfo(
        name=iv.name,
        quality=quality,
        generic=abs(iv.generic.undirected),
        simple_generic=abs(iv.generic.simpleUndirected),
        semitones=abs(iv.chromatic.semitones),
    )


def is_perfect_fifth(info: IntervalInfo) -> bool:
    """True for a perfect fifth, including compound fifths (P12, P19, ...)."""
    return info.quality == "P" and info.simple_generic == 5


def is_perfect_octave(info: IntervalInfo) -> bool:
    """True for a perfect octave or any compound octave (P15, P22, ...).

    Unisons (P1) are *not* considered perfect octaves here: parallel unisons
    are a separate case and out of scope for v0.1.
    """
    return info.quality == "P" and info.simple_generic == 1 and info.generic >= 8
