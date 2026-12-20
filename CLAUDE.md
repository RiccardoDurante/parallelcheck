# CLAUDE.md — ParallelCheck

Collaboration rules for this project. Read before every session.

## Roles

- **User (Riccardo)**: Sponsor / PM / Developer.
- **Claude**: Developer collaborator.

## Languages

- **Operational chat between us**: Italian.
- **Code, identifiers, commit messages, docs (README, LICENSE, docstrings), issue titles**: English.
- **Test names**: English, descriptive (`test_detects_parallel_fifths_between_soprano_and_bass`).

## Scope (v0.1 — rigid)

Do:
- Parse MusicXML via `music21`.
- Detect parallel perfect fifths (P5 → P5) between any pair of voices.
- Detect parallel perfect octaves (P8 → P8) between any pair of voices.
- CLI `parallelcheck file.musicxml` printing a plain-text report.
- Exit code 0 when clean, 1 when issues found.
- TDD with `pytest`.

Don't (for now):
- Direct or hidden fifths / octaves.
- Vocal range, voice crossing, dissonance checks.
- Graphical rendering, PDF, HTML output.
- Any other harmony rule.
- Web app, GUI.

Anything "nice" out of scope → one line under **Future work** in README, move on.

## Working rules

- **TDD**: write the failing test first, then the code to pass it.
- **Small commits**, English, conventional: `feat:`, `test:`, `fix:`, `docs:`, `chore:`, `refactor:`.
- **One feature per commit**. No mega-commits.
- When in doubt on a cosmetic / naming choice: pick the smallest reasonable option and move on, don't ask.
- Ask only when a decision changes **scope** or **external structure** (CLI shape, public API, file layout).

## Stack

- Python 3.11+ (3.13 is fine).
- `music21` (runtime).
- `pytest` (dev).
- `ruff` (dev, lint).
- No other runtime deps unless justified.
- Package name: `parallelcheck`. License: MIT.

## Definition of Done (v0.1)

- All tests green (`pytest -q`).
- `parallelcheck` invokable after `pip install -e .`.
- README with: What it does / Install / Usage / Example output / Limitations / Future work.
- ≥ 10 fixtures under `tests/fixtures/`.
- Clean repo, no junk, ready to `git push`.
