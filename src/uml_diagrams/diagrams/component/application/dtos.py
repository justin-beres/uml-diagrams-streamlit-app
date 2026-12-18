from dataclasses import dataclass

from uml_diagrams.diagrams.component.domain.entities import (
    AssemblyConnector,
    Component,
    ComponentDependency,
    ComponentInterfaceAssignment,
    Interface,
)


@dataclass(frozen=True, slots=True)
class ComponentDiagramData:
    components: tuple[Component, ...] = ()
    interfaces: tuple[Interface, ...] = ()
    component_interfaces: tuple[ComponentInterfaceAssignment, ...] = ()
    assembly_connectors: tuple[AssemblyConnector, ...] = ()
    component_dependencies: tuple[ComponentDependency, ...] = ()


@dataclass(frozen=True, slots=True)
class LoadComponentTablesResult:
    component_diagram_data: ComponentDiagramData


@dataclass(frozen=True, slots=True)
class SaveComponentTableRequest:
    table_name: str
    component_diagram_data: ComponentDiagramData
    persisted_component_diagram_data: ComponentDiagramData


@dataclass(frozen=True, slots=True)
class SaveComponentTableResult:
    table_name: str
    persisted_component_diagram_data: ComponentDiagramData


@dataclass(frozen=True, slots=True)
class GenerateComponentDiagramRequest:
    component_diagram_data: ComponentDiagramData


@dataclass(frozen=True, slots=True)
class GenerateComponentDiagramResult:
    plantuml_source: str
    png_bytes: bytes
