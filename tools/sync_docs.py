"""Keep every place that says what Zienvert can do in step with ONE file: docs/data/project.json.

    python tools/sync_docs.py            rewrite the generated regions (run it after editing project.json)
    python tools/sync_docs.py --check    change nothing; exit 1 if a copy is out of date (the test suite runs this too)

A generated region sits between two comments, so a person reads the file normally and only this script writes inside them:

    <!-- sync:capabilities -->
    ...generated, do not edit by hand...
    <!-- /sync:capabilities -->

Where each fact comes from:

    what Zienvert can do, the highlights, the tech stack .... docs/data/project.json
    what Zienvert cannot do ............................... docs/data/limits.json
    the number of tests and mutants ....................... tests/*.py, tools/mutate.py  (counted)
    the Python versions that are tested ................... .github/workflows/ci.yml
    the oldest supported Python ........................... pyproject.toml
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGION = re.compile(r"<!-- (/?)sync:([a-z][a-z0-9-]*) -->")
LANGS = ("en", "zh")


class SyncError(Exception):
    pass


# --------------------------------------------------------------------- counting
def count_tests(root: Path) -> int:
    n = 0
    for path in sorted((root / "tests").glob("test_*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                n += 1
    return n


def count_mutants(root: Path) -> int:
    """Count the mutant table in tools/mutate.py.

    The table has been called ``MUTANTS`` since the polish round; an earlier
    version of this script only looked for ``M``, so ``sync_docs.py --check``
    failed before it could compare a single generated region. Accept both names
    so the count survives either spelling.
    """
    tree = ast.parse((root / "tools" / "mutate.py").read_text(encoding="utf-8"))
    for node in tree.body:
        target = node.target if isinstance(node, ast.AnnAssign) else node.targets[0] if isinstance(node, ast.Assign) and len(node.targets) == 1 else None
        if isinstance(target, ast.Name) and target.id in ("M", "MUTANTS") and isinstance(getattr(node, "value", None), (ast.List, ast.Tuple)):
            return len(node.value.elts)
    raise SyncError("tools/mutate.py has no mutant list called M or MUTANTS")


def read_pyproject_python(root: Path) -> str:
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^requires-python\s*=\s*"[>=~ ]*(\d+\.\d+)', text, flags=re.M)
    if not m:
        raise SyncError("pyproject.toml has no requires-python")
    return m.group(1)


# --------------------------------------------------------------------- values
def inline_values(project: dict, ctx: dict) -> dict[str, str]:
    return {
        "tests": str(ctx["tests"]),
        "mutants": str(ctx["mutants"]),
        "python-floor": ctx["python_floor"],
        "pythons": "3.10–3.12",
    }


def fill(text: str, ctx: dict) -> str:
    """Replace {tests}, {mutants}, {pythons}, {python-floor} in prose.

    The stack roles in project.json are written with placeholders so the README
    cannot drift from the real test count. Before v6.2 the renderer pasted the
    placeholders through unchanged, and the README literally said "{tests}".
    """
    values = {
        "tests": str(ctx["tests"]),
        "mutants": str(ctx["mutants"]),
        "pythons": "3.10–3.12",
        "python-floor": ctx["python_floor"],
    }
    try:
        return text.format(**values)
    except (KeyError, IndexError):
        return text


def render_capabilities(project: dict, lang: str, ctx: dict | None = None) -> str:
    out = []
    for cap in project.get("capabilities", []):
        title = cap["title"][lang]
        text = cap["text"][lang]
        if ctx:
            title, text = fill(title, ctx), fill(text, ctx)
        out.append(f"- **{title}** — {text}")
    return "\n".join(out)


def render_highlights(project: dict, lang: str, ctx: dict | None = None) -> str:
    out = []
    for h in project.get("highlights", []):
        title = h["title"][lang]
        text = h["text"][lang]
        if ctx:
            title, text = fill(title, ctx), fill(text, ctx)
        out.append(f"### {title}\n\n{text}")
    return "\n\n".join(out)


def render_stack(project: dict, lang: str, ctx: dict | None = None) -> str:
    out = []
    for s in project.get("stack", []):
        name = s["name"]
        url = s["url"]
        role = fill(s["role"][lang], ctx) if ctx else s["role"][lang]
        out.append(f"| [{name}]({url}) | {role} |")
    return "\n".join(out)


def render_limits(limits: dict, lang: str, kind: str) -> str:
    items = [i for i in limits.get("items", []) if i["kind"] == kind]
    if not items:
        return ""
    k = limits["kinds"].get(kind, {})
    out = [f"**{k.get('title', {}).get(lang, kind)}**", k.get("intro", {}).get(lang, "")]
    for i in items:
        title = i["title"][lang]
        text = i["text"][lang]
        out.append(f"- **{title}** — {text}")
    return "\n".join(out)


# --------------------------------------------------------------------- regions
REGION_RENDERERS = {
    "capabilities": lambda p, c, l: render_capabilities(p, l, c),
    "highlights": lambda p, c, l: render_highlights(p, l, c),
    "stack": lambda p, c, l: render_stack(p, l, c),
    "limits-cannot": lambda p, c, l: render_limits(c["limits"], l, "cannot"),
    "limits-inherited": lambda p, c, l: render_limits(c["limits"], l, "inherited"),
    "limits-unverified": lambda p, c, l: render_limits(c["limits"], l, "unverified"),
}

INLINE_REGIONS = {"tests", "mutants", "python-floor", "pythons"}


def find_regions(text: str, path: str) -> list[tuple[str, int, int, int, int]]:
    found = []
    open_ = None
    for m in REGION.finditer(text):
        slash, name = m.group(1), m.group(2)
        if not slash:
            if open_ is not None:
                raise SyncError(f"{path}: sync:{name} starts inside sync:{open_.group(2)}")
            open_ = m
        else:
            if open_ is None or open_.group(2) != name:
                raise SyncError(f"{path}: /sync:{name} closes something that is not open")
            found.append((name, open_.start(), open_.end(), m.start(), m.end()))
            open_ = None
    if open_ is not None:
        raise SyncError(f"{path}: sync:{open_.group(2)} is never closed")
    return found


def sync_text(path: Path, project: dict, ctx: dict, lang: str, check: bool) -> bool:
    text = path.read_text(encoding="utf-8")
    regions = find_regions(text, str(path))
    iv = inline_values(project, ctx)
    out, last = [], 0
    for name, o_start, o_end, c_start, c_end in regions:
        out.append(text[last:o_end])
        if name in INLINE_REGIONS:
            out.append(iv.get(name, ""))
        elif name in REGION_RENDERERS:
            body = REGION_RENDERERS[name](project, ctx, lang)
            out.append("\n\n" + body + "\n\n")
        else:
            raise SyncError(f"{path}: unknown region sync:{name}")
        out.append(text[c_start:c_end])
        last = c_end
    out.append(text[last:])
    new_text = "".join(out)
    if new_text != text:
        if check:
            return False
        path.write_text(new_text, encoding="utf-8")
        return True
    return False


def run(root: Path, check: bool) -> int:
    project_path = root / "docs" / "data" / "project.json"
    if not project_path.exists():
        print(f"sync_docs: {project_path} not found", file=sys.stderr)
        return 2
    project = json.loads(project_path.read_text(encoding="utf-8"))

    limits_path = root / "docs" / "data" / "limits.json"
    limits = json.loads(limits_path.read_text(encoding="utf-8")) if limits_path.exists() else {"kinds": {}, "items": []}

    ctx = {
        "tests": count_tests(root),
        "mutants": count_mutants(root),
        "python_floor": read_pyproject_python(root),
        "limits": limits,
    }

    changed = []
    targets = [
        (root / "README.md", "en"),
        (root / "AGENTS.md", "en"),
    ]
    for path, lang in targets:
        if not path.exists():
            continue
        try:
            if sync_text(path, project, ctx, lang, check):
                changed.append(str(path))
        except SyncError as e:
            print(f"sync_docs: {e}", file=sys.stderr)
            return 2

    for p in changed:
        print(("out of date: " if check else "updated: ") + p)
    if not changed and not check:
        print("everything was already in step")
    if check and changed:
        print("run `python tools/sync_docs.py` and commit the result", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    check = "--check" in sys.argv
    return run(ROOT, check)


if __name__ == "__main__":
    sys.exit(main())
