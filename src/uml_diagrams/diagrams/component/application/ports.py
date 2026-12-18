from typing import Protocol

from uml_diagrams.diagrams.component.application.dtos import ComponentDiagramData


class ComponentTablesReaderPort(Protocol):
    def load(self) -> ComponentDiagramData: ...


class ComponentTablesWriterPort(Protocol):
    def save_table(self, table_name: str, data: ComponentDiagramData) -> None: ...


class ComponentDiagramRendererPort(Protocol):
    def render(self, plantuml_source: str) -> bytes: ...
