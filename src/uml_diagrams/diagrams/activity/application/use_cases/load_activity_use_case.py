from uml_diagrams.diagrams.activity.application.errors import (
    InvalidPersistedActivityModelError,
)
from uml_diagrams.diagrams.activity.application.ports.activity_reader import (
    ActivityReaderPort,
)
from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram
from uml_diagrams.diagrams.activity.domain.validation import (
    validate_persistence_integrity,
)


class LoadActivityUseCase:
    def __init__(self, reader: ActivityReaderPort) -> None:
        self._reader = reader

    def execute(self) -> ActivityDiagram:
        model = self._reader.load()
        try:
            validate_persistence_integrity(model)
        except ValueError as exc:
            raise InvalidPersistedActivityModelError(exc) from exc
        return model
