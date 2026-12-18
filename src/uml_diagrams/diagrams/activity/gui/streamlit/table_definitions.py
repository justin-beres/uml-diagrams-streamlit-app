"""Presentation-owned activity table columns and editor behavior."""

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind


ACTIVITY_TABLE_COLUMNS = {
    ActivityTableKind.ACTIVITIES.value: ("id", "name", "description"),
    ActivityTableKind.PARTITIONS.value: ("id", "name", "display_order"),
    ActivityTableKind.NODES.value: ("id", "label", "node_kind", "partition_id"),
    ActivityTableKind.CONTROL_NODE_PAIRS.value: (
        "id",
        "structure_kind",
        "opening_node_id",
        "closing_node_id",
    ),
    ActivityTableKind.EDGES.value: (
        "id",
        "source_node_id",
        "target_node_id",
        "guard",
        "branch_order",
    ),
}

ACTIVITY_TABLE_SPECS = (
    (ActivityTableKind.ACTIVITIES, "01 Activity", False),
    (ActivityTableKind.PARTITIONS, "02 Activity Partitions", True),
    (ActivityTableKind.NODES, "03 Activity Nodes", True),
    (ActivityTableKind.CONTROL_NODE_PAIRS, "04 Control Node Pairs", True),
    (ActivityTableKind.EDGES, "05 Activity Edges", True),
)

ACTIVITY_TABLE_LABELS = {
    ActivityTableKind.ACTIVITIES.value: "Activity",
    ActivityTableKind.PARTITIONS.value: "Activity Partitions",
    ActivityTableKind.NODES.value: "Activity Nodes",
    ActivityTableKind.CONTROL_NODE_PAIRS.value: "Control Node Pairs",
    ActivityTableKind.EDGES.value: "Activity Edges",
}
