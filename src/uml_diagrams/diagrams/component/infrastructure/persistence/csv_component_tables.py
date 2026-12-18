import csv
import os
import tempfile
from pathlib import Path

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
from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_schemas import (
    COMPONENT_TABLE_COLUMNS,
)


class ComponentCsvReader:
    def __init__(self, config: ComponentConfig) -> None:
        self._config = config

    def load(self) -> ComponentDiagramData:
        components = tuple(
            Component(
                id=_required(row, "id", path, line_number),
                name=_required(row, "name", path, line_number),
                package_name=_optional(row["package_name"]),
            )
            for path, line_number, row in self._read_table("components")
        )
        interfaces = tuple(
            Interface(
                id=_required(row, "id", path, line_number),
                name=_required(row, "name", path, line_number),
                description=_optional(row["description"]),
            )
            for path, line_number, row in self._read_table("interfaces")
        )
        component_interfaces: list[ComponentInterfaceAssignment] = []
        for path, line_number, row in self._read_table("component_interfaces"):
            direction_text = _required(row, "direction", path, line_number).lower()
            try:
                direction = InterfaceDirection(direction_text)
            except ValueError as exc:
                raise ValueError(
                    f"{path}:{line_number}: unsupported interface direction "
                    f"{direction_text!r}."
                ) from exc
            component_interfaces.append(
                ComponentInterfaceAssignment(
                    id=_required(row, "id", path, line_number),
                    component_id=_required(row, "component_id", path, line_number),
                    interface_id=_required(row, "interface_id", path, line_number),
                    direction=direction,
                )
            )

        assembly_connectors = tuple(
            AssemblyConnector(
                id=_required(row, "id", path, line_number),
                required_assignment_id=_required(
                    row, "required_assignment_id", path, line_number
                ),
                provided_assignment_id=_required(
                    row, "provided_assignment_id", path, line_number
                ),
                label=_optional(row["label"]),
            )
            for path, line_number, row in self._read_table("assembly_connectors")
        )

        component_dependencies: list[ComponentDependency] = []
        for path, line_number, row in self._read_table("component_dependencies"):
            kind_text = _required(row, "dependency_kind", path, line_number).lower()
            try:
                dependency_kind = DependencyKind(kind_text)
            except ValueError as exc:
                raise ValueError(
                    f"{path}:{line_number}: unsupported dependency kind "
                    f"{kind_text!r}."
                ) from exc
            component_dependencies.append(
                ComponentDependency(
                    id=_required(row, "id", path, line_number),
                    client_component_id=_required(
                        row, "client_component_id", path, line_number
                    ),
                    supplier_component_id=_required(
                        row, "supplier_component_id", path, line_number
                    ),
                    dependency_kind=dependency_kind,
                    label=_optional(row["label"]),
                )
            )

        return ComponentDiagramData(
            components=components,
            interfaces=interfaces,
            component_interfaces=tuple(component_interfaces),
            assembly_connectors=assembly_connectors,
            component_dependencies=tuple(component_dependencies),
        )

    def _read_table(
        self,
        table_name: str,
    ) -> list[tuple[Path, int, dict[str, str]]]:
        path = self._path_for(table_name)
        expected_columns = COMPONENT_TABLE_COLUMNS[table_name]
        if not path.is_file():
            raise FileNotFoundError(f"Component source CSV not found: {path}")
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as source:
                reader = csv.DictReader(source)
                if tuple(reader.fieldnames or ()) != expected_columns:
                    raise ValueError(
                        f"{path}: expected CSV header {expected_columns!r}; "
                        f"got {tuple(reader.fieldnames or ())!r}."
                    )
                rows = []
                for line_number, row in enumerate(reader, start=2):
                    if None in row:
                        raise ValueError(
                            f"{path}:{line_number}: row has more fields than "
                            "the header."
                        )
                    if any(value is None for value in row.values()):
                        raise ValueError(
                            f"{path}:{line_number}: row has fewer fields than "
                            "the header."
                        )
                    if not any((value or "").strip() for value in row.values()):
                        continue
                    rows.append((path, line_number, row))
                return rows
        except PermissionError as exc:
            raise PermissionError(f"Cannot read component source CSV {path}.") from exc

    def _path_for(self, table_name: str) -> Path:
        return _path_for(self._config, table_name)


class ComponentCsvWriter:
    def __init__(self, config: ComponentConfig) -> None:
        self._config = config

    def save_table(self, table_name: str, data: ComponentDiagramData) -> None:
        rows = _table_rows(table_name, data)
        path = _path_for(self._config, table_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                prefix=f".{path.stem}-",
                suffix=".tmp",
                dir=path.parent,
                delete=False,
            ) as target:
                temporary_path = Path(target.name)
                writer = csv.DictWriter(
                    target,
                    fieldnames=COMPONENT_TABLE_COLUMNS[table_name],
                    lineterminator="\n",
                )
                writer.writeheader()
                writer.writerows(rows)
            os.replace(temporary_path, path)
        except PermissionError as exc:
            raise PermissionError(f"Cannot write component source CSV {path}.") from exc
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)


def _table_rows(table_name: str, data: ComponentDiagramData) -> list[dict[str, str]]:
    if table_name == "components":
        return [
            {
                "id": item.id,
                "name": item.name,
                "package_name": item.package_name or "",
            }
            for item in data.components
        ]
    if table_name == "interfaces":
        return [
            {
                "id": item.id,
                "name": item.name,
                "description": item.description or "",
            }
            for item in data.interfaces
        ]
    if table_name == "component_interfaces":
        return [
            {
                "id": item.id,
                "component_id": item.component_id,
                "interface_id": item.interface_id,
                "direction": item.direction.value,
            }
            for item in data.component_interfaces
        ]
    if table_name == "assembly_connectors":
        return [
            {
                "id": item.id,
                "required_assignment_id": item.required_assignment_id,
                "provided_assignment_id": item.provided_assignment_id,
                "label": item.label or "",
            }
            for item in data.assembly_connectors
        ]
    if table_name == "component_dependencies":
        return [
            {
                "id": item.id,
                "client_component_id": item.client_component_id,
                "supplier_component_id": item.supplier_component_id,
                "dependency_kind": item.dependency_kind.value,
                "label": item.label or "",
            }
            for item in data.component_dependencies
        ]
    raise ValueError(f"Unknown component table {table_name!r}.")


def _path_for(config: ComponentConfig, table_name: str) -> Path:
    try:
        return {
            "components": config.components_csv_path,
            "interfaces": config.interfaces_csv_path,
            "component_interfaces": config.component_interfaces_csv_path,
            "assembly_connectors": config.assembly_connectors_csv_path,
            "component_dependencies": config.component_dependencies_csv_path,
        }[table_name]
    except KeyError as exc:
        raise ValueError(f"Unknown component table {table_name!r}.") from exc


def _required(row: dict[str, str], column: str, path: Path, line: int) -> str:
    value = row[column].strip()
    if not value:
        raise ValueError(f"{path}:{line}: column {column!r} must be nonblank.")
    return value


def _optional(value: str) -> str | None:
    normalized = value.strip()
    return normalized or None
