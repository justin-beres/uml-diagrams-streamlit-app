from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    GenerateActivityDiagramRequest,
    GenerateActivityDiagramResult,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityPlantUmlCompatibilityError,
    ActivityRenderingError,
)
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)
from uml_diagrams.diagrams.activity.application.use_cases.generate_activity_diagram_use_case import (
    GenerateActivityDiagramUseCase,
)
from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRenderingError
from uml_diagrams.diagrams.activity.domain.entities import Activity, ActivityDiagram
from uml_diagrams.diagrams.activity.domain.validation import validate_generation_readiness
from uml_diagrams.diagrams.activity.domain.validation_errors import ActivityValidationError
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "activity"


class RecordingRenderer:
    def __init__(self, result: bytes = b"png-result", error: Exception | None = None):
        self.result = result
        self.error = error
        self.sources: list[str] = []

    def render(self, source: str) -> bytes:
        self.sources.append(source)
        if self.error is not None:
            raise self.error
        return self.result


def _fixture_model():
    return ActivityCsvReader(FIXTURE).load()


def test_generation_use_case_returns_matching_source_and_png() -> None:
    model = _fixture_model()
    renderer = RecordingRenderer(b"specific-png-bytes")
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)

    result = use_case.execute(GenerateActivityDiagramRequest(model))

    assert result.plantuml_source.startswith("@startuml\ntitle Process Request")
    assert renderer.sources == [result.plantuml_source]
    assert result.png_bytes == b"specific-png-bytes"
    assert len(renderer.sources) == 1
    with pytest.raises(FrozenInstanceError):
        result.png_bytes = b"changed"  # type: ignore[misc]


def test_generation_uses_unsaved_draft_without_mutating_original() -> None:
    persisted = _fixture_model()
    draft = replace(
        persisted,
        nodes=tuple(
            replace(node, label="Unsaved request label") if node.id == "receive" else node
            for node in persisted.nodes
        ),
    )
    renderer = RecordingRenderer()
    result = GenerateActivityDiagramUseCase(
        ActivityPlantUmlSourceGenerator(), renderer
    ).execute(GenerateActivityDiagramRequest(draft))
    assert ":Unsaved request label;" in result.plantuml_source
    assert ":Receive request;" not in result.plantuml_source
    assert next(node for node in persisted.nodes if node.id == "receive").label == "Receive request"


@pytest.mark.parametrize(
    "model",
    [
        ActivityDiagram(Activity("incomplete", "Incomplete")),
        ActivityDiagram(Activity("invalid", "Invalid")),
    ],
)
def test_generation_validation_failure_does_not_invoke_renderer(model) -> None:
    renderer = RecordingRenderer()
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)
    with pytest.raises(ActivityValidationError):
        use_case.execute(GenerateActivityDiagramRequest(model))
    assert renderer.sources == []


def test_plantuml_compatibility_failure_is_distinct_and_structured() -> None:
    model = _fixture_model()
    mixed = replace(
        model,
        nodes=tuple(
            replace(node, partition_id=None) if node.id == "receive" else node
            for node in model.nodes
        ),
    )
    validate_generation_readiness(mixed)
    renderer = RecordingRenderer()
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)
    with pytest.raises(ActivityPlantUmlCompatibilityError) as error:
        use_case.execute(GenerateActivityDiagramRequest(mixed))
    assert error.value.issues
    assert error.value.issues[0].rule_id == "ACT-GEN-PARTITION-MIXED"
    assert renderer.sources == []


def test_renderer_failure_is_translated_with_original_cause() -> None:
    failure = PlantUmlRenderingError("renderer unavailable")
    renderer = RecordingRenderer(error=failure)
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)
    with pytest.raises(ActivityRenderingError, match="renderer unavailable") as error:
        use_case.execute(GenerateActivityDiagramRequest(_fixture_model()))
    assert error.value.__cause__ is failure
    assert len(renderer.sources) == 1


@pytest.mark.parametrize(
    "failure",
    [TypeError("bad renderer result"), AttributeError("missing method")],
)
def test_unexpected_renderer_failure_is_not_translated(failure: Exception) -> None:
    renderer = RecordingRenderer(error=failure)
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)

    with pytest.raises(type(failure)) as error:
        use_case.execute(GenerateActivityDiagramRequest(_fixture_model()))

    assert error.value is failure
    assert len(renderer.sources) == 1


def test_repeated_generation_is_source_deterministic_and_results_are_per_call() -> None:
    model = _fixture_model()

    class SequentialRenderer:
        def __init__(self):
            self.calls = 0

        def render(self, source: str) -> bytes:
            self.calls += 1
            return f"png-{self.calls}".encode()

    renderer = SequentialRenderer()
    use_case = GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer)
    first = use_case.execute(GenerateActivityDiagramRequest(model))
    second = use_case.execute(GenerateActivityDiagramRequest(model))
    assert first.plantuml_source == second.plantuml_source
    assert first.png_bytes == b"png-1"
    assert second.png_bytes == b"png-2"
    assert first.png_bytes != second.png_bytes


def test_generation_request_and_result_are_feature_specific_immutable_contracts() -> None:
    model = _fixture_model()
    request = GenerateActivityDiagramRequest(model)
    result = GenerateActivityDiagramResult("@startuml\n@enduml", b"png")
    assert request.model is model
    assert result.plantuml_source.startswith("@startuml")
    assert result.png_bytes == b"png"
    assert not hasattr(request, "output_directory")
    assert not hasattr(result, "filename")
    with pytest.raises(FrozenInstanceError):
        request.model = ActivityDiagram(Activity("other", "Other"))  # type: ignore[misc]
