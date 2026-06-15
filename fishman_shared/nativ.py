"""טעינת רשימת רשויות (NATIV) — מהמודול nativ_data.py המובנה בקוד.
שומר על API קיים: load(), list_recipients(), get_path(), get_code(), NATIV_FILE.
"""
from pathlib import Path
import pandas as pd
import streamlit as st

from . import nativ_data

# שמור לתאימות לאחור — נתיב הקובץ עם הרשימה (במקום קובץ Excel חיצוני)
NATIV_FILE = nativ_data._THIS_FILE


@st.cache_data(ttl=300)
def load() -> pd.DataFrame:
    """טוען את רשימת הרשויות מהמודול המובנה."""
    return nativ_data.load_nativ()


def list_recipients() -> list[str]:
    return load()["רשות"].tolist()


def get_path(recipient: str) -> Path | None:
    df = load()
    row = df[df["רשות"] == recipient]
    return Path(row.iloc[0]["נתיב"]) if not row.empty else None


def get_code(recipient: str) -> int | None:
    df = load()
    row = df[df["רשות"] == recipient]
    if row.empty:
        return None
    val = row.iloc[0]["סמל מוטב"]
    return int(val) if pd.notna(val) else None
