"""Load a MusicXML file and expose its voices as aligned note events."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from music21 import converter, stream
from music21 import pitch as m21pitch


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

    Rests are dropped. A part made of single notes becomes one :class:`Voice`
    (legacy path). A part containing chords — typical of piano-score SATB
    exercises written on two staves — is exploded into one voice per chord
    slot, ordered top-first (``(top)``/``(bottom)`` for 2-note chords, ``(1)``,
    ``(2)``, ``(3)`` … for 3+ notes). When two parts share the same base name,
    the part index is appended to keep voice names unique in the report.
    """
    path = Path(path)
    parsed = converter.parse(path)
    if not isinstance(parsed, stream.Score):
        # A single-part MusicXML may parse as a Part; wrap it so iteration works.
        score = stream.Score()
        score.insert(0, parsed)
    else:
        score = parsed

    parts = list(score.parts)
    base_names = [_part_base_name(part, i) for i, part in enumerate(parts)]
    # Disambiguate colliding base names (e.g. two "Piano" parts) by appending
    # the 1-based part index.
    duplicates = {n for n in base_names if base_names.count(n) > 1}
    if duplicates:
        base_names = [
            f"{n} {i + 1}" if n in duplicates else n
            for i, n in enumerate(base_names)
        ]

    voices: list[Voice] = []
    for part, base_name in zip(parts, base_names, strict=True):
        voices.extend(_part_to_voices(part, base_name))

    n_measures = max((e.measure for v in voices for e in v.events), default=0)
    return ScoreData(voices=tuple(voices), n_measures=n_measures, source=str(path))


def _part_base_name(part: stream.Part, index: int) -> str:
    raw = (part.partName or part.id or f"Voice {index + 1}")
    return raw.strip() or f"Voice {index + 1}"


def _part_to_voices(part: stream.Part, base_name: str) -> list[Voice]:
    """Convert one MusicXML part into one or more :class:`Voice` objects.

    If every notated element is a single note, returns one voice named
    ``base_name``. If the part holds any chord, returns ``n`` voices where
    ``n`` is the largest chord size seen in that part, each voice taking its
    pitch from one chord slot (slot 0 = top). Single notes inside a
    chord-bearing part go to the top voice; the lower voices simply have no
    event at that onset.
    """
    notes_iter = list(part.flatten().notes)
    max_chord_size = max(
        (len(el.pitches) for el in notes_iter if el.isChord),
        default=0,
    )
    if max_chord_size <= 1:
        events: list[NoteEvent] = []
        for element in notes_iter:
            pitch = (
                max(element.pitches, key=lambda p: p.ps)
                if element.isChord
                else element.pitch
            )
            measure = element.measureNumber or 1
            events.append(NoteEvent(onset=float(element.offset), measure=measure, pitch=pitch))
        return [Voice(name=base_name, events=tuple(events))]

    slot_names = _slot_names(base_name, max_chord_size)
    slot_events: list[list[NoteEvent]] = [[] for _ in range(max_chord_size)]
    for element in notes_iter:
        measure = element.measureNumber or 1
        onset = float(element.offset)
        if element.isChord:
            # Sort pitches top-first (highest ps first) and deposit into slots.
            pitches = sorted(element.pitches, key=lambda p: p.ps, reverse=True)
            for slot, pitch in enumerate(pitches):
                slot_events[slot].append(NoteEvent(onset=onset, measure=measure, pitch=pitch))
        else:
            slot_events[0].append(
                NoteEvent(onset=onset, measure=measure, pitch=element.pitch)
            )
    return [
        Voice(name=slot_names[slot], events=tuple(slot_events[slot]))
        for slot in range(max_chord_size)
    ]


def _slot_names(base_name: str, n_slots: int) -> list[str]:
    if n_slots == 2:
        return [f"{base_name} (top)", f"{base_name} (bottom)"]
    return [f"{base_name} ({i + 1})" for i in range(n_slots)]
