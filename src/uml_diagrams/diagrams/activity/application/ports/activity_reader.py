from typing import Protocol

from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram


class ActivityReaderPort(Protocol):
    def load(self) -> ActivityDiagram: ...
