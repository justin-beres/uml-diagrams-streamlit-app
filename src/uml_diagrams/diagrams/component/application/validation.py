from collections import Counter
from collections.abc import Iterable

from uml_diagrams.diagrams.component.application.dtos import ComponentDiagramData
from uml_diagrams.diagrams.component.domain.entities import (
    DependencyKind,
    InterfaceDirection,
)


class ComponentDataValidationError(ValueError):
    """Raised when component diagram data violates its semantic constraints."""


def validate_component_diagram_data(data: ComponentDiagramData) -> None:
    _validate_ids("component", (item.id for item in data.components))
    _validate_ids("interface", (item.id for item in data.interfaces))
    _validate_ids(
        "component-interface assignment",
        (item.id for item in data.component_interfaces),
    )
    _validate_ids(
        "assembly connector",
        (item.id for item in data.assembly_connectors),
    )
    _validate_ids(
        "component dependency",
        (item.id for item in data.component_dependencies),
    )

    for component in data.components:
        _required(component.id, f"component {component.id!r} ID")
        _required(component.name, f"component {component.id!r} name")
        _optional(component.package_name, f"component {component.id!r} package")

    for interface in data.interfaces:
        _required(interface.id, f"interface {interface.id!r} ID")
        _required(interface.name, f"interface {interface.id!r} name")
        _optional(interface.description, f"interface {interface.id!r} description")

    components = {item.id: item for item in data.components}
    interfaces = {item.id: item for item in data.interfaces}
    assignments = {item.id: item for item in data.component_interfaces}

    for assignment in data.component_interfaces:
        _required(assignment.component_id, "assignment component_id")
        _required(assignment.interface_id, "assignment interface_id")
        if not isinstance(assignment.direction, InterfaceDirection):
            raise ComponentDataValidationError(
                f"Assignment {assignment.id!r} has invalid direction "
                f"{assignment.direction!r}."
            )

    assignment_keys = [
        (item.component_id, item.interface_id, item.direction)
        for item in data.component_interfaces
    ]
    duplicates = [key for key, count in Counter(assignment_keys).items() if count > 1]
    if duplicates:
        raise ComponentDataValidationError(
            f"Duplicate component-interface assignments: {duplicates!r}."
        )

    for assignment in data.component_interfaces:
        if assignment.component_id not in components:
            raise ComponentDataValidationError(
                f"Assignment {assignment.id!r} references unknown component "
                f"{assignment.component_id!r}."
            )
        if assignment.interface_id not in interfaces:
            raise ComponentDataValidationError(
                f"Assignment {assignment.id!r} references unknown interface "
                f"{assignment.interface_id!r}."
            )

    connector_pairs: set[tuple[str, str]] = set()
    for connector in data.assembly_connectors:
        _optional(connector.label, f"connector {connector.id!r} label")
        _required(
            connector.required_assignment_id,
            f"connector {connector.id!r} required_assignment_id",
        )
        _required(
            connector.provided_assignment_id,
            f"connector {connector.id!r} provided_assignment_id",
        )
        required = assignments.get(connector.required_assignment_id)
        provided = assignments.get(connector.provided_assignment_id)
        if required is None:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} references unknown required "
                f"assignment {connector.required_assignment_id!r}."
            )
        if provided is None:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} references unknown provided "
                f"assignment {connector.provided_assignment_id!r}."
            )
        if required.direction != InterfaceDirection.REQUIRED:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} required endpoint must have "
                "direction 'required'."
            )
        if provided.direction != InterfaceDirection.PROVIDED:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} provided endpoint must have "
                "direction 'provided'."
            )
        if required.interface_id != provided.interface_id:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} endpoints must reference the same "
                "interface."
            )
        if required.component_id == provided.component_id:
            raise ComponentDataValidationError(
                f"Connector {connector.id!r} cannot connect assignments owned "
                "by the same component."
            )
        pair = (required.id, provided.id)
        if pair in connector_pairs:
            raise ComponentDataValidationError(
                f"Duplicate assembly connection: {pair!r}."
            )
        connector_pairs.add(pair)

    dependency_keys: set[tuple[str, str, DependencyKind]] = set()
    for dependency in data.component_dependencies:
        _required(dependency.client_component_id, "dependency client_component_id")
        _required(dependency.supplier_component_id, "dependency supplier_component_id")
        _optional(dependency.label, f"dependency {dependency.id!r} label")
        if dependency.client_component_id not in components:
            raise ComponentDataValidationError(
                f"Dependency {dependency.id!r} references unknown client "
                f"component {dependency.client_component_id!r}."
            )
        if dependency.supplier_component_id not in components:
            raise ComponentDataValidationError(
                f"Dependency {dependency.id!r} references unknown supplier "
                f"component {dependency.supplier_component_id!r}."
            )
        if dependency.client_component_id == dependency.supplier_component_id:
            raise ComponentDataValidationError(
                f"Dependency {dependency.id!r} cannot reference the same "
                "client and supplier component."
            )
        if not isinstance(dependency.dependency_kind, DependencyKind):
            raise ComponentDataValidationError(
                f"Dependency {dependency.id!r} has invalid kind "
                f"{dependency.dependency_kind!r}."
            )
        key = (
            dependency.client_component_id,
            dependency.supplier_component_id,
            dependency.dependency_kind,
        )
        if key in dependency_keys:
            raise ComponentDataValidationError(
                f"Duplicate component dependency: {key!r}."
            )
        dependency_keys.add(key)


def _validate_ids(entity: str, identifiers: Iterable[str]) -> None:
    seen: set[str] = set()
    for identifier in identifiers:
        _required(identifier, f"{entity} ID")
        if identifier in seen:
            raise ComponentDataValidationError(
                f"Duplicate {entity} ID {identifier!r}."
            )
        seen.add(identifier)


def _required(value: str | None, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ComponentDataValidationError(f"{field} must be nonblank.")
    if value != value.strip():
        raise ComponentDataValidationError(
            f"{field} must not have leading or trailing whitespace."
        )
    return value


def _optional(value: str | None, field: str) -> None:
    if value is not None and not isinstance(value, str):
        raise ComponentDataValidationError(f"{field} must be text or empty.")
