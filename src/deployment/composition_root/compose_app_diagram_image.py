# /src/deployment/composition_root/compose_app_diagram_image.py

from pathlib import Path

from src.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
)
from src.deployment.composition_root.compose_app_puml_script import (
    build_app_generate_puml_script,
)
from src.deployment.infrastructure.config.app_config_models import AppConfig
from src.deployment.infrastructure.services.puml_writer import PumlFileWriter
from src.deployment.infrastructure.visualization.puml_png_renderer import (
    PumlPngRenderer,
)


def build_app_diagram_image(
        request: DeploymentDiagramRequest,
        config: AppConfig,
) -> Path:
    result = build_app_generate_puml_script(request=request)
    puml_path = config.project_root / "data" / "results" / "deployment-diagram.puml"
    PumlFileWriter().write(
        out_path=puml_path,
        content=result.plan_uml_script,
    )
    return PumlPngRenderer(plantuml_jar=config.jar_file).render(
        puml_path=puml_path,
    )
