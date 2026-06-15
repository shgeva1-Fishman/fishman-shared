# -*- coding: utf-8 -*-
"""One-shot script to update imports across both projects after fishman-shared extraction."""
import re
from pathlib import Path

# Files relocated to fishman_shared
RELOCATED = ["auth", "active_sessions", "email_2fa", "logo_data",
             "nativ", "session_persist", "sessions_db"]

# Regex patterns to replace
PATTERNS = []
for name in RELOCATED:
    # `import X` -> `from fishman_shared import X`
    PATTERNS.append((
        re.compile(rf"^(\s*)import {name}$", re.MULTILINE),
        rf"\1from fishman_shared import {name}",
    ))
    # `import X as Y` -> `from fishman_shared import X as Y`
    PATTERNS.append((
        re.compile(rf"^(\s*)import {name} as (\w+)$", re.MULTILINE),
        rf"\1from fishman_shared import {name} as \2",
    ))
    # `from X import Y` -> `from fishman_shared.X import Y`
    PATTERNS.append((
        re.compile(rf"^(\s*)from {name} import ", re.MULTILINE),
        rf"\1from fishman_shared.{name} import ",
    ))


def update_file(path: Path) -> bool:
    """Returns True if file was changed."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return False
    new_text = text
    for pat, repl in PATTERNS:
        new_text = pat.sub(repl, new_text)
    if new_text == text:
        return False
    path.write_text(new_text, encoding="utf-8")
    return True


def process_project(root: Path, skip_dirs=("venv", "__pycache__", ".git", "_parquet_cache", "tools")):
    """Walk *.py files in project root, skip relocated files (they'll be deleted)."""
    changed = []
    for py in root.rglob("*.py"):
        # Skip files in excluded dirs
        if any(part in skip_dirs for part in py.parts):
            continue
        # Skip files that ARE the relocated ones (they're being deleted)
        if py.parent == root and py.stem in RELOCATED:
            continue
        if update_file(py):
            changed.append(py.relative_to(root))
    return changed


def main():
    for proj in (Path("C:/Projects/dashboard-web"), Path("C:/Projects/dashboard-MisrotMemumanot")):
        print(f"\n=== {proj.name} ===")
        changed = process_project(proj)
        for c in changed:
            print(f"  updated: {c}")
        print(f"  total: {len(changed)} files")


if __name__ == "__main__":
    main()
