---
title: ParallelCheck
emoji: 🎼
colorFrom: indigo
colorTo: pink
sdk: gradio
sdk_version: 4.44.0
python_version: 3.11
app_file: app.py
pinned: false
license: mit
---

# ParallelCheck — HuggingFace Space

This file is the Space configuration for the hosted demo of
[ParallelCheck](https://github.com/riccardodurante/parallelcheck). The YAML
block at the top is what HuggingFace reads to build the Space; the body
below is just notes for humans.

## How the deploy works

HuggingFace Spaces builds the image from `requirements.txt` and runs
`app.py` as the entry point (see `app_file` in the frontmatter). The
`parallelcheck` package is picked up from the repo via editable install
done implicitly by `pip install -r requirements.txt` — no change, since
the package is importable from `src/`.

Wait: HF Spaces does **not** run `pip install -e .` automatically. Make
sure `requirements.txt` on the Space either:

1. installs the current repo (`-e .`), **or**
2. the Space layout vendors `src/parallelcheck/` next to `app.py` and
   adjusts `sys.path`.

The simplest option is to add `-e .` to `requirements.txt` when pushing
to the Space. It is deliberately left out of the GitHub `requirements.txt`
so `python app.py` after a `pip install -e .` doesn't try to reinstall.

## Pushing to the Space

```bash
# One-off: create the Space on huggingface.co, then
git remote add space https://huggingface.co/spaces/USER/parallelcheck
git push space main
```

Rename this file to `README.md` on the Space branch, or keep it as
`README_HF.md` and symlink — HuggingFace only reads the YAML from
`README.md` at the repo root of the Space, so a push-time rename is the
cleanest path.

## What to expect

The Space exposes one file-upload component. Drop a MusicXML score,
read the plain-text report. A preloaded example (a short two-voice
exercise with three parallel fifths) is available under **Examples**.
