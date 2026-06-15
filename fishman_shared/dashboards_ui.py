# -*- coding: utf-8 -*-
"""
dashboards_ui — Streamlit table/matrix helpers משותפים.

הועברו ל-fishman_shared ב-2026-06-15 (step 14 partial). אלה הפונקציות שהיו
זהות לחלוטין byte-for-byte בין dashboard-web/dashboards/_shared.py לבין
dashboard-MisrotMemumanot/dashboards/_shared.py.

פונקציות שעדיין per-project (לא ב-shared):
    • dashboard-web: panel_expander, filter_label, filter_stub
    • web ו-MM: _scrollable_html (8-line diff), show_matrix (default fmt שונה),
      build_matrix (MM = subset), build_cumulative_subtable (MM-only)

ה-imports מהפרויקטים נשארים `from dashboards._shared import X` — הקבצים
המקומיים `dashboards/_shared.py` עושים re-export של הפונקציות מכאן.
"""
from __future__ import annotations

import re
import pandas as pd


def _inline_index_name(html: str, idx_name: str) -> str:
    """מעביר את index.name לתא הפינתי בשורת הכותרות, ומסיר את שורת ה-index_name הכפולה."""
    if not idx_name:
        return html
    # 1. הסרת שורת ה-index_name הנפרדת (פותחת ב-th עם class="index_name ...")
    html = re.sub(
        r'<tr>\s*<th[^>]*class="[^"]*index_name[^"]*"[^>]*>.*?</tr>',
        '', html, flags=re.DOTALL,
    )
    # 2. הצבת שם האינדקס בתא הפינתי הריק (blank level0)
    html = re.sub(
        r'(<th[^>]*class="[^"]*blank level0[^"]*"[^>]*>)\s*(?:&nbsp;)?\s*(</th>)',
        rf'\1{idx_name}\2', html, count=1,
    )
    return html


def fmt_month(ts: pd.Timestamp) -> str:
    """פורמט חודש לתצוגה: 09/2025."""
    return ts.strftime("%m/%Y") if pd.notna(ts) else ""


TABLE_STYLES = [
    {"selector": "table", "props": (
        "direction: rtl; border-collapse: collapse; "
        "font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; "
        "width: 100%; margin: 8px 0;"
    )},
    {"selector": "thead th", "props": (
        "background: #1f3a68; color: white; font-weight: 600; "
        "padding: 10px 12px; border: 1px solid #2d4a78; text-align: center; "
        "white-space: nowrap;"
    )},
    {"selector": "tbody th", "props": (
        "background: #e8eef7; color: #1f3a68; font-weight: 600; "
        "padding: 8px 12px; border: 1px solid #c4d4ec; text-align: center; "
        "white-space: nowrap; unicode-bidi: plaintext;"
    )},
    {"selector": "tbody td", "props": (
        "padding: 8px 12px; border: 1px solid #d8d8d8; text-align: center; "
        "background: #ffffff; unicode-bidi: plaintext;"
    )},
    {"selector": "tbody tr:nth-child(even) td", "props": "background: #f7f9fc;"},
    {"selector": "tbody tr:hover td", "props": "background: #fff8dc;"},
    {"selector": "tbody tr:last-child td", "props": (
        "background: #fff3cd; font-weight: 700; border-top: 2px solid #1f3a68;"
    )},
    {"selector": "tbody tr:last-child th", "props": (
        "background: #fff3cd; font-weight: 700; border-top: 2px solid #1f3a68;"
    )},
]


def show_summary_table(df: pd.DataFrame, formats: dict[str, str], with_total: bool = True,
                        scroll: bool = False, aria_label: str = "טבלת סיכום"):
    """
    טבלת סיכום (RTL).
    with_total=True: השורה האחרונה תודגש בצהוב (לטבלאות עם שורת סה"כ).
    with_total=False: כל השורות באותו עיצוב (לטבלאות ללא סיכום).
    scroll=True: עוטף ב-iframe עם גלילה אנכית/אופקית + כותרת צפה.
        כש-with_total=True ו-scroll=True: שורת הסה"כ מופרדת ומוצגת מתחת ל-iframe (תמיד גלויה).
    aria_label: תווית נגישות לקוראי מסך (במקרה של scroll=True).

    NOTE: scroll=True דורש את _scrollable_html שעדיין project-local.
          לכן הפונקציה תקרא ל-`dashboards._shared._scrollable_html` של הפרויקט הקורא.
    """
    import streamlit as st
    import streamlit.components.v1 as components

    if df.empty:
        st.info("אין נתונים להצגה.")
        return

    if with_total:
        styles = TABLE_STYLES
    else:
        styles = [s for s in TABLE_STYLES if "last-child" not in s["selector"]]
    styled = df.style.hide(axis="index").format(formats, na_rep="").set_table_styles(styles)
    table_html = styled.to_html()
    if scroll:
        # ייבא את _scrollable_html של הפרויקט הקורא (שכן יש בו עדיין הבדל קטן)
        from dashboards._shared import _scrollable_html
        # חיץ גדול כדי שלא יחתוך את שורת הסה"כ
        h = min(40 + 32 * len(df) + 120, 1000)
        components.html(_scrollable_html(table_html, with_total=with_total, aria_label=aria_label),
                        height=h, scrolling=False)
    else:
        st.markdown(table_html, unsafe_allow_html=True)


def _matrix_col_start(sel_hishov: pd.Timestamp) -> pd.Timestamp:
    """מחזיר את חודש ההתחלה לעמודות מטריצה.
    ברירת מחדל: ספטמבר של שנת הלימודים הנוכחית.
    אם המשתמש סימן 'הצג כל הטווח' בסיידבר — מחזיר את החודש הראשון מהטווח הנבחר."""
    import streamlit as st
    if st.session_state.get("matrix_full_range", False):
        # data_loader הוא per-project אבל get_month_range קיים בשניהם
        from data_loader import get_month_range
        mf, _ = get_month_range()
        # mf בפורמט YYYYMM
        if len(mf) == 6 and mf.isdigit():
            return pd.Timestamp(year=int(mf[:4]), month=int(mf[4:6]), day=1)
    # ברירת מחדל: ספטמבר של שנת הלימודים
    sept_year = sel_hishov.year - (1 if sel_hishov.month < 9 else 0)
    return pd.Timestamp(year=sept_year, month=9, day=1)


def smart_multiselect(label: str, options: list, key: str,
                      placeholder: str = "(הכל) — או בחר אחד או יותר",
                      empty_caption: str = "אין ערכים") -> list:
    """multiselect חכם — מציג widget רק אם יש 2+ ערכים.

    • 0 ערכים → caption "<label> _(אין ערכים)_", מחזיר [].
    • 1 ערך   → caption "<label> <value>", מחזיר [value] (auto-selected).
    • 2+ ערכים → multiselect רגיל. מחזיר רשימת הנבחרים (ריק = הכל).

    מבטל את הסבך של "No results" כש-Streamlit מסנן את הערך היחיד שכבר נבחר.

    Args:
        label: תווית. ":" בסוף יוסר לצורך הקפצן.
        options: רשימת ערכים זמינים.
        key: session_state key.
        placeholder: טקסט לתצוגה כשאין בחירה.
        empty_caption: טקסט להצגה כשאין ערכים בכלל.

    Returns:
        list של ערכים נבחרים (ריק → "הכל" בלוגיקת ה-caller).
    """
    import streamlit as st
    clean_label = label.rstrip(":").rstrip()
    if not options:
        st.caption(f"**{clean_label}:** _{empty_caption}_")
        return []
    if len(options) == 1:
        st.caption(f"**{clean_label}:** {options[0]}")
        return list(options)
    return st.multiselect(label, options, default=[], key=key,
                          placeholder=placeholder)


def add_total_row(df: pd.DataFrame, sum_cols: list[str] | None = None,
                  mean_cols: list[str] | None = None,
                  label_col: str | None = None,
                  label: str = "סה\"כ") -> pd.DataFrame:
    """מוסיף שורת סיכום בתחתית DataFrame.

    Args:
        df: ה-DataFrame המקורי.
        sum_cols: רשימת עמודות לסכום (אם None — כל העמודות הנומריות).
        mean_cols: רשימת עמודות לממוצע (לדוגמה: "עלות" — לוקח ממוצע ולא סכום).
        label_col: שם העמודה שבה לשים את התווית "סה\"כ"
                   (אם None — העמודה הראשונה ב-df).
        label: הטקסט בתא ה-label (ברירת מחדל: "סה\"כ").

    Returns:
        DataFrame עם שורת סיכום מוספת בסוף. ה-df המקורי לא משתנה.

    Example:
        >>> agg = df.groupby("נושא").agg(...)
        >>> display = add_total_row(agg, sum_cols=["ילדים", "הפרש"],
        ...                         mean_cols=["עלות"], label_col="נושא")
    """
    if df.empty:
        return df.copy()

    sum_cols = sum_cols or []
    mean_cols = mean_cols or []
    if label_col is None:
        label_col = df.columns[0]

    total_dict: dict = {label_col: label}
    for col in df.columns:
        if col == label_col:
            continue
        if col in sum_cols:
            total_dict[col] = df[col].sum()
        elif col in mean_cols:
            total_dict[col] = df[col].mean()
        else:
            # עמודה לא מנותחת — השאר ריק (NaN)
            total_dict[col] = None

    total_row = pd.DataFrame([total_dict], columns=df.columns)
    return pd.concat([df, total_row], ignore_index=True)
