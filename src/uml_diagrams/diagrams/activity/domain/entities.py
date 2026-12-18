from dataclasses import dataclass

from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind,
    ControlStructureKind,
)


@dataclass(frozen=True, slots=True)
class Activity:
    id: str
    name: str
    description: str | None = None


@dataclass(frozen=True, slots=True)
class ActivityNode:
    id: str
    kind: ActivityNodeKind
    label: str | None = None
    partition_id: str | None = None


@dataclass(frozen=True, slots=True)
class ControlFlow:
    id: str
    source_node_id: str
    target_node_id: str
    branch_order: int
    guard: str | None = None


@dataclass(frozen=True, slots=True)
class ActivityPartition:
    id: str
    name: str
    display_order: int


@dataclass(frozen=True, slots=True)
class ControlNodePair:
    """Explicit association between a decision/merge or fork/join pair.

    Terminal decision regions need no association record: both branches are
    required to reach their own activity final node. This avoids modeling a
    PlantUML ``endif`` token as a fictitious UML MergeNode.
    """

    id: str
    kind: ControlStructureKind
    opening_node_id: str
    closing_node_id: str


@dataclass(frozen=True, slots=True)
class ActivityDiagram:
    activity: Activity
    nodes: tuple[ActivityNode, ...] = ()
    edges: tuple[ControlFlow, ...] = ()
    partitions: tuple[ActivityPartition, ...] = ()
    control_pairs: tuple[ControlNodePair, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("nodes", "edges", "partitions", "control_pairs"):
            value = getattr(self, field_name)
            if not isinstance(value, tuple):
                object.__setattr__(self, field_name, tuple(value))
