from dataclasses import replace

from uml_diagrams.diagrams.component.application.dtos import (
    SaveComponentTableRequest,
    SaveComponentTableResult,
)
from uml_diagrams.diagrams.component.application.ports import (
    ComponentTablesWriterPort,
)
from uml_diagrams.diagrams.component.application.validation import (
    ComponentDataValidationError,
    validate_component_diagram_data,
)


COMPONENT_TABLE_NAMES = frozenset(
    {
        "components",
        "interfaces",
        "component_interfaces",
        "assembly_connectors",
        "component_dependencies",
    }
)


class InvalidPersistedComponentModelError(ComponentDataValidationError):
    """Raised when saving one table would invalidate persisted component data."""


class SaveComponentTableUseCase:
    def __init__(self, writer: ComponentTablesWriterPort) -> None:
        self._writer = writer

    def execute(self, request: SaveComponentTableRequest) -> SaveComponentTableResult:
        if request.table_name not in COMPONENT_TABLE_NAMES:
            raise ValueError(f"Unknown component table {request.table_name!r}.")
        validate_component_diagram_data(request.component_diagram_data)
        field_by_table = {
            "components": "components",
            "interfaces": "interfaces",
            "component_interfaces": "component_interfaces",
            "assembly_connectors": "assembly_connectors",
            "component_dependencies": "component_dependencies",
        }
        field = field_by_table[request.table_name]
        candidate_persisted_data = replace(
            request.persisted_component_diagram_data,
            **{field: getattr(request.component_diagram_data, field)},
        )
        try:
            validate_component_diagram_data(candidate_persisted_data)
        except ComponentDataValidationError as exc:
            raise InvalidPersistedComponentModelError(str(exc)) from exc
        self._writer.save_table(
            request.table_name,
            request.component_diagram_data,
        )
        return SaveComponentTableResult(
            table_name=request.table_name,
            persisted_component_diagram_data=candidate_persisted_data,
        )
