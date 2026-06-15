# -*- coding: utf-8 -*-
"""
sessions_db.py — שכבת SQLite ל-active_sessions ו-pending_2fa.

הקובץ sessions.db נשמר לוקאלית לכל פרויקט (ב-gitignore). שני הטבלאות:

  active_sessions(username PK, token, login_at, last_seen)
    — מי מחובר כרגע + heartbeat
    — שימוש: active_sessions.py

  pending_2fa(username PK, code_hash, expires, created, attempts,
              user_email, full_name)
    — קודי 2FA שנשלחו ומחכים לאימות
    — שימוש: email_2fa.py

ה-API החיצוני של active_sessions.py ו-email_2fa.py לא משתנה. רק האחסון
עבר מ-JSON ל-SQLite (יותר atomic, יותר עמיד לעומס).

מיגרציה אוטומטית: בעת אתחול ראשון, אם sessions.db חסר אבל
active_sessions.json / pending_2fa.json קיימים — הם מיובאים פעם אחת.
הקבצים הישנים נשמרים על הדיסק כ-backup; אפשר למחוק ידנית אחרי שמוודאים.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# NOTE: sessions.db and legacy JSON files live in the CALLING project's
# directory, not in fishman_shared. Streamlit always cd's to the project
# root before launch, so Path.cwd() resolves to e.g. C:\Projects\dashboard-web.
_PROJECT_DIR = Path.cwd()
_DB_PATH = _PROJECT_DIR / "sessions.db"
_LEGACY_ACTIVE_JSON = _PROJECT_DIR / "active_sessions.json"
_LEGACY_PENDING_JSON = _PROJECT_DIR / "pending_2fa.json"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS active_sessions (
    username  TEXT PRIMARY KEY,
    token     TEXT NOT NULL,
    login_at  TEXT NOT NULL,
    last_seen TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_2fa (
    username   TEXT PRIMARY KEY,
    code_hash  TEXT NOT NULL,
    expires    REAL NOT NULL,
    created    REAL NOT NULL,
    attempts   INTEGER NOT NULL DEFAULT 0,
    user_email TEXT,
    full_name  TEXT
);
"""

_initialized = False


def _migrate_json_to_db(conn: sqlite3.Connection) -> None:
    """ייבוא חד-פעמי מ-JSON אם קיים. נקרא רק אם ה-DB ריק/חדש."""
    # active_sessions.json
    if _LEGACY_ACTIVE_JSON.exists():
        try:
            with open(_LEGACY_ACTIVE_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for uname, sess in data.items():
                    if not isinstance(sess, dict):
                        continue
                    conn.execute(
                        "INSERT OR REPLACE INTO active_sessions "
                        "(username, token, login_at, last_seen) "
                        "VALUES (?, ?, ?, ?)",
                        (
                            str(uname),
                            str(sess.get("token", "")),
                            str(sess.get("login_at", "")),
                            str(sess.get("last_seen", "")),
                        ),
                    )
        except (json.JSONDecodeError, OSError):
            pass

    # pending_2fa.json
    if _LEGACY_PENDING_JSON.exists():
        try:
            with open(_LEGACY_PENDING_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for uname, rec in data.items():
                    if not isinstance(rec, dict):
                        continue
                    conn.execute(
                        "INSERT OR REPLACE INTO pending_2fa "
                        "(username, code_hash, expires, created, attempts, "
                        " user_email, full_name) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            str(uname),
                            str(rec.get("code_hash", "")),
                            float(rec.get("expires", 0) or 0),
                            float(rec.get("created", 0) or 0),
                            int(rec.get("attempts", 0) or 0),
                            str(rec.get("user_email", "") or ""),
                            str(rec.get("full_name", "") or ""),
                        ),
                    )
        except (json.JSONDecodeError, OSError):
            pass


def _ensure_db() -> None:
    """אתחול חד-פעמי של ה-DB. נקרא אוטומטית מ-connection()."""
    global _initialized
    if _initialized:
        return
    db_existed = _DB_PATH.exists()
    with sqlite3.connect(_DB_PATH) as conn:
        conn.executescript(_SCHEMA)
        try:
            conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.OperationalError:
            pass  # לא חוסם — מצב default עובד גם
        if not db_existed:
            _migrate_json_to_db(conn)
        conn.commit()
    _initialized = True


@contextmanager
def connection():
    """Context manager שמחזיר חיבור ל-DB. מבצע commit/close אוטומטית."""
    _ensure_db()
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def db_path() -> Path:
    """מחזיר את הנתיב לקובץ ה-DB (לבדיקות / debug)."""
    return _DB_PATH
