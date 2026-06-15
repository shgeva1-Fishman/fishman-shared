# -*- coding: utf-8 -*-
"""pytest fixtures for fishman_shared tests."""
import shutil
from pathlib import Path

import pytest


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Replaces sessions_db._DB_PATH with a fresh per-test temp file.

    Also resets _initialized so _ensure_db() will re-run for each test,
    and ensures audit_log.audit_log table exists in the temp DB.
    """
    from fishman_shared import sessions_db, audit_log
    db_path = tmp_path / "test_sessions.db"
    monkeypatch.setattr(sessions_db, "_DB_PATH", db_path)
    monkeypatch.setattr(sessions_db, "_LEGACY_ACTIVE_JSON",
                        tmp_path / "active_sessions.json")
    monkeypatch.setattr(sessions_db, "_LEGACY_PENDING_JSON",
                        tmp_path / "pending_2fa.json")
    monkeypatch.setattr(sessions_db, "_initialized", False)
    # Re-create audit_log table in the fresh DB (it's a separate table from
    # the ones in sessions_db._SCHEMA).
    audit_log._ensure_audit_table()
    return db_path


@pytest.fixture
def temp_users_json(tmp_path):
    """Returns a path to a fresh fake users.json with 3 users."""
    import json
    users_json = tmp_path / "users.json"
    users_json.write_text(json.dumps({
        "version": 1,
        "schema": "users",
        "users": [
            {"username": "admin", "password_hash": "$2b$12$test",
             "role": "admin", "projects": None, "active": True},
            {"username": "alice@example.com", "password_hash": "$2b$12$x",
             "role": "user", "projects": ["web"], "active": True},
            {"username": "bob@example.com", "password_hash": "$2b$12$y",
             "role": "user", "projects": ["mm"], "active": True},
        ],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return users_json
