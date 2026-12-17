# /src/deployment/composition_root/compose_app_diagram_image.py

from pathlib import Path

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_puml_script import (
    build_app_generate_puml_script,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import AppConfig
from uml_diagrams.diagrams.deployment.infrastructure.services.puml_writer import PumlFileWriter
from uml_diagrams.diagrams.deployment.infrastructure.visualization.puml_png_renderer import (
    PumlPngRenderer,
)


def build_app_diagram_image(
        request: DeploymentDiagramRequest,
        config: AppConfig,
) -> Path:
    result = build_app_generate_puml_script(request=request)
    puml_path = config.results_directory / "deployment-diagram.puml"
    PumlFileWriter().write(
        out_path=puml_path,
        content=result.plan_uml_script,
    )
    return PumlPngRenderer(plantuml_jar=config.jar_file).render(
        puml_path=puml_path,
    )
