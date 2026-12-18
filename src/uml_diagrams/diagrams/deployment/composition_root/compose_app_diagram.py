from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram import (
    GenerateDeploymentDiagramUseCase,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    GenerateDeploymentDiagramController,
)


def build_app_generate_diagram_controller(
    *,
    renderer: PlantUmlRendererPort,
) -> GenerateDeploymentDiagramController:
    use_case = GenerateDeploymentDiagramUseCase(
        plantuml_generator=GenerateDeploymentPlantUmlService(),
        renderer=renderer,
    )
    return GenerateDeploymentDiagramController(use_case)
