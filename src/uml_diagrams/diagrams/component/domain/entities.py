from dataclasses import dataclass
from enum import StrEnum


class InterfaceDirection(StrEnum):
    PROVIDED = "provided"
    REQUIRED = "required"


class DependencyKind(StrEnum):
    DEPENDENCY = "dependency"
    USAGE = "usage"


@dataclass(frozen=True, slots=True)
class Component:
    id: str
    name: str
    package_name: str | None = None


@dataclass(frozen=True, slots=True)
class Interface:
    id: str
    name: str
    description: str | None = None


@dataclass(frozen=True, slots=True)
class ComponentInterfaceAssignment:
    id: str
    component_id: str
    interface_id: str
    direction: InterfaceDirection


@dataclass(frozen=True, slots=True)
class AssemblyConnector:
    id: str
    required_assignment_id: str
    provided_assignment_id: str
    label: str | None = None


@dataclass(frozen=True, slots=True)
class ComponentDependency:
    id: str
    client_component_id: str
    supplier_component_id: str
    dependency_kind: DependencyKind
    label: str | None = None
