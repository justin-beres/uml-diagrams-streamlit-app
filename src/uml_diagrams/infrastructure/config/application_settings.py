from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from uml_diagrams.diagrams.activity.infrastructure.config.activity_config import (
    ActivityConfig,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)
from uml_diagrams.infrastructure.config.path_settings_loader import (
    SettingsError,
    resolve_config_path,
)


class ApplicationConfigurationError(RuntimeError):
    """Raised when application configuration is missing or malformed."""


@dataclass(frozen=True, slots=True)
class PlantUmlSettings:
    jar_path: Path


@dataclass(frozen=True, slots=True)
class ApplicationSettings:
    project_root: Path
    config_path: Path
    plantuml: PlantUmlSettings
    deployment: AppConfig
    # Optional to retain the supported deployment-only standalone setup.
    component: ComponentConfig | None
    # Optional so deployment-only callers can exclude activity configuration.
    activity: ActivityConfig | None


def load_application_settings(
    *,
    project_root: Path,
    config_path: Path | None = None,
    include_component: bool = True,
    include_activity: bool = True,
) -> ApplicationSettings:
    """Parse and validate config.json once, then resolve typed feature settings.

    The PlantUML JAR and data directories are configuration paths. Their
    runtime availability is checked by the operation that uses them, not here.
    Missing optional feature sections are represented as None and required by
    the corresponding composition operation. Deployment-only callers can set
    include_component=False and include_activity=False to ignore those sections,
    preserving the standalone deployment configuration contract.
    """
    root = project_root.resolve()
    try:
        resolved_config_path = resolve_config_path(root, config_path)
    except (SettingsError, OSError, ValueError) as exc:
        raise ApplicationConfigurationError(str(exc)) from exc

    try:
        raw: Any = json.loads(resolved_config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ApplicationConfigurationError(
            f"Application configuration file was not found: {resolved_config_path}"
        ) from exc
    except PermissionError as exc:
        raise ApplicationConfigurationError(
            f"Cannot read application configuration file: {resolved_config_path}"
        ) from exc
    except (OSError, UnicodeError) as exc:
        raise ApplicationConfigurationError(
            f"Could not read application configuration file "
            f"{resolved_config_path}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise ApplicationConfigurationError(
            f"Invalid JSON in application configuration file "
            f"{resolved_config_path} at line {exc.lineno}, column {exc.colno}."
        ) from exc

    if not isinstance(raw, dict):
        raise ApplicationConfigurationError(
            f"Application configuration must be a JSON object: {resolved_config_path}"
        )

    deployment_raw = _section(raw, "deployment", resolved_config_path)
    plantuml_raw = _section(raw, "plantuml", resolved_config_path)
    component_raw = raw.get("component") if include_component else None
    if include_component and component_raw is not None and not isinstance(component_raw, dict):
        raise ApplicationConfigurationError(
            "Configuration section 'component' must be an object."
        )
    activity_raw = raw.get("activity") if include_activity else None
    if (
        include_activity
        and activity_raw is not None
        and not isinstance(activity_raw, dict)
    ):
        raise ApplicationConfigurationError(
            "Configuration section 'activity' must be an object."
        )

    deployment_directory = _resolve_configured_path(
        root,
        deployment_raw,
        "data_directory",
        "deployment",
    )
    jar_path = _resolve_configured_path(
        root,
        plantuml_raw,
        "jar_file",
        "plantuml",
    )
    component_config = None
    if component_raw is not None:
        component_directory = _resolve_configured_path(
            root,
            component_raw,
            "data_directory",
            "component",
        )
        component_config = _build_component_config(root, component_directory)

    activity_config = None
    if activity_raw is not None:
        activity_directory = _resolve_configured_path(
            root,
            activity_raw,
            "data_directory",
            "activity",
        )
        activity_config = ActivityConfig(data_directory=activity_directory)

    return ApplicationSettings(
        project_root=root,
        config_path=resolved_config_path,
        plantuml=PlantUmlSettings(jar_path=jar_path),
        deployment=_build_deployment_config(root, deployment_directory),
        component=component_config,
        activity=activity_config,
    )


def _section(raw: dict[str, Any], name: str, config_path: Path) -> dict[str, Any]:
    value = raw.get(name)
    if not isinstance(value, dict):
        raise ApplicationConfigurationError(
            f"Required configuration section '{name}' is missing or is not an object "
            f"in {config_path}."
        )
    return value


def _resolve_configured_path(
    project_root: Path,
    section: dict[str, Any],
    key: str,
    section_name: str,
) -> Path:
    value = section.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ApplicationConfigurationError(
            f"Configuration value '{section_name}.{key}' must be a nonempty path string."
        )
    try:
        path = Path(value.strip())
        return (path if path.is_absolute() else project_root / path).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise ApplicationConfigurationError(
            f"Configuration value '{section_name}.{key}' is not a valid path."
        ) from exc


def _build_deployment_config(project_root: Path, data_directory: Path) -> AppConfig:
    return AppConfig(
        project_root=project_root,
        data_directory=data_directory,
        artifacts_csv_path=(data_directory / "artifacts.csv").resolve(),
        communication_csv_path=(data_directory / "communication_paths.csv").resolve(),
        nodes_csv_path=(data_directory / "nodes.csv").resolve(),
        components_csv_path=(data_directory / "components.csv").resolve(),
        component_deployments_path=(
            data_directory / "component_deployments.csv"
        ).resolve(),
        manifestations_path=(data_directory / "manifestations.csv").resolve(),
        node_dependencies_csv_path=(data_directory / "dependencies_nodes.csv").resolve(),
        component_dependencies_csv_path=(
            data_directory / "dependencies_components.csv"
        ).resolve(),
    )


def _build_component_config(
    project_root: Path,
    data_directory: Path,
) -> ComponentConfig:
    return ComponentConfig(
        project_root=project_root,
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
    )
