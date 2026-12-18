"""Checks imposed by translating the activity model into PlantUML syntax."""

from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram
from uml_diagrams.diagrams.activity.domain.enums import ActivityNodeKind
from uml_diagrams.diagrams.activity.domain.validation_errors import (
    ActivityValidationIssue,
    IssueSeverity,
    ValidationProfile,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityPlantUmlCompatibilityError,
)


def validate_plantuml_compatibility(diagram: ActivityDiagram) -> None:
    """Reject PlantUML text and lane combinations that cannot render faithfully."""
    issues: list[ActivityValidationIssue] = []
    assigned = [node for node in diagram.nodes if node.partition_id is not None]
    if assigned and len(assigned) != len(diagram.nodes):
        _issue(
            issues,
            "ACT-GEN-PARTITION-MIXED",
            "activity",
            diagram.activity.id,
            "Mixed assigned and unassigned nodes would require an unmodeled swimlane.",
            "Assign every node to a partition or remove all partition assignments.",
        )

    text = [("activity", diagram.activity.id, "name", diagram.activity.name)]
    text.extend(
        ("node", node.id, "label", node.label)
        for node in diagram.nodes
        if node.kind in (ActivityNodeKind.ACTION, ActivityNodeKind.DECISION)
    )
    text.extend(("edge", edge.id, "guard", edge.guard) for edge in diagram.edges)
    text.extend(
        ("partition", part.id, "name", part.name)
        for part in diagram.partitions
    )
    for entity_type, entity_id, field, value in text:
        if value is None:
            continue
        if _unsafe_plantuml_text(value):
            _issue(
                issues,
                "ACT-GEN-TEXT-UNSAFE",
                entity_type,
                entity_id,
                f"{field} contains a PlantUML escape or markup pattern that cannot "
                "be displayed as literal text.",
                "Remove backslashes and PlantUML/Creole formatting patterns.",
                field=field,
            )

    for partition in diagram.partitions:
        if (
            not partition.name.strip()
            or any(char in partition.name for char in "|\r\n")
            or any(ord(char) < 32 for char in partition.name)
        ):
            _issue(
                issues,
                "ACT-GEN-PARTITION-NAME",
                "partition",
                partition.id,
                "PlantUML swimlane names must be nonblank, single-line text without `|`.",
                "Change the display name; persistence remains valid while drafting.",
                field="name",
            )

    if issues:
        raise ActivityPlantUmlCompatibilityError(tuple(issues))


def _unsafe_plantuml_text(value: str) -> bool:
    if any(ord(char) < 32 and char not in "\r\n" for char in value):
        return True
    if "\\" in value:
        return True
    return any(
        token in value
        for token in ("<", ">", "&", "**", "//", "__", "--", "~~", "[[", "]]" )
    )


def _issue(
    issues: list[ActivityValidationIssue],
    rule_id: str,
    entity_type: str,
    entity_id: str,
    message: str,
    guidance: str,
    *,
    field: str | None = None,
) -> None:
    issues.append(
        ActivityValidationIssue(
            rule_id=rule_id,
            profile=ValidationProfile.GENERATION,
            severity=IssueSeverity.ERROR,
            entity_type=entity_type,
            entity_id=entity_id,
            field=field,
            message=message,
            guidance=guidance,
        )
    )
