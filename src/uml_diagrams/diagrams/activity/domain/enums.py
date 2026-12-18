from enum import StrEnum


class ActivityNodeKind(StrEnum):
    INITIAL = "initial"
    ACTION = "action"
    DECISION = "decision"
    MERGE = "merge"
    FORK = "fork"
    JOIN = "join"
    ACTIVITY_FINAL = "activity_final"


class ControlStructureKind(StrEnum):
    DECISION_MERGE = "decision_merge"
    FORK_JOIN = "fork_join"
