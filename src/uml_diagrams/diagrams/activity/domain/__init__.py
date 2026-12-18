"""Activity-diagram domain types and validation."""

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
from uml_diagrams.diagrams.activity.domain.validation import (
    ActivityValidationError,
    ActivityValidationIssue,
    ValidationProfile,
    validate_generation_readiness,
    validate_persistence_integrity,
)

__all__ = [
    "Activity",
    "ActivityDiagram",
    "ActivityNode",
    "ActivityNodeKind",
    "ActivityPartition",
    "ActivityValidationError",
    "ActivityValidationIssue",
    "ControlFlow",
    "ControlNodePair",
    "ControlStructureKind",
    "ValidationProfile",
    "validate_generation_readiness",
    "validate_persistence_integrity",
]
