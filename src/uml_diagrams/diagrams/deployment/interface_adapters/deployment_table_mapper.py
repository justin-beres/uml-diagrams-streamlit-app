# /src/deployment/interface_adapters/deployment_table_mapper.py

from typing import Any

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    CommunicationPath,
    ComponentDependency,
    ComponentDeployment,
    DeploymentArtifact,
    DeploymentComponent,
    DeploymentData,
    DeploymentNode,
    Manifestation,
    NodeDependency,
)
from uml_diagrams.diagrams.deployment.application.deployment_data_validation import (
    validate_deployment_data,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    ComponentDependenciesRawColumns,
    ComponentDeploymentsRawColumns,
    ComponentsRawColumns,
    ManifestationsRawColumns,
    NodeDependenciesRawColumns,
    NodesRawColumns,
)


def deployment_data_from_edited_tables(
        edited_tables: dict[str, pd.DataFrame],
) -> DeploymentData:
    """Convert editor view data into validated deployment domain data."""
    nodes = tuple(
        DeploymentNode(
            id=_required(row, "id", "nodes", row_number),
            name=_required(row, "name", "nodes", row_number),
            kind=_required(row, "kind", "nodes", row_number),
            parent_node_id=_optional(row, "parent_node_id"),
        )
        for row_number, row in _table_rows(
            edited_tables, "nodes", NodesRawColumns
        )
    )
    artifacts = tuple(
        DeploymentArtifact(
            id=_required(row, "id", "artifacts", row_number),
            name=_required(row, "name", "artifacts", row_number),
            deployed_to_node_id=_required(
                row, "deployed_to_node_id", "artifacts", row_number
            ),
        )
        for row_number, row in _table_rows(
            edited_tables, "artifacts", ArtifactsRawColumns
        )
    )
    communication_paths = tuple(
        CommunicationPath(
            source_node_id=_required(
                row, "source_node_id", "communication_paths", row_number
            ),
            target_node_id=_required(
                row, "target_node_id", "communication_paths", row_number
            ),
            protocol=_optional(row, "protocol"),
        )
        for row_number, row in _table_rows(
            edited_tables, "communication_paths", CommunicationPathsRawColumns
        )
    )
    components = tuple(
        DeploymentComponent(
            id=_required(row, "id", "components", row_number),
            name=_required(row, "name", "components", row_number),
            type=_required(row, "type", "components", row_number),
            domain=_required(row, "domain", "components", row_number),
        )
        for row_number, row in _table_rows(
            edited_tables, "components", ComponentsRawColumns
        )
    )
    component_deployments = tuple(
        ComponentDeployment(
            component_id=_required(
                row, "component_id", "component_deployments", row_number
            ),
            node_id=_required(row, "node_id", "component_deployments", row_number),
        )
        for row_number, row in _table_rows(
            edited_tables, "component_deployments", ComponentDeploymentsRawColumns
        )
    )
    manifestations = tuple(
        Manifestation(
            artifact_id=_required(row, "artifact_id", "manifestations", row_number),
            component_id=_required(row, "component_id", "manifestations", row_number),
        )
        for row_number, row in _table_rows(
            edited_tables, "manifestations", ManifestationsRawColumns
        )
    )
    node_dependencies = tuple(
        NodeDependency(
            source_id=_required(row, "source_id", "node_dependencies", row_number),
            target_id=_required(row, "target_id", "node_dependencies", row_number),
            label=_required(row, "label", "node_dependencies", row_number),
        )
        for row_number, row in _table_rows(
            edited_tables, "node_dependencies", NodeDependenciesRawColumns
        )
    )
    component_dependencies = tuple(
        ComponentDependency(
            source_component_id=_required(
                row, "source_component_id", "component_dependencies", row_number
            ),
            target_component_id=_required(
                row, "target_component_id", "component_dependencies", row_number
            ),
            relationship=_required(
                row, "relationship", "component_dependencies", row_number
            ),
            label=_required(row, "label", "component_dependencies", row_number),
        )
        for row_number, row in _table_rows(
            edited_tables, "component_dependencies", ComponentDependenciesRawColumns
        )
    )

    data = DeploymentData(
        nodes=nodes,
        artifacts=artifacts,
        communication_paths=communication_paths,
        components=components,
        component_deployments=component_deployments,
        manifestations=manifestations,
        node_dependencies=node_dependencies,
        component_dependencies=component_dependencies,
    )
    validate_deployment_data(data)
    return data


def _table_rows(
        edited_tables: dict[str, pd.DataFrame],
        table_name: str,
        columns: Any,
) -> list[tuple[int, dict[str, str | None]]]:
    if table_name not in edited_tables:
        raise ValueError(f"The edited '{table_name}' table is missing.")

    frame = edited_tables[table_name]
    display_headers = _display_headers(columns.ORDER)
    missing_headers = [header for header in display_headers if header not in frame]
    if missing_headers:
        raise ValueError(
            f"The edited '{table_name}' table is missing columns: "
            f"{', '.join(missing_headers)}."
        )

    result: list[tuple[int, dict[str, str | None]]] = []
    for row_number, (_, series) in enumerate(
            frame.loc[:, display_headers].iterrows(), start=1
    ):
        values = {
            raw_header: _cell_value(series[display_header])
            for raw_header, display_header in zip(columns.ORDER, display_headers)
        }
        # Streamlit's dynamic editor can leave a trailing blank row after an add.
        if any(value is not None for value in values.values()):
            result.append((row_number, values))
    return result


def _cell_value(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _display_headers(headers: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(
        header.title()
        .replace("_", " ")
        .replace("Id", "ID")
        .replace("To", "to")
        for header in headers
    )


def _required(
        row: dict[str, str | None],
        field: str,
        table: str,
        row_number: int,
) -> str:
    value = row[field]
    if value is None:
        raise ValueError(
            f"'{table}' row {row_number}: '{field}' is required."
        )
    return value


def _optional(row: dict[str, str | None], field: str) -> str | None:
    return row[field]
