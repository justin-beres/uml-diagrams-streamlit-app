from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st


def render_data_editor(
    data: pd.DataFrame,
    *,
    key: str,
    column_config: dict[str, Any] | None = None,
    num_rows: str = "dynamic",
    width: str = "stretch",
    hide_index: bool = True,
    **editor_options: Any,
) -> pd.DataFrame:
    """Render the common editor widget while leaving table semantics to callers."""
    options: dict[str, Any] = {
        "key": key,
        "num_rows": num_rows,
        "width": width,
        "hide_index": hide_index,
        **editor_options,
    }
    if column_config is not None:
        options["column_config"] = column_config
    return st.data_editor(data, **options)
