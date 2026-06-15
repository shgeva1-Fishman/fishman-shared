# -*- coding: utf-8 -*-
"""Tests for fishman_shared.sessions_db."""
import json
import sqlite3
import pytest


class TestSessionsDb:
    def test_connection_creates_tables(self, temp_db):
        from fishman_shared import sessions_db
        with sessions_db.connection() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        tables = {row["name"] for row in rows}
        assert "active_sessions" in tables
        assert "pending_2fa" in tables

    def test_active_sessions_schema(self, temp_db):
        from fishman_shared import sessions_db
        with sessions_db.connection() as conn:
            cols = conn.execute("PRAGMA table_info(active_sessions)").fetchall()
        names = {c["name"] for c in cols}
        assert names == {"username", "token", "login_at", "last_seen"}

    def test_pending_2fa_schema(self, temp_db):
        from fishman_shared import sessions_db
        with sessions_db.connection() as conn:
            cols = conn.execute("PRAGMA table_info(pending_2fa)").fetchall()
        names = {c["name"] for c in cols}
        assert "username" in names
        assert "code_hash" in names
        assert "expires" in names
        assert "attempts" in names

    def test_insert_and_query(self, temp_db):
        from fishman_shared import sessions_db
        with sessions_db.connection() as conn:
            conn.execute(
                "INSERT INTO active_sessions VALUES (?, ?, ?, ?)",
                ("test@x.com", "abc123", "2026-06-16T10:00:00", "2026-06-16T10:00:00"),
            )
        with sessions_db.connection() as conn:
            rows = list(conn.execute("SELECT username, token FROM active_sessions"))
        assert len(rows) == 1
        assert rows[0]["token"] == "abc123"

    def test_idempotent_init(self, temp_db):
        """Calling _ensure_db twice doesn't break anything."""
        from fishman_shared import sessions_db
        sessions_db._initialized = False
        sessions_db._ensure_db()
        sessions_db._initialized = False
        sessions_db._ensure_db()  # second call shouldn't raise
        # Tables still there
        with sessions_db.connection() as conn:
            conn.execute("SELECT COUNT(*) FROM active_sessions").fetchone()


class TestMigrationFromJson:
    def test_migrates_active_sessions(self, tmp_path, monkeypatch):
        """JSON-to-SQLite migration runs on first DB creation."""
        from fishman_shared import sessions_db
        db_path = tmp_path / "fresh.db"
        json_path = tmp_path / "active_sessions.json"
        # Setup legacy JSON BEFORE _ensure_db runs
        json_path.write_text(json.dumps({
            "test@x.com": {
                "token": "migrated_token",
                "login_at": "2026-06-15T09:00:00",
                "last_seen": "2026-06-15T09:30:00",
            },
        }), encoding="utf-8")
        monkeypatch.setattr(sessions_db, "_DB_PATH", db_path)
        monkeypatch.setattr(sessions_db, "_LEGACY_ACTIVE_JSON", json_path)
        monkeypatch.setattr(sessions_db, "_LEGACY_PENDING_JSON",
                            tmp_path / "pending_2fa.json")
        monkeypatch.setattr(sessions_db, "_initialized", False)
        # Now call connection() — migration runs because db_path is new
        with sessions_db.connection() as conn:
            row = conn.execute(
                "SELECT token FROM active_sessions WHERE username = ?",
                ("test@x.com",),
            ).fetchone()
        assert row is not None
        assert row["token"] == "migrated_token"
