"""Reusable Streamlit presentation mechanics shared across diagram pages."""

from uml_diagrams.gui.streamlit.shared.data_editor import render_data_editor
from uml_diagrams.gui.streamlit.shared.diagram_preview import (
    render_diagram_preview,
    render_stale_preview_warning,
)
from uml_diagrams.gui.streamlit.shared.table_session import (
    copy_table_collection,
    get_table_drafts,
    initialize_table_drafts,
    store_table_drafts,
    table_collections_equal,
)

__all__ = [
    "copy_table_collection",
    "get_table_drafts",
    "initialize_table_drafts",
    "render_data_editor",
    "render_diagram_preview",
    "render_stale_preview_warning",
    "store_table_drafts",
    "table_collections_equal",
]
