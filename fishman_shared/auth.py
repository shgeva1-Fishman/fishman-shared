"""
ניהול הרשאות והתחברות לדשבורד.

המבנה הוחלף: כל המשתמשים (כולל מנהל) ב-users_data.py עם סיסמאות מוצפנות (bcrypt).

שתי רמות:
  - admin: גישה מלאה כולל עריכת רשימות (NATIV, SHOTTEKENT, HAAVAROT, USERS).
  - user: גישה לצפייה בלבד, ולרשות יחידה שהוקצתה לו.
"""
from users_data import authenticate as _authenticate


def authenticate(username: str, password: str) -> dict | None:
    """מחזיר dict של פרטי המשתמש אם הזדהות מוצלחת, אחרת None.
    שדות: username, email, first_name, last_name, recipient, role."""
    result = _authenticate(username, password)

    # audit log — login success/failure (admin=שם הניסיון, לא session)
    try:
        from .audit_log import log_event, ACTION
        if result:
            log_event(ACTION.LOGIN, target=username, admin=username,
                      details={"role": result.get("role", "user")})
        else:
            log_event(ACTION.LOGIN_FAILED, target=username, admin=username)
    except Exception:
        pass  # never break login on audit failure

    return result
