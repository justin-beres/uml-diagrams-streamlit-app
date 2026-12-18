# src/deployment/application/generate_deployment_diagram_use_case.py

from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramRequest,
    DeploymentPumlScriptResult,
)


class GenerateDeploymentPumlScriptUseCase:
    def __init__(
            self,
            generate_deployment_uml_service: GenerateDeploymentPlantUmlService,
    ):
        self._generate_deployment_uml = generate_deployment_uml_service

    def execute(
            self,
            request: DeploymentDiagramRequest,
    ) -> DeploymentPumlScriptResult:
        puml_text: str = self._generate_deployment_uml.generate(
            data=request.deployment_data,
        )
        return DeploymentPumlScriptResult(
            plan_uml_script=puml_text,
        )
