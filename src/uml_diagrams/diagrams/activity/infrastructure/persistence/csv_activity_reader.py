from pathlib import Path
import re

from uml_diagrams.diagrams.activity.application.errors import (
    ActivityMappingError,
    ActivityReadError,
)
from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.application.ports.activity_reader import (
    ActivityReaderPort,
)
from uml_diagrams.diagrams.activity.domain.entities import (
    Activity,
    ActivityDiagram,
    ActivityNode,
    ActivityPartition,
    ControlFlow,
    ControlNodePair,
)
from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind,
    ControlStructureKind,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_schemas import (
    ACTIVITY_TABLE_COLUMNS,
    ACTIVITY_TABLE_FILES,
)
from uml_diagrams.infrastructure.persistence.csv_files import (
    CsvBlankRowPolicy,
    CsvHeaderPolicy,
    CsvRowWidthPolicy,
    CsvRecord,
    read_csv_rows,
)


_INTEGER_TEXT = re.compile(r"[+-]?[0-9]+\Z")


class ActivityCsvReader(ActivityReaderPort):
    """Read the five activity CSV tables and map them to the domain aggregate."""

    def __init__(self, data_directory: Path) -> None:
        self._data_directory = Path(data_directory)
        if not self._data_directory.is_absolute():
            raise ValueError("Activity CSV data_directory must be an absolute path.")

    def load(self) -> ActivityDiagram:
        records = {
            table: self._read_table(table)
            for table in ActivityTableKind
        }
        metadata = records[ActivityTableKind.ACTIVITIES]
        if len(metadata) != 1:
            path = self._path_for(ActivityTableKind.ACTIVITIES)
            raise ActivityMappingError(
                f"{path}: expected exactly one activity metadata record; "
                f"found {len(metadata)}."
            )

        row = metadata[0]
        activity = Activity(
            id=_required(row, "id", self._path_for(ActivityTableKind.ACTIVITIES)),
            name=_required(row, "name", self._path_for(ActivityTableKind.ACTIVITIES)),
            description=_optional(row, "description"),
        )

        partitions = tuple(
            ActivityPartition(
                id=_required(record, "id", path),
                name=_required(record, "name", path),
                display_order=_integer(record, "display_order", path),
            )
            for record, path in self._with_path(ActivityTableKind.PARTITIONS, records)
        )
        nodes = tuple(
            ActivityNode(
                id=_required(record, "id", path),
                label=_optional(record, "label"),
                kind=_enum(record, "node_kind", ActivityNodeKind, path),
                partition_id=_optional(record, "partition_id"),
            )
            for record, path in self._with_path(ActivityTableKind.NODES, records)
        )
        edges = tuple(
            ControlFlow(
                id=_required(record, "id", path),
                source_node_id=_required(record, "source_node_id", path),
                target_node_id=_required(record, "target_node_id", path),
                guard=_optional(record, "guard"),
                branch_order=_integer(record, "branch_order", path),
            )
            for record, path in self._with_path(ActivityTableKind.EDGES, records)
        )
        control_pairs = tuple(
            ControlNodePair(
                id=_required(record, "id", path),
                kind=_enum(record, "structure_kind", ControlStructureKind, path),
                opening_node_id=_required(record, "opening_node_id", path),
                closing_node_id=_required(record, "closing_node_id", path),
            )
            for record, path in self._with_path(
                ActivityTableKind.CONTROL_NODE_PAIRS, records
            )
        )
        return ActivityDiagram(
            activity=activity,
            nodes=nodes,
            edges=edges,
            partitions=partitions,
            control_pairs=control_pairs,
        )

    def _read_table(self, table: ActivityTableKind) -> list[CsvRecord]:
        path = self._path_for(table)
        try:
            return read_csv_rows(
                path,
                ACTIVITY_TABLE_COLUMNS[table],
                header_policy=CsvHeaderPolicy.EXACT_ORDERED,
                row_width_policy=CsvRowWidthPolicy.REJECT,
                blank_row_policy=CsvBlankRowPolicy.SKIP,
            )
        except (OSError, ValueError) as exc:
            raise ActivityReadError(
                f"Could not read activity table {table.value!r} from {path}: {exc}"
            ) from exc

    def _path_for(self, table: ActivityTableKind) -> Path:
        return self._data_directory / ACTIVITY_TABLE_FILES[table]

    def _with_path(self, table: ActivityTableKind, records_by_table):
        path = self._path_for(table)
        return ((record, path) for record in records_by_table[table])


def _required(record: CsvRecord, field: str, path: Path) -> str:
    value = record.values.get(field)
    if value is None or not value.strip():
        raise _mapping_error(record, field, path, "must be nonblank text")
    return value


def _optional(record: CsvRecord, field: str) -> str | None:
    value = record.values.get(field)
    return None if value is None or not value.strip() else value


def _integer(record: CsvRecord, field: str, path: Path) -> int:
    value = record.values.get(field)
    if value is None or not value.strip() or not _INTEGER_TEXT.fullmatch(value.strip()):
        raise _mapping_error(
            record,
            field,
            path,
            "must be integer text (optional surrounding whitespace and a sign are accepted)",
        )
    return int(value.strip(), 10)


def _enum(record: CsvRecord, field: str, enum_type, path: Path):
    value = record.values.get(field)
    try:
        return enum_type(value)
    except (TypeError, ValueError) as exc:
        allowed = ", ".join(member.value for member in enum_type)
        raise _mapping_error(
            record, field, path, f"has unsupported value {value!r}; expected one of: {allowed}"
        ) from exc


def _mapping_error(record: CsvRecord, field: str, path: Path, reason: str) -> ActivityMappingError:
    identifier = record.values.get("id")
    id_part = f" record {identifier!r}" if identifier else ""
    return ActivityMappingError(
        f"{path}:{record.line_number}:{id_part} field {field!r} {reason}."
    )
