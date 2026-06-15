# -*- coding: utf-8 -*-
"""Tests for fishman_shared.month_parser."""
import pandas as pd
import pytest

from fishman_shared.month_parser import (
    HEB_MONTHS, parse_month, with_parsed_months, vectorized_parse_months,
)


class TestParseMonth:
    @pytest.mark.parametrize("input_str, expected", [
        ("5/2026", pd.Timestamp(2026, 5, 1)),
        ("05/2026", pd.Timestamp(2026, 5, 1)),
        ("12/2025", pd.Timestamp(2025, 12, 1)),
        ("2026/05", pd.Timestamp(2026, 5, 1)),
        ("202508", pd.Timestamp(2025, 8, 1)),
        ("82025", pd.Timestamp(2025, 8, 1)),
    ])
    def test_numeric_formats(self, input_str, expected):
        assert parse_month(input_str) == expected

    @pytest.mark.parametrize("input_str, expected", [
        ("ינו-25", pd.Timestamp(2025, 1, 1)),
        ("דצמ-24", pd.Timestamp(2024, 12, 1)),
        ("Jun-26", pd.Timestamp(2026, 6, 1)),
        ("Sep-25", pd.Timestamp(2025, 9, 1)),
    ])
    def test_hebrew_english_dash(self, input_str, expected):
        assert parse_month(input_str) == expected

    @pytest.mark.parametrize("invalid", [
        None, "", "  ", "garbage", "13/2025", "0/2025", "999/2025",
    ])
    def test_invalid_returns_none(self, invalid):
        result = parse_month(invalid)
        assert result is None

    def test_nan_returns_none(self):
        assert parse_month(float("nan")) is None
        assert parse_month(pd.NA) is None


class TestHebMonths:
    def test_all_hebrew_months_present(self):
        for m in ("ינו", "פבר", "מרץ", "אפר", "מאי", "יונ",
                  "יול", "אוג", "ספט", "אוק", "נוב", "דצמ"):
            assert m in HEB_MONTHS

    def test_all_english_months_present(self):
        for m in ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"):
            assert m in HEB_MONTHS

    def test_values_are_1_to_12(self):
        for m, v in HEB_MONTHS.items():
            assert 1 <= v <= 12, f"{m} → {v}"


class TestWithParsedMonths:
    def test_basic_conversion(self):
        df = pd.DataFrame({
            "חודש": ["5/2026", "6/2026", "7/2026"],
            "value": [10, 20, 30],
        })
        out = with_parsed_months(df, ["חודש"])
        assert out["חודש"].iloc[0] == pd.Timestamp(2026, 5, 1)
        assert out["חודש"].iloc[2] == pd.Timestamp(2026, 7, 1)

    def test_empty_df_unchanged(self):
        df = pd.DataFrame()
        out = with_parsed_months(df, ["חודש"])
        assert out.empty

    def test_missing_column_skipped(self):
        df = pd.DataFrame({"other": [1, 2, 3]})
        out = with_parsed_months(df, ["חודש"])
        assert list(out.columns) == ["other"]

    def test_invalid_values_become_nat(self):
        df = pd.DataFrame({"חודש": ["5/2026", "garbage", "7/2026"]})
        out = with_parsed_months(df, ["חודש"])
        assert pd.notna(out["חודש"].iloc[0])
        assert pd.isna(out["חודש"].iloc[1])
        assert pd.notna(out["חודש"].iloc[2])


class TestVectorizedParseMonths:
    def test_alias_is_internal_function(self):
        from fishman_shared.month_parser import _vectorized_parse_months
        assert vectorized_parse_months is _vectorized_parse_months

    def test_handles_mixed_formats(self):
        s = pd.Series(["5/2026", "202508", "ינו-25", "garbage", None])
        result = vectorized_parse_months(s)
        assert result.iloc[0] == pd.Timestamp(2026, 5, 1)
        assert result.iloc[1] == pd.Timestamp(2025, 8, 1)
        assert result.iloc[2] == pd.Timestamp(2025, 1, 1)
        assert pd.isna(result.iloc[3])
        assert pd.isna(result.iloc[4])
