import json
from pathlib import Path

from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)


def load_component_config(
    *,
    project_root: Path,
    config_path: Path | None = None,
) -> ComponentConfig:
    root = project_root.resolve()
    source = config_path or root / "config" / "config.json"
    settings = json.loads(source.read_text(encoding="utf-8"))
    component_settings = settings["component"]
    plantuml_settings = settings["plantuml"]
    data_directory = root / Path(component_settings["data_directory"])

    return ComponentConfig(
        project_root=root,
        components_csv_path=(data_directory / "components.csv").resolve(),
        interfaces_csv_path=(data_directory / "interfaces.csv").resolve(),
        component_interfaces_csv_path=(
            data_directory / "component_interfaces.csv"
        ).resolve(),
        assembly_connectors_csv_path=(
            data_directory / "assembly_connectors.csv"
        ).resolve(),
        component_dependencies_csv_path=(
            data_directory / "component_dependencies.csv"
        ).resolve(),
        results_directory=(
            root / Path(component_settings["results_directory"])
        ).resolve(),
        plantuml_jar_path=(root / Path(plantuml_settings["jar_file"])).resolve(),
    )
