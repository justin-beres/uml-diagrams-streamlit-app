# /src/deployment/gui/streamlit/render_tables_screen.py

import streamlit as st
import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_nodes import (
    render_nodes_table
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_artifacts import (
    render_artifacts_table
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_communication_paths import (
    render_table_comm_paths,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_components import (
    render_table_components
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_dependencies_components import (
    render_table_component_dependencies
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_dependencies_nodes import (
    render_table_dependencies_nodes
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_manifestations import (
    render_table_manifestations,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.render_table_component_deployments import (
    render_table_component_deployments
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig
)


def render_tables_screen(
        config: AppConfig,
        data: DeploymentData,
        project_title: str,
) -> tuple[dict[str, pd.DataFrame], set[str]]:
    st.title("Deployment Data")

    st.write("")
    st.subheader(project_title)
    st.write("")

    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)
    col5, col6 = st.columns(2)
    col7, col8 = st.columns(2)
    edited_tables: dict[str, pd.DataFrame] = {}
    save_requests: set[str] = set()

    with col1:
        n = "Nodes"
        with st.expander(
                label=n,
                expanded=False,
        ):
            edited_tables["nodes"] = render_nodes_table(
                data=data.nodes,
                columns=config.column_headers_nodes,
                title=n,
            )
            if st.button("Save Changes", key="save_nodes"):
                save_requests.add("nodes")

    with col2:
        nd = "Node Dependencies"
        with st.expander(
                label=nd,
                expanded=False,
        ):
            edited_tables["node_dependencies"] = render_table_dependencies_nodes(
                data=data.node_dependencies,
                columns=config.column_headers_node_dependencies,
                title=nd,
            )
            if st.button("Save Changes", key="save_node_dependencies"):
                save_requests.add("node_dependencies")

    with col3:
        c_ = "Components"
        with st.expander(
                label=c_,
                expanded=False,
        ):
            edited_tables["components"] = render_table_components(
                data=data.components,
                columns=config.column_headers_components,
                title=c_,
            )
            if st.button("Save Changes", key="save_components"):
                save_requests.add("components")

    with col4:
        cdd = "Component Dependencies"
        with st.expander(
                label=cdd,
                expanded=False,
        ):
            edited_tables["component_dependencies"] = render_table_component_dependencies(
                data=data.component_dependencies,
                columns=config.column_headers_component_dependencies,
                title=cdd,
            )
            if st.button("Save Changes", key="save_component_dependencies"):
                save_requests.add("component_dependencies")

    with col5:
        cdm = "Component Deployments"
        with st.expander(
                label=cdm,
                expanded=False,
        ):
            edited_tables["component_deployments"] = render_table_component_deployments(
                data=data.component_deployments,
                columns=config.column_headers_component_deployments,
                title=cdm,
            )
            if st.button("Save Changes", key="save_component_deployments"):
                save_requests.add("component_deployments")

    with col6:
        cp = "Communication Paths"
        with st.expander(
                label=cp,
                expanded=False,
        ):
            edited_tables["communication_paths"] = render_table_comm_paths(
                data=data.communication_paths,
                columns=config.column_headers_communication,
                title=cp,
            )
            if st.button("Save Changes", key="save_communication_paths"):
                save_requests.add("communication_paths")

    with col7:
        a = "Artifacts"
        with st.expander(
                label=a,
                expanded=False,
        ):
            edited_tables["artifacts"] = render_artifacts_table(
                data=data.artifacts,
                columns=config.column_headers_artifacts,
                title=a,
            )
            if st.button("Save Changes", key="save_artifacts"):
                save_requests.add("artifacts")

    with col8:
        m = "Manifestations"
        with st.expander(
                label=m,
                expanded=False,
        ):
            edited_tables["manifestations"] = render_table_manifestations(
                data=data.manifestations,
                columns=config.column_headers_manifestations,
                title=m,
            )
            if st.button("Save Changes", key="save_manifestations"):
                save_requests.add("manifestations")

    return edited_tables, save_requests
