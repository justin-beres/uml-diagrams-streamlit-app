from uml_diagrams.diagrams.component.application.dtos import (
    LoadComponentTablesResult,
)
from uml_diagrams.diagrams.component.application.ports import (
    ComponentTablesReaderPort,
)
from uml_diagrams.diagrams.component.application.validation import (
    validate_component_diagram_data,
)


class LoadComponentTablesUseCase:
    def __init__(self, reader: ComponentTablesReaderPort) -> None:
        self._reader = reader

    def execute(self) -> LoadComponentTablesResult:
        data = self._reader.load()
        validate_component_diagram_data(data)
        return LoadComponentTablesResult(component_diagram_data=data)
