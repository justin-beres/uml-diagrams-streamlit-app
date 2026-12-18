from __future__ import annotations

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
from uml_diagrams.diagrams.component.application.use_cases.save_component_table import (
    InvalidPersistedComponentModelError,
)
from uml_diagrams.diagrams.component.gui.streamlit.component_table_mapper import (
    component_data_from_tables,
    tables_from_component_data,
)
from uml_diagrams.diagrams.component.gui.streamlit.render_tables_screen import (
    render_tables_screen,
)
from uml_diagrams.gui.streamlit.shared import (
    copy_table_collection,
    initialize_table_drafts,
    render_diagram_preview,
    render_stale_preview_warning,
    store_table_drafts,
    table_collections_equal,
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
        drafts = initialize_table_drafts(
            st.session_state,
            DRAFTS_KEY,
            lambda: tables_from_component_data(persisted),
        )
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        st.error(f"Could not load component source tables: {exc}")
        return

    edited_tables, save_requests = render_tables_screen(drafts)
    store_table_drafts(st.session_state, DRAFTS_KEY, edited_tables)

    preview = st.session_state.get(PREVIEW_KEY)
    if preview is not None and not table_collections_equal(
        edited_tables, preview["tables"]
    ):
        st.session_state[PREVIEW_KEY] = None
        st.session_state[PREVIEW_STALE_KEY] = True
        preview = None

    if st.session_state.get(PREVIEW_STALE_KEY, False):
        render_stale_preview_warning("component")

    for table_name in save_requests:
        try:
            draft_data = component_data_from_tables(edited_tables)
        except (ValueError, KeyError, TypeError) as exc:
            st.error(
                "The edited component diagram contains invalid data and was not "
                f"saved. Correct the reported values first. Details: {exc}"
            )
            continue

        try:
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
        except InvalidPersistedComponentModelError as exc:
            st.error(
                f"Saving the {table_name.replace('_', ' ')} table would make the "
                "persisted component diagram invalid. Save referenced records "
                "first, or remove dependent relationships before deleting "
                f"referenced records. Details: {exc}"
            )
        except ComponentDataValidationError as exc:
            st.error(
                "The edited component diagram contains invalid data. Correct the "
                f"reported validation errors before saving. Details: {exc}"
            )
        except (OSError, ValueError, RuntimeError) as exc:
            st.error(
                f"The {table_name.replace('_', ' ')} table could not be saved. "
                f"Your edits have been retained. Details: {exc}"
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
                "tables": copy_table_collection(edited_tables),
                "plantuml_source": result.plantuml_source,
            }
            st.session_state[PREVIEW_STALE_KEY] = False
            preview = st.session_state[PREVIEW_KEY]
        except (OSError, ValueError, RuntimeError) as exc:
            st.session_state[PREVIEW_KEY] = None
            st.error(f"Could not generate the component diagram: {exc}")

    if preview is not None:
        render_diagram_preview(
            png_bytes=preview["png"],
            plantuml_source=preview["plantuml_source"],
            png_filename="component-diagram.png",
            plantuml_filename="component-diagram.puml",
            png_widget_key="component:download-diagram",
            plantuml_widget_key="component:download-plantuml",
        )
