# Contributing to Zienvert

Thanks for looking. Zienvert is a batch audio/video converter built on FFmpeg with a Python GUI.
The aim is to keep every behaviour testable: every claim has a test that fails if the behaviour breaks.

If you are an AI agent, read `AGENTS.md` after this page.

## Set up

```
git clone https://github.com/zien0709/Zienvert
cd Zienvert
pip install -e ".[dev]"
pytest -q                          # everything (about 30 seconds)
```

Python 3.10 or newer. You do not need FFmpeg installed separately: `imageio-ffmpeg` bundles it.

## What a good change looks like

1. **A test that fails without your change.** For a bug, write the test first and watch it fail.
2. **Mutation check.** `python tools/mutate.py` breaks the code on purpose, one small change at a time, and every one of those
   bugs must be caught by a test. If you add behaviour, add a mutant for it in `tools/mutate.py` (a one-line entry: file, the text
   to replace, what to replace it with, what bug that represents, which tests should catch it). A mutant that survives means a
   behaviour nobody is checking.
3. **Plain words in the UI.** Every setting has a clear label. If you add a setting, add the label in the appropriate tab file.
4. **Say what you did not verify.** Be honest in the pull request about what was only reasoned about, not run.

Pull requests: one change each, a short description of the problem, and the test output. Bug reports: what you ran, what you
expected, what happened, and your OS and Python version.

## Decisions that are settled

These were chosen on purpose. A pull request against one will most likely be declined.

- **FFmpeg is the only encoding engine.** The AI engine (`engine/ai_engine.py`) is a placeholder for future Demucs/Whisper
  integration, not an alternative to FFmpeg. Do not wire GPU encoders (NVENC, AMF) into the default path.
- **No real-time processing.** Zienvert reads a file and writes a file. Do not add streaming or live preview of conversions.
- **Delete means recycle bin.** `send2trash` is the only delete path. Never use `os.remove` on user files.

## Adding a feature, step by step

### 1. Write the test first, and watch it fail

Put it next to the tests for the same area:

| What you are changing | Where its test goes |
|---|---|
| queue logic (`task_queue/queue_manager.py`) | `tests/test_queue_manager.py` |
| FFmpeg command building (`engine/ffmpeg_engine.py`) | `tests/test_ffmpeg_engine.py` |
| CLI arguments (`cli.py`) | `tests/test_cli.py` |
| hardware detection (`hardware/probe.py`) | `tests/test_probe.py` |
| config migration (`config.py`) | `tests/test_config.py` |

Run just that file until it fails for the right reason: `pytest tests/test_ffmpeg_engine.py -q`.

### 2. Change the code

Keep the change small enough that you can say in one sentence what it does.

### 3. Update the single source of truth

Numbers and sentences that appear in the README are written once and copied by `tools/sync_docs.py`.
Edit the source, never a copy:

| You changed | Edit | If you forget |
|---|---|---|
| a capability | `docs/data/project.json` | the sync fails |
| something Zienvert cannot do | `docs/data/limits.json` | the sync fails |
| a dependency in `pyproject.toml` | the `stack` section of `docs/data/project.json` | the README shows the wrong version |

Then rewrite the copies and prove nothing is stale:

```
python tools/sync_docs.py            # rewrites the README
python tools/sync_docs.py --check    # must exit 0
```

`tests/test_sync_docs.py` runs the check too.

### 4. Add a mutant

Every new behaviour gets a deliberate bug planted in `tools/mutate.py`. The bug is a one-line change that would silently
break the behaviour, and the test you wrote must catch it. The entry is a tuple:

```python
("V3", "engine/ffmpeg_engine.py", "old text", "new text", "what this represents", ["tests/test_ffmpeg_engine.py"]),
```

Run it: `python tools/mutate.py V3`. It must say `killed`.

### 5. Run the full suite

```
pytest -q
python tools/mutate.py               # all mutants
python tools/sync_docs.py --check    # nothing is stale
```

All three must pass.

## Commits

- The first line is a Conventional Commit: `feat(engine): add H.265 video conversion`. The body says why.
- Do not change `version` in `pyproject.toml` or create tags.

## Security

Never put a real file path or a private filename in a commit, an issue or a test. Zip Slip is tested with synthetic archives.

## The website (`docs/`)

The site is a single `DownloadPage.html` deployed to GitHub Pages. Numbers that appear there come from `docs/data/project.json`.
Do not edit generated regions between `<!-- sync:... -->` markers by hand.

## Releases

Pushing a tag `vX.Y.Z` runs the release workflow: tests on every Python and system, mutation testing, PyInstaller build,
and a draft GitHub release. Publishing it by hand is what makes it public.

The tag must name the version `pyproject.toml` says it is. Change `version` in `pyproject.toml` first, then push the tag.

## Licence

By contributing you agree your work is released under the MIT licence (see `LICENSE`).
