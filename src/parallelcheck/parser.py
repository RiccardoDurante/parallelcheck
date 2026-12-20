"""Load a MusicXML file and expose its voices as aligned note events."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from music21 import converter
from music21 import pitch as m21pitch
from music21 import stream


@dataclass(frozen=True)
class NoteEvent:
    """A single note attack in one voice."""

    onset: float            # absolute offset from the start of the piece, in quarterLengths
    measure: int            # 1-based measure number
    pitch: m21pitch.Pitch


@dataclass(frozen=True)
class Voice:
    """One voice (a part in MusicXML terms) with its note attacks in time order."""

    name: str
    events: tuple[NoteEvent, ...]


@dataclass(frozen=True)
class ScoreData:
    """A parsed score, reduced to just the information the detector needs."""

    voices: tuple[Voice, ...]
    n_measures: int
    source: str


def load_score(path: str | Path) -> ScoreData:
    """Parse a MusicXML file into a :class:`ScoreData`.

    Rests are dropped. Chords (should they occur in a single-voice part) are
    reduced to their topmost pitch — a crude choice that is out of scope for
    v0.1 but keeps the parser total.
    """
    path = Path(path)
    parsed = converter.parse(path)
    if not isinstance(parsed, stream.Score):
        # A single-part MusicXML may parse as a Part; wrap it so iteration works.
        score = stream.Score()
        score.insert(0, parsed)
    else:
        score = parsed

    voices: list[Voice] = []
    for index, part in enumerate(score.parts):
        name = (part.partName or part.id or f"Voice {index + 1}").strip() or f"Voice {index + 1}"
        events: list[NoteEvent] = []
        for element in part.flatten().notes:
            if element.isChord:
                pitch = max(element.pitches, key=lambda p: p.ps)
            else:
                pitch = element.pitch
            measure = element.measureNumber or 1
            events.append(NoteEvent(onset=float(element.offset), measure=measure, pitch=pitch))
        voices.append(Voice(name=name, events=tuple(events)))

    n_measures = max((e.measure for v in voices for e in v.events), default=0)
    return ScoreData(voices=tuple(voices), n_measures=n_measures, source=str(path))
