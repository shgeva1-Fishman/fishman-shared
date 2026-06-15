# -*- coding: utf-8 -*-
"""
pdf_helpers — עזרי PDF/Excel export משותפים.

פונקציות:
    logo_bytes() — bytes של הלוגו (PNG, מ-base64)
    bidi(text)   — אלגוריתם bidi מלא לטקסט עברי (RTL) — חיוני
                   ל-ReportLab/PDF שמטפל לא טוב בעברית native

הועברו ל-fishman_shared ב-2026-06-15 (audit cleanup). אלה היו ב-3 קבצי
export ב-MM (doh_export, matching_export, mosadot_export) בעותקים זהים.
"""
from __future__ import annotations

import base64


def logo_bytes() -> bytes:
    """מחזיר bytes של לוגו (PNG) מ-base64. ריק אם נכשל."""
    try:
        from .logo_data import LOGO_B64
        return base64.b64decode(LOGO_B64)
    except Exception:
        return b""


def register_hebrew_font() -> str:
    """רושם פונט עברי ל-ReportLab. מחזיר את שם הפונט לשימוש.

    מחזיר "ArialHeb" אם הצליח לרשום, אחרת "Helvetica" כ-fallback.
    הפונט נרשם פעם אחת (idempotent — ReportLab מתעלם מקריאה כפולה).

    שימוש:
        font_name = register_hebrew_font()
        style = ParagraphStyle("title", fontName=font_name, fontSize=11)
    """
    import os
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return "Helvetica"

    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\ARIAL.TTF",
        r"C:\Windows\Fonts\david.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                pdfmetrics.registerFont(TTFont("ArialHeb", p))
                return "ArialHeb"
            except Exception:
                continue
    return "Helvetica"


def excel_header_style() -> dict:
    """מחזיר dict עם font + fill לסגנון כותרת Excel סטנדרטי.

    Returns:
        {"font": Font(...), "fill": PatternFill(...)} — דשבורד style.

    שימוש:
        from openpyxl.styles import Font, PatternFill
        style = excel_header_style()
        cell.font = style["font"]
        cell.fill = style["fill"]
    """
    from openpyxl.styles import Font, PatternFill
    return {
        "font": Font(bold=True, color="FFFFFF", size=11),
        "fill": PatternFill("solid", fgColor="1F3A68"),  # COLORS["navy"]
    }


def excel_subtotal_style() -> dict:
    """מחזיר dict עם fill לסגנון שורת sub-total (תכלת)."""
    from openpyxl.styles import PatternFill
    return {
        "fill": PatternFill("solid", fgColor="E8EEF7"),  # COLORS["subhead_bg"]
    }


def bidi(text) -> str:
    """RTL fix לעברית — אלגוריתם bidi מלא (מטפל נכון בסוגריים ובמספרים).

    משתמש ב-python-bidi אם זמין, אחרת fallback להיפוך פשוט.
    החשיבות: get_display מטפל נכון ב-(04/2026) ובסוגריים זוגיים, בעוד
    היפוך פשוט הופך אותם לכיוון לא נכון.

    שימוש עיקרי: ב-ReportLab PDF שלא יודע לטפל בעברית native.
    אין צורך ב-Excel (openpyxl מטפל ברוורד אוטומטית עם sheet_view.rightToLeft).
    """
    if text is None or text == "":
        return ""
    s = str(text)
    # אם אין עברית — אין צורך ב-bidi
    has_heb = any('֐' <= ch <= '׿' for ch in s)
    if not has_heb:
        return s
    try:
        from bidi.algorithm import get_display
        return get_display(s)
    except Exception:
        return s[::-1]
