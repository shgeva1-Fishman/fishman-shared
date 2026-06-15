# -*- coding: utf-8 -*-
"""One-shot migration: replace duplicate UI messages with M.NAME from fishman_shared.messages."""
import re
from pathlib import Path

# Mapping of EXACT string literal → M.constant_name
# Only includes high-confidence consolidations.
REPLACEMENTS = {
    # NO_DATA_PERIOD (most common — 40+ occurrences combined)
    '"אין נתונים לתקופה הנבחרת."': "M.NO_DATA_PERIOD",
    '"אין נתונים בתקופה הנבחרת."': "M.NO_DATA_PERIOD",
    '"אין נתונים להצגה לחודש שנבחר."': "M.NO_DATA_PERIOD",
    '"אין שורות עם נתונים לתקופה הנבחרת."': "M.NO_DATA_PERIOD",
    '"אין שורות לתקופה הנבחרת."': "M.NO_DATA_PERIOD",

    # NO_DATA (generic)
    '"אין נתונים להצגה."': "M.NO_DATA",
    '"אין שורות עם נתונים."': "M.NO_DATA",

    # NO_DATA_FILTERS
    '"אין נתונים עבור הסינון הנבחר."': "M.NO_DATA_FILTERS",
    '"אין נתונים להצגה לפי הפילטרים שנבחרו."': "M.NO_DATA_FILTERS",
    '"אין נתונים לחתך הנבחר."': "M.NO_DATA_FILTERS",
    '"אין שורות המתאימות לסינון."': "M.NO_DATA_FILTERS",

    # SELECT_RECIPIENT
    '"בחר רשות בסרגל הצד."': "M.SELECT_RECIPIENT",
    '"👈 בחר רשות בסרגל הצד כדי להתחיל."': "M.SELECT_RECIPIENT_HINT",

    # SAVED_REFRESHING
    '"✅ נשמר. מרענן..."': "M.SAVED_REFRESHING",

    # SAVED
    '"✅ נשמר."': "M.SAVED",

    # DELETED
    '"✅ הרשימה נמחקה."': "M.DELETED",

    # 2FA
    '"📧 קוד חדש נשלח. בדוק את המייל."': "M.CODE_SENT_NEW",
}


def update_file(path: Path) -> tuple[bool, int]:
    """Returns (changed, num_replacements)."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return False, 0

    original = text
    n = 0
    for literal, constant in REPLACEMENTS.items():
        count = text.count(literal)
        if count > 0:
            text = text.replace(literal, constant)
            n += count

    if n > 0 and text != original:
        # Add import if needed
        if "from fishman_shared.messages import M" not in text:
            lines = text.split("\n")
            # Find last top-level import line
            last_import = -1
            for i, line in enumerate(lines):
                if (line.startswith("import ") or
                        (line.startswith("from ") and " import " in line)):
                    last_import = i
            if last_import >= 0:
                lines.insert(last_import + 1,
                             "from fishman_shared.messages import M")
                text = "\n".join(lines)
            else:
                text = "from fishman_shared.messages import M\n" + text

        path.write_text(text, encoding="utf-8")
        return True, n
    return False, 0


def main():
    total_files = 0
    total_replacements = 0
    skip_parts = ("venv", "__pycache__", "_parquet_cache", "tools", "fishman_shared")
    for root in (Path("C:/Projects/dashboard-web"),
                 Path("C:/Projects/dashboard-MisrotMemumanot")):
        for py in root.rglob("*.py"):
            if any(p in skip_parts for p in py.parts):
                continue
            changed, n = update_file(py)
            if changed:
                total_files += 1
                total_replacements += n
                print(f"  {n}x  {py.relative_to(root)}")
    print(f"\nTotal: {total_replacements} replacements across {total_files} files")


if __name__ == "__main__":
    main()
