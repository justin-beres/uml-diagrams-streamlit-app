from pathlib import Path

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.application.errors import ActivityWriteError
from uml_diagrams.diagrams.activity.application.ports.activity_writer import (
    ActivityWriterPort,
)
from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_schemas import (
    ACTIVITY_TABLE_COLUMNS,
    ACTIVITY_TABLE_FILES,
)
from uml_diagrams.infrastructure.persistence.csv_files import write_csv_atomically


class ActivityCsvWriter(ActivityWriterPort):
    """Atomically replace exactly one selected activity table."""

    def __init__(self, data_directory: Path) -> None:
        self._data_directory = Path(data_directory)
        if not self._data_directory.is_absolute():
            raise ValueError("Activity CSV data_directory must be an absolute path.")

    def save_table(self, table: ActivityTableKind, model: ActivityDiagram) -> None:
        if not isinstance(table, ActivityTableKind):
            raise ValueError(f"Unknown activity table {table!r}.")
        path = self._data_directory / ACTIVITY_TABLE_FILES[table]
        rows = _rows_for(table, model)
        try:
            write_csv_atomically(path, ACTIVITY_TABLE_COLUMNS[table], rows)
        except OSError as exc:
            raise ActivityWriteError(
                f"Could not write activity table {table.value!r} at {path}: {exc}"
            ) from exc


def _rows_for(table: ActivityTableKind, model: ActivityDiagram) -> list[dict[str, object]]:
    if table is ActivityTableKind.ACTIVITIES:
        return [{
            "id": model.activity.id,
            "name": model.activity.name,
            "description": model.activity.description or "",
        }]
    if table is ActivityTableKind.PARTITIONS:
        return [
            {"id": item.id, "name": item.name, "display_order": item.display_order}
            for item in model.partitions
        ]
    if table is ActivityTableKind.NODES:
        return [
            {
                "id": item.id,
                "label": item.label or "",
                "node_kind": item.kind.value,
                "partition_id": item.partition_id or "",
            }
            for item in model.nodes
        ]
    if table is ActivityTableKind.EDGES:
        return [
            {
                "id": item.id,
                "source_node_id": item.source_node_id,
                "target_node_id": item.target_node_id,
                "guard": item.guard or "",
                "branch_order": item.branch_order,
            }
            for item in model.edges
        ]
    if table is ActivityTableKind.CONTROL_NODE_PAIRS:
        return [
            {
                "id": item.id,
                "structure_kind": item.kind.value,
                "opening_node_id": item.opening_node_id,
                "closing_node_id": item.closing_node_id,
            }
            for item in model.control_pairs
        ]
    raise ValueError(f"Unknown activity table {table!r}.")
