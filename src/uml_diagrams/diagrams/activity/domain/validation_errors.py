from dataclasses import dataclass
from enum import StrEnum


class ValidationProfile(StrEnum):
    PERSISTENCE = "persistence_integrity"
    GENERATION = "generation_readiness"


class IssueSeverity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True, slots=True)
class ActivityValidationIssue:
    rule_id: str
    profile: ValidationProfile
    severity: IssueSeverity
    entity_type: str
    entity_id: str | None
    message: str
    guidance: str
    related_ids: tuple[str, ...] = ()
    field: str | None = None

    def __str__(self) -> str:
        target = (
            f" {self.entity_type} {self.entity_id!r}"
            if self.entity_id is not None
            else f" {self.entity_type}"
        )
        return f"{self.rule_id}:{target}: {self.message} {self.guidance}"


class ActivityValidationError(ValueError):
    def __init__(self, issues: tuple[ActivityValidationIssue, ...]) -> None:
        self.issues = issues
        super().__init__("\n".join(str(issue) for issue in issues))
