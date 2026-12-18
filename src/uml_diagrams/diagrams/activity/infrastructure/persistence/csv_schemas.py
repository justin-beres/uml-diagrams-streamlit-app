from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind


ACTIVITIES_FILENAME = "activities.csv"
ACTIVITIES_COLUMNS = ("id", "name", "description")

ACTIVITY_PARTITIONS_FILENAME = "activity_partitions.csv"
ACTIVITY_PARTITIONS_COLUMNS = ("id", "name", "display_order")

ACTIVITY_NODES_FILENAME = "activity_nodes.csv"
ACTIVITY_NODES_COLUMNS = ("id", "label", "node_kind", "partition_id")

ACTIVITY_EDGES_FILENAME = "activity_edges.csv"
ACTIVITY_EDGES_COLUMNS = (
    "id", "source_node_id", "target_node_id", "guard", "branch_order"
)

CONTROL_NODE_PAIRS_FILENAME = "control_node_pairs.csv"
CONTROL_NODE_PAIRS_COLUMNS = (
    "id", "structure_kind", "opening_node_id", "closing_node_id"
)

ACTIVITY_TABLE_FILES = {
    ActivityTableKind.ACTIVITIES: ACTIVITIES_FILENAME,
    ActivityTableKind.PARTITIONS: ACTIVITY_PARTITIONS_FILENAME,
    ActivityTableKind.NODES: ACTIVITY_NODES_FILENAME,
    ActivityTableKind.EDGES: ACTIVITY_EDGES_FILENAME,
    ActivityTableKind.CONTROL_NODE_PAIRS: CONTROL_NODE_PAIRS_FILENAME,
}

ACTIVITY_TABLE_COLUMNS = {
    ActivityTableKind.ACTIVITIES: ACTIVITIES_COLUMNS,
    ActivityTableKind.PARTITIONS: ACTIVITY_PARTITIONS_COLUMNS,
    ActivityTableKind.NODES: ACTIVITY_NODES_COLUMNS,
    ActivityTableKind.EDGES: ACTIVITY_EDGES_COLUMNS,
    ActivityTableKind.CONTROL_NODE_PAIRS: CONTROL_NODE_PAIRS_COLUMNS,
}
