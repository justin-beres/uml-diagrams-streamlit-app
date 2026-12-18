from __future__ import annotations

import pandas as pd
import streamlit as st

from uml_diagrams.composition_root.app_container import ComponentDependencies
from uml_diagrams.diagrams.component.application.dtos import (
    ComponentDiagramData,
    GenerateComponentDiagramRequest,
    SaveComponentTableRequest,
)
from uml_diagrams.diagrams.component.application.validation import (
    ComponentDataValidationError,
)
from uml_diagrams.diagrams.component.gui.streamlit.component_table_mapper import (
    component_data_from_tables,
    copy_tables,
    tables_equal,
    tables_from_component_data,
)
from uml_diagrams.diagrams.component.gui.streamlit.render_tables_screen import (
    render_tables_screen,
)


PERSISTED_KEY = "component:persisted"
DRAFTS_KEY = "component:drafts"
PREVIEW_KEY = "component:preview"
PREVIEW_STALE_KEY = "component:preview-stale"


def render_component_page(dependencies: ComponentDependencies) -> None:
    st.title("Component Diagram")

    try:
        if PERSISTED_KEY not in st.session_state:
            st.session_state[PERSISTED_KEY] = (
                dependencies.load_tables_controller.execute().component_diagram_data
            )
        persisted: ComponentDiagramData = st.session_state[PERSISTED_KEY]
        if DRAFTS_KEY not in st.session_state:
            st.session_state[DRAFTS_KEY] = tables_from_component_data(persisted)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        st.error(f"Could not load component source tables: {exc}")
        return

    drafts: dict[str, pd.DataFrame] = st.session_state[DRAFTS_KEY]
    edited_tables, save_requests = render_tables_screen(drafts)
    st.session_state[DRAFTS_KEY] = copy_tables(edited_tables)

    preview = st.session_state.get(PREVIEW_KEY)
    if preview is not None and not tables_equal(edited_tables, preview["tables"]):
        st.session_state[PREVIEW_KEY] = None
        st.session_state[PREVIEW_STALE_KEY] = True
        preview = None

    if st.session_state.get(PREVIEW_STALE_KEY, False):
        st.warning(
            "The previous preview was cleared because component table data "
            "changed. Generate a new diagram to preview the current edits."
        )

    for table_name in save_requests:
        try:
            draft_data = component_data_from_tables(edited_tables)
            result = dependencies.save_table_controller.execute(
                SaveComponentTableRequest(
                    table_name=table_name,
                    component_diagram_data=draft_data,
                    persisted_component_diagram_data=st.session_state[PERSISTED_KEY],
                )
            )
            st.session_state[PERSISTED_KEY] = (
                result.persisted_component_diagram_data
            )
            st.success(f"Saved {table_name.replace('_', ' ')}.")
        except ComponentDataValidationError as exc:
            st.error(
                f"Could not save the {table_name.replace('_', ' ')} table. "
                "Saving this table must leave persisted component data valid. "
                f"Save referenced rows first where applicable. Details: {exc}"
            )
        except (OSError, ValueError, RuntimeError) as exc:
            st.error(
                f"Could not write the {table_name.replace('_', ' ')} table: {exc}"
            )

    if st.button("Show Diagram", key="component:show-diagram"):
        try:
            draft_data = component_data_from_tables(edited_tables)
            result = dependencies.generate_diagram_controller.execute(
                GenerateComponentDiagramRequest(draft_data)
            )
            if not result.png_bytes:
                raise RuntimeError("The generated PNG is empty.")
            st.session_state[PREVIEW_KEY] = {
                "png": result.png_bytes,
                "tables": copy_tables(edited_tables),
                "plantuml_source": result.plantuml_source,
            }
            st.session_state[PREVIEW_STALE_KEY] = False
            preview = st.session_state[PREVIEW_KEY]
        except (OSError, ValueError, RuntimeError) as exc:
            st.session_state[PREVIEW_KEY] = None
            st.error(f"Could not generate the component diagram: {exc}")

    if preview is not None:
        png_bytes = preview["png"]
        st.image(png_bytes)
        st.download_button(
            label="Download Diagram",
            data=png_bytes,
            file_name="component-diagram.png",
            mime="image/png",
            key="component:download-diagram",
        )
        st.download_button(
            label="Download PlantUML",
            data=preview["plantuml_source"].encode("utf-8"),
            file_name="component-diagram.puml",
            mime="text/plain",
            key="component:download-plantuml",
        )
