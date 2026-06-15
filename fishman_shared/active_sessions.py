# -*- coding: utf-8 -*-
"""
active_sessions.py — ניהול חיבורים פעילים (single-session per user, last-login-wins).

מטרה: למנוע מאותו משתמש לעבוד מ-2 מחשבים בו-זמנית.
אדמין (role="admin") פטור מהמגבלה — יכול להתחבר ממספר מקומות במקביל.

אחסון: SQLite (sessions.db) — ראה sessions_db.py.
טבלה: active_sessions(username PK, token, login_at, last_seen).

לוגיקה (last-login-wins):
  • התחברות חדשה (try_create_session) **תמיד מצליחה** — מחליפה את ה-token הקיים.
  • אם יש משתמש שכבר מחובר עם ה-token הישן → הוא ייזרק בריקור הבא שלו,
    כי heartbeat ימצא שה-token שלו לא תואם.
  • ב-`stale` (last_seen ישן יותר מ-SESSION_TIMEOUT_MINUTES) — נוקה אוטומטית.
  • אדמין לא נכנס למערכת הזו כלל (פטור).

API ציבורי (לא השתנה מהגרסה הקודמת):
  • try_create_session(username) -> (token, error_msg|None)
  • heartbeat(username, token) -> bool
  • end_session(username, token=None) -> None
  • list_active() -> list[dict]
  • cleanup_stale() -> int (מספר sessions שהוסרו)
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from . import sessions_db


# טיימאאוט — אם אין heartbeat X דקות, session נחשב פג ומותר התחברות חדשה.
SESSION_TIMEOUT_MINUTES = 15


def _uname_key(username: str) -> str:
    return (username or "").strip().lower()


def _is_expired_iso(last_seen_iso: str) -> bool:
    if not last_seen_iso:
        return True
    try:
        last_dt = datetime.fromisoformat(last_seen_iso)
    except (ValueError, TypeError):
        return True
    return datetime.now() - last_dt > timedelta(minutes=SESSION_TIMEOUT_MINUTES)


def cleanup_stale() -> int:
    """מנקה sessions שפג תוקפם. מחזיר את מספר ה-sessions שהוסרו."""
    cutoff = (datetime.now() - timedelta(minutes=SESSION_TIMEOUT_MINUTES))
    cutoff_iso = cutoff.isoformat(timespec="seconds")
    with sessions_db.connection() as conn:
        cur = conn.execute(
            "DELETE FROM active_sessions WHERE last_seen < ?",
            (cutoff_iso,),
        )
        return cur.rowcount or 0


def try_create_session(username: str) -> tuple[str, str | None]:
    """יוצר session חדש למשתמש — **תמיד מצליח** (last-login-wins).

    אם יש כבר session ל-username הזה — הוא מוחלף ב-token חדש.

    Returns:
        (token, error_msg). error_msg=None תמיד אלא אם username ריק.
    """
    key = _uname_key(username)
    if not key:
        return ("", "שם משתמש ריק.")

    cleanup_stale()

    token = secrets.token_urlsafe(32)
    now_iso = datetime.now().isoformat(timespec="seconds")
    with sessions_db.connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO active_sessions "
            "(username, token, login_at, last_seen) "
            "VALUES (?, ?, ?, ?)",
            (key, token, now_iso, now_iso),
        )
    return (token, None)


def heartbeat(username: str, token: str) -> bool:
    """מעדכן last_seen של ה-session.

    Returns:
        True  — ה-token תקף, ה-session ממשיך פעיל.
        False — ה-token לא תואם (משתמש אחר התחבר במקביל) או שאין session.
                ה-caller צריך לזרוק את המשתמש החוצה.
    """
    key = _uname_key(username)
    if not key or not token:
        return False
    now_iso = datetime.now().isoformat(timespec="seconds")
    with sessions_db.connection() as conn:
        row = conn.execute(
            "SELECT token FROM active_sessions WHERE username = ?",
            (key,),
        ).fetchone()
        if not row:
            return False
        if row["token"] != token:
            return False
        conn.execute(
            "UPDATE active_sessions SET last_seen = ? WHERE username = ?",
            (now_iso, key),
        )
    return True


def end_session(username: str, token: str | None = None) -> None:
    """מסיר את ה-session (logout מפורש).
    אם token ניתן — מוחקים רק אם תואם.
    """
    key = _uname_key(username)
    if not key:
        return
    with sessions_db.connection() as conn:
        if token is None:
            conn.execute(
                "DELETE FROM active_sessions WHERE username = ?",
                (key,),
            )
        else:
            conn.execute(
                "DELETE FROM active_sessions WHERE username = ? AND token = ?",
                (key, token),
            )


def list_active() -> list[dict]:
    """מחזיר רשימת sessions פעילים (לצרכי תצוגה לאדמין)."""
    cleanup_stale()
    out: list[dict] = []
    with sessions_db.connection() as conn:
        rows = conn.execute(
            "SELECT username, login_at, last_seen FROM active_sessions"
        ).fetchall()
        for row in rows:
            out.append({
                "username": row["username"],
                "login_at": row["login_at"] or "",
                "last_seen": row["last_seen"] or "",
            })
    return out
