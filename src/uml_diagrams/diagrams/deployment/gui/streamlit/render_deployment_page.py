from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
import streamlit as st

from uml_diagrams.composition_root.app_container import DeploymentDependencies
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
    DeploymentDiagramRequest,
    SaveRelationshipTablesRequest,
)
from uml_diagrams.diagrams.deployment.application.tables.save_relationship_tables_use_case import (
    InvalidPersistedDeploymentModelError,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.render_tables_screen import (
    render_tables_screen,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_table_mapper import (
    deployment_data_from_edited_tables,
)


PERSISTED_DATA_KEY = "deployment:persisted"
DRAFTS_KEY = "deployment:drafts"
PREVIEW_KEY = "deployment:preview"
PREVIEW_STALE_KEY = "deployment:preview-stale"


def render_deployment_page(
    dependencies: DeploymentDependencies,
    *,
    project_title: str = "System-level Deployment Diagram",
) -> None:
    """Render deployment tables and actions without configuring the app shell."""
    st.title("Deployment Diagram")

    if PERSISTED_DATA_KEY not in st.session_state:
        st.session_state[PERSISTED_DATA_KEY] = (
            dependencies.load_tables_controller.run_load_tables_use_case()
        )
    source_data: DeploymentData = st.session_state[PERSISTED_DATA_KEY]
    drafts: Mapping[str, pd.DataFrame] = st.session_state.get(DRAFTS_KEY, {})

    edited_tables, save_requests = render_tables_screen(
        config=dependencies.config,
        data=source_data,
        project_title=project_title,
        drafts=drafts,
    )
    st.session_state[DRAFTS_KEY] = _copy_tables(edited_tables)

    csv_paths_by_table = {
        "nodes": dependencies.config.nodes_csv_path,
        "node_dependencies": dependencies.config.node_dependencies_csv_path,
        "components": dependencies.config.components_csv_path,
        "component_dependencies": dependencies.config.component_dependencies_csv_path,
        "component_deployments": dependencies.config.component_deployments_path,
        "communication_paths": dependencies.config.communication_csv_path,
        "artifacts": dependencies.config.artifacts_csv_path,
        "manifestations": dependencies.config.manifestations_path,
    }
    for table_name in save_requests:
        try:
            edited_data = deployment_data_from_edited_tables(edited_tables)
        except (ValueError, KeyError, TypeError) as exc:
            st.error(
                f"The current deployment draft is invalid and was not saved: {exc}"
            )
            continue

        try:
            result = dependencies.save_tables_controller.run_save_tables_use_case(
                SaveRelationshipTablesRequest(
                    table_name=table_name,
                    deployment_data=edited_data,
                    persisted_deployment_data=st.session_state[PERSISTED_DATA_KEY],
                )
            )
            st.session_state[PERSISTED_DATA_KEY] = result.persisted_deployment_data
            st.success(
                f"Saved {table_name.replace('_', ' ')} to "
                f"{csv_paths_by_table[table_name]}"
            )
        except InvalidPersistedDeploymentModelError as exc:
            st.error(
                f"Could not save the {table_name.replace('_', ' ')} table. "
                "Saving it alone would leave persisted deployment data invalid. "
                "Save referenced nodes, components, or artifacts first; when "
                "deleting referenced records, save dependent relationships first. "
                f"Details: {exc}"
            )
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(
                f"Could not save the {table_name.replace('_', ' ')} table: {exc}"
            )

    preview = st.session_state.get(PREVIEW_KEY)
    if preview is not None and not _tables_equal(edited_tables, preview["tables"]):
        st.session_state[PREVIEW_KEY] = None
        st.session_state[PREVIEW_STALE_KEY] = True
        preview = None

    if st.session_state.get(PREVIEW_STALE_KEY, False):
        st.warning(
            "The previous preview was cleared because deployment table data "
            "changed. Generate a new diagram to preview the current edits."
        )

    if st.button("Show Diagram", key="deployment:show-diagram"):
        try:
            edited_data = deployment_data_from_edited_tables(edited_tables)
            request = DeploymentDiagramRequest(deployment_data=edited_data)
            result = dependencies.generate_diagram_controller.generate(request)
            png_bytes = result.png_bytes
            if not png_bytes:
                raise RuntimeError("The generated PNG file is empty.")
            st.session_state[PREVIEW_KEY] = {
                "png": png_bytes,
                "plantuml_source": result.plan_uml_script,
                "tables": _copy_tables(edited_tables),
            }
            st.session_state[PREVIEW_STALE_KEY] = False
            preview = st.session_state[PREVIEW_KEY]
        except (ValueError, FileNotFoundError, RuntimeError, OSError) as exc:
            st.session_state[PREVIEW_KEY] = None
            st.error(f"Could not generate the deployment diagram: {exc}")

    if preview is not None:
        png_bytes = preview["png"]
        st.image(png_bytes)
        st.download_button(
            label="Download Diagram",
            data=png_bytes,
            file_name="deployment-diagram.png",
            mime="image/png",
            key="deployment:download-diagram",
        )
        st.download_button(
            label="Download PlantUML",
            data=preview["plantuml_source"].encode("utf-8"),
            file_name="deployment-diagram.puml",
            mime="text/plain",
            key="deployment:download-plantuml",
        )


def _copy_tables(tables: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {name: frame.copy(deep=True) for name, frame in tables.items()}


def _tables_equal(
    current: Mapping[str, pd.DataFrame],
    snapshot: Mapping[str, pd.DataFrame],
) -> bool:
    return current.keys() == snapshot.keys() and all(
        current[name].equals(snapshot[name]) for name in current
    )
