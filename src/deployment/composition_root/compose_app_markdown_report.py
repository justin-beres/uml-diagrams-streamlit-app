# src/deployment/composition_root/compose_app_load_tables.py

from dataclasses import dataclass

from src.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesCsvReaderPort,
)
from src.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from src.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
)
from src.deployment.application.plant_uml.generate_deployment_diagram_use_case import (
    GenerateDeploymentPumlScriptUseCase,
)
from src.deployment.infrastructure.config.app_config_models import AppConfig
from src.deployment.infrastructure.services.read_csv_files import (
    DeploymentCsvReader,
)
from src.deployment.interface_adapters.deployment_controller import (
    LoadTablesController
)
from src.deployment.interface_adapters.load_tables_presenter import (
    DeploymentPresenter
)


@dataclass(frozen=True, slots=True)
class DeploymentDiagramAppContainer:
    deployment_controller: LoadTablesController
    deployment_presenter: DeploymentPresenter


def build_app_deployment_diagram(
        config: AppConfig,
) -> DeploymentData:
    relationship_table_csv_reader: RelationshipTablesCsvReaderPort = DeploymentCsvReader(
        nodes_path=config.nodes_csv_path,
        artifacts_path=config.artifacts_csv_path,
        communication_paths_path=config.communication_csv_path,
        components_path=config.components_csv_path,
        component_deployments_path=config.component_deployments_path,
        manifestations_path=config.manifestations_path,
        node_dependencies_path=config.node_dependencies_csv_path,
        component_dependencies_path=config.component_dependencies_csv_path,
    )

    generate_deployment_puml = GenerateDeploymentPlantUmlService()
    use_case = GenerateDeploymentPumlScriptUseCase(
        load_raw_data_tables_service=relationship_table_csv_reader,
        generate_deployment_uml_service=generate_deployment_puml,
    )

    controller = LoadTablesController(
        use_case=use_case,
        presenter=DeploymentPresenter()
    )

    return DeploymentDiagramAppContainer(
        deployment_controller=controller,
        deployment_presenter=presenter,
    )

    return data


"""
from src.auth_firebase.application.app_auth_use_case.ports import (
    AuthenticationPort
)
from src.auth_firebase.application.app_auth_use_case.login_user_use_case import (
    LoginUser
)
from src.auth_firebase.infrastructure.auth_fb.firebase_client_auth_service import (
    FirebaseAuthenticationAdapter,
)
from src.auth_firebase.interface_adapters.auth_controllers.auth_controller import (
    AuthController,
)
from src.auth_firebase.interface_adapters.presenters.auth.auth_presenter import (
    AuthPresenter,
)
from src.auth_firebase.composition_root.compose_root_config import (
    RuntimeConfiguration,
    load_runtime_config,
)
"""
