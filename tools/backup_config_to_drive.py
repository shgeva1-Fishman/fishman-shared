# -*- coding: utf-8 -*-
r"""
backup_config_to_drive — גיבוי יומי של G:\config\ ל-My Drive (Google Drive).

מקור:  G:\תיקיות אחסון שיתופי\DATA\config\           (Shared Drive)
יעד:   G:\האחסון שלי\Projects\config-backups\          (My Drive)

מבנה היעד:
    config-backups/
        backup-2026-06-17/
            users.json
            users.json.bak
            backups/                ← הגיבויים הקודמים גם נכללים
                users-...-.json
                ...
        backup-2026-06-18/
            ...

Retention: 30 ימים. תיקיות ישנות נמחקות אוטומטית.

מצב הרצה:
    כתוב להרצה ידנית או דרך Windows Task Scheduler (יומי).
    מצב dry-run: --dry-run
    Verbose:   --verbose

Exit codes:
    0 — הצלחה
    1 — שגיאת קריאה מהמקור (לדוגמה G:\ לא נגיש)
    2 — שגיאת כתיבה ליעד
    3 — שגיאת config (לדוגמה נתיב לא קיים)
"""
from __future__ import annotations

import argparse
import logging
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path


# ============================================================
# Configuration — שנה כאן אם הנתיבים שלך שונים
# ============================================================

SOURCE_DIR = Path("G:/") / "תיקיות אחסון שיתופי" / "DATA" / "config"
TARGET_PARENT = Path("G:/") / "האחסון שלי" / "Projects" / "config-backups"
RETENTION_DAYS = 30
TODAY = datetime.now()


# ============================================================
# Helpers
# ============================================================

def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def verify_source() -> None:
    """מוודא שהמקור קיים ונגיש."""
    if not SOURCE_DIR.exists():
        logging.error(f"מקור לא נמצא: {SOURCE_DIR}")
        logging.error("ייתכן שהכונן השיתופי G:\\ לא ממופה כעת.")
        sys.exit(1)
    if not SOURCE_DIR.is_dir():
        logging.error(f"המקור אינו תיקייה: {SOURCE_DIR}")
        sys.exit(1)
    logging.info(f"מקור נמצא: {SOURCE_DIR}")


def ensure_target_parent() -> None:
    """מוודא שתיקיית-העל ביעד קיימת (יוצר אם צריך)."""
    try:
        TARGET_PARENT.mkdir(parents=True, exist_ok=True)
        logging.info(f"תיקיית יעד מוכנה: {TARGET_PARENT}")
    except OSError as e:
        logging.error(f"לא ניתן ליצור תיקיית יעד: {e}")
        sys.exit(2)


def perform_backup(dry_run: bool = False) -> Path:
    """מעתיק את המקור ליעד תחת תיקיית-תאריך. מחזיר את נתיב היעד."""
    date_str = TODAY.strftime("%Y-%m-%d")
    target = TARGET_PARENT / f"backup-{date_str}"

    if target.exists():
        logging.warning(f"גיבוי של היום כבר קיים: {target}")
        logging.warning("יידרס.")
        if not dry_run:
            shutil.rmtree(target)

    logging.info(f"יוצר גיבוי: {target}")
    if dry_run:
        logging.info("[dry-run] לא מועתק בפועל")
        return target

    try:
        shutil.copytree(SOURCE_DIR, target)
    except OSError as e:
        logging.error(f"שגיאת העתקה: {e}")
        sys.exit(2)

    # Count files & bytes for log
    files = list(target.rglob("*"))
    total_bytes = sum(f.stat().st_size for f in files if f.is_file())
    logging.info(f"הועתקו {sum(1 for f in files if f.is_file())} קבצים, "
                  f"{total_bytes:,} bytes")
    return target


def rotate_old_backups(dry_run: bool = False) -> int:
    """מוחק תיקיות backup-YYYY-MM-DD שגילן > RETENTION_DAYS. מחזיר מספר שנמחקו."""
    cutoff = TODAY - timedelta(days=RETENTION_DAYS)
    cutoff_str = cutoff.strftime("%Y-%m-%d")
    deleted = 0
    for entry in TARGET_PARENT.iterdir():
        if not entry.is_dir():
            continue
        name = entry.name
        if not name.startswith("backup-"):
            continue
        # Extract date from "backup-YYYY-MM-DD"
        try:
            entry_date_str = name[len("backup-"):]
            datetime.strptime(entry_date_str, "%Y-%m-%d")
        except ValueError:
            continue  # malformed — skip
        if entry_date_str < cutoff_str:
            logging.info(f"מוחק גיבוי ישן: {entry.name}")
            if not dry_run:
                try:
                    shutil.rmtree(entry)
                    deleted += 1
                except OSError as e:
                    logging.warning(f"לא ניתן למחוק {entry.name}: {e}")
    if deleted:
        logging.info(f"נמחקו {deleted} גיבויים ישנים (מעל {RETENTION_DAYS} ימים)")
    return deleted


def list_current_backups() -> None:
    """מציג סיכום של כל הגיבויים הקיימים."""
    if not TARGET_PARENT.exists():
        return
    backups = sorted([d for d in TARGET_PARENT.iterdir()
                       if d.is_dir() and d.name.startswith("backup-")])
    if not backups:
        logging.info("אין גיבויים קיימים.")
        return
    logging.info(f"גיבויים קיימים: {len(backups)}")
    for b in backups[-5:]:  # last 5
        size_mb = sum(f.stat().st_size for f in b.rglob("*") if f.is_file()) / (1024 * 1024)
        logging.info(f"  {b.name}  ({size_mb:.2f} MB)")


# ============================================================
# Main
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="גיבוי יומי של G:\\config\\ ל-My Drive",
    )
    parser.add_argument("--dry-run", action="store_true",
                         help="הצג מה ייעשה בלי לבצע בפועל")
    parser.add_argument("--verbose", "-v", action="store_true",
                         help="פלט מפורט")
    args = parser.parse_args()

    setup_logging(args.verbose)
    logging.info("=" * 60)
    logging.info(f"התחלת גיבוי — {TODAY:%Y-%m-%d %H:%M:%S}")
    logging.info("=" * 60)

    verify_source()
    ensure_target_parent()
    target = perform_backup(dry_run=args.dry_run)
    deleted = rotate_old_backups(dry_run=args.dry_run)
    list_current_backups()

    logging.info("=" * 60)
    logging.info(f"הסתיים בהצלחה. יעד: {target}")
    if deleted:
        logging.info(f"נמחקו {deleted} גיבויים ישנים.")
    logging.info("=" * 60)


if __name__ == "__main__":
    main()
