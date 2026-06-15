# -*- coding: utf-8 -*-
"""One-shot migration: replace hardcoded ttl=1800/300 with CACHE_TTL_LONG/SHORT."""
import re
from pathlib import Path


def update_file(path: Path) -> tuple[bool, int]:
    """Returns (changed, num_replacements)."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return False, 0

    original = text
    n_long = len(re.findall(r"\bttl=1800\b", text))
    n_short = len(re.findall(r"\bttl=300\b", text))

    if n_long == 0 and n_short == 0:
        return False, 0

    text = re.sub(r"\bttl=1800\b", "ttl=CACHE_TTL_LONG", text)
    text = re.sub(r"\bttl=300\b", "ttl=CACHE_TTL_SHORT", text)

    # Add import if not present and constants are used
    if "CACHE_TTL_LONG" in text or "CACHE_TTL_SHORT" in text:
        if "from fishman_shared.constants import" not in text:
            # Find a good place to insert the import (after other imports)
            lines = text.split("\n")
            insert_idx = 0
            for i, line in enumerate(lines):
                if line.startswith("import ") or line.startswith("from "):
                    insert_idx = i + 1
                elif insert_idx > 0 and line.strip() == "":
                    break
            names = []
            if "CACHE_TTL_LONG" in text:
                names.append("CACHE_TTL_LONG")
            if "CACHE_TTL_SHORT" in text:
                names.append("CACHE_TTL_SHORT")
            import_line = f"from fishman_shared.constants import {', '.join(names)}"
            lines.insert(insert_idx, import_line)
            text = "\n".join(lines)
        else:
            # Already imports from fishman_shared.constants — add names to existing
            def _extend(m):
                existing = m.group(1)
                if "CACHE_TTL_LONG" in text and "CACHE_TTL_LONG" not in existing:
                    existing += ", CACHE_TTL_LONG"
                if "CACHE_TTL_SHORT" in text and "CACHE_TTL_SHORT" not in existing:
                    existing += ", CACHE_TTL_SHORT"
                return f"from fishman_shared.constants import {existing}"
            text = re.sub(
                r"from fishman_shared\.constants import ([^\n]+)",
                _extend, text, count=1,
            )

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True, n_long + n_short
    return False, 0


def main():
    total_files = 0
    total_replacements = 0
    skip_parts = ("venv", "__pycache__", "_parquet_cache")
    for root in (Path("C:/Projects/dashboard-web"),
                 Path("C:/Projects/dashboard-MisrotMemumanot")):
        for py in root.rglob("*.py"):
            if any(p in skip_parts for p in py.parts):
                continue
            changed, n = update_file(py)
            if changed:
                total_files += 1
                total_replacements += n
                rel = py.relative_to(py.parent.parent if py.parent.parent != root else root)
                print(f"  {n}× in {rel}")
    print(f"\nTotal: {total_replacements} replacements across {total_files} files")


if __name__ == "__main__":
    main()
