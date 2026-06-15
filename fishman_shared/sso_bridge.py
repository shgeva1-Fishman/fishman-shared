"""
SSO Bridge — מעבר אוטומטי בין דשבורד-משרות-ממומנות לדשבורד-מוסדות-חינוך (מיתר).

זרימה:
  1. משתמש בדשבורד A לוחץ "מעבר לדשבורד: B" בסיידבר.
  2. נוצר טוקן חד-פעמי בקובץ G:\\...\\DATA\\.sso\\sso_tokens.json:
     הטוקן מכיל: username + password (מוצפן Fernet) + תוקף 30 שניות.
  3. הדפדפן מנותב ל-<B_URL>?sso=<token_id> (window.top redirect).
  4. דשבורד B קורא את ה-query param, צורך את הטוקן (מוחק), ומפענח.
  5. B קורא ל-authenticate(username, password) ומבדיל בין 3 תרחישים:
     - הצלחה + הרשאה לדשבורד B → התחברות אוטומטית, st.rerun().
     - הצלחה ללא הרשאה → מסך "אין לך הרשאות" + כפתור חזרה.
     - כשל (משתמש לא קיים / סיסמה שונה):
         · אם המשתמש קיים בדשבורד B אבל הסיסמה שונה → מסך כניסה עם username ממולא.
         · אם המשתמש לא קיים בכלל → מסך "אין לך הרשאות".

אבטחה:
  - TTL: 30 שניות, חד-פעמי (נמחק לאחר קריאה גם אם פג-תוקף).
  - הסיסמה מוצפנת ב-Fernet (AES-128-CBC + HMAC-SHA256).
  - מפתח הצפנה משותף בקובץ G:\\...\\.sso\\.sso_key (נוצר אוטומטית).
  - הקבצים בכונן רשת ארגוני פנימי בלבד.
"""
from __future__ import annotations
import json
import os
import time
import uuid
from pathlib import Path
from typing import Optional, Callable

import streamlit as st
from cryptography.fernet import Fernet, InvalidToken


# ===== קונפיגורציה =====

_SSO_DIR = Path(r"G:\תיקיות אחסון שיתופי\DATA\.sso")
_SSO_TOKENS_FILE = _SSO_DIR / "sso_tokens.json"
_SSO_KEY_FILE = _SSO_DIR / ".sso_key"

TOKEN_TTL_SECONDS = 30  # תוקף הטוקן (שניות)

# קודי דשבורדים → פורט + שם תצוגה.
# ה-host (IP / hostname / domain) נגזר דינמית מהדפדפן ב-runtime
# דרך window.parent.location — ככה אותו קוד עובד מ-localhost, IP מקומי,
# IP חיצוני, או דומיין בענן (dashboard.fishmancpa.co.il וכד').
DASHBOARD_PORTS: dict[str, int] = {
    "MM": 8503,  # משרות ממומנות (dashboard-MisrotMemumanot)
    "DW": 8501,  # מיתר (dashboard-web)
}
DASHBOARD_LABELS: dict[str, str] = {
    "MM": "משרות ממומנות",
    "DW": "מיתר",
}


# ===== Fernet key management =====

def _ensure_key() -> bytes:
    """מוודא שיש מפתח Fernet בקובץ המשותף. יוצר אם לא קיים."""
    _SSO_DIR.mkdir(parents=True, exist_ok=True)
    if _SSO_KEY_FILE.exists():
        key = _SSO_KEY_FILE.read_bytes().strip()
        if key:
            return key
    key = Fernet.generate_key()
    _SSO_KEY_FILE.write_bytes(key)
    try:
        # בווינדוס: hidden + system attributes
        os.system(f'attrib +h "{_SSO_KEY_FILE}" >nul 2>&1')
    except Exception:
        pass
    return key


def _get_fernet() -> Fernet:
    return Fernet(_ensure_key())


# ===== Token file I/O =====

def _read_tokens() -> dict:
    """קורא את קובץ הטוקנים. מחזיר dict ריק אם הקובץ לא קיים או פגום."""
    if not _SSO_TOKENS_FILE.exists():
        return {}
    try:
        with _SSO_TOKENS_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _write_tokens(tokens: dict) -> None:
    """כותב את קובץ הטוקנים בצורה אטומית (temp → rename)."""
    _SSO_DIR.mkdir(parents=True, exist_ok=True)
    tmp = _SSO_TOKENS_FILE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)
    # Windows: replace() אטומי גם כשהיעד קיים
    tmp.replace(_SSO_TOKENS_FILE)


def _clean_expired(tokens: dict) -> dict:
    """מסיר טוקנים פג-תוקף."""
    now = time.time()
    return {k: v for k, v in tokens.items()
            if isinstance(v, dict) and v.get("expires_at", 0) > now}


# ===== Public API: create / consume tokens =====

def create_sso_token(username: str, password_plain: str) -> str:
    """יוצר טוקן SSO חדש ומחזיר את ה-token_id.

    הסיסמה מוצפנת בקובץ עם Fernet. הטוקן בתוקף TOKEN_TTL_SECONDS שניות, חד-פעמי.
    """
    if not username:
        raise ValueError("username חובה")
    token_id = uuid.uuid4().hex
    fernet = _get_fernet()
    pwd_blob = fernet.encrypt((password_plain or "").encode("utf-8")).decode("ascii")

    tokens = _read_tokens()
    tokens = _clean_expired(tokens)
    tokens[token_id] = {
        "username": username,
        "password_blob": pwd_blob,
        "expires_at": time.time() + TOKEN_TTL_SECONDS,
    }
    _write_tokens(tokens)
    return token_id


def consume_sso_token(token_id: str) -> Optional[dict]:
    """צורך טוקן (מוחק מיד לאחר קריאה גם אם פג-תוקף).

    מחזיר: {"username": str, "password": str} אם תקין, אחרת None.
    """
    if not token_id:
        return None
    tokens = _read_tokens()
    info = tokens.pop(token_id, None)
    if info is None:
        return None
    # מחיקה מיידית — חד-פעמי
    _write_tokens(_clean_expired(tokens))

    if not isinstance(info, dict) or info.get("expires_at", 0) <= time.time():
        return None

    try:
        pwd_blob = info.get("password_blob", "").encode("ascii")
        password = _get_fernet().decrypt(pwd_blob).decode("utf-8")
    except (InvalidToken, ValueError, AttributeError, UnicodeDecodeError):
        return None

    return {
        "username": info.get("username", ""),
        "password": password,
    }


# ===== Streamlit helpers =====

def _get_current_hostname() -> str:
    """מחזיר את ה-hostname (בלי הפורט) שדרכו הגיע המשתמש הנוכחי לדשבורד.
    משתמש ב-st.context.headers['Host'] (Streamlit 1.30+).

    דוגמאות חזרה: 'localhost', '192.168.1.160', '141.226.241.230',
                  'dashboard.fishmancpa.co.il'.
    """
    try:
        host_header = st.context.headers.get("Host", "") or ""
    except Exception:
        host_header = ""
    if not host_header:
        return "localhost"
    # מסיר את הפורט אם קיים: '192.168.1.160:8501' → '192.168.1.160'
    if ":" in host_header:
        host_header = host_header.split(":", 1)[0]
    return host_header or "localhost"


def _get_current_protocol() -> str:
    """מחזיר 'http:' או 'https:' לפי הבקשה הנוכחית."""
    try:
        # X-Forwarded-Proto עדיף כשרצים מאחורי Nginx/proxy
        xfp = st.context.headers.get("X-Forwarded-Proto", "") or ""
        if xfp:
            return f"{xfp.split(',')[0].strip()}:"
    except Exception:
        pass
    return "http:"


def _build_dynamic_url(target_port: int, token_query: str = "") -> str:
    """בונה URL ליעד SSO לפי ה-host שדרכו המשתמש גלוש עכשיו + הפורט של היעד.

    דוגמאות:
      • הגלישה דרך localhost:8503 + יעד DW (8501) → http://localhost:8501/
      • הגלישה דרך 192.168.1.160:8503 + יעד DW → http://192.168.1.160:8501/
      • דרך dashboard.fishmancpa.co.il + יעד MM (8503) → https://...:8503/
    """
    proto = _get_current_protocol()
    host = _get_current_hostname()
    return f"{proto}//{host}:{target_port}/{token_query}"


def _render_sso_anchor(target_port: int,
                        button_label: str,
                        token_query: str = "",
                        primary: bool = True,
                        key_suffix: str = "") -> None:
    """מציג קישור-ככפתור שפותח את הדשבורד היעד ב-**טאב חדש**.

    מימוש: <a target="_blank"> בתוך iframe (components.html).
    target="_blank" עובד תחת ה-sandbox של Streamlit (allow-popups), שלא
    כמו target="_top" שחסום (אין allow-top-navigation). ה-URL נבנה ב-Python
    מ-st.context.headers['Host'] ומוטמע ישירות ב-href.
    """
    import streamlit.components.v1 as components

    url = _build_dynamic_url(target_port, token_query)
    bg = "#1F3A68" if primary else "#6c757d"
    bg_hover = "#2d4a78" if primary else "#5a6268"

    # הוספת חץ קטן שמסמן "טאב חדש" (קונבנציה web)
    label_with_arrow = f"{button_label} ↗"

    components.html(
        f"""
<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
  <meta charset="utf-8">
  <style>
    html, body {{
      margin: 0; padding: 0;
      background: transparent;
      font-family: 'Segoe UI', Arial, sans-serif;
      direction: rtl;
    }}
    .sso-link {{
      display: block;
      width: 100%;
      box-sizing: border-box;
      padding: 0.5rem 0.6rem;
      background: {bg};
      color: #ffffff !important;
      text-align: center;
      border-radius: 6px;
      text-decoration: none !important;
      font-weight: 600;
      font-size: 0.78rem;
      line-height: 1.3;
      transition: background 0.15s;
      cursor: pointer;
      white-space: normal;
      word-break: keep-all;
    }}
    .sso-link:hover {{ background: {bg_hover}; }}
    .sso-link:visited {{ color: #ffffff !important; }}
  </style>
</head>
<body>
  <a class="sso-link" href="{url}" target="_blank" rel="noopener">{label_with_arrow}</a>
</body>
</html>
""",
        height=44,
    )


def render_sidebar_sso_button(target_code: str,
                                current_dashboard_code: str) -> None:
    """מציג כפתור "מעבר לדשבורד: <שם>" בסיידבר.

    target_code: "MM" או "DW" — אל איזה דשבורד לעבור.
    current_dashboard_code: הדשבורד הנוכחי — מונע הצגת כפתור לאותו דשבורד.

    זרימה:
      • אם המשתמש לא מחובר → לא מציג כלום.
      • אם יש שם משתמש + סיסמה ב-session → יוצר טוקן SSO ומציג קישור עם ?sso=...
      • אם יש משתמש אך אין סיסמה (session ישן) → מציג קישור פשוט (יצטרך כניסה).
      • הקישור מנווט את frame העליון (target=_top), URL נבנה ב-JS מ-host הנוכחי.
      • אין st.stop() — שאר הסיידבר ממשיך לרנדר (כפתור logout נשאר).
    """
    if target_code == current_dashboard_code:
        return
    target_label = DASHBOARD_LABELS.get(target_code, "")
    target_port = DASHBOARD_PORTS.get(target_code)
    if not target_label or not target_port:
        return

    user_info = st.session_state.get("user_info") or {}
    username = user_info.get("username", "")
    pwd = st.session_state.get("_login_password_plain", "")
    btn_label = f"🔀 מעבר לדשבורד: {target_label}"

    if not username:
        return

    if not pwd:
        # אין סיסמה ב-session_state — נציג קישור פשוט (משתמש יצטרך להתחבר ביעד).
        _render_sso_anchor(target_port, btn_label, token_query="",
                            primary=True, key_suffix=f"side-{target_code}")
        st.caption("ℹ️ תידרש להזין סיסמה — לא נשמרה במצב SSO")
        return

    # בדיקה האם הכונן G:\ נגיש לפני ניסיון יצירת SSO token
    # (יוצרים אותו ב-G:\תיקיות אחסון שיתופי\DATA\.sso\)
    if not _SSO_DIR.parent.exists():
        # G:\ לא מופה / לא נגיש — מציגים קישור בלי SSO + הודעה ידידותית
        _render_sso_anchor(target_port, btn_label, token_query="",
                            primary=True, key_suffix=f"side-{target_code}")
        st.caption("⚠️ הכונן G:\\ לא נגיש כעת — מעבר ללא SSO "
                    "(תידרש להזין סיסמה ביעד)")
        return

    # יש סיסמה — ניצור טוקן SSO ונשבץ ב-URL.
    try:
        tok = create_sso_token(username, pwd)
    except Exception as e:
        # שגיאה ביצירת token — מציגים מעבר ללא SSO במקום שגיאה אדומה
        _render_sso_anchor(target_port, btn_label, token_query="",
                            primary=True, key_suffix=f"side-{target_code}")
        st.caption(f"ℹ️ מעבר ללא SSO (תידרש להזין סיסמה ביעד). "
                    f"פרטי שגיאה: {type(e).__name__}")
        return

    _render_sso_anchor(target_port, btn_label,
                        token_query=f"?sso={tok}", primary=True,
                        key_suffix=f"side-{target_code}")


def handle_incoming_sso(authenticate_fn: Callable,
                          current_dashboard_code: str,
                          dash_keys: list[str]) -> None:
    """מטפל ב-?sso=<token> בכתובת. יש לקרוא לפונקציה זו בתחילת app.py,
    לפני בדיקת user_info.

    Parameters:
        authenticate_fn: פונקציית authenticate (מ-auth.py).
        current_dashboard_code: "MM" או "DW".
        dash_keys: מפתחות הדשבורדים של הדשבורד הזה
                   (MM_DASH_KEYS או DW_DASH_KEYS).

    תופעות לוואי:
        - מוחק את ה-query param ?sso.
        - על הצלחה: מציב user_info ב-session_state + ssoredirect via rerun.
        - על "אין הרשאה" / "משתמש לא קיים": שומר _sso_no_access ב-session_state.
        - על "סיסמה שונה אך משתמש קיים": שומר _sso_prefill_username.
    """
    qp = st.query_params
    token_id = qp.get("sso")
    if not token_id:
        return

    # ניקוי ה-query param כדי שלא נטפל שוב ברענון
    try:
        del st.query_params["sso"]
    except Exception:
        try:
            st.query_params.clear()
        except Exception:
            pass

    info = consume_sso_token(token_id)
    if not info:
        # טוקן לא נמצא / פג-תוקף — התעלם בשקט (משתמש יראה את מסך הכניסה הרגיל)
        return

    username = info["username"]
    password = info["password"]

    user = authenticate_fn(username, password)

    if user is None:
        # סיסמה לא תואמת או שהמשתמש לא קיים/לא פעיל.
        # בודקים אם המשתמש קיים בדשבורד זה.
        try:
            from users_data import load_users
            users_df = load_users()
            exists = (
                users_df["username"].astype(str).str.lower().str.strip()
                == username.strip().lower()
            ).any()
        except Exception:
            exists = False

        if exists:
            # א — משתמש קיים אבל הסיסמה שונה → מסך כניסה עם username ממולא
            st.session_state["_sso_prefill_username"] = username
        else:
            # ב — אין משתמש בכלל → מסך "אין הרשאות"
            st.session_state["_sso_no_access"] = {
                "username": username,
                "reason": "המשתמש לא קיים בדשבורד זה.",
            }
        return

    # אומת בהצלחה — בדיקת הרשאות לפי dashboards
    user_dash = user.get("dashboards")
    if user_dash is not None and not any(k in user_dash for k in dash_keys):
        # אין לו הרשאה לאף דשבורד בדשבורד הזה
        st.session_state["_sso_no_access"] = {
            "username": username,
            "reason": "אין לך הרשאה לדשבורד זה.",
        }
        return

    # התחברות מוצלחת!
    st.session_state.user_info = user
    st.session_state["_login_password_plain"] = password
    st.rerun()


def render_no_access_screen(current_dashboard_code: str) -> None:
    """מציג מסך "אין לך הרשאות לדשבורד זה" + כפתור חזרה.

    אם _sso_no_access לא קיים ב-session_state — לא מציג כלום ולא עוצר.
    אחרת — מציג, ועוצר עם st.stop().
    """
    if "_sso_no_access" not in st.session_state:
        return

    info = st.session_state.get("_sso_no_access", {}) or {}
    username = str(info.get("username", "") or "")
    reason = str(info.get("reason", "") or "")

    # קביעת הדשבורד "השני" (לכפתור החזרה)
    other_code = "DW" if current_dashboard_code == "MM" else "MM"
    other_label = DASHBOARD_LABELS.get(other_code, "")
    other_port = DASHBOARD_PORTS.get(other_code)

    st.markdown("""
    <style>
        html, body, .stApp { direction: rtl; }
        [data-testid="stSidebar"] { display: none; }
        h1 { text-align: center !important; color: #c0392b !important;
              margin-top: 2rem; }
        .no-access-box {
            max-width: 640px;
            margin: 2rem auto;
            padding: 2rem;
            text-align: center;
            background: #fff;
            border: 2px solid #c0392b;
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        .no-access-box p { font-size: 1.05rem; color: #444; }
    </style>
    """, unsafe_allow_html=True)

    safe_user = username or "משתמש"
    safe_reason = reason or "אין הרשאה."

    st.markdown(
        f"""
        <div class="no-access-box">
            <div style="font-size:3rem;">🚫</div>
            <h1>אין לך הרשאות לדשבורד זה</h1>
            <p>שלום <b>{safe_user}</b>,</p>
            <p>{safe_reason}</p>
            <p style="color:#777;font-size:0.95rem;margin-top:1.5rem;">
                ניתן לחזור לדשבורד <b>{other_label}</b> שממנו הגעת,
                או להתחבר עם משתמש אחר.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cl1, cl2, cl3 = st.columns([1, 2, 1])
    with cl2:
        if other_port:
            # ה-URL נגזר דינמית מ-host הנוכחי + פורט הדשבורד השני.
            _render_sso_anchor(other_port,
                                f"↩️ חזרה לדשבורד {other_label}",
                                token_query="", primary=True,
                                key_suffix="back")

        if st.button("🔐 התחבר עם משתמש אחר",
                      use_container_width=True,
                      key="sso_no_access_relogin"):
            st.session_state.pop("_sso_no_access", None)
            st.session_state.user_info = None
            st.session_state.pop("_login_password_plain", None)
            st.rerun()

    st.stop()


def get_prefilled_username() -> str:
    """מחזיר שם משתמש למילוי-מראש במסך הכניסה (אם הגיע מ-SSO עם סיסמה שגויה).
    הקריאה צורכת את הערך (pop) — קוראים פעם אחת בלבד ברינדור של מסך הכניסה.
    """
    return st.session_state.pop("_sso_prefill_username", "")


def clear_session_password() -> None:
    """מנקה את הסיסמה הגלויה מ-session_state. יש לקרוא ב-logout."""
    st.session_state.pop("_login_password_plain", None)
    st.session_state.pop("_sso_no_access", None)
    st.session_state.pop("_sso_prefill_username", None)
