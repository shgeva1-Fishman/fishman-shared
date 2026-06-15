# -*- coding: utf-8 -*-
"""Tests for fishman_shared.dashboards_ui (pure functions only)."""
import pandas as pd
import pytest


class TestAddTotalRow:
    def test_basic_sum(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({
            "name": ["a", "b", "c"],
            "x": [1, 2, 3],
        })
        result = add_total_row(df, sum_cols=["x"], label_col="name")
        assert len(result) == 4
        assert result["name"].iloc[3] == 'סה"כ'
        assert result["x"].iloc[3] == 6

    def test_basic_mean(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({
            "name": ["a", "b", "c"],
            "cost": [100.0, 200.0, 300.0],
        })
        result = add_total_row(df, mean_cols=["cost"], label_col="name")
        assert result["cost"].iloc[3] == 200.0

    def test_mixed_sum_and_mean(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({
            "name": ["x", "y", "z"],
            "qty": [1, 2, 3],
            "price": [100.0, 200.0, 300.0],
        })
        result = add_total_row(df, sum_cols=["qty"], mean_cols=["price"],
                                label_col="name")
        assert result["qty"].iloc[3] == 6
        assert result["price"].iloc[3] == 200.0

    def test_empty_df_returns_copy(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame()
        result = add_total_row(df)
        assert result.empty
        assert result is not df  # copy, not same object

    def test_unspecified_columns_become_none(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({
            "name": ["a", "b"],
            "qty": [1, 2],
            "other": ["x", "y"],
        })
        result = add_total_row(df, sum_cols=["qty"], label_col="name")
        # "other" wasn't in sum/mean — should be None
        assert pd.isna(result["other"].iloc[2])

    def test_custom_label(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({"name": ["a"], "x": [5]})
        result = add_total_row(df, sum_cols=["x"], label_col="name",
                                label="ממוצע")
        assert result["name"].iloc[1] == "ממוצע"

    def test_does_not_mutate_original(self):
        from fishman_shared.dashboards_ui import add_total_row
        df = pd.DataFrame({"name": ["a", "b"], "x": [1, 2]})
        original_len = len(df)
        add_total_row(df, sum_cols=["x"], label_col="name")
        assert len(df) == original_len  # untouched
