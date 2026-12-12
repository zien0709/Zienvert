# For AI agents working on Zienvert

Read `CONTRIBUTING.md` first. It is the rule book, and this file only lists what is easiest to get wrong.

## Settled decisions

A change against one of these will be declined.

- **FFmpeg is the only encoding engine.** The AI engine is a placeholder.
- **No real-time processing.** Every conversion reads a file and writes a file.
- **Delete means recycle bin.** `send2trash` only, never `os.remove` on user files.
- **Zip Slip is always checked.** Every archive path is validated before extraction.

## Learn how the project sounds first

Before you change anything, read these in this order:

1. The top of `README.md`.
2. `docs/data/project.json` — what Zienvert can do and what it is built with.
3. `docs/data/limits.json` — what it cannot do, and what nobody has checked.
4. The last five commits, from `git log`.

## What Zienvert cannot do, and what nobody has checked

Do not write documentation, a test or a pull request that says otherwise. Every entry is in `docs/data/limits.json`.

**What Zienvert does not do, on purpose.**

- **No real-time processing.** Zienvert is a batch converter. It does not stream audio or video.
- **No GPU video encoding by default.** Software codecs only (libx264, libx265, libvpx-vp9), even when the GPU is detected.
- **AI engine is a placeholder.** Demucs, Whisper, and Rembg are listed as optional dependencies but never loaded.
- **No subtitle extraction or embedding.**

**What comes with FFmpeg.**

- **FFmpeg version is fixed at install.** imageio-ffmpeg bundles a specific build.

**What nobody has checked yet.**

- **macOS has not been manually tested.** CI runs tests, but nobody has reported using the GUI on a real Mac.
- **GPU hardware decoding not verified.** The probe detects GPU capabilities, but no test confirms FFmpeg actually uses GPU decoding.

## Before you say something works

1. Set up with `pip install -e ".[dev]"`, then run `pytest -q`. Read the failures; do not summarise a run you did not read.
2. A new behaviour has a test that fails without it, and a mutant in `tools/mutate.py`. Run that mutant with `python tools/mutate.py` and its id.
3. Generated files are never edited by hand: the regions between `sync:` comments in the README and in this one. Change the source, run `python tools/sync_docs.py`, and commit what it changed. `python tools/sync_docs.py --check` must pass.
4. Support the oldest Python that `pyproject.toml` names (3.10), not only the one you are running.
5. Say in the pull request what you did not run: a platform you could not try, a test you reasoned about but did not execute.

## Commits

- The first line is a Conventional Commit: `feat(engine): add H.265 video conversion`. The body says why.
- Do not change `version` in `pyproject.toml`, create tags or touch a release.
- A change under `.github/workflows/` says in the pull request what each changed line does.

## How to write

Write the way `README.md` and `CONTRIBUTING.md` do: plain sentences, concrete numbers, no superlatives, no emoji in headings, and a sentence about
what is not known when something is not known. A claim you did not check is a guess, and a guess says so. Do not describe your own work as
robust, comprehensive or seamless; show the test that makes it so.

## Common mistakes agents make

### 1. Forgetting to mock subprocess

```python
# ❌ Wrong: actually runs ffmpeg
def test_run():
    engine = FFmpegEngine()
    engine.run(...)

# ✅ Right: mock Popen
def test_run():
    with patch("engine.ffmpeg_engine.subprocess.Popen") as mock_popen:
        # ... set up mock ...
        engine.run(...)
```

### 2. CLI argument name errors

```python
# ❌ Wrong: args.sr does not exist
parser.add_argument('--sr', '--sample-rate', default='保留原始')
settings["sample_rate"] = args.sr

# ✅ Right: use dest
parser.add_argument('--sr', '--sample-rate', dest='sample_rate', default='保留原始')
settings["sample_rate"] = args.sample_rate
```

### 3. Not handling encoding on Windows

Every `open()`, `read_text()`, `write_text()` call must say `encoding="utf-8"`. On a Windows PC set up for Chinese the default is cp950, not UTF-8.

## Security

Never put a secret, a real file path or a private filename in a commit, an issue or a test.
