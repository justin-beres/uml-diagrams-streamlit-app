from pathlib import Path

from uml_diagrams.infrastructure.config.application_settings import (
    ApplicationConfigurationError,
    load_application_settings,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config import ComponentConfig


def load_component_config(
    *,
    project_root: Path,
    config_path: Path | None = None,
) -> ComponentConfig:
    settings = load_application_settings(
        project_root=project_root,
        config_path=config_path,
    )
    if settings.component is None:
        raise ApplicationConfigurationError(
            "Configuration section 'component' is required for component capability."
        )
    return settings.component
