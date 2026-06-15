# -*- coding: utf-8 -*-
"""
python_code_io — helpers ל-rewriting in-place של מבני נתונים בקבצי Python.

⚠️ דפוס מסוכן: שכתוב regex של ליטרל list[dict] בקובץ Python.
המודול הזה מרכז את הדפוס שכבר היה משוכפל ב-11 קבצי `*_data.py` ב-MM:
    eshkol214_data, gananot_data, gananot_ezor_data, hatab_data, megamot_data,
    moadon_data, sharatim_yoha_data, work_hours_data, yesodi_data,
    aluiot_data, bs214_data

הפתרון העדיף לעתיד: לעבור ל-data/*.json עם atomic write
(כמו mosadot_data.save_constants). עד שזה יקרה, ה-helpers כאן מאפשרים
לכל הקבצים להשתמש באותו קוד.

הועברו ל-fishman_shared ב-2026-06-15 (audit cleanup, ב-deep refactor).
"""
from __future__ import annotations

import os
import re
from pathlib import Path


def escape_python_str(s) -> str:
    """ברח (escape) מחרוזת לשימוש בליטרל "..." בקובץ Python.

    מבריח רק backslash וגרשיים כפולים — מספיק לתוכן עברי רגיל.
    אינו מבריח \\n, \\t וכו' — אם יש לך multi-line strings, עטוף ב-triple-quoted.
    """
    return str(s).replace("\\", "\\\\").replace("\"", "\\\"")


def rewrite_python_list_block(target_file: Path, var_name: str,
                               new_block: str) -> None:
    """שכתוב atomic של ליטרל list[dict] בקובץ Python.

    חיפוש: `VAR_NAME: list[dict] = [...]` (כולל את ה-`]` הסוגר).
    החלפה ב-`new_block` שלם.

    Args:
        target_file: נתיב לקובץ Python שמכיל את הליטרל.
        var_name: שם המשתנה (לדוגמה "ALUIOT_LIST").
        new_block: הטקסט המלא להחליף בו (חייב להתחיל ב-`VAR_NAME: list[dict] = [`
                   ולסיים ב-`]`).

    שכתוב atomic: כותב לקובץ זמני קודם, ואז os.replace. מבטיח שאם
    התהליך נפסק באמצע, הקובץ המקורי נשמר.
    """
    content = target_file.read_text(encoding="utf-8")
    pattern = rf'{var_name}:\s*list\[dict\]\s*=\s*\[[^\]]*?\n\]'
    new_content = re.sub(pattern, new_block, content, count=1, flags=re.DOTALL)
    if new_content == content:
        raise RuntimeError(
            f"rewrite_python_list_block: לא נמצא '{var_name}: list[dict] = [...]' "
            f"בקובץ {target_file}. האם השם תקין?"
        )
    # Atomic write
    tmp = target_file.with_suffix(target_file.suffix + ".tmp")
    tmp.write_text(new_content, encoding="utf-8")
    os.replace(tmp, target_file)
