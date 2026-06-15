# -*- coding: utf-8 -*-
"""Tests for fishman_shared.users_backup."""
import time
import pytest

from fishman_shared.users_backup import (
    create_backup, list_backups, restore_from_backup,
)


class TestCreateBackup:
    def test_basic_create(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text('{"version": 1}', encoding="utf-8")
        result = create_backup(source)
        assert result is not None
        assert result.exists()
        assert (tmp_path / "backups").exists()
        assert result.parent == tmp_path / "backups"

    def test_missing_source_returns_none(self, tmp_path):
        source = tmp_path / "doesnt_exist.json"
        result = create_backup(source)
        assert result is None

    def test_preserves_content(self, tmp_path):
        source = tmp_path / "users.json"
        original_content = '{"users": ["alice", "bob"]}'
        source.write_text(original_content, encoding="utf-8")
        backup = create_backup(source)
        assert backup.read_text(encoding="utf-8") == original_content

    def test_timestamp_in_filename(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text("{}", encoding="utf-8")
        backup = create_backup(source)
        assert "users-" in backup.name
        # Timestamp pattern: YYYYMMDD-HHMMSS
        parts = backup.stem.split("-")
        assert len(parts) >= 3
        assert len(parts[1]) == 8  # YYYYMMDD
        assert len(parts[2]) == 6  # HHMMSS


class TestRotation:
    def test_keeps_only_last_n(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text("{}", encoding="utf-8")
        # Create 6 backups
        for _ in range(6):
            time.sleep(1.05)  # ensure distinct timestamps (seconds precision)
            create_backup(source, retention=3)
        existing = list_backups(source)
        assert len(existing) == 3

    def test_no_rotation_under_limit(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text("{}", encoding="utf-8")
        for _ in range(3):
            time.sleep(1.05)
            create_backup(source, retention=10)
        assert len(list_backups(source)) == 3


class TestListBackups:
    def test_empty_returns_empty_list(self, tmp_path):
        source = tmp_path / "no_backups.json"
        source.write_text("{}", encoding="utf-8")
        assert list_backups(source) == []

    def test_sorted_oldest_first(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text("{}", encoding="utf-8")
        backups = []
        for _ in range(3):
            time.sleep(1.05)
            backups.append(create_backup(source))
        listed = list_backups(source)
        # Sort by name (timestamp suffix sorts chronologically)
        assert listed == sorted(listed)


class TestRestoreFromBackup:
    def test_basic_restore(self, tmp_path):
        source = tmp_path / "users.json"
        source.write_text('{"v": 1}', encoding="utf-8")
        backup = create_backup(source)
        # Modify source
        source.write_text('{"v": 2}', encoding="utf-8")
        # Restore
        success = restore_from_backup(backup, source)
        assert success
        assert source.read_text(encoding="utf-8") == '{"v": 1}'

    def test_missing_backup_returns_false(self, tmp_path):
        target = tmp_path / "target.json"
        bad_backup = tmp_path / "missing.json"
        assert restore_from_backup(bad_backup, target) is False
