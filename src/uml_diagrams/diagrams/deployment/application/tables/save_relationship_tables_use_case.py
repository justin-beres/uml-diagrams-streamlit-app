from dataclasses import replace

from uml_diagrams.diagrams.deployment.application.deployment_data_validation import (
    validate_deployment_data,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentData,
    SaveRelationshipTablesRequest,
    SaveRelationshipTablesResult,
)
from uml_diagrams.diagrams.deployment.application.tables.deployment_relationship_table_ports import (
    RelationshipTablesWriterPort,
)


DEPLOYMENT_TABLE_FIELDS = {
    "nodes": "nodes",
    "artifacts": "artifacts",
    "communication_paths": "communication_paths",
    "components": "components",
    "component_deployments": "component_deployments",
    "manifestations": "manifestations",
    "node_dependencies": "node_dependencies",
    "component_dependencies": "component_dependencies",
}


class InvalidPersistedDeploymentModelError(ValueError):
    """Raised when replacing one saved table would leave dangling relations."""


class SaveRelationshipTablesUseCase:
    def __init__(self, writer: RelationshipTablesWriterPort):
        self._writer = writer

    def execute(
        self, request: SaveRelationshipTablesRequest
    ) -> SaveRelationshipTablesResult:
        if request.table_name not in DEPLOYMENT_TABLE_FIELDS:
            raise ValueError(f"Unknown deployment table: {request.table_name!r}.")

        # The draft may be valid as a whole while its relationships depend on
        # entities that have not yet been saved. Validate it before constructing
        # the candidate persisted model so draft errors remain distinguishable.
        validate_deployment_data(request.deployment_data)

        field = DEPLOYMENT_TABLE_FIELDS[request.table_name]
        candidate_persisted_data = replace(
            request.persisted_deployment_data,
            **{field: getattr(request.deployment_data, field)},
        )
        try:
            validate_deployment_data(candidate_persisted_data)
        except ValueError as exc:
            raise InvalidPersistedDeploymentModelError(
                f"Saving only '{request.table_name}' would leave persisted "
                f"deployment data invalid: {exc}"
            ) from exc

        # Writers receive the candidate so every unselected table continues to
        # come from the persisted snapshot, even if a future adapter reads more
        # than the selected field.
        self._writer.save_table(
            table_name=request.table_name,
            data=candidate_persisted_data,
        )
        return SaveRelationshipTablesResult(
            table_name=request.table_name,
            persisted_deployment_data=candidate_persisted_data,
        )
