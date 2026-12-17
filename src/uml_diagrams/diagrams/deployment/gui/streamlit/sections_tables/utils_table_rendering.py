# /src/deployment/gui/streamlit/sections_tables/utils_table_rendering.py

import pandas as pd
import streamlit as st


def normalize_column_headers(
        headers: tuple[str, ...],
) -> tuple[str, ...]:
    return tuple(
        header.title()
        .replace("_", " ")
        .replace("Id", "ID")
        .replace("To", "to")
        for header in headers
    )


def render_streamlit_table(
        title: str,
         df: pd.DataFrame,
):
    label = title.lower().replace(" ", "_")

    st.markdown(f"#### {title}")

    edited_df = st.data_editor(
        df,
        key=f"deployment:{label}:editor",
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
    )

    return edited_df
