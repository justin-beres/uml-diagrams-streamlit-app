# src/deployment/infrastructure/app_config_loader.py

from pathlib import Path

from src.deployment.infrastructure.config.app_config_models import (
    AppConfig
)
from src.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    ComponentDeploymentsRawColumns,
    ComponentsRawColumns,
    NodeDependenciesRawColumns,
    ComponentDependenciesRawColumns,
    ManifestationsRawColumns,
    NodesRawColumns
)


PLANTUML_JAR = Path(
    r"resources/plantuml"
    r"/plantuml-mit-1.2026.10.jar"
)

"plantuml-mit-1.2026.10.jar"


def load_app_config(
        project_root: Path,
) -> AppConfig:
    data_dir: Path = project_root / "data"

    DEFAULT_CONFIG = AppConfig(
        project_root=project_root,
        artifacts_csv_path=data_dir / "artifacts.csv",
        communication_csv_path=data_dir / "communication_paths.csv",
        nodes_csv_path=data_dir / "nodes.csv",
        components_csv_path=data_dir / "components.csv",
        component_deployments_path=data_dir / "component_deployments.csv",
        manifestations_path=data_dir / "manifestations.csv",
        node_dependencies_csv_path=data_dir / "dependencies_nodes.csv",
        component_dependencies_csv_path=data_dir / "dependencies_components.csv",
        column_headers_artifacts=ArtifactsRawColumns,
        column_headers_communication=CommunicationPathsRawColumns,
        column_headers_nodes=NodesRawColumns,
        column_headers_components=ComponentsRawColumns,
        column_headers_component_deployments=ComponentDeploymentsRawColumns,
        column_headers_manifestations=ManifestationsRawColumns,
        column_headers_node_dependencies=NodeDependenciesRawColumns,
        column_headers_component_dependencies=ComponentDependenciesRawColumns,
        jar_file=project_root / PLANTUML_JAR
    )

    return DEFAULT_CONFIG
