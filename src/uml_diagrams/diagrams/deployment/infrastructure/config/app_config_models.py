# /src/infrastructure/config/app_config_models.py

from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    data_directory: Path

    artifacts_csv_path: Path
    communication_csv_path: Path
    nodes_csv_path: Path
    components_csv_path: Path
    component_deployments_path: Path
    manifestations_path: Path
    node_dependencies_csv_path: Path
    component_dependencies_csv_path: Path
