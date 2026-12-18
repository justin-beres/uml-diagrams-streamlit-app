from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ComponentConfig:
    project_root: Path
    components_csv_path: Path
    interfaces_csv_path: Path
    component_interfaces_csv_path: Path
    assembly_connectors_csv_path: Path
    component_dependencies_csv_path: Path
    results_directory: Path
    plantuml_jar_path: Path

