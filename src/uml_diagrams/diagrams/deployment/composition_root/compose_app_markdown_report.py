# src/deployment/composition_root/compose_app_load_tables.py

from dataclasses import dataclass

from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesCsvReaderPort,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram_use_case import (
    GenerateDeploymentPumlScriptUseCase,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import AppConfig
from uml_diagrams.diagrams.deployment.infrastructure.services.read_csv_files import (
    DeploymentCsvReader,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    LoadTablesController
)
from uml_diagrams.diagrams.deployment.interface_adapters.load_tables_presenter import (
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


