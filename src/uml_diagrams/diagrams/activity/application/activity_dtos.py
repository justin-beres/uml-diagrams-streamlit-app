from dataclasses import dataclass
from enum import StrEnum

from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram


class ActivityTableKind(StrEnum):
    ACTIVITIES = "activities"
    PARTITIONS = "activity_partitions"
    NODES = "activity_nodes"
    EDGES = "activity_edges"
    CONTROL_NODE_PAIRS = "control_node_pairs"


@dataclass(frozen=True, slots=True)
class SaveActivityTableRequest:
    selected_table: ActivityTableKind
    draft_model: ActivityDiagram
    persisted_model: ActivityDiagram


@dataclass(frozen=True, slots=True)
class SaveActivityTableResult:
    selected_table: ActivityTableKind
    persisted_model: ActivityDiagram


@dataclass(frozen=True, slots=True)
class GenerateActivityDiagramRequest:
    model: ActivityDiagram


@dataclass(frozen=True, slots=True)
class GenerateActivityDiagramResult:
    plantuml_source: str
    png_bytes: bytes
