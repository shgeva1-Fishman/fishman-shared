# -*- coding: utf-8 -*-
"""
audit_log — רישום פעולות admin ב-sessions.db.

מטרה: לדעת מי שינה מה ומתי. חיוני ל:
  • Compliance — לקוחות SaaS עשויים לדרוש audit trail
  • Debugging — "מי הוסיף את המשתמש הזה?", "מי שינה את הקבוע?"
  • Security — זיהוי שימוש לרעה

הטבלה נשמרת ב-sessions.db (לוקאלי לכל פרויקט). אם פעולה התרחשה
דרך web, היא נרשמת ב-web/sessions.db. אם דרך MM — ב-MM/sessions.db.

Schema:
    audit_log(
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp   TEXT NOT NULL,   -- ISO 8601
        admin       TEXT,            -- username של הפועל
        project     TEXT,            -- "web" / "mm"
        action      TEXT NOT NULL,   -- "user_save", "constant_save", "login"
        target      TEXT,            -- מה הושפע (username, const_name)
        details     TEXT             -- JSON עם before/after / metadata
    )

שימוש:
    from fishman_shared.audit_log import log_event, ACTION
    log_event(ACTION.USER_SAVE, target="hodaya@...", details={"before": ..., "after": ...})
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Optional

from . import sessions_db


# ============================================================
# Action constants (use class for IDE autocomplete)
# ============================================================
class ACTION:
    """סוגי פעולות הנרשמות. שמות snake_case."""
    LOGIN = "login"
    LOGIN_FAILED = "login_failed"
    LOGOUT = "logout"
    USER_SAVE = "user_save"          # admin שמר רשימת users
    USER_ADD = "user_add"            # משתמש חדש נוסף
    USER_REMOVE = "user_remove"      # משתמש נמחק
    USER_PASSWORD_RESET = "user_password_reset"
    CONSTANT_SAVE = "constant_save"  # קבוע נשמר (mosadot, gananot, וכו')
    NATIV_SAVE = "nativ_save"        # רשימת רשויות שונתה


# ============================================================
# Schema setup (idempotent — extends sessions_db._ensure_db)
# ============================================================

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    admin     TEXT,
    project   TEXT,
    action    TEXT NOT NULL,
    target    TEXT,
    details   TEXT
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_admin ON audit_log(admin);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
"""


def _ensure_audit_table() -> None:
    """יוצר את הטבלה ב-sessions.db אם לא קיימת."""
    with sessions_db.connection() as conn:
        conn.executescript(_SCHEMA)


# Initialize on import
try:
    _ensure_audit_table()
except sqlite3.Error:
    pass  # best-effort


# ============================================================
# Helpers
# ============================================================

def current_admin_username() -> str:
    """מחזיר את שם המשתמש המחובר כעת מ-Streamlit session_state.

    אם לא בריצת Streamlit (CLI/tests) — מחזיר "system".
    """
    try:
        import streamlit as st
        user_info = st.session_state.get("user_info", {})
        if isinstance(user_info, dict):
            return user_info.get("username", "system") or "system"
    except Exception:
        pass
    return "system"


def _current_project() -> str:
    """מחזיר 'web' או 'mm' לפי users_data._PROJECT (אם נטען)."""
    try:
        from . import users_data  # type: ignore
        return getattr(users_data, "_PROJECT", "unknown")
    except Exception:
        pass
    # fallback: try to detect via cwd
    try:
        from pathlib import Path
        cwd = Path.cwd().name
        if "MisrotMemumanot" in cwd:
            return "mm"
        if "dashboard-web" in cwd:
            return "web"
    except Exception:
        pass
    return "unknown"


# ============================================================
# Public API
# ============================================================

def log_event(action: str,
              target: str = "",
              details: dict | None = None,
              admin: str | None = None,
              project: str | None = None) -> int | None:
    """רושם אירוע ב-audit log.

    Args:
        action: שם הפעולה (השתמש ב-ACTION.*).
        target: מה הושפע (username, שם קבוע, וכו').
        details: dict נוסף שיישמר כ-JSON. למשל {"before": {...}, "after": {...}}.
        admin: שם המשתמש שבצע — None = ניקח מ-session_state אוטומטית.
        project: "web" / "mm" — None = ניקח אוטומטית.

    Returns:
        id של הרשומה (rowid), או None אם נכשל.
    """
    if not action:
        return None
    if admin is None:
        admin = current_admin_username()
    if project is None:
        project = _current_project()

    timestamp = datetime.now().isoformat(timespec="seconds")
    details_str = json.dumps(details, ensure_ascii=False, default=str) if details else None

    try:
        with sessions_db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO audit_log "
                "(timestamp, admin, project, action, target, details) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (timestamp, admin, project, action, target, details_str),
            )
            return cur.lastrowid
    except sqlite3.Error:
        return None  # logging failure should never break the calling code


def get_recent_events(limit: int = 100,
                      action: str | None = None,
                      admin: str | None = None) -> list[dict]:
    """מחזיר אירועים אחרונים (מהחדשים לישנים).

    Args:
        limit: כמה אירועים מקסימום.
        action: סינון לפעולה אחת (אם None — הכל).
        admin: סינון למשתמש (אם None — הכל).

    Returns:
        list של dicts: [{id, timestamp, admin, project, action, target, details}, ...]
        details הוא dict (parsed מ-JSON) או None.
    """
    where = []
    params: list = []
    if action:
        where.append("action = ?")
        params.append(action)
    if admin:
        where.append("admin = ?")
        params.append(admin)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    sql = (
        "SELECT id, timestamp, admin, project, action, target, details "
        "FROM audit_log "
        f"{where_sql} "
        "ORDER BY id DESC LIMIT ?"
    )
    params.append(int(limit))

    out = []
    try:
        with sessions_db.connection() as conn:
            for row in conn.execute(sql, params):
                d = dict(row)
                if d.get("details"):
                    try:
                        d["details"] = json.loads(d["details"])
                    except (ValueError, TypeError):
                        pass  # leave as raw string
                out.append(d)
    except sqlite3.Error:
        pass
    return out


def count_events(action: str | None = None) -> int:
    """מספר רשומות בלוג (אופציונלי עם סינון פעולה)."""
    try:
        with sessions_db.connection() as conn:
            if action:
                cur = conn.execute(
                    "SELECT COUNT(*) FROM audit_log WHERE action = ?",
                    (action,),
                )
            else:
                cur = conn.execute("SELECT COUNT(*) FROM audit_log")
            return cur.fetchone()[0]
    except sqlite3.Error:
        return 0


def purge_old(days: int = 365) -> int:
    """מוחק רשומות ישנות מ-N ימים. מחזיר מספר השורות שנמחקו."""
    from datetime import timedelta
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    try:
        with sessions_db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM audit_log WHERE timestamp < ?", (cutoff,),
            )
            return cur.rowcount or 0
    except sqlite3.Error:
        return 0
