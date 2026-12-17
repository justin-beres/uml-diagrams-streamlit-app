# application/generate_puml_file_service.py

from types import MappingProxyType
from typing import Mapping

import re

from uml_diagrams.diagrams.component.infrastructure.read_csv_files import (
    Component,
    InterfaceContract,
    RelationType
)

_RELATION_OPERATORS: Mapping[RelationType, str] = MappingProxyType({
    RelationType.PROVIDED: "--",
    RelationType.REQUIRED: "--(",
})

_ALIAS_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_label(value: str) -> str:
    """Escape text used as a quoted PlantUML label."""
    escaped = value.replace("\\", "\\\\")
    escaped = escaped.replace('"', '\\"')
    escaped = escaped.replace("\r\n", "\n").replace("\r", "\n")
    return escaped.replace("\n", "\\n")


def _validate_inputs(
        components: tuple[Component, ...],
        interfaces: tuple[InterfaceContract, ...],
) -> None:
    aliases = [component.id for component in components]
    aliases.extend(interface.id for interface in interfaces)

    invalid_aliases = [
        alias for alias in aliases
        if not _ALIAS_PATTERN.fullmatch(alias)
    ]
    if invalid_aliases:
        raise ValueError(
            f"Invalid PlantUML aliases: {invalid_aliases}"
        )

    if len(aliases) != len(set(aliases)):
        raise ValueError("Component and interface aliases must be unique.")

    component_ids = {component.id for component in components}
    unknown_links = [
        link.component_id
        for interface in interfaces
        for link in interface.links
        if link.component_id not in component_ids
    ]
    if unknown_links:
        raise ValueError(
            f"Interface links reference unknown components: {unknown_links}"
        )


def generate_puml(
        components: tuple[Component, ...],
        interfaces: tuple[InterfaceContract, ...],
) -> str:
    _validate_inputs(components, interfaces)

    lines = [
        "@startuml",
        "skinparam componentStyle uml2",
        "",
    ]

    components_by_domain: dict[str, list[Component]] = {}
    for component in components:
        components_by_domain.setdefault(component.domain, []).append(component)

    for domain in sorted(components_by_domain):
        lines.append(f'package "{_quote_label(domain)}" {{')

        for component in sorted(
                components_by_domain[domain],
                key=lambda item: item.id,
        ):
            name = _quote_label(component.name)
            lines.append(
                f'  component "{name}" as {component.id}'
            )

        lines.extend(["}", ""])

    for interface in sorted(interfaces, key=lambda item: item.id):
        name = _quote_label(interface.name)
        lines.append(f'interface "{name}" as {interface.id}')

    lines.append("")

    for interface in sorted(interfaces, key=lambda item: item.id):
        for link in interface.links:
            operator = _RELATION_OPERATORS[link.relation]
            lines.append(
                f"{link.component_id} {operator} {interface.id} "
                # f": {link.relation.value}"
            )

    lines.append("@enduml")
    return "\n".join(lines)
