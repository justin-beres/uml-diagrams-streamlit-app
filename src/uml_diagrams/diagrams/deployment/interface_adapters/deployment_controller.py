# src/deployment/interface_adapters/deployment_controller.py

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
    DeploymentDiagramRequest,
    DeploymentDiagramResult,
    LoadRelationshipTablesResult,
    DeploymentPumlScriptResult,
    SaveRelationshipTablesRequest,
    SaveRelationshipTablesResult,
)
from uml_diagrams.diagrams.deployment.application.tables.load_tables_use_case import (
    LoadRelationshipTablesUseCase,
)
from uml_diagrams.diagrams.deployment.application.tables.save_relationship_tables_use_case import (
    SaveRelationshipTablesUseCase,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram_use_case import (
    GenerateDeploymentPumlScriptUseCase
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram import (
    GenerateDeploymentDiagramUseCase,
)


class LoadTablesController:
    def __init__(
            self,
            use_case: LoadRelationshipTablesUseCase,
    ):
        self._use_case = use_case

    def run_load_tables_use_case(
            self,
    ) -> DeploymentData:
        result: LoadRelationshipTablesResult = self._use_case.execute()
        return result.deployment_data


class SaveTablesController:
    def __init__(self, use_case: SaveRelationshipTablesUseCase):
        self._use_case = use_case

    def run_save_tables_use_case(
            self,
            request: SaveRelationshipTablesRequest,
    ) -> SaveRelationshipTablesResult:
        return self._use_case.execute(request)


class GenerateScriptController:
    def __init__(
            self,
            use_case: GenerateDeploymentPumlScriptUseCase,
    ):
        self._use_case = use_case

    def run_generate_puml_script(
            self,
            request: DeploymentDiagramRequest,
    ):
        result: DeploymentPumlScriptResult = self._use_case.execute(
            request=request
        )
        return result


class GenerateDeploymentDiagramController:
    def __init__(self, use_case: GenerateDeploymentDiagramUseCase) -> None:
        self._use_case = use_case

    def generate(self, request: DeploymentDiagramRequest) -> DeploymentDiagramResult:
        return self._use_case.execute(request)
