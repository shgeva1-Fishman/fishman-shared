# -*- coding: utf-8 -*-
"""
users_backup — גיבוי אוטומטי לפני שמירה של users.json.

מטרה: לאפשר שחזור אם admin עורך/מוחק משתמש בטעות. כל שמירה דרך
save_users() תיצור backup מתוארך של הגרסה הקודמת לפני הדריסה.

מיקום: <users.json parent>/backups/users-YYYYMMDD-HHMMSS.json
Retention: שמירת N הקבצים האחרונים בלבד (ברירת מחדל 30).

שימוש מתוך users_data.save_users():
    from fishman_shared.users_backup import create_backup
    create_backup(_USERS_JSON_PATH)

אם הקובץ המקור לא קיים — אין-op (אין מה לגבות).
אם המיקום ל-backup לא זמין — אזהרה ב-stderr, אבל לא חוסם.
"""
from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path


def create_backup(source: Path, retention: int = 30) -> Path | None:
    """יוצר backup מתוארך של הקובץ source. מסובב — שומר רק N אחרונים.

    Args:
        source: נתיב לקובץ המקור (לדוגמה users.json ב-G:\\config\\).
        retention: כמה גיבויים לשמור (ברירת מחדל 30). הישנים נמחקים.

    Returns:
        נתיב ה-backup שנוצר, או None אם נכשל / אם המקור לא קיים.
    """
    source = Path(source)
    if not source.exists():
        return None

    backup_dir = source.parent / "backups"
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        try:
            print(f"[users_backup] WARN: cannot create backup dir: {e}",
                  file=sys.stderr)
        except Exception:
            pass
        return None

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = backup_dir / f"{source.stem}-{timestamp}{source.suffix}"

    try:
        shutil.copy2(source, dest)
    except OSError as e:
        try:
            print(f"[users_backup] WARN: backup copy failed: {e}",
                  file=sys.stderr)
        except Exception:
            pass
        return None

    # Rotation: keep last `retention` backups for this stem
    try:
        pattern = f"{source.stem}-*{source.suffix}"
        existing = sorted(backup_dir.glob(pattern))
        if len(existing) > retention:
            for old in existing[:-retention]:
                try:
                    old.unlink()
                except OSError:
                    pass  # not critical — try next one
    except OSError:
        pass  # rotation failure non-critical

    return dest


def list_backups(source: Path) -> list[Path]:
    """מחזיר רשימה ממוינת (חדשים בסוף) של כל הגיבויים הזמינים למקור."""
    source = Path(source)
    backup_dir = source.parent / "backups"
    if not backup_dir.exists():
        return []
    pattern = f"{source.stem}-*{source.suffix}"
    return sorted(backup_dir.glob(pattern))


def restore_from_backup(backup_path: Path, target: Path) -> bool:
    """משחזר את target מ-backup_path. דורס. מחזיר True בהצלחה.

    NOTE: לא יוצר backup-של-המצב-הנוכחי לפני השחזור.
    אם רוצים — לקרוא ל-create_backup(target) קודם.
    """
    backup_path = Path(backup_path)
    target = Path(target)
    if not backup_path.exists():
        return False
    try:
        shutil.copy2(backup_path, target)
        return True
    except OSError:
        return False
