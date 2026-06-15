# -*- coding: utf-8 -*-
"""Tests for fishman_shared.audit_log."""
import pytest


class TestActionConstants:
    def test_all_actions_defined(self):
        from fishman_shared.audit_log import ACTION
        assert ACTION.LOGIN == "login"
        assert ACTION.LOGIN_FAILED == "login_failed"
        assert ACTION.LOGOUT == "logout"
        assert ACTION.USER_SAVE == "user_save"
        assert ACTION.CONSTANT_SAVE == "constant_save"


class TestLogEvent:
    def test_basic_log(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        rowid = log_event(ACTION.LOGIN, target="alice", admin="alice",
                           project="web")
        assert rowid is not None
        events = get_recent_events(limit=10)
        assert len(events) == 1
        assert events[0]["action"] == ACTION.LOGIN
        assert events[0]["target"] == "alice"
        assert events[0]["admin"] == "alice"

    def test_details_json_round_trip(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        log_event(ACTION.USER_SAVE, target="3 users",
                   admin="admin", project="web",
                   details={"saved_count": 3, "skipped": 0,
                            "names": ["a", "b", "c"]})
        events = get_recent_events(limit=1)
        details = events[0]["details"]
        assert isinstance(details, dict)
        assert details["saved_count"] == 3
        assert details["names"] == ["a", "b", "c"]

    def test_empty_action_returns_none(self, temp_db):
        from fishman_shared.audit_log import log_event
        assert log_event("") is None
        assert log_event(None) is None

    def test_no_details_stored_as_null(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        log_event(ACTION.LOGOUT, target="alice", admin="alice")
        events = get_recent_events(limit=1)
        assert events[0]["details"] is None


class TestGetRecentEvents:
    def test_ordered_newest_first(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        log_event(ACTION.LOGIN, target="first")
        log_event(ACTION.LOGIN, target="second")
        log_event(ACTION.LOGIN, target="third")
        events = get_recent_events(limit=10)
        assert events[0]["target"] == "third"
        assert events[2]["target"] == "first"

    def test_limit_respected(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        for i in range(10):
            log_event(ACTION.LOGIN, target=f"user{i}")
        events = get_recent_events(limit=5)
        assert len(events) == 5

    def test_filter_by_action(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        log_event(ACTION.LOGIN, target="a")
        log_event(ACTION.LOGIN_FAILED, target="b")
        log_event(ACTION.LOGIN, target="c")
        events = get_recent_events(action=ACTION.LOGIN, limit=10)
        assert len(events) == 2
        assert all(e["action"] == ACTION.LOGIN for e in events)

    def test_filter_by_admin(self, temp_db):
        from fishman_shared.audit_log import log_event, get_recent_events, ACTION
        log_event(ACTION.LOGIN, target="x", admin="alice")
        log_event(ACTION.LOGIN, target="y", admin="bob")
        log_event(ACTION.LOGIN, target="z", admin="alice")
        events = get_recent_events(admin="alice", limit=10)
        assert len(events) == 2


class TestCountEvents:
    def test_count_all(self, temp_db):
        from fishman_shared.audit_log import log_event, count_events, ACTION
        assert count_events() == 0
        log_event(ACTION.LOGIN)
        log_event(ACTION.LOGIN_FAILED)
        assert count_events() == 2

    def test_count_filtered(self, temp_db):
        from fishman_shared.audit_log import log_event, count_events, ACTION
        log_event(ACTION.LOGIN)
        log_event(ACTION.LOGIN)
        log_event(ACTION.LOGIN_FAILED)
        assert count_events(ACTION.LOGIN) == 2
        assert count_events(ACTION.LOGIN_FAILED) == 1
        assert count_events(ACTION.USER_SAVE) == 0


class TestCurrentAdminUsername:
    def test_fallback_to_system(self):
        from fishman_shared.audit_log import current_admin_username
        # Outside Streamlit → "system"
        assert current_admin_username() == "system"
