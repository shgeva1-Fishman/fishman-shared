# -*- coding: utf-8 -*-
"""One-shot migration: replace local _rewrite_block/_escape_str with fishman_shared.python_code_io."""
import re
from pathlib import Path

FILES = [
    "aluiot_data.py", "bs214_data.py", "eshkol214_data.py",
    "gananot_data.py", "gananot_ezor_data.py", "hatab_data.py",
    "megamot_data.py", "moadon_data.py", "sharatim_yoha_data.py",
    "work_hours_data.py", "yesodi_data.py",
]
ROOT = Path("C:/Projects/dashboard-MisrotMemumanot")


# Patterns for local _rewrite_block (slight variations across files)
REWRITE_BLOCK_PATTERN = re.compile(
    r"def _rewrite_block\(var_name: str, new_block: str\) -> None:\s*\n"
    r"(?:    .*\n)*?"  # function body
    r"    _THIS_FILE\.write_text\(new_content, encoding=\"utf-8\"\)\n",
    re.MULTILINE,
)

ESCAPE_STR_PATTERN = re.compile(
    r"def _escape_str\(s: str\) -> str:\s*\n"
    r"(?:    .*\n){1,3}",
    re.MULTILINE,
)


def update_file(path: Path) -> dict:
    """Returns dict of what changed."""
    text = path.read_text(encoding="utf-8")
    original = text
    changed = {}

    # Try to remove _rewrite_block definition (and its 2 surrounding blank lines)
    if "_rewrite_block" in text:
        m = REWRITE_BLOCK_PATTERN.search(text)
        if m:
            text = text[:m.start()] + text[m.end():]
            changed["removed_rewrite_block"] = True

    # Remove _escape_str definition
    if "_escape_str" in text:
        m = ESCAPE_STR_PATTERN.search(text)
        if m:
            text = text[:m.start()] + text[m.end():]
            changed["removed_escape_str"] = True

    # If we removed something, add the import
    if changed:
        # Add import — try to place near other top-level imports
        import_line = (
            "from fishman_shared.python_code_io import (\n"
            "    rewrite_python_list_block as _rewrite_block_impl,\n"
            "    escape_python_str as _escape_str,\n"
            ")\n"
        )
        # Find last `from X import Y` or `import X` at top
        last_import = 0
        for m in re.finditer(r"^(from \S+ import .+|import \S+)$",
                              text, re.MULTILINE):
            last_import = m.end()
        if last_import > 0:
            text = (text[:last_import] + "\n" + import_line.rstrip()
                    + text[last_import:])
        else:
            text = import_line + "\n" + text

        # Add wrapper for _rewrite_block (since it took only var_name + new_block,
        # but new helper needs target_file too)
        if changed.get("removed_rewrite_block"):
            # Find _THIS_FILE definition
            this_file_line = re.search(r"_THIS_FILE\s*=\s*Path\(__file__\)", text)
            if this_file_line:
                # Insert wrapper after _THIS_FILE definition
                # Find end of that line
                end = text.find("\n", this_file_line.end()) + 1
                wrapper = (
                    "\n\n"
                    "def _rewrite_block(var_name: str, new_block: str) -> None:\n"
                    '    """Wrapper — uses fishman_shared.python_code_io.rewrite_python_list_block."""\n'
                    "    _rewrite_block_impl(_THIS_FILE, var_name, new_block)\n"
                )
                text = text[:end] + wrapper + text[end:]

    if text != original:
        path.write_text(text, encoding="utf-8")
        return changed
    return {}


def main():
    for fname in FILES:
        p = ROOT / fname
        if not p.exists():
            print(f"SKIP missing: {fname}")
            continue
        changed = update_file(p)
        if changed:
            print(f"  {fname}: {', '.join(changed.keys())}")
        else:
            print(f"  {fname}: no changes (pattern not matched?)")


if __name__ == "__main__":
    main()
