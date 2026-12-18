from dataclasses import replace

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    SaveActivityTableRequest,
    SaveActivityTableResult,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityWriteError,
    InvalidActivityDraftError,
    InvalidPersistedActivityModelError,
)
from uml_diagrams.diagrams.activity.application.ports.activity_writer import (
    ActivityWriterPort,
)
from uml_diagrams.diagrams.activity.domain.validation import (
    validate_persistence_integrity,
)


_FIELD_BY_TABLE = {
    ActivityTableKind.ACTIVITIES: "activity",
    ActivityTableKind.PARTITIONS: "partitions",
    ActivityTableKind.NODES: "nodes",
    ActivityTableKind.EDGES: "edges",
    ActivityTableKind.CONTROL_NODE_PAIRS: "control_pairs",
}


class SaveActivityTableUseCase:
    def __init__(self, writer: ActivityWriterPort) -> None:
        self._writer = writer

    def execute(self, request: SaveActivityTableRequest) -> SaveActivityTableResult:
        if not isinstance(request.selected_table, ActivityTableKind):
            raise ValueError(f"Unknown activity table {request.selected_table!r}.")

        try:
            validate_persistence_integrity(request.draft_model)
        except ValueError as exc:
            raise InvalidActivityDraftError(exc) from exc

        field = _FIELD_BY_TABLE[request.selected_table]
        candidate = replace(
            request.persisted_model,
            **{field: getattr(request.draft_model, field)},
        )
        try:
            validate_persistence_integrity(candidate)
        except ValueError as exc:
            raise InvalidPersistedActivityModelError(exc) from exc

        try:
            self._writer.save_table(request.selected_table, request.draft_model)
        except ActivityWriteError:
            raise
        except OSError as exc:
            raise ActivityWriteError(
                f"Could not save activity table {request.selected_table.value}: {exc}"
            ) from exc
        return SaveActivityTableResult(
            selected_table=request.selected_table,
            persisted_model=candidate,
        )
