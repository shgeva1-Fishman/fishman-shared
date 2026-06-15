# -*- coding: utf-8 -*-
"""
constants_lookup — חיפוש ערכים ב-CONSTANTS table של *_data.py.

ב-MM יש 30+ קבצי `*_data.py` (gananot_data, mosadot_data, work_hours_data וכו')
כשהמבנה הסטנדרטי הוא רשימת dicts:
    CONSTANTS = [
        {"שם תצוגה": "...", "שם קבוע": "X", "ערך": "5", "תיאור": "..."},
        ...
    ]

ה-helpers כאן מרכזים את ה-boilerplate שהיה משוכפל ב-4 קבצים לפחות:
    lookup_value(CONSTANTS, name) — קודם היה _get_value מקומי
    constants_df(CONSTANTS)       — קודם היה load_constants מקומי

הועברו ל-fishman_shared ב-2026-06-15 (audit cleanup).
"""
from __future__ import annotations

from typing import Iterable


def lookup_value(constants: Iterable[dict], name: str,
                 key_col: str = "שם קבוע", value_col: str = "ערך") -> str:
    """מחפש את הערך של קבוע ברשימת CONSTANTS לפי שמו.

    Args:
        constants: רשימת dicts (CONSTANTS).
        name: שם הקבוע (כפי שמופיע בעמודת key_col).
        key_col: שם העמודה שמכילה את שם הקבוע. ברירת מחדל: "שם קבוע".
        value_col: שם העמודה שמכילה את הערך. ברירת מחדל: "ערך".

    Returns:
        הערך כ-str.

    Raises:
        KeyError אם הקבוע לא נמצא.
    """
    for c in constants:
        if c.get(key_col) == name:
            return str(c.get(value_col, ""))
    raise KeyError(f"קבוע לא מוגדר: {name}")


def constants_df(constants: Iterable[dict]):
    """מחזיר DataFrame מרשימת CONSTANTS — קיצור לdomain-loaders.

    מוחזר ב-lazy import כדי להימנע מתלות ב-pandas כשלא נדרש.
    """
    import pandas as pd
    return pd.DataFrame(list(constants))
