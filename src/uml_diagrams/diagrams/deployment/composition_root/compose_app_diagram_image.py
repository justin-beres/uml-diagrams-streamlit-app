# /src/deployment/composition_root/compose_app_diagram_image.py

from dataclasses import dataclass
from pathlib import Path

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import AppConfig
from uml_diagrams.diagrams.deployment.infrastructure.services.puml_writer import PumlFileWriter
from uml_diagrams.diagrams.deployment.infrastructure.visualization.puml_png_renderer import (
    PumlPngRenderer,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    GenerateScriptController,
)


@dataclass(frozen=True, slots=True)
class DeploymentDiagramImageController:
    config: AppConfig
    script_controller: GenerateScriptController
    puml_writer: PumlFileWriter
    png_renderer: PumlPngRenderer

    def generate(self, request: DeploymentDiagramRequest) -> Path:
        result = self.script_controller.run_generate_puml_script(request=request)
        puml_path = self.config.results_directory / "deployment-diagram.puml"
        self.puml_writer.write(
            out_path=puml_path,
            content=result.plan_uml_script,
        )
        return self.png_renderer.render(puml_path=puml_path)


def build_app_diagram_image_controller(
        *,
        config: AppConfig,
        script_controller: GenerateScriptController,
) -> DeploymentDiagramImageController:
    """Construct the image workflow without generating or rendering anything."""
    return DeploymentDiagramImageController(
        config=config,
        script_controller=script_controller,
        puml_writer=PumlFileWriter(),
        png_renderer=PumlPngRenderer(plantuml_jar=config.jar_file),
    )
