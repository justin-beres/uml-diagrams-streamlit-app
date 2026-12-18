from typing import Protocol

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram


class ActivityWriterPort(Protocol):
    def save_table(self, table: ActivityTableKind, model: ActivityDiagram) -> None: ...
