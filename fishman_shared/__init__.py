# -*- coding: utf-8 -*-
"""fishman_shared — modules shared between dashboard-web and dashboard-MisrotMemumanot.

This package holds files that were 100% identical in both dashboards before
extraction (2026-06-15). Files with project-specific differences (users_data,
data_loader, accessibility, etc.) stay in each project for now.

Modules:
    auth             — login UI + 2FA flow integration
    active_sessions  — single-session-per-user (SQLite-backed)
    email_2fa        — 2FA code generation, email send, verify
    logo_data        — company logo helper
    nativ            — path helpers
    session_persist  — Streamlit session resumption across browser refresh
    sessions_db      — shared SQLite layer for active_sessions + pending_2fa

Note: `_PROJECT` constants and project-specific paths remain in each project's
own users_data.py / data_loader.py / app.py. This shared library only contains
truly project-agnostic code.
"""
