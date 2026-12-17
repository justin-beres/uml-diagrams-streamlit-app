# src/deployment/application/tables/load_tables_use_case.py

from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesCsvReaderPort,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
    LoadRelationshipTablesResult,
)


class LoadRelationshipTablesUseCase:
    def __init__(
            self,
            load_raw_data_tables_service: RelationshipTablesCsvReaderPort,
    ):
        self._load_data_tables = load_raw_data_tables_service

    def execute(self) -> LoadRelationshipTablesResult:
        data: DeploymentData = (
            self._load_data_tables.load()
        )

        return LoadRelationshipTablesResult(deployment_data=data)
