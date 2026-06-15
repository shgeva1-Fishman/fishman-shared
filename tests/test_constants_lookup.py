# -*- coding: utf-8 -*-
"""Tests for fishman_shared.constants_lookup."""
import pytest
import pandas as pd

from fishman_shared.constants_lookup import lookup_value, constants_df


CONSTANTS = [
    {"שם תצוגה": "Multiplier 5", "שם קבוע": "MULT_5", "ערך": "1.18"},
    {"שם תצוגה": "Divisor", "שם קבוע": "DIV", "ערך": "33"},
    {"שם תצוגה": "Status", "שם קבוע": "STATUS", "ערך": "פעיל"},
]


class TestLookupValue:
    def test_finds_existing(self):
        assert lookup_value(CONSTANTS, "MULT_5") == "1.18"
        assert lookup_value(CONSTANTS, "DIV") == "33"
        assert lookup_value(CONSTANTS, "STATUS") == "פעיל"

    def test_missing_raises_key_error(self):
        with pytest.raises(KeyError, match="MISSING"):
            lookup_value(CONSTANTS, "MISSING")

    def test_empty_constants_raises(self):
        with pytest.raises(KeyError):
            lookup_value([], "ANY")

    def test_custom_columns(self):
        custom = [{"name": "X", "value": "42"}]
        assert lookup_value(custom, "X", key_col="name", value_col="value") == "42"


class TestConstantsDf:
    def test_returns_dataframe(self):
        df = constants_df(CONSTANTS)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert "שם קבוע" in df.columns

    def test_empty_list_returns_empty_df(self):
        df = constants_df([])
        assert df.empty

    def test_preserves_order(self):
        df = constants_df(CONSTANTS)
        assert df["שם קבוע"].iloc[0] == "MULT_5"
        assert df["שם קבוע"].iloc[2] == "STATUS"
