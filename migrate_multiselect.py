# -*- coding: utf-8 -*-
"""One-shot migration: replace st.multiselect with smart_multiselect."""
import re
from pathlib import Path

# Pattern: st.multiselect(
#     "label",  options_var,
#     default=[],  key="some_key",
#     placeholder="...",
# )
# Captures: (label, options_var, key)
PATTERN = re.compile(
    r'st\.multiselect\(\s*'
    r'"([^"]+)",\s*'         # 1: label
    r'(\w+),\s*'             # 2: options variable
    r'default=\[\],\s*'
    r'key="([^"]+)",\s*'     # 3: key
    r'placeholder="[^"]*",?\s*'
    r'\)',
    re.DOTALL,
)


def update_file(path: Path) -> tuple[bool, int]:
    text = path.read_text(encoding="utf-8")
    original = text

    def _repl(m):
        label, options_var, key = m.group(1), m.group(2), m.group(3)
        return f'smart_multiselect("{label}", {options_var}, key="{key}")'

    new_text, n = PATTERN.subn(_repl, text)
    if n == 0:
        return False, 0

    # Add import if needed
    if "smart_multiselect" in new_text and "from fishman_shared.dashboards_ui import" not in new_text:
        # Insert after last top-level import
        lines = new_text.split("\n")
        last_import = -1
        for i, line in enumerate(lines):
            if line.startswith("import ") or (line.startswith("from ") and " import " in line):
                last_import = i
        if last_import >= 0:
            lines.insert(last_import + 1,
                         "from fishman_shared.dashboards_ui import smart_multiselect")
            new_text = "\n".join(lines)
    elif "smart_multiselect" in new_text and "from fishman_shared.dashboards_ui" in new_text:
        # File already imports from fishman_shared.dashboards_ui; ensure smart_multiselect is in import
        def _ensure(m):
            existing = m.group(1)
            if "smart_multiselect" in existing:
                return m.group(0)
            return f"from fishman_shared.dashboards_ui import {existing}, smart_multiselect"
        new_text = re.sub(
            r"from fishman_shared\.dashboards_ui import ((?!\()[^\n]+)",
            _ensure, new_text, count=1,
        )

    path.write_text(new_text, encoding="utf-8")
    return True, n


def main():
    skip_parts = ("venv", "__pycache__", "_parquet_cache", "tools", "fishman_shared")
    total_files = 0
    total_n = 0
    for root in (Path("C:/Projects/dashboard-web/dashboards"),
                 Path("C:/Projects/dashboard-MisrotMemumanot/dashboards")):
        for py in root.rglob("*.py"):
            if any(p in skip_parts for p in py.parts):
                continue
            changed, n = update_file(py)
            if changed:
                total_files += 1
                total_n += n
                print(f"  {n}x  {py.name}")
    print(f"\nTotal: {total_n} multiselects across {total_files} files")


if __name__ == "__main__":
    main()
