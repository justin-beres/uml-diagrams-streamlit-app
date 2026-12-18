from __future__ import annotations

import math
import re
from collections.abc import Mapping
from numbers import Integral, Real
from typing import Any

import pandas as pd

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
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
from uml_diagrams.diagrams.activity.gui.streamlit.table_definitions import (
    ACTIVITY_TABLE_COLUMNS,
)


class ActivityPresentationMappingError(ValueError):
    """Editor data cannot be represented by the activity application model."""

    def __init__(
        self,
        *,
        table: ActivityTableKind,
        message: str,
        row_id: str | None = None,
        column: str | None = None,
    ) -> None:
        self.table = table
        self.row_id = row_id
        self.column = column
        context = [ACTIVITY_TABLE_LABELS_FOR_ERROR[table.value]]
        if row_id is not None:
            context.append(f"record {row_id!r}")
        if column is not None:
            context.append(f"column {column!r}")
        super().__init__(f"{' / '.join(context)}: {message}")


ACTIVITY_TABLE_LABELS_FOR_ERROR = {
    ActivityTableKind.ACTIVITIES: "Activity",
    ActivityTableKind.PARTITIONS: "Activity Partitions",
    ActivityTableKind.NODES: "Activity Nodes",
    ActivityTableKind.CONTROL_NODE_PAIRS: "Control Node Pairs",
    ActivityTableKind.EDGES: "Activity Edges",
}

_INTEGER_TEXT = re.compile(r"^[+-]?\d+$")
_INTEGER_COLUMNS = {"display_order", "branch_order"}


def tables_from_activity_model(model: ActivityDiagram) -> dict[str, pd.DataFrame]:
    """Create independent, ordered editor tables from an immutable model."""
    rows: dict[str, list[dict[str, object]]] = {
        ActivityTableKind.ACTIVITIES.value: [
            {
                "id": model.activity.id,
                "name": model.activity.name,
                "description": model.activity.description or "",
            }
        ],
        ActivityTableKind.PARTITIONS.value: [
            {
                "id": item.id,
                "name": item.name,
                "display_order": item.display_order,
            }
            for item in model.partitions
        ],
        ActivityTableKind.NODES.value: [
            {
                "id": item.id,
                "label": item.label or "",
                "node_kind": item.kind.value,
                "partition_id": item.partition_id or "",
            }
            for item in model.nodes
        ],
        ActivityTableKind.CONTROL_NODE_PAIRS.value: [
            {
                "id": item.id,
                "structure_kind": item.kind.value,
                "opening_node_id": item.opening_node_id,
                "closing_node_id": item.closing_node_id,
            }
            for item in model.control_pairs
        ],
        ActivityTableKind.EDGES.value: [
            {
                "id": item.id,
                "source_node_id": item.source_node_id,
                "target_node_id": item.target_node_id,
                "guard": item.guard or "",
                "branch_order": item.branch_order,
            }
            for item in model.edges
        ],
    }
    return {
        table: _dataframe(table, table_rows)
        for table, table_rows in rows.items()
    }


def activity_model_from_tables(
    tables: Mapping[str, pd.DataFrame],
) -> ActivityDiagram:
    """Map the five current editor tables to the established domain aggregate."""
    for table, columns in ACTIVITY_TABLE_COLUMNS.items():
        if table not in tables:
            raise ActivityPresentationMappingError(
                table=ActivityTableKind(table),
                message="The editor table is missing.",
            )
        frame = tables[table]
        if not isinstance(frame, pd.DataFrame):
            raise ActivityPresentationMappingError(
                table=ActivityTableKind(table),
                message="Expected an editable table.",
            )
        if tuple(frame.columns) != columns:
            raise ActivityPresentationMappingError(
                table=ActivityTableKind(table),
                message=f"Expected columns in this order: {', '.join(columns)}.",
            )

    metadata = tables[ActivityTableKind.ACTIVITIES.value]
    if len(metadata.index) != 1:
        raise ActivityPresentationMappingError(
            table=ActivityTableKind.ACTIVITIES,
            message="Exactly one metadata row is required; restore the row if it was deleted.",
        )
    activity_row = metadata.iloc[0].to_dict()
    activity_id = _required_text(
        activity_row["id"], ActivityTableKind.ACTIVITIES, "id"
    )
    activity_name = _required_text(
        activity_row["name"], ActivityTableKind.ACTIVITIES, "name", activity_id
    )
    activity = Activity(
        id=activity_id,
        name=activity_name,
        description=_optional_text(
            activity_row["description"], ActivityTableKind.ACTIVITIES, "description"
        ),
    )

    partitions = tuple(
        ActivityPartition(
            id=_required_text(row["id"], ActivityTableKind.PARTITIONS, "id"),
            name=_required_text(
                row["name"], ActivityTableKind.PARTITIONS, "name", row.get("id")
            ),
            display_order=_integer(
                row["display_order"],
                ActivityTableKind.PARTITIONS,
                "display_order",
                row.get("id"),
            ),
        )
        for row in _records(tables[ActivityTableKind.PARTITIONS.value], ActivityTableKind.PARTITIONS)
    )

    nodes = tuple(
        ActivityNode(
            id=_required_text(row["id"], ActivityTableKind.NODES, "id"),
            label=_optional_text(
                row["label"], ActivityTableKind.NODES, "label", row.get("id")
            ),
            kind=_enum(
                ActivityNodeKind,
                row["node_kind"],
                ActivityTableKind.NODES,
                "node_kind",
                row.get("id"),
            ),
            partition_id=_optional_text(
                row["partition_id"],
                ActivityTableKind.NODES,
                "partition_id",
                row.get("id"),
            ),
        )
        for row in _records(tables[ActivityTableKind.NODES.value], ActivityTableKind.NODES)
    )

    control_pairs = tuple(
        ControlNodePair(
            id=_required_text(row["id"], ActivityTableKind.CONTROL_NODE_PAIRS, "id"),
            kind=_enum(
                ControlStructureKind,
                row["structure_kind"],
                ActivityTableKind.CONTROL_NODE_PAIRS,
                "structure_kind",
                row.get("id"),
            ),
            opening_node_id=_required_text(
                row["opening_node_id"],
                ActivityTableKind.CONTROL_NODE_PAIRS,
                "opening_node_id",
                row.get("id"),
            ),
            closing_node_id=_required_text(
                row["closing_node_id"],
                ActivityTableKind.CONTROL_NODE_PAIRS,
                "closing_node_id",
                row.get("id"),
            ),
        )
        for row in _records(
            tables[ActivityTableKind.CONTROL_NODE_PAIRS.value],
            ActivityTableKind.CONTROL_NODE_PAIRS,
        )
    )

    edges = tuple(
        ControlFlow(
            id=_required_text(row["id"], ActivityTableKind.EDGES, "id"),
            source_node_id=_required_text(
                row["source_node_id"], ActivityTableKind.EDGES, "source_node_id", row.get("id")
            ),
            target_node_id=_required_text(
                row["target_node_id"], ActivityTableKind.EDGES, "target_node_id", row.get("id")
            ),
            guard=_optional_text(
                row["guard"], ActivityTableKind.EDGES, "guard", row.get("id")
            ),
            branch_order=_integer(
                row["branch_order"],
                ActivityTableKind.EDGES,
                "branch_order",
                row.get("id"),
            ),
        )
        for row in _records(tables[ActivityTableKind.EDGES.value], ActivityTableKind.EDGES)
    )
    return ActivityDiagram(
        activity=activity,
        nodes=nodes,
        edges=edges,
        partitions=partitions,
        control_pairs=control_pairs,
    )


def _dataframe(table: str, rows: list[dict[str, object]]) -> pd.DataFrame:
    columns = ACTIVITY_TABLE_COLUMNS[table]
    data: dict[str, pd.Series] = {}
    for column in columns:
        values = [row[column] for row in rows]
        if column in _INTEGER_COLUMNS:
            data[column] = pd.Series(values, dtype="int64" if values else "Int64")
        else:
            data[column] = pd.Series(values, dtype="object")
    return pd.DataFrame(data, columns=columns)


def _records(
    frame: pd.DataFrame,
    table: ActivityTableKind,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in frame.to_dict(orient="records"):
        if all(_blank(value) for value in row.values()):
            continue
        records.append(row)
    return records


def _required_text(
    value: object,
    table: ActivityTableKind,
    column: str,
    row_id: object | None = None,
) -> str:
    if not isinstance(value, str):
        raise ActivityPresentationMappingError(
            table=table,
            row_id=None if _is_missing(row_id) else str(row_id),
            column=column,
            message="Enter text for this required value.",
        )
    if not value.strip():
        raise ActivityPresentationMappingError(
            table=table,
            row_id=None if _is_missing(row_id) else str(row_id),
            column=column,
            message="This value is required; enter a nonblank value.",
        )
    return value


def _optional_text(
    value: object,
    table: ActivityTableKind,
    column: str,
    row_id: object | None = None,
) -> str | None:
    if _is_missing(value):
        return None
    if not isinstance(value, str):
        raise ActivityPresentationMappingError(
            table=table,
            row_id=None if _is_missing(row_id) else str(row_id),
            column=column,
            message="Enter text or leave this optional field blank.",
        )
    return None if not value.strip() else value


def _enum(
    enum_type: type,
    value: object,
    table: ActivityTableKind,
    column: str,
    row_id: object | None = None,
) -> Any:
    if isinstance(value, enum_type):
        return value
    if not isinstance(value, str):
        raise ActivityPresentationMappingError(
            table=table,
            row_id=None if _is_missing(row_id) else str(row_id),
            column=column,
            message=f"Choose one of: {', '.join(item.value for item in enum_type)}.",
        )
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ActivityPresentationMappingError(
            table=table,
            row_id=None if _is_missing(row_id) else str(row_id),
            column=column,
            message=f"Unsupported value {value!r}; choose one of: "
            f"{', '.join(item.value for item in enum_type)}.",
        ) from exc


def _integer(
    value: object,
    table: ActivityTableKind,
    column: str,
    row_id: object | None = None,
) -> int:
    context = {
        "table": table,
        "column": column,
        "row_id": None if _is_missing(row_id) else str(row_id),
    }
    if isinstance(value, bool) or _is_missing(value):
        raise ActivityPresentationMappingError(
            **context,
            message="Enter a whole-number value; blank and Boolean values are not allowed.",
        )
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real):
        if math.isfinite(float(value)) and float(value).is_integer():
            return int(value)
        raise ActivityPresentationMappingError(
            **context,
            message=f"{value!r} is not a finite whole number; fractions are not truncated.",
        )
    if isinstance(value, str) and _INTEGER_TEXT.fullmatch(value.strip()):
        return int(value.strip())
    raise ActivityPresentationMappingError(
        **context,
        message=f"{value!r} is not a whole-number value.",
    )


def _is_missing(value: object) -> bool:
    if value is None:
        return True
    try:
        missing = pd.isna(value)
        return bool(missing) if not hasattr(missing, "__len__") else False
    except (TypeError, ValueError):
        return False


def _blank(value: object) -> bool:
    return _is_missing(value) or (isinstance(value, str) and not value.strip())
