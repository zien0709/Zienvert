#!/usr/bin/env python3
"""Mutation testing tool for Zienvert.

Breaks one line of code at a time (plants a "mutant") and runs the test suite.
If all tests still pass, the mutant SURVIVED — meaning there's no test catching
that bug. The test suite should be updated to kill the mutant.

Usage:
    python tools/mutate.py              # Run all mutants
    python tools/mutate.py F1 F3 C2     # Run specific mutants
    python tools/mutate.py --list       # Show all mutants
    python tools/mutate.py --report reports/mutation.json  # Save results
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

# Mutant definitions: (id, file, line_old, line_new, description)
MUTANTS = [
    # Queue manager
    ("Q1", "task_queue/queue_manager.py",
     'if key in self._keys:',
     "if False:",
     "Queue dedup always disabled"),
    ("Q2", "task_queue/queue_manager.py",
     'self.files.append({"src": file_path, "name": name, "size": f"{size_mb:.2f} MB"})',
     "pass",
     "Files never added to queue"),
    ("Q3", "task_queue/queue_manager.py",
     'for root_dir, _, fs in os.walk(folder):',
     "for root_dir, _, fs in []:",
     "Recursive scan never walks subdirs"),
    ("Q4", "task_queue/queue_manager.py",
     "if f.lower().endswith(SUPPORTED_EXTENSIONS) or f.lower().endswith('.zip'):",
     "if False:",
     "Extension filter disabled"),
    ("Q5", "task_queue/queue_manager.py",
     "size_mb = os.path.getsize(file_path) / (1024 * 1024)",
     "size_mb = 0.0",
     "File size always 0"),
    ("Q6", "task_queue/queue_manager.py",
     'key = self._norm_key(file_path)',
     'key = file_path',
     "Queue dedup not normalized"),
    ("Q7", "task_queue/queue_manager.py",
     'self._keys.clear()',
     'pass',
     "Queue clear doesn't reset keys"),

    # FFmpeg engine
    ("F1", "engine/ffmpeg_engine.py",
     'args += ["-acodec", codec]',
     'pass',
     "Audio codec never set"),
    ("F2", "engine/ffmpeg_engine.py",
     'args += ["-b:a", br]',
     'pass',
     "Audio bitrate never set"),
    ("F3", "engine/ffmpeg_engine.py",
     'if "Mono" in ch:',
     'if False:',
     "Mono channel ignored"),
    ("F4", "engine/ffmpeg_engine.py",
     'if settings.get("norm"):',
     'if False:',
     "Normalization disabled"),
    ("F5", "engine/ffmpeg_engine.py",
     'if settings.get("denoise"):',
     'if False:',
     "Denoise disabled"),
    ("F6", "engine/ffmpeg_engine.py",
     'args += ["-vcodec", vinfo["vcodec"]]',
     'pass',
     "Video codec never set"),
    ("F7", "engine/ffmpeg_engine.py",
     'if vinfo["vcodec"] == "libx264":',
     'if False:',
     "H.264 preset/CRF disabled"),
    ("F8", "engine/ffmpeg_engine.py",
     'if vinfo["acodec"] is None or strip_audio:',
     'if False:',
     "Audio stripping disabled"),
    ("F9", "engine/ffmpeg_engine.py",
     'if res in RESOLUTION_MAP:',
     'if False:',
     "Resolution scaling disabled"),
    ("F10", "engine/ffmpeg_engine.py",
     'if fmt == "gif":',
     'if False:',
     "GIF framerate limit disabled"),
    ("F11", "engine/ffmpeg_engine.py",
     'if "Duration:" in line:',
     'if False:',
     "Duration parsing disabled"),
    ("F12", "engine/ffmpeg_engine.py",
     'if "time=" in line and duration_seconds > 0:',
     'if False:',
     "Progress update disabled"),
    ("F13", "engine/ffmpeg_engine.py",
     'if os.path.abspath(current_file).lower() == os.path.abspath(final_out_path).lower():',
     'if False:',
     "Source overwrite protection disabled"),
    ("F14", "engine/ffmpeg_engine.py",
     'if not safe:',
     'if False:',
     "Zip Slip path traversal check disabled"),
    ("F15", "engine/ffmpeg_engine.py",
     'safe = os.path.commonpath([temp_root, target_path]) == temp_root',
     'safe = True',
     "Zip Slip commonpath check disabled"),
    ("F16", "engine/ffmpeg_engine.py",
     'if settings.get("delete_after") and not is_zip_task and not check_cancel() and file_had_success:',
     'if settings.get("delete_after") and not is_zip_task and not check_cancel():',
     "delete_after doesn't check file_had_success"),
    ("F17", "engine/ffmpeg_engine.py",
     'while remaining < 0.5:',
     'while False:',
     "atempo chain for < 0.5 disabled"),
    ("F18", "engine/ffmpeg_engine.py",
     'while remaining > 2.0:',
     'while False:',
     "atempo chain for > 2.0 disabled"),
    ("F19", "engine/ffmpeg_engine.py",
     'elif vinfo["vcodec"] in ("libx264", "libx265"):',
     'elif False:',
     "Even dimension floor disabled"),
    ("F20", "engine/ffmpeg_engine.py",
     'elif vinfo["vcodec"] == "libx265":',
     'elif False:',
     "H.265 preset/CRF disabled"),
    ("F21", "engine/ffmpeg_engine.py",
     'while os.path.exists(final_zip_path):',
     'while False:',
     "zip_after uniquify disabled"),
    ("F22", "engine/ffmpeg_engine.py",
     'elif not self.is_video_source(current_file):',
     'elif False:',
     "video target not skipped for audio source"),
    ("F23", "engine/ffmpeg_engine.py",
     'if send2trash:',
     'if True:',
     "missing send2trash falls through to permanent delete"),

    # UI -> engine settings contract
    ("U1", "ui/settings.py",
     '"video_strip_audio": bool(video_strip_audio),',
     '"strip_audio": bool(video_strip_audio),',
     "GUI uses the wrong strip-audio key"),

    # CLI
    ("C1", "cli.py",
     '"volume": args.volume,',
     '"volume": 1.0,',
     "Volume arg ignored"),
    ("C2", "cli.py",
     '"speed": args.speed,',
     '"speed": 1.0,',
     "Speed arg ignored"),
    ("C3", "cli.py",
     'if args.dry_run:',
     'if False:',
     "Dry-run disabled"),
    ("C4", "cli.py",
     'return 0',
     'return 1',
     "Exit code success changed"),
    ("C5", "cli.py",
     'return 1',
     'return 0',
     "Exit code failure changed"),
    ("C6", "cli.py",
     'parser.error("--speed 必須大於 0")',
     'pass',
     "Speed validation disabled"),
    ("C7", "cli.py",
     'parser.error("--end 必須大於 --start")',
     'pass',
     "Trim validation disabled"),

    # Config
    ("CFG1", "config.py",
     'shutil.move(str(old), str(self.config_file))',
     'pass',
     "Config migration disabled"),
    ("CFG2", "config.py",
     'if self.config_file.exists():',
     'if False:',
     "Migration overwrite protection disabled"),
    ("CFG3", "config.py",
     'tmp_path = self.config_file.with_suffix(".json.tmp")',
     'tmp_path = self.config_file',
     "Atomic save disabled"),
    ("CFG4", "config.py",
     'if key in data and isinstance(data[key], type(default)):',
     'if key in data:',
     "Typed merge disabled"),

    # Hardware probe
    ("P1", "hardware/probe.py",
     '@lru_cache(maxsize=1)',
     '# @lru_cache(maxsize=1)',
     "lru_cache disabled"),
    ("P2", "hardware/probe.py",
     'cores = psutil.cpu_count(logical=False) or psutil.cpu_count(logical=True)',
     'cores = 0',
     "CPU core count always 0"),
]


def list_mutants():
    """Print all mutant definitions."""
    print(f"{'ID':<6} {'File':<30} {'Description'}")
    print("=" * 80)
    for mid, file, _, _, desc in MUTANTS:
        print(f"{mid:<6} {file:<30} {desc}")


def run_mutant(mid: str, project_root: Path) -> dict:
    """Run a single mutant test.

    Returns dict with keys: id, status (killed/survived/broken), details
    """
    # Find mutant definition
    mutant = next((m for m in MUTANTS if m[0] == mid), None)
    if not mutant:
        return {"id": mid, "status": "broken", "details": "Unknown mutant ID"}

    _, file, line_old, line_new, desc = mutant
    file_path = project_root / file

    # Read source
    try:
        source = file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"id": mid, "status": "broken", "details": f"File not found: {file}"}

    # Check line exists
    if line_old not in source:
        return {"id": mid, "status": "broken", "details": f"Line not found in {file}"}

    # Create temp copy
    temp_dir = project_root / f".mutant_{mid}"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)

    try:
        # Copy relevant dirs. `tools` is needed because test_sync_docs runs
        # tools/sync_docs.py inside the mutant copy. `docs` is copied by parts:
        # only docs/data and the architecture files are read by tests, while
        # docs/Portable can be >100 MB of binaries and would be copied once per
        # mutant.
        for dir_name in ["engine", "task_queue", "hardware", "tests", "ui", "tools"]:
            src_dir = project_root / dir_name
            if src_dir.exists():
                shutil.copytree(src_dir, temp_dir / dir_name)
        docs_src = project_root / "docs"
        if docs_src.exists():
            (temp_dir / "docs").mkdir(parents=True, exist_ok=True)
            data_src = docs_src / "data"
            if data_src.exists():
                shutil.copytree(data_src, temp_dir / "docs" / "data")
            for doc in docs_src.glob("architecture.*.md"):
                shutil.copy2(doc, temp_dir / "docs" / doc.name)

        # Copy root files
        for f in [
            "cli.py",
            "config.py",
            "main.py",
            "pyproject.toml",
            "theme.py",
            "version.py",
            "README.md",
            "AGENTS.md",
        ]:
            src_file = project_root / f
            if src_file.exists():
                shutil.copy2(src_file, temp_dir / f)

        # Apply mutation
        temp_file = temp_dir / file
        temp_source = temp_file.read_text(encoding="utf-8")
        mutated_source = temp_source.replace(line_old, line_new, 1)
        temp_file.write_text(mutated_source, encoding="utf-8")

        # Run tests
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "-q", "-x", "--tb=no"],
            cwd=temp_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )

        if result.returncode == 0:
            return {"id": mid, "status": "survived", "details": desc}
        else:
            return {"id": mid, "status": "killed", "details": desc}

    except subprocess.TimeoutExpired:
        return {"id": mid, "status": "broken", "details": "Test timeout"}
    except Exception as e:
        return {"id": mid, "status": "broken", "details": str(e)}
    finally:
        # Cleanup
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Mutation testing for Zienvert")
    parser.add_argument("mutants", nargs="*", help="Mutant IDs to test (default: all)")
    parser.add_argument("--list", action="store_true", help="List all mutants")
    parser.add_argument("--report", type=Path, help="Save results to JSON file")

    args = parser.parse_args()

    if args.list:
        list_mutants()
        return 0

    project_root = Path(__file__).resolve().parent.parent
    mutant_ids = args.mutants if args.mutants else [m[0] for m in MUTANTS]

    print(f"Running {len(mutant_ids)} mutant tests...")
    print("=" * 80)

    results = []
    killed = 0
    survived = 0
    broken = 0

    for mid in mutant_ids:
        result = run_mutant(mid, project_root)
        results.append(result)

        status = result["status"]
        details = result["details"]

        if status == "killed":
            killed += 1
            print(f"{mid:<6} KILLED   {details}")
        elif status == "survived":
            survived += 1
            print(f"{mid:<6} SURVIVED {details}")
        else:
            broken += 1
            print(f"{mid:<6} BROKEN   {details}")

    print("=" * 80)
    print(f"Results: {killed} killed, {survived} survived, {broken} broken")
    print(f"Mutation score: {killed}/{len(mutant_ids)} = {100*killed/len(mutant_ids):.1f}%")

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps({
            "killed": killed,
            "survived": survived,
            "broken": broken,
            "score": f"{100*killed/len(mutant_ids):.1f}%",
            "results": results,
        }, indent=2, ensure_ascii=False))
        print(f"Report saved to: {args.report}")

    # A broken mutant means the tool could not apply the change, so the score
    # says nothing about that line. Treat it as a failure for CI: a stale
    # mutant string must be fixed, not silently skipped.
    return 1 if (survived > 0 or broken > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
