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
    return _authenticate(username, password)
