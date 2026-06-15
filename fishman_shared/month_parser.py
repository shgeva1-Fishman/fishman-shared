# -*- coding: utf-8 -*-
"""
month_parser — המרת חודשים מפורמטים מגוונים ל-pd.Timestamp.

מקור: נשאב מ-data_loader.py של שני הדשבורדים (זהה בשניהם).
הועבר ל-fishman_shared ב-2026-06-15.

פונקציות:
    parse_month(val)           — single value, scalar parser
    with_parsed_months(df, cols) — מחזיר DataFrame עם עמודות שעברו המרה
    vectorized_parse_months(s) — public alias ל-_vectorized_parse_months
    _vectorized_parse_months(s) — מהיר פי 50-100 מ-apply

קבועים:
    HEB_MONTHS — מילון תרגום שמות חודשים (עברית + English) למספר 1-12

פורמטים נתמכים:
    '9/2023', '09/2023'  (MM/YYYY)
    '2024/09'            (YYYY/MM)
    '202508'             (YYYYMM)
    '82025'              (MYYYY — נדיר)
    'ינו-25', 'Sep-24'  (HEB/ENG-YY)
"""
from __future__ import annotations

import re
import pandas as pd


HEB_MONTHS = {
    "ינו": 1, "פבר": 2, "מרץ": 3, "אפר": 4, "מאי": 5, "יונ": 6,
    "יול": 7, "אוג": 8, "ספט": 9, "אוק": 10, "נוב": 11, "דצמ": 12,
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def parse_month(val) -> pd.Timestamp | None:
    """המרת חודש מתוך CSV (פורמטים: '9/2023', '09/2023', '2024/09', '202508', 'ינו-25')."""
    if pd.isna(val):
        return None
    s = str(val).strip()
    if not s:
        return None
    if "/" in s:
        try:
            a, b = s.split("/")
            a_int, b_int = int(a), int(b)
            # זיהוי אוטומטי: אם החלק הראשון 4 ספרות או > 12, זו שנה
            if len(a) == 4 or a_int > 12:
                year, month = a_int, b_int
            else:
                month, year = a_int, b_int
            return pd.Timestamp(year=year, month=month, day=1)
        except Exception:
            return None
    # פורמט מספרי בלי slash: 202508 (YYYYMM) או 82025 (MYYYY)
    if s.isdigit():
        try:
            if len(s) == 6:  # YYYYMM
                year = int(s[:4])
                month = int(s[4:])
                if 1 <= month <= 12 and 1900 <= year <= 2100:
                    return pd.Timestamp(year=year, month=month, day=1)
            elif len(s) == 5:  # MYYYY (e.g. 82025 = 8/2025)
                month = int(s[0])
                year = int(s[1:])
                if 1 <= month <= 9 and 1900 <= year <= 2100:
                    return pd.Timestamp(year=year, month=month, day=1)
        except Exception:
            pass
    # תאריך עם מקפים, בעברית: ינו-25
    m = re.match(r"^(.+?)-(\d+)$", s)
    if not m:
        return None
    heb, yy = m.group(1), int(m.group(2))
    if heb not in HEB_MONTHS:
        return None
    return pd.Timestamp(year=2000 + yy, month=HEB_MONTHS[heb], day=1)


def _vectorized_parse_months(s: pd.Series) -> pd.Series:
    """המרה מהירה של עמודה שלמה ל-Timestamp - מהיר פי 50-100 מ-apply."""
    s_str = s.astype(str).str.strip()
    result = pd.Series([pd.NaT] * len(s_str), index=s_str.index, dtype="datetime64[ns]")

    # פורמט: M/YYYY (כמו 9/2023, 09/2023)
    mask = result.isna()
    if mask.any():
        try:
            r = pd.to_datetime(s_str[mask], format="%m/%Y", errors="coerce")
            result.loc[mask] = r
        except Exception:
            pass

    # פורמט: YYYY/MM (כמו 2024/09)
    mask = result.isna()
    if mask.any():
        try:
            r = pd.to_datetime(s_str[mask], format="%Y/%m", errors="coerce")
            result.loc[mask] = r
        except Exception:
            pass

    # פורמט: YYYYMM (6 ספרות בלי slash)
    mask = result.isna() & s_str.str.fullmatch(r"\d{6}", na=False)
    if mask.any():
        try:
            r = pd.to_datetime(s_str[mask], format="%Y%m", errors="coerce")
            result.loc[mask] = r
        except Exception:
            pass

    # שאר הפורמטים (עברית, MYYYY) - fallback ל-apply (איטי אבל נדיר)
    mask = result.isna() & s_str.notna() & (s_str != "") & (s_str != "nan")
    if mask.any():
        # parse_month עלול להחזיר None - חשוב לעטוף ב-pd.to_datetime כדי להמיר None ל-NaT
        applied = s_str[mask].apply(parse_month)
        result.loc[mask] = pd.to_datetime(applied, errors="coerce")

    return result


def with_parsed_months(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """ממיר עמודות חודש לעמודות Timestamp (במקום) - מהיר באמצעות פעולה מקבילית."""
    if df.empty:
        return df
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = _vectorized_parse_months(out[c])
    return out


# Alias ציבורי ל-parsing וקטורי — שימוש מומלץ בדשבורדים שזקוקים להוספת
# עמודות _calc/_eff בלי לעבור דרך load_prep_csvs.
vectorized_parse_months = _vectorized_parse_months
