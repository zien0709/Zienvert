"""SSOT limits self-check (zinc style): every claim in docs/data/limits.json must stay true.

A "cannot" item names a test that fails the day it stops being true. This file
makes sure those proof tests actually exist, and re-asserts a few behaviours
directly so the list cannot quietly go out of date.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _limits():
    return json.loads((ROOT / "docs" / "data" / "limits.json").read_text(encoding="utf-8"))


def test_every_proof_resolves():
    """Each proof must point at something real — a test function, a file, or a source URL.

    A broken proof means the list has silently gone out of date.
    """
    for item in _limits()["items"]:
        proof = item.get("proof", {})
        if "test" in proof:
            file, _, func = proof["test"].partition("::")
            p = ROOT / file
            assert p.exists(), f"{item['id']}: proof file missing: {file}"
            tree = ast.parse(p.read_text(encoding="utf-8"))
            names = {
                n.name for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            assert func in names, f"{item['id']}: proof test {func} not found in {file}"
        elif "file" in proof:
            assert (ROOT / proof["file"]).exists(), f"{item['id']}: proof file missing: {proof['file']}"


def test_ai_engine_is_placeholder():
    """AI engine must stay a placeholder until the lazy-load wiring is actually done."""
    src = (ROOT / "engine" / "ai_engine.py").read_text(encoding="utf-8")
    low = src.lower()
    assert "onnxruntime" not in low
    assert "demucs" not in low
    assert "whisper" not in low
    assert len(src.splitlines()) < 20


def test_video_uses_software_codecs():
    """Video encoding uses software codecs only — no NVENC/AMF/QSV wired in."""
    from engine.ffmpeg_engine import VIDEO_CODECS

    allowed = {"libx264", "libx265", "libvpx-vp9", "gif"}
    for fmt, v in VIDEO_CODECS.items():
        assert v["vcodec"] in allowed, f"{fmt} uses non-software codec {v['vcodec']}"
