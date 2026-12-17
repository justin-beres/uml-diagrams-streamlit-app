# /src/deployment/gui/streamlit/app.py

from pathlib import Path

import streamlit as st

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
    DeploymentDiagramRequest,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_diagram_image import (
    DeploymentDiagramImageController,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.render_tables_screen import (
    render_tables_screen,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_table_mapper import (
    deployment_data_from_edited_tables,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    SaveTablesController,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig
)

# this is default icon
_FAVICON_FILE_NAME: str = "favicon.ico"

_FAVICON_DIRECTORY: Path = Path(
    "src/uml_diagrams/diagrams/deployment/gui/streamlit/static/favicon"
)

_DEFAULT_PROJECT_TITLE: str = "System-level Deployment Diagram"


def _validate_favicon(
        project_root: Path,
        favicon_path_file: Path | str | None,
) -> Path:
    default_favicon: Path = (
            project_root
            / _FAVICON_DIRECTORY
            / _FAVICON_FILE_NAME
    )

    if favicon_path_file is None:
        return default_favicon

    if not isinstance(favicon_path_file, (Path, str)):
        return default_favicon

    favicon = Path(favicon_path_file)

    if not favicon.is_absolute():
        favicon = project_root / favicon

    if not favicon.is_file():
        return default_favicon

    return favicon


def run_app(
        project_root: Path,
        config: AppConfig,
        project_title: str | None,
        load_tables_app: DeploymentData,
        save_tables_controller: SaveTablesController,
        diagram_image_controller: DeploymentDiagramImageController,
        favicon_path_file: Path | str | None = None,
) -> None:
    favicon: Path = _validate_favicon(
        project_root,
        favicon_path_file,
    )

    st.set_page_config(
        page_title="UML Deployment Diagram",
        page_icon=favicon,
        layout="wide",
    )

    edited_tables, save_requests = render_tables_screen(
        config=config,
        data=load_tables_app,
        project_title=(
            project_title
            if project_title is not None else _DEFAULT_PROJECT_TITLE),
    )

    csv_paths_by_table = {
        "nodes": config.nodes_csv_path,
        "node_dependencies": config.node_dependencies_csv_path,
        "components": config.components_csv_path,
        "component_dependencies": config.component_dependencies_csv_path,
        "component_deployments": config.component_deployments_path,
        "communication_paths": config.communication_csv_path,
        "artifacts": config.artifacts_csv_path,
        "manifestations": config.manifestations_path,
    }
    for table_name in save_requests:
        try:
            edited_data: DeploymentData = deployment_data_from_edited_tables(
                edited_tables
            )
            save_tables_controller.run_save_tables_use_case(
                table_name=table_name,
                data=edited_data,
            )
            st.success(
                f"Saved {table_name.replace('_', ' ')} to "
                f"{csv_paths_by_table[table_name]}"
            )
        except Exception as exc:
            st.error(
                f"Could not save the {table_name.replace('_', ' ')} table: {exc}"
            )

    btn_show_diagram: bool = st.button("Show Diagram", key="show_diagram")

    if btn_show_diagram:
        st.session_state["generated_diagram_png"] = None
        try:
            edited_data: DeploymentData = deployment_data_from_edited_tables(
                edited_tables
            )
            request = DeploymentDiagramRequest(deployment_data=edited_data)
            generated_diagram_path = diagram_image_controller.generate(request)
            generated_diagram_png = generated_diagram_path.read_bytes()
            if not generated_diagram_png:
                raise RuntimeError("The generated PNG file is empty.")
            st.session_state["generated_diagram_png"] = generated_diagram_png
        except (ValueError, FileNotFoundError, RuntimeError, OSError) as exc:
            st.error(f"Could not generate the deployment diagram: {exc}")

    generated_diagram_png: bytes | None = st.session_state.get(
        "generated_diagram_png"
    )
    if generated_diagram_png is not None:
        st.image(generated_diagram_png)
        st.download_button(
            label="Download Diagram",
            data=generated_diagram_png,
            file_name="deployment-diagram.png",
            mime="image/png",
            key="download_diagram",
        )
