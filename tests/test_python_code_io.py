# -*- coding: utf-8 -*-
"""Tests for fishman_shared.python_code_io."""
import pytest

from fishman_shared.python_code_io import (
    escape_python_str, rewrite_python_list_block,
)


class TestEscapePythonStr:
    @pytest.mark.parametrize("input_val, expected", [
        ("hello", "hello"),
        ("שלום", "שלום"),
        ('with "quotes"', 'with \\"quotes\\"'),
        ("back\\slash", "back\\\\slash"),
        (42, "42"),  # non-str coerced
        (None, "None"),
    ])
    def test_escapes_correctly(self, input_val, expected):
        assert escape_python_str(input_val) == expected


class TestRewritePythonListBlock:
    def test_replaces_existing_block(self, tmp_path):
        target = tmp_path / "config.py"
        target.write_text(
            'HEADER = "x"\n\n'
            'MY_LIST: list[dict] = [\n'
            '    {"a": 1},\n'
            ']\n\n'
            'FOOTER = "y"\n',
            encoding="utf-8",
        )
        new_block = 'MY_LIST: list[dict] = [\n    {"a": 99},\n    {"b": 100},\n]'
        rewrite_python_list_block(target, "MY_LIST", new_block)
        content = target.read_text(encoding="utf-8")
        assert '"a": 99' in content
        assert '"b": 100' in content
        assert 'HEADER = "x"' in content  # preserved
        assert 'FOOTER = "y"' in content  # preserved

    def test_atomic_write_creates_temp_first(self, tmp_path):
        target = tmp_path / "data.py"
        target.write_text(
            'MY_LIST: list[dict] = [\n]\n',
            encoding="utf-8",
        )
        new_block = 'MY_LIST: list[dict] = [\n    {"x": 1},\n]'
        rewrite_python_list_block(target, "MY_LIST", new_block)
        # Temp file should be cleaned up
        assert not (tmp_path / "data.py.tmp").exists()
        assert target.exists()

    def test_missing_variable_raises(self, tmp_path):
        target = tmp_path / "no_var.py"
        target.write_text('# nothing here\n', encoding="utf-8")
        with pytest.raises(RuntimeError, match="NONEXISTENT"):
            rewrite_python_list_block(
                target, "NONEXISTENT",
                'NONEXISTENT: list[dict] = [\n]',
            )

    def test_typical_data_file_pattern(self, tmp_path):
        """Tests against the actual pattern used in *_data.py files in MM."""
        target = tmp_path / "gananot_data.py"
        target.write_text(
            'CONSTANTS: list[dict] = [\n'
            '    {"שם תצוגה": "MULT_5", "ערך": "1.1785"},\n'
            ']\n',
            encoding="utf-8",
        )
        new_block = (
            'CONSTANTS: list[dict] = [\n'
            '    {"שם תצוגה": "MULT_5", "ערך": "2.0"},\n'
            ']'
        )
        rewrite_python_list_block(target, "CONSTANTS", new_block)
        assert '"ערך": "2.0"' in target.read_text(encoding="utf-8")
