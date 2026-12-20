"""Detect parallel perfect fifths and perfect octaves between voice pairs.

A parallel is reported when, between two consecutive **shared** onsets of a
voice pair, both voices move and the interval before and after is a perfect
fifth (P5 or any compound fifth) or a perfect octave (P8 or any compound
octave). Repeated notes in either voice, and oblique motion where one voice
holds, are not reported.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from music21 import pitch as m21pitch

from parallelcheck.intervals import classify_interval, is_perfect_fifth, is_perfect_octave
from parallelcheck.parser import ScoreData, Voice


@dataclass(frozen=True)
class ParallelIssue:
    """A single detected parallel-fifths or parallel-octaves event."""

    kind: str                  # "P5" or "P8" — the category (always the simple-form name)
    voice_a: str
    voice_b: str
    measure_from: int
    measure_to: int
    onset_from: float
    onset_to: float
    pitch_a_from: str
    pitch_a_to: str
    pitch_b_from: str
    pitch_b_to: str
    interval_from_name: str    # may be a compound form, e.g. "P12", "P19"
    interval_to_name: str


def find_parallels(score: ScoreData) -> list[ParallelIssue]:
    """Return every parallel P5 or P8 found between any pair of voices.

    Results are sorted by onset of the first event, then by voice names and
    issue kind for a stable, human-friendly ordering.
    """
    issues: list[ParallelIssue] = []
    for v1, v2 in combinations(score.voices, 2):
        issues.extend(_check_pair(v1, v2))
    issues.sort(key=lambda i: (i.onset_from, i.voice_a, i.voice_b, i.kind))
    return issues


def _check_pair(v1: Voice, v2: Voice) -> list[ParallelIssue]:
    by_onset_1 = {e.onset: e for e in v1.events}
    by_onset_2 = {e.onset: e for e in v2.events}
    shared = sorted(set(by_onset_1) & set(by_onset_2))
    out: list[ParallelIssue] = []
    for onset_before, onset_after in zip(shared, shared[1:], strict=False):
        e1a, e1b = by_onset_1[onset_before], by_onset_1[onset_after]
        e2a, e2b = by_onset_2[onset_before], by_onset_2[onset_after]
        # Both voices must actually move: a repeated/held interval is not parallel.
        if _same_pitch(e1a.pitch, e1b.pitch) or _same_pitch(e2a.pitch, e2b.pitch):
            continue
        iv_before = classify_interval(e1a.pitch, e2a.pitch)
        iv_after = classify_interval(e1b.pitch, e2b.pitch)
        for kind, test in (("P5", is_perfect_fifth), ("P8", is_perfect_octave)):
            if test(iv_before) and test(iv_after):
                out.append(
                    ParallelIssue(
                        kind=kind,
                        voice_a=v1.name,
                        voice_b=v2.name,
                        measure_from=e1a.measure,
                        measure_to=e1b.measure,
                        onset_from=onset_before,
                        onset_to=onset_after,
                        pitch_a_from=e1a.pitch.nameWithOctave,
                        pitch_a_to=e1b.pitch.nameWithOctave,
                        pitch_b_from=e2a.pitch.nameWithOctave,
                        pitch_b_to=e2b.pitch.nameWithOctave,
                        interval_from_name=iv_before.name,
                        interval_to_name=iv_after.name,
                    )
                )
    return out


def _same_pitch(a: m21pitch.Pitch, b: m21pitch.Pitch) -> bool:
    return a.nameWithOctave == b.nameWithOctave
