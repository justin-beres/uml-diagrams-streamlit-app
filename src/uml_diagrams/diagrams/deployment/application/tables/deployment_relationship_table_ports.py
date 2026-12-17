# /src/deployment/application/tables/deployment_relationship_table_ports.py

from typing import Protocol

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
)


class RelationshipTablesCsvReaderPort(Protocol):
    def load(self) -> DeploymentData:
        ...


class RelationshipTablesWriterPort(Protocol):
    def save_table(self, table_name: str, data: DeploymentData) -> None:
        ...
