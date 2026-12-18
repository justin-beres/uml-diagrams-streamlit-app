# src/deployment/infrastructure/app_config_loader.py

from pathlib import Path

from uml_diagrams.infrastructure.config.application_settings import (
    load_application_settings,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)


def load_app_config(
        project_root: Path,
        config_path: Path | None = None,
) -> AppConfig:
    return load_application_settings(
        project_root=project_root,
        config_path=config_path,
        include_component=False,
        include_activity=False,
    ).deployment
