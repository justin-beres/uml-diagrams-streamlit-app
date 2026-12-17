# /src/deployment/composition_root/compose_app_puml_script.py

from src.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from src.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
    DeploymentDiagramResult,
)
from src.deployment.application.plant_uml.generate_deployment_diagram_use_case import (
    GenerateDeploymentPumlScriptUseCase,
)
from src.deployment.interface_adapters.deployment_controller import (
    GenerateScriptController,
)


def build_app_generate_puml_script(
        request: DeploymentDiagramRequest,
) -> DeploymentDiagramResult:
    generate_deployment_puml = GenerateDeploymentPlantUmlService()
    use_case = GenerateDeploymentPumlScriptUseCase(
        generate_deployment_uml_service=generate_deployment_puml,
    )

    controller = GenerateScriptController(
        use_case=use_case,
    )

    return controller.run_generate_puml_script(request=request)
