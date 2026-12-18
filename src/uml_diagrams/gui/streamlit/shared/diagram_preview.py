from __future__ import annotations

import streamlit as st


def render_diagram_preview(
    *,
    png_bytes: bytes,
    plantuml_source: str,
    png_filename: str,
    plantuml_filename: str,
    png_widget_key: str,
    plantuml_widget_key: str,
    png_download_label: str = "Download Diagram",
    plantuml_download_label: str = "Download PlantUML",
) -> None:
    """Present a generated image and matching browser downloads."""
    st.image(png_bytes)
    st.download_button(
        label=png_download_label,
        data=png_bytes,
        file_name=png_filename,
        mime="image/png",
        key=png_widget_key,
    )
    st.download_button(
        label=plantuml_download_label,
        data=plantuml_source.encode("utf-8"),
        file_name=plantuml_filename,
        mime="text/plain",
        key=plantuml_widget_key,
    )


def render_stale_preview_warning(diagram_name: str) -> None:
    st.warning(
        f"The previous preview was cleared because {diagram_name} table data "
        "changed. Generate a new diagram to preview the current edits."
    )
