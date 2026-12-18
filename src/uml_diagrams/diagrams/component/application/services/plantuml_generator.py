from collections.abc import Iterable

from uml_diagrams.diagrams.component.application.dtos import ComponentDiagramData
from uml_diagrams.diagrams.component.application.validation import (
    validate_component_diagram_data,
)
from uml_diagrams.diagrams.component.domain.entities import (
    Component,
    DependencyKind,
    InterfaceDirection,
)


def generate_component_plantuml(data: ComponentDiagramData) -> str:
    """Generate deterministic PlantUML using aliases separate from source IDs."""
    validate_component_diagram_data(data)

    component_aliases = _aliases((item.id for item in data.components), "component")
    interface_aliases = _aliases((item.id for item in data.interfaces), "interface")
    assignment_aliases = _aliases(
        (item.id for item in data.component_interfaces),
        "assignment",
    )
    interfaces = {item.id: item for item in data.interfaces}

    lines = [
        "@startuml",
        "skinparam componentStyle uml2",
        "left to right direction",
        "",
    ]
    grouped: dict[str | None, list[Component]] = {}
    for component in data.components:
        grouped.setdefault(component.package_name, []).append(component)

    for package_name in sorted(name for name in grouped if name is not None):
        lines.append(f"package {_quote(package_name)} {{")
        lines.extend(
            _component_declaration(component, component_aliases[component.id], "  ")
            for component in sorted(grouped[package_name], key=lambda item: item.id)
        )
        lines.extend(["}", ""])

    lines.extend(
        _component_declaration(component, component_aliases[component.id])
        for component in sorted(grouped.get(None, []), key=lambda item: item.id)
    )

    assigned_interface_ids = {item.interface_id for item in data.component_interfaces}
    for interface in sorted(data.interfaces, key=lambda item: item.id):
        if interface.id in assigned_interface_ids:
            continue
        label = _interface_label(interface.name, interface.description)
        lines.append(
            f"interface {_quote(label)} as {interface_aliases[interface.id]}"
        )
    if data.interfaces and not data.component_interfaces:
        lines.append("")

    for assignment in sorted(data.component_interfaces, key=lambda item: item.id):
        interface = interfaces[assignment.interface_id]
        role_label = assignment.direction.value
        label = _interface_label(interface.name, interface.description)
        lines.append(
            f"interface {_quote(f'{label} ({role_label})')} "
            f"as {assignment_aliases[assignment.id]}"
        )
        component_alias = component_aliases[assignment.component_id]
        assignment_alias = assignment_aliases[assignment.id]
        if assignment.direction == InterfaceDirection.REQUIRED:
            lines.append(f"{component_alias} --( {assignment_alias}")
        else:
            lines.append(f"{component_alias} -- {assignment_alias}")

    for connector in sorted(data.assembly_connectors, key=lambda item: item.id):
        required_alias = assignment_aliases[connector.required_assignment_id]
        provided_alias = assignment_aliases[connector.provided_assignment_id]
        if connector.label:
            lines.append(
                f"{required_alias} -- {provided_alias} : {_quote(connector.label)}"
            )
        else:
            lines.append(f"{required_alias} -- {provided_alias}")

    for dependency in sorted(data.component_dependencies, key=lambda item: item.id):
        client = component_aliases[dependency.client_component_id]
        supplier = component_aliases[dependency.supplier_component_id]
        relation_label = _dependency_label(
            dependency.dependency_kind,
            dependency.label,
        )
        if relation_label is None:
            lines.append(f"{client} ..> {supplier}")
        else:
            lines.append(f"{client} ..> {supplier} : {_quote(relation_label)}")

    lines.extend(["", "@enduml"])
    return "\n".join(lines)


def _aliases(identifiers: Iterable[str], prefix: str) -> dict[str, str]:
    return {
        identifier: f"{prefix}_{index:04d}"
        for index, identifier in enumerate(sorted(identifiers), start=1)
    }


def _component_declaration(
    component: Component,
    alias: str,
    indent: str = "",
) -> str:
    return f"{indent}component {_quote(component.name)} as {alias}"


def _interface_label(name: str, description: str | None) -> str:
    if not description:
        return name
    return f"{name}\n{description}"


def _dependency_label(kind: DependencyKind, label: str | None) -> str | None:
    if kind == DependencyKind.USAGE:
        return "<<use>>" if not label else f"<<use>> {label}"
    return label


def _quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("\r\n", "\n").replace("\r", "\n")
    escaped = escaped.replace("\n", "\\n")
    return f'"{escaped}"'
