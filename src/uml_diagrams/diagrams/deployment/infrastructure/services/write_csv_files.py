# /src/deployment/infrastructure/services/write_csv_files.py

from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentData
from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesWriterPort,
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


class DeploymentCsvWriter(RelationshipTablesWriterPort):
    def __init__(
            self,
            *,
            nodes_path: Path,
            artifacts_path: Path,
            communication_paths_path: Path,
            components_path: Path,
            component_deployments_path: Path,
            manifestations_path: Path,
            node_dependencies_path: Path,
            component_dependencies_path: Path,
    ) -> None:
        self._nodes_path = nodes_path
        self._artifacts_path = artifacts_path
        self._communication_paths_path = communication_paths_path
        self._components_path = components_path
        self._component_deployments_path = component_deployments_path
        self._manifestations_path = manifestations_path
        self._node_dependencies_path = node_dependencies_path
        self._component_dependencies_path = component_dependencies_path

    def save_table(self, table_name: str, data: DeploymentData) -> None:
        tables = {
            "nodes": (self._nodes_path, data.nodes, NodesRawColumns.ORDER),
            "artifacts": (
                self._artifacts_path,
                data.artifacts,
                ArtifactsRawColumns.ORDER,
            ),
            "communication_paths": (
                self._communication_paths_path,
                data.communication_paths,
                CommunicationPathsRawColumns.ORDER,
            ),
            "components": (
                self._components_path,
                data.components,
                ComponentsRawColumns.ORDER,
            ),
            "component_deployments": (
                self._component_deployments_path,
                data.component_deployments,
                ComponentDeploymentsRawColumns.ORDER,
            ),
            "manifestations": (
                self._manifestations_path,
                data.manifestations,
                ManifestationsRawColumns.ORDER,
            ),
            "node_dependencies": (
                self._node_dependencies_path,
                data.node_dependencies,
                NodeDependenciesRawColumns.ORDER,
            ),
            "component_dependencies": (
                self._component_dependencies_path,
                data.component_dependencies,
                ComponentDependenciesRawColumns.ORDER,
            ),
        }
        if table_name not in tables:
            raise ValueError(f"Unknown deployment table: {table_name!r}.")

        path, rows, columns = tables[table_name]
        _dataframe(rows, columns).to_csv(path, index=False)


def _dataframe(
        rows: Iterable[Any],
        columns: tuple[str, ...],
) -> pd.DataFrame:
    return pd.DataFrame.from_records(
        [asdict(row) for row in rows],
        columns=columns,
    )
