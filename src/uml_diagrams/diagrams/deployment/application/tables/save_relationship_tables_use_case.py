# /src/deployment/application/tables/save_relationship_tables_use_case.py

from uml_diagrams.diagrams.deployment.application.deployment_data_validation import (
    validate_deployment_data,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentData
from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesWriterPort,
)


class SaveRelationshipTablesUseCase:
    def __init__(self, writer: RelationshipTablesWriterPort):
        self._writer = writer

    def execute(self, table_name: str, data: DeploymentData) -> None:
        validate_deployment_data(data)
        self._writer.save_table(table_name=table_name, data=data)
