"""The generated parts of README.md and AGENTS.md must be in step.

`tools/sync_docs.py --check` is the contract: it counts tests and mutants from
the source and compares every `<!-- sync:... -->` region. If it fails, the
README is telling users a number that is no longer true.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_generated_docs_are_in_step():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "sync_docs.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 0, (
        "tools/sync_docs.py --check failed; run `python tools/sync_docs.py` "
        f"and commit the result.\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )


def test_readme_has_no_unresolved_placeholders():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for placeholder in ("{tests}", "{mutants}", "{pythons}", "{python-floor}"):
        assert placeholder not in readme, f"README still says {placeholder}"
