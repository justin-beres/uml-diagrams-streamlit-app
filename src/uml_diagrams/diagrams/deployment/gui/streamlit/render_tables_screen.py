# /src/deployment/gui/streamlit/render_tables_screen.py

from collections.abc import Mapping

import pandas as pd
import streamlit as st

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
from uml_diagrams.diagrams.deployment.gui.streamlit.table_definitions import (
    ArtifactsTableColumns,
    CommunicationPathsTableColumns,
    ComponentDependenciesTableColumns,
    ComponentDeploymentsTableColumns,
    ComponentsTableColumns,
    ManifestationsTableColumns,
    NodeDependenciesTableColumns,
    NodesTableColumns,
)


def render_tables_screen(
        data: DeploymentData,
        project_title: str,
        drafts: Mapping[str, pd.DataFrame] | None = None,
) -> tuple[dict[str, pd.DataFrame], set[str]]:
    drafts = drafts or {}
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
                data=drafts.get("nodes", data.nodes),
                columns=NodesTableColumns,
                title=n,
            )
            if st.button("Save Changes", key="deployment:nodes:save"):
                save_requests.add("nodes")

    with col2:
        nd = "Node Dependencies"
        with st.expander(
                label=nd,
                expanded=False,
        ):
            edited_tables["node_dependencies"] = render_table_dependencies_nodes(
                data=drafts.get("node_dependencies", data.node_dependencies),
                columns=NodeDependenciesTableColumns,
                title=nd,
            )
            if st.button("Save Changes", key="deployment:node_dependencies:save"):
                save_requests.add("node_dependencies")

    with col3:
        c_ = "Components"
        with st.expander(
                label=c_,
                expanded=False,
        ):
            edited_tables["components"] = render_table_components(
                data=drafts.get("components", data.components),
                columns=ComponentsTableColumns,
                title=c_,
            )
            if st.button("Save Changes", key="deployment:components:save"):
                save_requests.add("components")

    with col4:
        cdd = "Component Dependencies"
        with st.expander(
                label=cdd,
                expanded=False,
        ):
            edited_tables["component_dependencies"] = render_table_component_dependencies(
                data=drafts.get("component_dependencies", data.component_dependencies),
                columns=ComponentDependenciesTableColumns,
                title=cdd,
            )
            if st.button("Save Changes", key="deployment:component_dependencies:save"):
                save_requests.add("component_dependencies")

    with col5:
        cdm = "Component Deployments"
        with st.expander(
                label=cdm,
                expanded=False,
        ):
            edited_tables["component_deployments"] = render_table_component_deployments(
                data=drafts.get("component_deployments", data.component_deployments),
                columns=ComponentDeploymentsTableColumns,
                title=cdm,
            )
            if st.button("Save Changes", key="deployment:component_deployments:save"):
                save_requests.add("component_deployments")

    with col6:
        cp = "Communication Paths"
        with st.expander(
                label=cp,
                expanded=False,
        ):
            edited_tables["communication_paths"] = render_table_comm_paths(
                data=drafts.get("communication_paths", data.communication_paths),
                columns=CommunicationPathsTableColumns,
                title=cp,
            )
            if st.button("Save Changes", key="deployment:communication_paths:save"):
                save_requests.add("communication_paths")

    with col7:
        a = "Artifacts"
        with st.expander(
                label=a,
                expanded=False,
        ):
            edited_tables["artifacts"] = render_artifacts_table(
                data=drafts.get("artifacts", data.artifacts),
                columns=ArtifactsTableColumns,
                title=a,
            )
            if st.button("Save Changes", key="deployment:artifacts:save"):
                save_requests.add("artifacts")

    with col8:
        m = "Manifestations"
        with st.expander(
                label=m,
                expanded=False,
        ):
            edited_tables["manifestations"] = render_table_manifestations(
                data=drafts.get("manifestations", data.manifestations),
                columns=ManifestationsTableColumns,
                title=m,
            )
            if st.button("Save Changes", key="deployment:manifestations:save"):
                save_requests.add("manifestations")

    return edited_tables, save_requests
