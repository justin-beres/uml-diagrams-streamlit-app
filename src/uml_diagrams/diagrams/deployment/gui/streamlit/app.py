"""Compatibility launcher for the independently runnable deployment UI."""

from pathlib import Path

import streamlit as st

from uml_diagrams.composition_root.app_container import DeploymentDependencies
from uml_diagrams.diagrams.deployment.gui.streamlit.render_deployment_page import (
    render_deployment_page,
)


def run_app(
    *,
    project_root: Path,
    dependencies: DeploymentDependencies,
    project_title: str | None = None,
    favicon_path_file: Path | str | None = None,
) -> None:
    """Configure the standalone shell and invoke the shared page renderer."""
    favicon = _resolve_favicon(project_root, favicon_path_file)
    st.set_page_config(
        page_title="UML Deployment Diagram",
        page_icon=favicon,
        layout="wide",
    )
    render_deployment_page(
        dependencies,
        project_title=project_title or "System-level Deployment Diagram",
    )


def _resolve_favicon(
    project_root: Path,
    favicon_path_file: Path | str | None,
) -> Path:
    if favicon_path_file is not None:
        favicon = Path(favicon_path_file)
        if not favicon.is_absolute():
            favicon = project_root / favicon
        if favicon.is_file():
            return favicon
    return (
        project_root
        / "src"
        / "uml_diagrams"
        / "diagrams"
        / "deployment"
        / "gui"
        / "streamlit"
        / "static"
        / "favicon"
        / "favicon.ico"
    )
