from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
    DeploymentDiagramResult,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)


class GenerateDeploymentDiagramUseCase:
    def __init__(
        self,
        *,
        plantuml_generator: GenerateDeploymentPlantUmlService,
        renderer: PlantUmlRendererPort,
    ) -> None:
        self._plantuml_generator = plantuml_generator
        self._renderer = renderer

    def execute(self, request: DeploymentDiagramRequest) -> DeploymentDiagramResult:
        source = self._plantuml_generator.generate(data=request.deployment_data)
        png_bytes = self._renderer.render(source)
        return DeploymentDiagramResult(
            plan_uml_script=source,
            png_bytes=png_bytes,
        )
