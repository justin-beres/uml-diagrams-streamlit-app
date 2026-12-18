from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

from uml_diagrams.diagrams.component.application.dtos import ComponentDiagramData
from uml_diagrams.diagrams.component.domain.entities import (
    AssemblyConnector,
    Component,
    ComponentDependency,
    ComponentInterfaceAssignment,
    DependencyKind,
    Interface,
    InterfaceDirection,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_schemas import (
    COMPONENT_TABLE_COLUMNS,
)


def tables_from_component_data(data: ComponentDiagramData) -> dict[str, pd.DataFrame]:
    return {
        "components": pd.DataFrame(
            [
                {"id": item.id, "name": item.name, "package_name": item.package_name or ""}
                for item in data.components
            ],
            columns=COMPONENT_TABLE_COLUMNS["components"],
        ),
        "interfaces": pd.DataFrame(
            [
                {"id": item.id, "name": item.name, "description": item.description or ""}
                for item in data.interfaces
            ],
            columns=COMPONENT_TABLE_COLUMNS["interfaces"],
        ),
        "component_interfaces": pd.DataFrame(
            [
                {
                    "id": item.id,
                    "component_id": item.component_id,
                    "interface_id": item.interface_id,
                    "direction": item.direction.value,
                }
                for item in data.component_interfaces
            ],
            columns=COMPONENT_TABLE_COLUMNS["component_interfaces"],
        ),
        "assembly_connectors": pd.DataFrame(
            [
                {
                    "id": item.id,
                    "required_assignment_id": item.required_assignment_id,
                    "provided_assignment_id": item.provided_assignment_id,
                    "label": item.label or "",
                }
                for item in data.assembly_connectors
            ],
            columns=COMPONENT_TABLE_COLUMNS["assembly_connectors"],
        ),
        "component_dependencies": pd.DataFrame(
            [
                {
                    "id": item.id,
                    "client_component_id": item.client_component_id,
                    "supplier_component_id": item.supplier_component_id,
                    "dependency_kind": item.dependency_kind.value,
                    "label": item.label or "",
                }
                for item in data.component_dependencies
            ],
            columns=COMPONENT_TABLE_COLUMNS["component_dependencies"],
        ),
    }


def component_data_from_tables(
    tables: Mapping[str, pd.DataFrame],
) -> ComponentDiagramData:
    return ComponentDiagramData(
        components=tuple(
            Component(
                id=_text(row["id"]),
                name=_text(row["name"]),
                package_name=_optional(row["package_name"]),
            )
            for row in _records(tables, "components")
        ),
        interfaces=tuple(
            Interface(
                id=_text(row["id"]),
                name=_text(row["name"]),
                description=_optional(row["description"]),
            )
            for row in _records(tables, "interfaces")
        ),
        component_interfaces=tuple(
            ComponentInterfaceAssignment(
                id=_text(row["id"]),
                component_id=_text(row["component_id"]),
                interface_id=_text(row["interface_id"]),
                direction=_enum_or_raw(InterfaceDirection, row["direction"]),
            )
            for row in _records(tables, "component_interfaces")
        ),
        assembly_connectors=tuple(
            AssemblyConnector(
                id=_text(row["id"]),
                required_assignment_id=_text(row["required_assignment_id"]),
                provided_assignment_id=_text(row["provided_assignment_id"]),
                label=_optional(row["label"]),
            )
            for row in _records(tables, "assembly_connectors")
        ),
        component_dependencies=tuple(
            ComponentDependency(
                id=_text(row["id"]),
                client_component_id=_text(row["client_component_id"]),
                supplier_component_id=_text(row["supplier_component_id"]),
                dependency_kind=_enum_or_raw(
                    DependencyKind,
                    row["dependency_kind"],
                ),
                label=_optional(row["label"]),
            )
            for row in _records(tables, "component_dependencies")
        ),
    )


def copy_tables(tables: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {name: frame.copy(deep=True) for name, frame in tables.items()}


def tables_equal(
    left: Mapping[str, pd.DataFrame],
    right: Mapping[str, pd.DataFrame],
) -> bool:
    return left.keys() == right.keys() and all(
        left[name].equals(right[name]) for name in left
    )


def _records(tables: Mapping[str, pd.DataFrame], table_name: str) -> list[dict]:
    frame = tables[table_name]
    return [row for row in frame.to_dict(orient="records") if not _empty_row(row)]


def _empty_row(row: Mapping[str, object]) -> bool:
    return all(_optional(value) is None for value in row.values())


def _text(value: object) -> str:
    return "" if _is_missing(value) else str(value)


def _optional(value: object) -> str | None:
    normalized = _text(value).strip()
    return normalized or None


def _enum_or_raw(enum_type, value: object):
    text = _text(value)
    try:
        return enum_type(text)
    except ValueError:
        return text


def _is_missing(value: object) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
