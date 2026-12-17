# src/deployment/infrastructure/app_config_loader.py

import json
from pathlib import Path

from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    ComponentDeploymentsRawColumns,
    ComponentsRawColumns,
    NodeDependenciesRawColumns,
    ComponentDependenciesRawColumns,
    ManifestationsRawColumns,
    NodesRawColumns
)


def load_app_config(
        project_root: Path,
        config_path: Path | None = None,
) -> AppConfig:
    project_root = project_root.resolve()
    config_path = config_path or (project_root / "config" / "config.json")
    raw_config = json.loads(config_path.read_text(encoding="utf-8"))
    deployment_config = raw_config["deployment"]
    plantuml_config = raw_config["plantuml"]

    data_dir = project_root / Path(deployment_config["data_directory"])
    results_directory = project_root / Path(
        deployment_config["results_directory"]
    )
    jar_file = project_root / Path(plantuml_config["jar_file"])

    return AppConfig(
        project_root=project_root,
        artifacts_csv_path=(data_dir / "artifacts.csv").resolve(),
        communication_csv_path=(data_dir / "communication_paths.csv").resolve(),
        nodes_csv_path=(data_dir / "nodes.csv").resolve(),
        components_csv_path=(data_dir / "components.csv").resolve(),
        component_deployments_path=(data_dir / "component_deployments.csv").resolve(),
        manifestations_path=(data_dir / "manifestations.csv").resolve(),
        node_dependencies_csv_path=(data_dir / "dependencies_nodes.csv").resolve(),
        component_dependencies_csv_path=(data_dir / "dependencies_components.csv").resolve(),
        results_directory=results_directory.resolve(),
        column_headers_artifacts=ArtifactsRawColumns,
        column_headers_communication=CommunicationPathsRawColumns,
        column_headers_nodes=NodesRawColumns,
        column_headers_components=ComponentsRawColumns,
        column_headers_component_deployments=ComponentDeploymentsRawColumns,
        column_headers_manifestations=ManifestationsRawColumns,
        column_headers_node_dependencies=NodeDependenciesRawColumns,
        column_headers_component_dependencies=ComponentDependenciesRawColumns,
        jar_file=jar_file.resolve(),
    )
