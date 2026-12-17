# infrastructure/read_csv_files.py

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import csv

from uml_diagrams.diagrams.component.infrastructure.csv_reader_utils import CsvReaderUtils


class RelationType(StrEnum):
    PROVIDED = "provided"  # "--"   # ball
    REQUIRED = "required"  # "--("  # socket


class ComponentRawColumns:
    TYPE: str = "type"
    ID: str = "id"
    NAME: str = "name"
    DOMAIN: str = "domain"
    ORDER = (
        TYPE,
        ID,
        NAME,
        DOMAIN,
    )


class InterfacesRawColumns:
    TYPE: str = "type"
    ID: str = "id"
    NAME: str = "name"
    LINK_ID: str = "link_id"
    RELATION: str = "relation"


@dataclass
class Component:
    type: str
    id: str
    name: str
    domain: str  # Groups components into PlantUML packages


@dataclass
class InterfaceLink:
    component_id: str
    relation: RelationType


@dataclass
class InterfaceContract:
    id: str
    name: str
    links: list[InterfaceLink]




class ComponentsCsvReader:
    def __init__(self, path: Path) -> None:
        self._path = path

    def read_rows(self) -> tuple[Component, ...]:
        if not self._path.is_file():
            raise FileNotFoundError(
                f"Component CSV file not found: {self._path}"
            )

        with self._path.open(
                mode="r",
                encoding="utf-8-sig",
                newline="",
        ) as file_obj:
            reader = csv.DictReader(file_obj)
            return tuple(self._to_component(row) for row in reader)

    @staticmethod
    def _to_component(row: dict[str, object]) -> Component:
        columns = ComponentRawColumns

        return Component(
            type=CsvReaderUtils.to_required_str(
                CsvReaderUtils.get_required(row, columns.TYPE)
            ),
            id=CsvReaderUtils.to_required_str(
                CsvReaderUtils.get_required(row, columns.ID)
            ),
            name=CsvReaderUtils.to_required_str(
                CsvReaderUtils.get_required(row, columns.NAME)
            ),
            domain=CsvReaderUtils.to_required_str(
                CsvReaderUtils.get_required(row, columns.DOMAIN)
            ),
        )


class InterfacesCsvReader:
    def __init__(self, path: Path) -> None:
        self._path = path

    def read_rows(self) -> tuple[InterfaceContract, ...]:
        if not self._path.is_file():
            raise FileNotFoundError(
                f"Interface CSV file not found: {self._path}"
            )

        grouped: dict[str, tuple[str, list[InterfaceLink]]] = {}

        with self._path.open(
                mode="r",
                encoding="utf-8-sig",
                newline="",
        ) as file_obj:
            reader = csv.DictReader(file_obj)

            for row in reader:
                interface_id, name, link = self._to_interface_row(row)

                existing = grouped.get(interface_id)
                if existing is None:
                    grouped[interface_id] = (name, [link])
                    continue

                existing_name, links = existing
                if existing_name != name:
                    raise ValueError(
                        f"Interface {interface_id!r} has inconsistent names: "
                        f"{existing_name!r} and {name!r}"
                    )

                links.append(link)

        return tuple(
            InterfaceContract(
                id=interface_id,
                name=name,
                links=tuple(links),
            )
            for interface_id, (name, links) in grouped.items()
        )

    @staticmethod
    def _to_interface_row(
            row: dict[str, object],
    ) -> tuple[str, str, InterfaceLink]:
        columns = InterfacesRawColumns

        row_type = CsvReaderUtils.to_required_str(
            CsvReaderUtils.get_required(row, columns.TYPE)
        ).lower()

        if row_type != "interface":
            raise ValueError(
                f"Expected row type 'interface'; got {row_type!r}"
            )

        interface_id = CsvReaderUtils.to_required_str(
            CsvReaderUtils.get_required(row, columns.ID)
        )
        name = CsvReaderUtils.to_required_str(
            CsvReaderUtils.get_required(row, columns.NAME)
        )
        component_id = CsvReaderUtils.to_required_str(
            CsvReaderUtils.get_required(row, columns.LINK_ID)
        )
        relation_value = CsvReaderUtils.to_required_str(
            CsvReaderUtils.get_required(row, columns.RELATION)
        ).lower()

        try:
            relation = RelationType(relation_value)
        except ValueError as exc:
            raise ValueError(
                f"Unsupported relation {relation_value!r} "
                f"for interface {interface_id!r}"
            ) from exc

        return (
            interface_id,
            name,
            InterfaceLink(
                component_id=component_id,
                relation=relation,
            ),
        )
