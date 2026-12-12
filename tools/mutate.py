"""Mutation check: break the code on purpose, one small change at a time, and confirm the tests notice.

    python tools/mutate.py            # run every mutation (about 2-5 minutes)
    python tools/mutate.py Q1 F3      # only these ids
    python tools/mutate.py --list
    python tools/mutate.py --report reports/mutation.json     (machine-readable result; MUTATE_JOBS=4 to run 4 at once)

A mutant that SURVIVES (all tests still pass) means a behaviour nobody is checking. Each run happens in a
throw-away copy of the project, so the real files are never touched.
A mutant whose tests need a real browser or node reports SKIPPED where there is none (nothing could be checked: it counts
as neither caught nor missed).
"""
from __future__ import annotations

import concurrent.futures as cf
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_TESTS = ["tests/test_queue_manager.py"]
FFMPEG_TESTS = ["tests/test_ffmpeg_engine.py", "tests/test_survived_mutants.py"]
VIDEO_TESTS = ["tests/test_video_conversion.py"]
CLI_TESTS = ["tests/test_cli.py", "tests/test_survived_mutants.py"]
PROBE_TESTS = ["tests/test_probe.py", "tests/test_survived_mutants.py"]
CONFIG_TESTS = ["tests/test_config.py"]
SURVIVED_MUTANTS_TESTS = ["tests/test_survived_mutants.py"]
FAST = QUEUE_TESTS + FFMPEG_TESTS + CLI_TESTS + PROBE_TESTS + VIDEO_TESTS + CONFIG_TESTS + SURVIVED_MUTANTS_TESTS

# (id, file, old, new, what a good test suite would say, test files)
M: list[tuple[str, str, str, str, str, list[str]]] = [
    # ---- queue_manager: deduplication, scanning, ZIP handling ----
    ("Q1", "task_queue/queue_manager.py", 'if any(item["src"] == file_path for item in self.files): return False', 'if False: return False', "duplicate files are not filtered out", QUEUE_TESTS),
    ("Q2", "task_queue/queue_manager.py", 'self.files.append({"src": file_path, "name": name, "size": f"{size_mb:.2f} MB"})', 'pass', "files are not added to the queue", QUEUE_TESTS),
    ("Q3", "task_queue/queue_manager.py", "for root_dir, _, fs in os.walk(folder):", "for root_dir, _, fs in []:", "recursive folder scanning finds nothing", QUEUE_TESTS),
    ("Q4", "task_queue/queue_manager.py", "for root_dir, _, fs in os.walk(folder):\n                for f in fs:\n                    if f.lower().endswith(SUPPORTED_EXTENSIONS) or f.lower().endswith('.zip'):", "for root_dir, _, fs in os.walk(folder):\n                for f in fs:\n                    if False:", "unsupported extensions are still added in recursive scan", QUEUE_TESTS),
    ("Q5", "task_queue/queue_manager.py", "size_mb = os.path.getsize(file_path) / (1024 * 1024)", "size_mb = 0", "file sizes are always reported as zero", QUEUE_TESTS),

    # ---- ffmpeg_engine: audio codec selection ----
    ("F1", "engine/ffmpeg_engine.py", 'args += ["-acodec", codec]', "pass", "audio codec is never set", FFMPEG_TESTS),
    ("F2", "engine/ffmpeg_engine.py", 'args += ["-b:a", br]', "pass", "audio bitrate is ignored", FFMPEG_TESTS),
    ("F3", "engine/ffmpeg_engine.py", 'if "Mono" in ch:', "if False:", "mono channel setting is ignored", FFMPEG_TESTS),
    ("F4", "engine/ffmpeg_engine.py", 'if settings.get("norm"):', "if False:", "normalization is never applied", FFMPEG_TESTS),
    ("F5", "engine/ffmpeg_engine.py", 'if settings.get("denoise"):', "if False:", "denoise filter is never applied", FFMPEG_TESTS),

    # ---- ffmpeg_engine: video codec selection ----
    ("F6", "engine/ffmpeg_engine.py", 'args += ["-vcodec", vinfo["vcodec"]]', "pass", "video codec is never set", VIDEO_TESTS),
    ("F7", "engine/ffmpeg_engine.py", 'if vinfo["vcodec"] == "libx264":', "if False:", "H.264 preset/CRF is never set", VIDEO_TESTS),
    ("F8", "engine/ffmpeg_engine.py", 'if vinfo["acodec"] is None or strip_audio:', "if False:", "GIF audio is never stripped", VIDEO_TESTS),
    ("F9", "engine/ffmpeg_engine.py", "if res in RESOLUTION_MAP:", "if False:", "resolution scaling is never applied", VIDEO_TESTS),
    ("F10", "engine/ffmpeg_engine.py", 'if fmt == "gif":', "if False:", "GIF framerate is never limited", VIDEO_TESTS),

    # ---- ffmpeg_engine: progress parsing ----
    ("F11", "engine/ffmpeg_engine.py", 'if "Duration:" in line:', "if False:", "duration is never parsed, progress stays at 0%", FFMPEG_TESTS),
    ("F12", "engine/ffmpeg_engine.py", 'if "time=" in line and duration_seconds > 0:', "if False:", "progress is never updated from time=", FFMPEG_TESTS),

    # ---- ffmpeg_engine: safety ----
    ("F13", "engine/ffmpeg_engine.py", 'if os.path.abspath(current_file).lower() == os.path.abspath(final_out_path).lower():', "if False:", "source file may be overwritten by output", FFMPEG_TESTS),
    ("F14", "engine/ffmpeg_engine.py", "if not target_path.startswith(os.path.abspath(temp_dir)):", "if False:", "Zip Slip attack is not detected", FFMPEG_TESTS),

    # ---- cli: argument parsing ----
    ("C1", "cli.py", '"volume": args.volume,', '"volume": 1.0,', "volume setting is ignored in CLI", CLI_TESTS),
    ("C2", "cli.py", '"speed": args.speed,', '"speed": 1.0,', "speed setting is ignored in CLI", CLI_TESTS),
    ("C3", "cli.py", "if args.dry_run:", "if False:", "dry-run mode never activates", CLI_TESTS),

    # ---- config: migration ----
    ("CFG1", "config.py", "shutil.move(str(old), str(self.config_file))", "pass", "legacy config file is never migrated", CONFIG_TESTS),
    ("CFG2", "config.py", "if self.config_file.exists():", "if False:", "migration runs even when new config already exists", CONFIG_TESTS),

    # ---- hardware probe ----
    ("P1", "hardware/probe.py", "    @lru_cache(maxsize=1)\n    def get_cpu_cores() -> int:", "    def get_cpu_cores() -> int:", "hardware info is re-probed every call", PROBE_TESTS),
    ("P2", "hardware/probe.py", "cores = psutil.cpu_count(logical=False) or psutil.cpu_count(logical=True)", "cores = 0", "physical CPU count is always zero", PROBE_TESTS),
]


COPIED_DIRS = ("tools", "packaging", ".github", "docs")
COPIED_FILES = ("pyproject.toml", "README.md", "CONTRIBUTING.md", "AGENTS.md", "LICENSE")


def run_one(item) -> tuple[str, str, str]:
    mid, rel, old, new, what, tests = item
    src = (ROOT / rel).read_text(encoding="utf-8")
    if src.count(old) != 1:
        return mid, "BROKEN", f"pattern found {src.count(old)} times in {rel}"
    with tempfile.TemporaryDirectory(prefix=f"mut-{mid}-") as tmp:
        work = Path(tmp)
        shutil.copytree(ROOT / "engine", work / "engine", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "task_queue", work / "task_queue", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "hardware", work / "hardware", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "tests", work / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        # Copy standalone files
        for f in ("cli.py", "config.py", "main.py", "theme.py"):
            if (ROOT / f).exists():
                shutil.copy2(ROOT / f, work / f)
        for extra in COPIED_DIRS:
            if (ROOT / extra).exists():
                shutil.copytree(ROOT / extra, work / extra, ignore=shutil.ignore_patterns("__pycache__"))
        for extra in COPIED_FILES:
            if (ROOT / extra).exists():
                shutil.copy2(ROOT / extra, work / extra)
        (work / rel).write_text(src.replace(old, new), encoding="utf-8")
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests],
                cwd=work, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace",
            )
        except subprocess.TimeoutExpired:
            return mid, "killed", "timeout (a hang counts as caught)"
        out = r.stdout + r.stderr
        if r.returncode in (0, 5) and not re.search(r"\b\d+ passed\b", out):
            if re.search(r"\b\d+ skipped\b", out):
                return mid, "SKIPPED", "its tests need something that is not here"
            return mid, "BROKEN", "no test ran: the test list matches nothing"
        if "No module named pytest" in out and not re.search(r"\b\d+ (passed|failed|errors?|skipped)\b", out):
            return mid, "BROKEN", "this Python cannot import pytest, so nothing was tested"
        if r.returncode == 0:
            return mid, "SURVIVED", what
        first = next((ln for ln in out.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")), "failed")
        return mid, "killed", first[:110]


USAGE = """usage: python tools/mutate.py [ID ...] [--report FILE] [--list]

Break the code on purpose, one small change at a time, and require the tests to notice each one.
  ID ...         only these mutants (default: all)           --list     show every mutant and the bug it plants
  --report FILE  also write the results as JSON              MUTATE_JOBS=N   run N at a time (default 2)
Exit status 1 if any mutant SURVIVED (an unchecked behaviour) or is BROKEN (its pattern no longer matches the code),
2 for a bad command line (an unknown ID is an error, never a silent "0 of 0 caught")."""


def main(argv: list[str]) -> int:
    import json
    import os
    argv = list(argv)
    if "-h" in argv or "--help" in argv:
        print(USAGE)
        return 0
    report = None
    if "--report" in argv:
        i = argv.index("--report")
        if i + 1 >= len(argv) or argv[i + 1].startswith("-"):
            print("error: --report needs a file name\n" + USAGE, file=sys.stderr)
            return 2
        report = Path(argv[i + 1])
        del argv[i:i + 2]
    if "--list" in argv:
        for mid, rel, _o, _n, what, _t in M:
            print(f"{mid:4} {rel:32} {what}")
        return 0
    want = set(argv)
    unknown = sorted(want - {m[0] for m in M})
    if unknown:
        print(f"error: unknown mutant id(s): {', '.join(unknown)}  (see --list)", file=sys.stderr)
        return 2
    items = [m for m in M if not want or m[0] in want]
    meta = {m[0]: (m[1], m[4]) for m in M}
    results, bad = [], 0
    jobs = max(1, int(os.environ.get("MUTATE_JOBS", "2")))
    with cf.ThreadPoolExecutor(max_workers=jobs) as pool:
        for mid, status, info in pool.map(run_one, items):
            print(f"{mid:4} {status:9} {info}", flush=True)
            results.append({"id": mid, "status": status, "info": info, "file": meta[mid][0], "bug": meta[mid][1]})
            bad += status in ("SURVIVED", "BROKEN")
    skipped = sum(r["status"] == "SKIPPED" for r in results)
    ran = len(items) - skipped
    print(f"\n{ran - bad}/{ran} mutants caught" + ("" if not bad else f"  ·  {bad} need attention")
          + ("" if not skipped else f"  ·  {skipped} not run"))
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({
            "total": ran, "caught": ran - bad, "needs_attention": bad, "skipped": skipped,
            "results": results,
        }, indent=1, ensure_ascii=False), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
