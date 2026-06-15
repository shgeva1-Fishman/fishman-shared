"""
session_persist.py — שמירת session על refresh של הדפדפן.

הבעיה: Streamlit שומר st.session_state רק ל-WebSocket connection הנוכחי.
       רענון דף = connection חדש = איבוד user_info = login מחדש.

הפתרון (גרסה 2 — cookies):
1. בהתחברות מוצלחת → JS שומר cookie (TTL 8 שעות) עם נתוני המשתמש
2. ב-refresh → דפדפן שולח את ה-cookie אוטומטית עם בקשת WebSocket החדשה
3. Python קורא דרך st.context.cookies, מאמת, מחזיר user_info

למה לא localStorage:
- Streamlit חוסם top-level navigation מתוך components.html iframes
  (sandbox: allow-top-navigation-by-user-activation בלבד) → location.replace
  נחסם, ולכן לא ניתן לדחוף URL param מ-JS אחרי refresh.
- Cookies לעומת זאת נשלחים אוטומטית עם כל HTTP request — אין צורך navigation.

אבטחה:
- TTL של 8 שעות (יום עבודה)
- משתמש רגיל: token מאומת מול active_sessions (last-login-wins נשמר)
- אדמין: סומך על role בקובץ users — בלי validation מול active_sessions
- ב-logout: cookie מתבטל
"""
from __future__ import annotations
import base64
import json
import streamlit as st


SESSION_TTL_HOURS = 8
COOKIE_NAME = "auth_session_v2"

# מפתחות session_state שנשמרים בעוגייה ומשוחזרים ב-refresh.
# שינוי כאן ישפיע על מה מתחיל מאיפה שהיינו אחרי refresh.
PERSISTED_STATE_KEYS = [
    "selected_recipient",   # רשות נבחרת
    "selected_dashboard",   # דשבורד נבחר (dashboard-web state machine)
    "selected_subtab",      # תת-טאב נבחר
    "month_from_yyyymm",    # חודש "מ"
    "month_to_yyyymm",      # חודש "עד"
    "matrix_full_range",    # toggle של טווח מטריצה
    "show_panels",          # toggle של פאנלים
    "_prev_recipient",      # רשות קודמת (לזיהוי שינוי)
    "_active_tab_key",      # MM: מפתח טאב נוכחי
]


def _collect_state_to_save() -> dict:
    """אוסף מ-session_state רק ערכים JSON-serializable מתוך הרשימה."""
    state = {}
    for key in PERSISTED_STATE_KEYS:
        if key not in st.session_state:
            continue
        val = st.session_state[key]
        # מסנן ערכים non-JSON-serializable
        if val is None or isinstance(val, (str, int, float, bool)):
            state[key] = val
        elif isinstance(val, (list, tuple)):
            try:
                json.dumps(val)
                state[key] = list(val)
            except (TypeError, ValueError):
                pass
    return state


def _restore_state(state: dict) -> None:
    """משחזר ערכים ל-session_state — רק מפתחות מהרשימה המוגדרת.
    בנוסף, מסנכרן ל-widget keys כדי שה-UI יציג את הערכים השמורים."""
    if not isinstance(state, dict):
        return
    for key, val in state.items():
        if key not in PERSISTED_STATE_KEYS:
            continue
        if key not in st.session_state:
            st.session_state[key] = val
    # סינכרון widget keys שלא יוזכרו בPERSISTED — חשוב כדי שה-UI יציג נכון
    recipient = state.get('selected_recipient')
    if recipient:
        if 'recipient_select' not in st.session_state:
            st.session_state['recipient_select'] = recipient
        if 'recipient_select_locked' not in st.session_state:
            st.session_state['recipient_select_locked'] = recipient


def _get_user_by_username(username: str) -> dict | None:
    """טוען משתמש מתוך USERS_LIST של users_data.py.
    מחזיר None אם המשתמש לא קיים / לא פעיל / פג תוקף."""
    try:
        from users_data import USERS_LIST, _is_user_expired
    except ImportError:
        return None
    if not username:
        return None
    uname = username.strip().lower()
    for user in USERS_LIST:
        if str(user.get("username", "")).strip().lower() != uname:
            continue
        if not user.get("active", False):
            return None
        if _is_user_expired(user):
            return None
        return {
            "username": user["username"],
            "email": user.get("email", ""),
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "recipient": user.get("recipient"),
            "role": user.get("role", "user"),
            "dashboards": user.get("dashboards"),
        }
    return None


def inject_diagnostic_banner() -> None:
    """🔧 DEBUG: באנר דיאגנוסטי שמציג מצב cookie + URL.
    להסיר אחרי שמאמתים שהמנגנון עובד."""
    import streamlit.components.v1 as components
    # מחפש בכל cookies של הדומיין — לא רק שלנו
    components.html(
        f"""
        <script>
        (function() {{
            const win = window.parent;
            const doc = win.document;
            if (!doc.body) return;
            let banner = doc.getElementById('_session_debug_banner');
            if (!banner) {{
                banner = doc.createElement('div');
                banner.id = '_session_debug_banner';
                banner.style.cssText = `
                    position: fixed; top: 0; left: 0; right: 0;
                    background: #ffc; color: #000; padding: 6px 12px;
                    font: 12px monospace; z-index: 999999;
                    border-bottom: 2px solid #1f3a68; direction: ltr;
                    text-align: left;
                `;
                doc.body.insertBefore(banner, doc.body.firstChild);
            }}
            let cookieInfo = 'COOKIE: <none>';
            try {{
                const cookies = doc.cookie.split('; ').filter(c => c.startsWith('{COOKIE_NAME}='));
                if (cookies.length > 0) {{
                    const val = cookies[0].split('=', 2)[1];
                    cookieInfo = `COOKIE present (len=${{val.length}})`;
                }}
            }} catch(_e) {{
                cookieInfo = 'COOKIE: error reading';
            }}
            const url = win.location.href.split('?')[1] || '<no-params>';
            banner.textContent = `🔧 ${{cookieInfo}} | URL params: ${{url.substring(0,100)}}`;
        }})();
        </script>
        """,
        height=0,
    )


def try_resume() -> bool:
    """אם יש cookie של session תקף → מילוי st.session_state.user_info.

    Returns:
        True אם session שוחזר (משתמש מחובר), False אחרת.
    """
    # קריאה ל-st.context.cookies — Streamlit שולח את כל ה-cookies שבדפדפן
    try:
        cookies = st.context.cookies
        cookie_val = cookies.get(COOKIE_NAME)
    except Exception:
        return False

    if not cookie_val:
        return False

    # פענוח base64 + JSON
    try:
        # cookies שנשלחו מהדפדפן כבר URL-decoded ע"י Streamlit
        json_str = base64.b64decode(cookie_val).decode('utf-8')
        data = json.loads(json_str)
    except Exception:
        return False

    username = data.get('username')
    role = data.get('role')
    token = data.get('session_token')
    saved_ts = data.get('timestamp', 0)

    if not username or not role:
        return False

    # בדיקת תוקף (8 שעות)
    try:
        import time
        now_ms = int(time.time() * 1000)
        max_age_ms = SESSION_TTL_HOURS * 60 * 60 * 1000
        if not saved_ts or (now_ms - int(saved_ts)) >= max_age_ms:
            return False
    except Exception:
        pass

    # טעינת פרטי המשתמש המעודכנים
    user_data = _get_user_by_username(username)
    if not user_data:
        return False

    # אדמין — סומך על role בקובץ
    if role == 'admin' and user_data.get('role') == 'admin':
        user_data['_session_token'] = None
        st.session_state.user_info = user_data
        # שחזור state מהעוגייה
        _restore_state(data.get('state', {}))
        return True

    # משתמש רגיל — מאמת token מול active_sessions
    if token and user_data.get('role') == 'user':
        try:
            from . import active_sessions
            if active_sessions.heartbeat(username, token):
                user_data['_session_token'] = token
                st.session_state.user_info = user_data
                _restore_state(data.get('state', {}))
                return True
        except Exception:
            pass

    return False


def save(username: str, role: str, session_token: str = "") -> None:
    """שומר session ב-cookie. מופעל בכל render אחרי login (idempotent).

    כולל גם state נוכחי (רשות, דשבורד, פילטרים) משוחזרים אחרי refresh.

    Args:
        username: שם המשתמש
        role: 'admin' / 'user'
        session_token: token מ-active_sessions (ריק לאדמין)
    """
    import streamlit.components.v1 as components
    import time

    payload = {
        'username': username,
        'role': role,
        'session_token': session_token or '',
        'timestamp': int(time.time() * 1000),
        'state': _collect_state_to_save(),
    }
    json_str = json.dumps(payload, ensure_ascii=False)
    # קידוד base64 (לתאימות עם cookie — בלי תווים בעייתיים)
    encoded = base64.b64encode(json_str.encode('utf-8')).decode('ascii')

    # מחפש אם כבר יש cookie זהה — אם כן, אין צורך לכתוב מחדש
    # session cookie — בלי max-age. cookie מת בסגירת דפדפן (לא סגירת טאב).
    components.html(
        f"""
        <script>
        (function() {{
            try {{
                const doc = window.parent.document;
                const encoded = '{encoded}';
                const cookieName = '{COOKIE_NAME}';
                // בדוק אם cookie קיים ועם אותו ערך
                const cookies = doc.cookie.split('; ');
                for (const c of cookies) {{
                    const eq = c.indexOf('=');
                    if (eq < 0) continue;
                    const name = c.substring(0, eq);
                    if (name === cookieName) {{
                        const val = c.substring(eq + 1);
                        if (val === encoded) return;  // כבר זהה
                    }}
                }}
                // כתוב cookie חדש כ-session cookie (בלי max-age)
                doc.cookie = cookieName + '=' + encoded
                    + '; path=/'
                    + '; SameSite=Lax';
            }} catch(_e) {{}}
        }})();
        </script>
        """,
        height=0,
    )


def clear() -> None:
    """מנקה session cookie. נקרא ב-logout."""
    import streamlit.components.v1 as components
    components.html(
        f"""
        <script>
        try {{
            window.parent.document.cookie = '{COOKIE_NAME}=; path=/; max-age=0; SameSite=Lax';
        }} catch(_e) {{}}
        </script>
        """,
        height=0,
    )
