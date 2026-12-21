# ParallelCheck

A tiny, focused tool that reads a **MusicXML** score and tells you where it
contains **parallel perfect fifths** or **parallel perfect octaves**.

ParallelCheck is written for first-year conservatory students working through
species counterpoint and four-part harmony. It does one job and tries to do it
well; it is **not** a general-purpose harmony checker.

## Try online

A live demo is deployed on HuggingFace Spaces — drop in a MusicXML file and
read the report, no install required:

> **https://huggingface.co/spaces/USER/parallelcheck** *(replace with the
> real URL once the Space is live)*

To run the same web UI locally:

```bash
pip install -r requirements.txt
python app.py
```

Gradio will open on `http://127.0.0.1:7860`. The web layer lives in
`app.py` only; the `parallelcheck` package itself has no web dependency.

## What it does

For every pair of voices in the score and every transition between two
consecutive shared onsets:

- If the interval before and after is a **perfect fifth** (P5 or any compound
  form — P12, P19, ...) and both voices actually move, it reports **parallel
  fifths**.
- If the interval before and after is a **perfect octave** (P8 or any compound
  form — P15, P22, ...) and both voices actually move, it reports **parallel
  octaves**.

That's it.

## Install

Requires Python **3.11+**.

```bash
git clone https://github.com/riccardodurante/parallelcheck.git
cd parallelcheck
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -e .
```

For development (tests + lint):

```bash
pip install -e ".[dev]"
```

## Usage

```bash
parallelcheck path/to/score.musicxml
```

Exit codes:

| Code | Meaning                 |
| ---- | ----------------------- |
| `0`  | No issues found         |
| `1`  | One or more issues      |
| `2`  | File not found          |

## Example output

Running against a short two-voice exercise that contains one parallel fifth
and one parallel octave:

```
$ parallelcheck tests/fixtures/mixed_parallels.musicxml

Analyzing mixed_parallels.musicxml (1 bar, 2 voices)

PARALLEL FIFTHS (1):
  m.1 -> m.1   Soprano G4->A4, Bass C3->D3   (P12 -> P12)

PARALLEL OCTAVES (1):
  m.1 -> m.1   Soprano A5->B5, Bass A3->B3   (P15 -> P15)

2 issues found.
```

The interval names after the arrow reflect the actual (possibly compound)
interval, so a parallel pair of twelfths shows as `P12 -> P12`, not `P5 -> P5`.
The underlying category is still a parallel fifth.

## Graphical output

Beyond the plain-text report, ParallelCheck can render the score with the
notes involved in parallels **painted red**. Two optional backends power
this: [Verovio](https://pypi.org/project/verovio/) for SVG and
[cairosvg](https://pypi.org/project/cairosvg/) for PDF. Install them with
the `[render]` extra:

```bash
pip install -e ".[render]"
```

Then pass `--svg` and/or `--pdf`:

```bash
parallelcheck tests/fixtures/parallel_fifths_basic.musicxml \
    --svg out.svg --pdf out.pdf
```

The text report is still printed to stdout and still drives the exit
code. If the extra is not installed (or `cairosvg`'s native Cairo
library is missing on this host), ParallelCheck prints a one-line
warning to stderr and skips just the graphical output.

The web demo exposes the same thing automatically: the inline SVG
appears under the report and the PDF is offered as a download.

## Limitations

ParallelCheck v0.1 is intentionally minimal. It does **not** detect:

- Direct (hidden) fifths or octaves.
- Parallel unisons.
- Voice crossing, overlap, or vocal-range violations.
- Dissonance handling, resolution rules, non-chord tones.
- Any other harmony or counterpoint rule.

It also treats rhythm pragmatically: two voices are only compared at
**simultaneous onsets**. If one voice holds a note while the other changes,
no comparison is made at the intermediate onsets — the next comparison
happens at the next shared onset. Scores with heavily independent rhythms
between voices may therefore miss parallels that a strict interpretation
would flag.

Piano-score SATB — one chord per staff, soprano+alto in the treble staff
and tenor+bass in the bass staff — is supported: each chord is split into
one voice per note (top-first), so a two-staff piano score becomes four
voices named `… (top)` and `… (bottom)`. The split is based on sounding
pitch, so a voice crossing is reflected in the labels.

## Future work

Ideas that are deliberately **out of scope** for v0.1 but might be worth
revisiting:

- Direct fifths / direct octaves (similar motion landing on a perfect
  interval).
- Parallel unisons as a distinct category.
- Configurable strictness (treat compound parallels separately from simple).
- Checks for voice crossing and vocal range.
- Richer rhythm model: flag parallels across held notes on either side.
- Grouped reporting: cluster adjacent parallels from the same voice pair.
- JSON output and LilyPond annotations (the annotated PDF is already
  available via `--pdf`).
- `--satb` flag: when a piano score is detected, map the four exploded
  voices to `Soprano` / `Alto` / `Tenor` / `Bass` by staff position
  instead of the generic `(top)` / `(bottom)` labels, for tonal-harmony
  exercises.

## Development

```bash
pip install -e ".[dev]"
pytest -q           # run the test suite
ruff check          # lint
```

Fixtures under `tests/fixtures/` are generated by
`tests/fixtures/_build_fixtures.py`; re-run that script if a fixture needs
to change or a new one is added.

## License

[MIT](LICENSE).
