# /src/deployment/infrastructure/services/read_csv_files.py

from pathlib import Path

from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesCsvReaderPort,
)

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    CommunicationPath,
    ComponentDeployment,
    DeploymentArtifact,
    DeploymentComponent,
    DeploymentNode,
    Manifestation,
    NodeDependency,
    ComponentDependency,
    DeploymentData,
)
from uml_diagrams.diagrams.deployment.application.deployment_data_validation import (
    validate_deployment_data,
)
from uml_diagrams.infrastructure.persistence.csv_files import (
    CsvBlankRowPolicy,
    CsvHeaderPolicy,
    CsvRowWidthPolicy,
    read_csv_rows,
)


class DeploymentCsvReader(RelationshipTablesCsvReaderPort):

    def __init__(
            self,
            nodes_path: Path,
            artifacts_path: Path,
            communication_paths_path: Path,
            components_path: Path | None = None,
            component_deployments_path: Path | None = None,
            manifestations_path: Path | None = None,
            node_dependencies_path: Path | None = None,
            component_dependencies_path: Path | None = None,
    ):
        self.nodes_path = nodes_path
        self.artifacts_path = artifacts_path
        self.communication_paths_path = communication_paths_path
        self.components_path = components_path
        self.component_deployments_path = component_deployments_path
        self.manifestations_path = manifestations_path
        self.node_dependencies_path = node_dependencies_path
        self.component_dependencies_path = component_dependencies_path

    def load(self) -> DeploymentData:
        optional = (
            self.components_path,
            self.component_deployments_path,
            self.manifestations_path,
        )
        if any(path is None
               for path in optional) and not all(path is None
                                                 for path in optional):
            raise ValueError("Supply all three component CSV paths together.")

        nodes = tuple(
            DeploymentNode(
                _value(row, "id"),
                _value(row, "name"),
                _value(row, "kind"),
                (row.get("parent_node_id") or "").strip() or None,
            ) for row in _rows(self.nodes_path,
                               {"id", "name", "kind", "parent_node_id"}))
        artifacts = tuple(
            DeploymentArtifact(
                _value(row, "id"),
                _value(row, "name"),
                _value(row, "deployed_to_node_id"),
            ) for row in _rows(self.artifacts_path,
                               {"id", "name", "deployed_to_node_id"}))
        paths = tuple(
            CommunicationPath(
                _value(row, "source_node_id"),
                _value(row, "target_node_id"),
                (row.get("protocol") or "").strip() or None,
            ) for row in _rows(
                self.communication_paths_path,
                {"source_node_id", "target_node_id", "protocol"},
            ))

        components: tuple[DeploymentComponent, ...] = ()
        placements: tuple[ComponentDeployment, ...] = ()
        manifestations: tuple[Manifestation, ...] = ()
        if self.components_path is not None:
            components = tuple(
                DeploymentComponent(
                    id=_value(row, "id"),
                    name=_value(row, "name"),
                    type=_value(row, "type"),
                    domain=_value(row, "domain"),
                ) for row in _rows(
                    self.components_path,
                    {"id", "name", "type", "domain"},
                ))
            assert self.component_deployments_path is not None
            assert self.manifestations_path is not None

            placements = tuple(
                ComponentDeployment(
                    _value(row, "component_id"),
                    _value(row, "node_id"),
                ) for row in _rows(
                    self.component_deployments_path,
                    {"component_id", "node_id"},
                ))

            manifestations = tuple(
                Manifestation(
                    _value(row, "artifact_id"),
                    _value(row, "component_id"),
                ) for row in _rows(
                    self.manifestations_path,
                    {"artifact_id", "component_id"},
                ))

        node_dependencies: tuple[NodeDependency, ...] = ()

        if self.node_dependencies_path is not None:
            node_dependencies = tuple(
                NodeDependency(
                    source_id=_value(row, "source_id"),
                    target_id=_value(row, "target_id"),
                    label=_value(row, "label"),
                )
                for row in _rows(
                    self.node_dependencies_path,
                    {"source_id", "target_id", "label"},
                )
            )

        comp_dependencies: tuple[ComponentDependency, ...] = ()

        if self.component_dependencies_path is not None:
            comp_dependencies = tuple(
                ComponentDependency(
                    source_component_id=_value(row, "source_component_id"),
                    target_component_id=_value(row, "target_component_id"),
                    relationship=_value(row, "relationship"),
                    label=_value(row, "label"),
                )
                for row in _rows(
                    self.component_dependencies_path,
                    {"source_component_id", "target_component_id", "relationship", "label"},
                )
            )

        data = DeploymentData(
            nodes=nodes,
            artifacts=artifacts,
            communication_paths=paths,
            components=components,
            component_deployments=placements,
            manifestations=manifestations,
            node_dependencies=node_dependencies,
            component_dependencies=comp_dependencies,
        )

        validate_deployment_data(data)
        return data


def _rows(
        path: Path,
        columns: set[str],
) -> list[dict[str, str | None]]:
    return [
        record.values
        for record in read_csv_rows(
            path,
            tuple(columns),
            header_policy=CsvHeaderPolicy.REQUIRED_COLUMNS,
            row_width_policy=CsvRowWidthPolicy.ALLOW,
            blank_row_policy=CsvBlankRowPolicy.KEEP,
        )
    ]


def _value(
        row: dict[str, str | None],
        key: str,
) -> str:
    value = (row.get(key) or "").strip()
    if not value:
        raise ValueError(f"Required value {key!r} is empty: {row}")
    return value
