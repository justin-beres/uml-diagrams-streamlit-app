# src/composition_root/compose_root_config.py

from dataclasses import dataclass
from pathlib import Path

#
# --- INFRASTRUCTURE CONFIGURATION

from uml_diagrams.infrastructure.config.settings_model import (
    Settings
)
from uml_diagrams.infrastructure.config.settings_loader import (
    load_settings
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_loader import (
    load_app_config
)


@dataclass(frozen=True, slots=True)
class DeploymentRuntimeConfiguration:
    settings: Settings
    app_config: AppConfig


"""
def _build_secret_provider(
        *,
        project_root: Path,
) -> SecretProvider:
    secret_provider = FallbackSecretProvider(
        StreamlitSecretProvider(),
        EnvSecretProvider(
            env_path=project_root / ".env",
            require_env_file=False,
        ),
    )
    return secret_provider
"""


def load_runtime_config(
        project_root: Path,
) -> DeploymentRuntimeConfiguration:
    # secret_provider = _build_secret_provider(
    # project_root=project_root,
    # )

    settings = load_settings(project_root=project_root)
    return DeploymentRuntimeConfiguration(
        settings=settings,
        app_config=load_app_config(
            project_root=project_root,
            config_path=settings.config_path,
        )
    )
