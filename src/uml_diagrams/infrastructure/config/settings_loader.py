# src/infrastructure/config/settings_loader.py

from pathlib import Path

from uml_diagrams.infrastructure.config.path_settings_loader import (
    resolve_config_path,
)
from uml_diagrams.infrastructure.config.settings_model import (
    Settings,
)


def load_settings(
        *,
        project_root: Path,
) -> Settings:
    project_root = project_root.resolve()

    config_path = resolve_config_path(project_root)

    return Settings(
        project_root=project_root,
        config_path=config_path,
    )
