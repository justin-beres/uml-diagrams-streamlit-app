# /src/infrastructure/config/app_config_models.py

from dataclasses import dataclass
from pathlib import Path

from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    NodesRawColumns,
    ComponentsRawColumns,
    ComponentDeploymentsRawColumns,
    ManifestationsRawColumns,
    NodeDependenciesRawColumns,
    ComponentDependenciesRawColumns,
)


@dataclass(frozen=True)
class AppConfig:
    project_root: Path

    artifacts_csv_path: Path
    communication_csv_path: Path
    nodes_csv_path: Path
    components_csv_path: Path
    component_deployments_path: Path
    manifestations_path: Path
    node_dependencies_csv_path: Path
    component_dependencies_csv_path: Path
    results_directory: Path

    column_headers_artifacts: type[ArtifactsRawColumns]
    column_headers_communication: type[CommunicationPathsRawColumns]
    column_headers_nodes: type[NodesRawColumns]
    column_headers_components: type[ComponentsRawColumns]
    column_headers_component_deployments: type[ComponentDeploymentsRawColumns]
    column_headers_manifestations: type[ManifestationsRawColumns]
    column_headers_node_dependencies: type[NodeDependenciesRawColumns]
    column_headers_component_dependencies: type[ComponentDependenciesRawColumns]

    jar_file: Path
