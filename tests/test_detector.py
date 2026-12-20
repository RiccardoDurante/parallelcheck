"""Tests for the parallel-fifths / parallel-octaves detector."""
from __future__ import annotations

from pathlib import Path

from parallelcheck.detector import ParallelIssue, find_parallels
from parallelcheck.parser import load_score

FIXTURES = Path(__file__).parent / "fixtures"


def _issues(fixture_name: str) -> list[ParallelIssue]:
    return find_parallels(load_score(FIXTURES / fixture_name))


def _count(issues: list[ParallelIssue], kind: str) -> int:
    return sum(1 for i in issues if i.kind == kind)


def test_parallel_fifths_basic_detects_three_fifths():
    issues = _issues("parallel_fifths_basic.musicxml")
    assert _count(issues, "P5") == 3
    assert _count(issues, "P8") == 0


def test_parallel_octaves_basic_detects_three_octaves():
    issues = _issues("parallel_octaves_basic.musicxml")
    assert _count(issues, "P8") == 3
    assert _count(issues, "P5") == 0


def test_clean_passage_has_no_issues():
    assert _issues("clean_thirds_sixths.musicxml") == []


def test_contrary_motion_has_no_issues():
    assert _issues("contrary_motion.musicxml") == []


def test_oblique_motion_has_no_issues():
    assert _issues("oblique_motion.musicxml") == []


def test_similar_motion_different_intervals_has_no_issues():
    assert _issues("similar_motion_no_parallel.musicxml") == []


def test_repeated_notes_in_either_voice_do_not_produce_parallels():
    assert _issues("repeated_notes.musicxml") == []


def test_unequal_fifths_d5_to_p5_is_not_parallel():
    assert _issues("d5_to_p5_no_parallel.musicxml") == []


def test_compound_fifths_count_as_parallel_fifths():
    issues = _issues("parallel_compound_fifths.musicxml")
    assert _count(issues, "P5") == 2
    assert _count(issues, "P8") == 0
    # Both reported events are compound (P19 in this fixture).
    assert all(i.interval_from_name == "P19" for i in issues)
    assert all(i.interval_to_name == "P19" for i in issues)


def test_three_voices_detects_only_outer_octaves():
    issues = _issues("three_voices_outer_octaves.musicxml")
    assert _count(issues, "P8") == 3
    assert _count(issues, "P5") == 0
    assert all({i.voice_a, i.voice_b} == {"Soprano", "Bass"} for i in issues)


def test_mixed_parallels_fixture_has_one_fifth_and_one_octave():
    issues = _issues("mixed_parallels.musicxml")
    assert _count(issues, "P5") == 1
    assert _count(issues, "P8") == 1


def test_half_note_fixture_reports_one_bar_crossing_transition():
    issues = _issues("parallel_fifths_half_notes.musicxml")
    assert _count(issues, "P5") == 3
    bar_crossings = [i for i in issues if i.measure_from != i.measure_to]
    assert len(bar_crossings) == 1
    assert (bar_crossings[0].measure_from, bar_crossings[0].measure_to) == (1, 2)


def test_issue_fields_include_voices_and_pitches_and_interval_names():
    issues = _issues("parallel_fifths_basic.musicxml")
    first = issues[0]
    assert first.kind == "P5"
    assert first.voice_a == "Soprano"
    assert first.voice_b == "Bass"
    assert first.pitch_a_from == "G4"
    assert first.pitch_a_to == "A4"
    assert first.pitch_b_from == "C4"
    assert first.pitch_b_to == "D4"
    assert first.interval_from_name == "P5"
    assert first.interval_to_name == "P5"


def test_issues_are_sorted_by_onset():
    issues = _issues("parallel_octaves_basic.musicxml")
    onsets = [i.onset_from for i in issues]
    assert onsets == sorted(onsets)
