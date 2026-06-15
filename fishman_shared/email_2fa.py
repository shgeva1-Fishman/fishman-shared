"""
2FA דרך מייל — יצירת קוד, שמירה עם expiry, אימות, שליחה ב-SMTP.

- קוד 6-ספרות רנדומלי
- נשמר ב-sessions.db (טבלת pending_2fa) עם hash (bcrypt) — לא בטקסט גלוי
- תוקף 15 דקות (ניתן לשינוי ב-CODE_TTL_MINUTES)
- מייל נשלח דרך SMTP (Gmail App Password / Brevo / Office365)
- ההגדרות נטענות מ-email_config.json (לא ב-git)

מעבר מ-JSON ל-SQLite בוצע ב-step 16 בריפקטור (2026-06-15).
ה-API החיצוני נשמר זהה.

API:
    init_email_2fa(username, full_name, user_email, admin_recipients)
        → יוצר קוד, שולח מייל, שומר ב-DB. מחזיר (success, error_msg)
    verify(username, code) → True / False
    cleanup_expired()
"""
import json
import secrets
import smtplib
import ssl
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path

import bcrypt

from . import sessions_db

# ---------- הגדרות ----------
CODE_TTL_MINUTES = 15
CODE_LENGTH = 6
# NOTE: email_config.json lives in the CALLING project's directory, not in
# fishman_shared. Streamlit always cd's to the project root before launch,
# so Path.cwd() resolves to e.g. C:\Projects\dashboard-web or .\dashboard-MisrotMemumanot.
CONFIG_FILE = Path.cwd() / "email_config.json"


# ---------- ניהול pending (SQLite) ----------
def _get_pending(username: str) -> dict | None:
    """מחזיר רשומה לפי username, או None."""
    with sessions_db.connection() as conn:
        row = conn.execute(
            "SELECT code_hash, expires, created, attempts, user_email, full_name "
            "FROM pending_2fa WHERE username = ?",
            (username.lower(),),
        ).fetchone()
    if not row:
        return None
    return {
        "code_hash": row["code_hash"],
        "expires": row["expires"],
        "created": row["created"],
        "attempts": row["attempts"],
        "user_email": row["user_email"] or "",
        "full_name": row["full_name"] or "",
    }


def _set_pending(username: str, rec: dict) -> None:
    """שומר רשומה — INSERT OR REPLACE."""
    with sessions_db.connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO pending_2fa "
            "(username, code_hash, expires, created, attempts, user_email, full_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                username.lower(),
                str(rec.get("code_hash", "")),
                float(rec.get("expires", 0) or 0),
                float(rec.get("created", 0) or 0),
                int(rec.get("attempts", 0) or 0),
                str(rec.get("user_email", "") or ""),
                str(rec.get("full_name", "") or ""),
            ),
        )


def _delete_pending(username: str) -> None:
    """מוחק רשומה ספציפית."""
    with sessions_db.connection() as conn:
        conn.execute(
            "DELETE FROM pending_2fa WHERE username = ?",
            (username.lower(),),
        )


def cleanup_expired() -> int:
    """מוחק רשומות שפג תוקפן. מחזיר את מספר הרשומות שנמחקו."""
    now = time.time()
    with sessions_db.connection() as conn:
        cur = conn.execute(
            "DELETE FROM pending_2fa WHERE expires <= ?",
            (now,),
        )
        return cur.rowcount or 0


# ---------- טעינת קונפיג ----------
def _load_config() -> dict | None:
    """טוען את הקונפיגורציה של ה-SMTP. מחזיר None אם הקובץ לא קיים/פגום."""
    if not CONFIG_FILE.exists():
        return None
    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def is_configured() -> bool:
    """בודק אם הגדרות SMTP קיימות וחוקיות."""
    cfg = _load_config()
    if not cfg:
        return False
    required = ("smtp_host", "smtp_port", "smtp_user", "smtp_password",
                "from_email")
    return all(cfg.get(k) for k in required)


# ---------- יצירת קוד + hash ----------
def _generate_code() -> str:
    """מייצר קוד רנדומלי בן CODE_LENGTH ספרות (000000 - 999999)."""
    # secrets.randbelow(10**6) → 0-999999 → str padded
    num = secrets.randbelow(10 ** CODE_LENGTH)
    return str(num).zfill(CODE_LENGTH)


def _hash_code(code: str) -> str:
    """hash של הקוד באמצעות bcrypt — לא נשמר בטקסט גלוי."""
    return bcrypt.hashpw(code.encode("utf-8"),
                         bcrypt.gensalt(rounds=4)).decode("utf-8")


def _verify_hash(code: str, hashed: str) -> bool:
    """בדיקה אם הקוד תואם ל-hash."""
    try:
        return bcrypt.checkpw(code.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ---------- בניית גוף המייל ----------
def _build_email_body(full_name: str, username: str, code: str,
                      dashboard_name: str) -> tuple[str, str]:
    """מחזיר (plain_text, html) של גוף המייל."""
    plain = f"""שלום {full_name},

ניסיון התחברות בוצע ל"{dashboard_name}" עבור החשבון: {username}

קוד האימות שלך: {code}

הקוד תקף ל-{CODE_TTL_MINUTES} דקות.

אם לא ניסית להתחבר — אנא הודע מיד למנהל המערכת.

---
דוא"ל זה נשלח באופן אוטומטי. אין להשיב.
"""

    html = f"""<!DOCTYPE html>
<html dir="rtl" lang="he">
<head><meta charset="utf-8"></head>
<body style="font-family: 'Segoe UI', Arial, sans-serif; direction: rtl;
              background: #f7f9fc; padding: 20px; margin: 0;">
  <div style="max-width: 560px; margin: 0 auto; background: white;
              border: 1px solid #d8d8d8; border-radius: 8px;
              padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.05);">
    <h2 style="color: #1f3a68; margin-top: 0; border-bottom: 2px solid #1f3a68;
                padding-bottom: 10px;">🔐 אימות כפול — {dashboard_name}</h2>

    <p style="font-size: 15px; color: #333;">שלום <b>{full_name}</b>,</p>

    <p style="font-size: 14px; color: #555;">
      ניסיון התחברות בוצע לדשבורד עבור החשבון <b>{username}</b>.<br>
      להלן קוד האימות שלך:
    </p>

    <div style="text-align: center; margin: 25px 0;">
      <div style="display: inline-block; background: #1f3a68; color: white;
                  font-size: 32px; font-weight: 700; letter-spacing: 8px;
                  padding: 18px 32px; border-radius: 6px;
                  font-family: 'Consolas', 'Courier New', monospace;">
        {code}
      </div>
    </div>

    <p style="font-size: 13px; color: #666; text-align: center;">
      ⏱️ הקוד תקף ל-<b>{CODE_TTL_MINUTES} דקות</b>
    </p>

    <hr style="border: none; border-top: 1px solid #e0e0e0; margin: 25px 0;">

    <p style="font-size: 12px; color: #888;">
      ⚠️ אם לא ניסית להתחבר — אנא הודע מיד למנהל המערכת
      כדי לאבטח את החשבון שלך.
    </p>

    <p style="font-size: 11px; color: #aaa; text-align: center;
              margin-top: 25px;">
      דוא"ל זה נשלח באופן אוטומטי. אין להשיב.
    </p>
  </div>
</body>
</html>"""

    return plain, html


# ---------- שליחת המייל ----------
def _send_email(to_addresses: list[str], code: str, full_name: str,
                username: str) -> tuple[bool, str]:
    """שולח את המייל עם הקוד. מחזיר (success, error_msg)."""
    cfg = _load_config()
    if not cfg:
        return False, "קובץ email_config.json לא נמצא או פגום"

    dashboard_name = cfg.get("dashboard_name", "דשבורד חינוך")
    from_email = cfg.get("from_email", cfg.get("smtp_user", ""))
    from_name = cfg.get("from_name", dashboard_name)

    plain, html = _build_email_body(full_name, username, code, dashboard_name)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"אימות כפול - {dashboard_name}"
    msg["From"] = formataddr((from_name, from_email))
    # היוזר ב-To, האדמין ב-CC (אם שונה). נשלח בלקוח ל-list אחד.
    if to_addresses:
        msg["To"] = to_addresses[0]
        if len(to_addresses) > 1:
            msg["Cc"] = ", ".join(to_addresses[1:])
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP(cfg["smtp_host"], int(cfg["smtp_port"]),
                          timeout=15) as server:
            server.starttls(context=ctx)
            server.login(cfg["smtp_user"], cfg["smtp_password"])
            server.send_message(msg, from_addr=from_email,
                                to_addrs=to_addresses)
        return True, ""
    except smtplib.SMTPAuthenticationError as e:
        return False, f"שגיאת אימות SMTP: {e.smtp_error.decode('utf-8', errors='replace') if hasattr(e, 'smtp_error') else str(e)}"
    except smtplib.SMTPException as e:
        return False, f"שגיאת SMTP: {e}"
    except (OSError, ConnectionError) as e:
        return False, f"שגיאת רשת בשליחת מייל: {e}"


# ---------- API ציבורי ----------
def init_email_2fa(username: str, full_name: str, user_email: str,
                   admin_recipients: list[str] | None = None
                   ) -> tuple[bool, str]:
    """
    מייצר קוד 2FA, שולח אותו במייל ושומר את ה-hash ב-pending.

    Returns:
        (success, error_msg) — error_msg ריק אם הצליח
    """
    if not is_configured():
        return False, ("הגדרות SMTP חסרות. צור email_config.json "
                       "לפני הפעלת 2FA.")

    if not user_email:
        return False, ("לא ניתן לשלוח קוד אימות — לא הוגדרה כתובת דוא\"ל "
                       "למשתמש. פנה למנהל המערכת.")

    # ניקוי רשומות שפג תוקפן (לפני יצירת אחת חדשה)
    cleanup_expired()

    # יצירת קוד
    code = _generate_code()
    code_hash = _hash_code(code)
    expires = time.time() + CODE_TTL_MINUTES * 60

    # הרכבת רשימת נמענים: היוזר + כל האדמינים (בלי כפילויות)
    recipients = [user_email]
    for ad in (admin_recipients or []):
        if ad and ad not in recipients:
            recipients.append(ad)

    # שליחת המייל
    ok, err = _send_email(recipients, code, full_name, username)
    if not ok:
        return False, f"כשל בשליחת המייל: {err}"

    # שמירה ב-pending (מפתח = username, lower-case)
    _set_pending(username, {
        "code_hash": code_hash,
        "expires": expires,
        "created": time.time(),
        "attempts": 0,
        "user_email": user_email,
        "full_name": full_name,
    })

    return True, ""


def verify(username: str, code: str, max_attempts: int = 5
           ) -> tuple[bool, str]:
    """
    מאמת קוד 2FA. מחזיר (success, error_msg).

    - אם הקוד נכון: מסיר את הרשומה ומחזיר (True, "")
    - אם שגוי: מעלה counter; אחרי max_attempts ניסיונות — חוסם.
    - אם פג תוקף: מסיר ומחזיר שגיאה.
    """
    rec = _get_pending(username)
    if not rec:
        return False, "לא קיים קוד פעיל. בקש קוד חדש."

    now = time.time()
    if rec.get("expires", 0) < now:
        _delete_pending(username)
        return False, "הקוד פג תוקף. בקש קוד חדש."

    if rec.get("attempts", 0) >= max_attempts:
        _delete_pending(username)
        return False, ("חרגת ממספר הניסיונות המותר. "
                       "בקש קוד חדש כדי לנסות שוב.")

    # בדיקה
    if not _verify_hash(code.strip(), rec["code_hash"]):
        rec["attempts"] = rec.get("attempts", 0) + 1
        _set_pending(username, rec)
        left = max_attempts - rec["attempts"]
        if left <= 0:
            return False, ("חרגת ממספר הניסיונות המותר. "
                           "בקש קוד חדש כדי לנסות שוב.")
        return False, f"הקוד שגוי. נותרו {left} ניסיונות."

    # הצלחה — מחק
    _delete_pending(username)
    return True, ""


def cancel(username: str) -> None:
    """ביטול רשומת pending (למשל אם המשתמש לוחץ 'בטל')."""
    _delete_pending(username)


def get_pending_info(username: str) -> dict | None:
    """מחזיר מידע על רשומת pending קיימת (לתצוגה: כמה זמן נשאר, וכו')."""
    rec = _get_pending(username)
    if not rec:
        return None
    now = time.time()
    if rec.get("expires", 0) < now:
        return None
    return {
        "expires_in_seconds": int(rec["expires"] - now),
        "attempts": rec.get("attempts", 0),
        "user_email": rec.get("user_email", ""),
    }


def get_admin_recipients() -> list[str]:
    """מחזיר את רשימת המיילים שצריכים לקבל עותק (מהקונפיג)."""
    cfg = _load_config()
    if not cfg:
        return []
    val = cfg.get("admin_recipients", [])
    if isinstance(val, list):
        return [str(x).strip() for x in val if x]
    if isinstance(val, str):
        return [val.strip()] if val.strip() else []
    return []
