"""Tests for the detector on realistic four-voice SATB fixtures.

Beyond simply counting issues, these tests pin down the *voice pair* each
expected issue belongs to. The detector has to enumerate every unordered
voice pair — with S A T B that is six: S-A, S-T, S-B, A-T, A-B, T-B — so
if a future refactor silently drops a pair, the pair-specific assertions
below fail even if the total count is still right.

The pair coverage of the fixtures:
    - parallel5  (3 issues) exercises A-B, T-B, S-T
    - parallel8  (2 issues) exercises T-B only
    - mixed_32  (5 issues) exercises A-B (x2), T-B (x2), S-T

The clean fixture carries no issues and is used to verify the baseline.
Pair-enumeration-across-all-six is exercised through a synthetic
monkeypatched ``classify_interval`` further down.
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

from parallelcheck.detector import find_parallels
from parallelcheck.parser import load_score

FIXTURES = Path(__file__).parent / "fixtures"

SATB_PAIRS: frozenset[tuple[str, str]] = frozenset(
    tuple(sorted((a, b))) for a, b in combinations(["Soprano", "Alto", "Tenor", "Bass"], 2)
)
assert len(SATB_PAIRS) == 6


def _pairs_in(issues) -> list[tuple[str, str]]:
    return [tuple(sorted((i.voice_a, i.voice_b))) for i in issues]


# ---- Baseline -----------------------------------------------------------


def test_clean_satb_has_no_issues():
    score = load_score(FIXTURES / "harmony_4voices_8bars_clean.musicxml")
    assert find_parallels(score) == []


# ---- Expected issue counts per fixture ---------------------------------


def test_parallel5_fixture_flags_three_fifths_on_three_pairs():
    """Expected: exactly 3 issues on three *different* voice pairs."""
    score = load_score(FIXTURES / "harmony_4voices_8bars_parallel5.musicxml")
    issues = find_parallels(score)

    assert len(issues) == 3
    assert {i.kind for i in issues} == {"P5"}

    pairs = _pairs_in(issues)
    assert set(pairs) == {
        ("Alto", "Bass"),
        ("Bass", "Tenor"),
        ("Soprano", "Tenor"),
    }
    assert len(set(pairs)) == 3, "three distinct pairs, one issue each"


def test_parallel8_fixture_flags_two_octaves_on_tenor_bass():
    """Expected: exactly 2 issues, both P8, both on Tenor-Bass."""
    score = load_score(FIXTURES / "harmony_4voices_8bars_parallel8.musicxml")
    issues = find_parallels(score)

    assert len(issues) == 2
    assert {i.kind for i in issues} == {"P8"}
    assert _pairs_in(issues) == [("Bass", "Tenor"), ("Bass", "Tenor")]


def test_mixed_32bars_flags_five_issues_across_three_pairs():
    """Expected: 5 issues (1 P8 + 4 P5s) distributed over three pairs."""
    score = load_score(FIXTURES / "harmony_4voices_32bars_mixed.musicxml")
    issues = find_parallels(score)

    assert len(issues) == 5

    # Issue breakdown — pair, kind, from-measure. Ordering is by onset,
    # then voice names, then kind (see detector.find_parallels).
    expected = [
        (("Alto", "Bass"), "P5", 1),
        (("Bass", "Tenor"), "P8", 9),
        (("Bass", "Tenor"), "P5", 19),
        (("Alto", "Bass"), "P5", 25),
        (("Soprano", "Tenor"), "P5", 29),
    ]
    actual = [(tuple(sorted((i.voice_a, i.voice_b))), i.kind, i.measure_from) for i in issues]
    assert actual == expected


# ---- Full 6-pair enumeration -------------------------------------------


def test_detector_enumerates_all_six_satb_pairs(monkeypatch):
    """Force every pair to produce an issue, then check we see all six.

    We can't rely on a hand-written fixture to carry an issue on every
    one of the six pairs at once (voices with parallel 5ths on every
    pair form a highly degenerate chord), so we inject a synthetic
    ``classify_interval`` that always returns a perfect fifth. The
    detector then flags every pair at every transition; the test only
    checks that *all six* pairs are represented.
    """
    from parallelcheck import detector as det_mod
    from parallelcheck.intervals import IntervalInfo

    fake_p5 = IntervalInfo(name="P5", quality="P", generic=5, simple_generic=5, semitones=7)
    monkeypatch.setattr(det_mod, "classify_interval", lambda a, b: fake_p5)

    score = load_score(FIXTURES / "harmony_4voices_8bars_clean.musicxml")
    issues = find_parallels(score)

    pairs = {tuple(sorted((i.voice_a, i.voice_b))) for i in issues}
    assert pairs == SATB_PAIRS, (
        "detector must check all 6 unordered voice pairs for a 4-voice score"
    )
