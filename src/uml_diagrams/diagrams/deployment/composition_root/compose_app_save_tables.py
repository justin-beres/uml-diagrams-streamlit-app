# /src/deployment/composition_root/compose_app_save_tables.py

from uml_diagrams.diagrams.deployment.application.tables.save_relationship_tables_use_case import (
    SaveRelationshipTablesUseCase,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import AppConfig
from uml_diagrams.diagrams.deployment.infrastructure.services.write_csv_files import (
    DeploymentCsvWriter,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    SaveTablesController,
)


def build_app_save_tables_controller(config: AppConfig) -> SaveTablesController:
    writer = DeploymentCsvWriter(
        nodes_path=config.nodes_csv_path,
        artifacts_path=config.artifacts_csv_path,
        communication_paths_path=config.communication_csv_path,
        components_path=config.components_csv_path,
        component_deployments_path=config.component_deployments_path,
        manifestations_path=config.manifestations_path,
        node_dependencies_path=config.node_dependencies_csv_path,
        component_dependencies_path=config.component_dependencies_csv_path,
    )
    use_case = SaveRelationshipTablesUseCase(writer=writer)
    return SaveTablesController(use_case=use_case)
