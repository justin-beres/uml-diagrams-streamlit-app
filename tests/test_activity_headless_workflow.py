from __future__ import annotations

import hashlib
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRenderingError
from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    GenerateActivityDiagramRequest,
    SaveActivityTableRequest,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityPlantUmlCompatibilityError,
    ActivityRenderingError,
    InvalidPersistedActivityModelError,
)
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)
from uml_diagrams.diagrams.activity.application.use_cases.generate_activity_diagram_use_case import (
    GenerateActivityDiagramUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.load_activity_use_case import (
    LoadActivityUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.save_activity_table_use_case import (
    SaveActivityTableUseCase,
)
from uml_diagrams.diagrams.activity.domain.entities import (
    Activity,
    ActivityDiagram,
    ActivityNode,
    ActivityPartition,
)
from uml_diagrams.diagrams.activity.domain.enums import ActivityNodeKind as Kind
from uml_diagrams.diagrams.activity.domain.validation_errors import ActivityValidationError
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)
from uml_diagrams.diagrams.activity.interface_adapters.activity_controller import (
    ActivityController,
)
from uml_diagrams.infrastructure.config.application_settings import (
    load_application_settings,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "activity"
SAMPLE = ROOT / "data" / "activity"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class RecordingRenderer:
    def __init__(self, result: bytes = b"renderer-png", error: Exception | None = None):
        self.result = result
        self.error = error
        self.sources: list[str] = []

    def render(self, source: str) -> bytes:
        self.sources.append(source)
        if self.error:
            raise self.error
        return self.result


def _controller(directory: Path, renderer=None) -> ActivityController:
    if renderer is None:
        settings = load_application_settings(project_root=ROOT)
        renderer = PlantUmlPngRenderer(plantuml_jar_path=settings.plantuml.jar_path)
    return ActivityController(
        LoadActivityUseCase(ActivityCsvReader(directory)),
        SaveActivityTableUseCase(ActivityCsvWriter(directory)),
        GenerateActivityDiagramUseCase(ActivityPlantUmlSourceGenerator(), renderer),
    )


def _copy(source: Path, target: Path) -> Path:
    return shutil.copytree(source, target)


def _hashes(directory: Path) -> dict[str, str]:
    return {
        file.name: hashlib.sha256(file.read_bytes()).hexdigest()
        for file in directory.glob("*.csv")
    }


@pytest.mark.parametrize("dataset", ["sample", "fixture"])
def test_controller_loads_and_renders_persisted_datasets(dataset: str, tmp_path: Path) -> None:
    source = SAMPLE if dataset == "sample" else FIXTURE
    data = _copy(source, tmp_path / dataset)
    controller = _controller(data)
    before = _hashes(data)

    model = controller.load()
    result = controller.generate(GenerateActivityDiagramRequest(model))

    after = _hashes(data)
    assert after == before
    assert result.plantuml_source.startswith("@startuml")
    assert result.plantuml_source.endswith("@enduml")
    assert result.png_bytes.startswith(PNG_SIGNATURE)
    assert len(result.png_bytes) > 500
    if dataset == "sample":
        assert result.plantuml_source.count("stop") == 2
        assert "endif" in result.plantuml_source
        assert "merge" not in result.plantuml_source.lower()
    else:
        assert "fork" in result.plantuml_source
        assert "end fork" in result.plantuml_source
        assert "endif" in result.plantuml_source


def test_generate_unsaved_draft_without_saving_or_reloading(tmp_path: Path) -> None:
    data = _copy(FIXTURE, tmp_path / "data")
    controller = _controller(data, RecordingRenderer())
    persisted = controller.load()
    draft = replace(
        persisted,
        nodes=tuple(
            replace(node, label="Uncommitted screen edit") if node.id == "receive" else node
            for node in persisted.nodes
        ),
    )
    before = _hashes(data)

    result = controller.generate(GenerateActivityDiagramRequest(draft))

    assert ":Uncommitted screen edit;" in result.plantuml_source
    assert _hashes(data) == before
    assert next(node for node in controller.load().nodes if node.id == "receive").label == "Receive request"


def test_save_one_table_then_generate_complete_current_draft(tmp_path: Path) -> None:
    data = _copy(FIXTURE, tmp_path / "data")
    renderer = RecordingRenderer()
    controller = _controller(data, renderer)
    persisted = controller.load()
    draft = replace(
        persisted,
        activity=replace(persisted.activity, description="Saved metadata"),
        nodes=tuple(
            replace(node, label="Unsaved label change") if node.id == "receive" else node
            for node in persisted.nodes
        ),
    )
    result = controller.save_table(
        SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, draft, persisted)
    )
    assert result.persisted_model.activity.description == "Saved metadata"
    assert result.persisted_model.nodes == persisted.nodes
    assert renderer.sources == []

    generation = controller.generate(GenerateActivityDiagramRequest(draft))
    assert ":Unsaved label change;" in generation.plantuml_source
    assert renderer.sources == [generation.plantuml_source]
    reloaded = controller.load()
    assert reloaded.activity.description == "Saved metadata"
    assert next(node for node in reloaded.nodes if node.id == "receive").label == "Receive request"


def test_headless_sequential_partition_then_node_save(tmp_path: Path) -> None:
    data = _copy(FIXTURE, tmp_path / "data")
    controller = _controller(data, RecordingRenderer())
    persisted = controller.load()
    draft = replace(
        persisted,
        partitions=persisted.partitions + (ActivityPartition("new-lane", "New Lane", 40),),
        nodes=persisted.nodes + (ActivityNode("new-action", Kind.ACTION, "New task", "new-lane"),),
    )
    with pytest.raises(InvalidPersistedActivityModelError):
        controller.save_table(SaveActivityTableRequest(ActivityTableKind.NODES, draft, persisted))
    partitions_result = controller.save_table(
        SaveActivityTableRequest(ActivityTableKind.PARTITIONS, draft, persisted)
    )
    nodes_result = controller.save_table(
        SaveActivityTableRequest(
            ActivityTableKind.NODES, draft, partitions_result.persisted_model
        )
    )
    assert controller.load() == nodes_result.persisted_model
    assert any(node.id == "new-action" for node in nodes_result.persisted_model.nodes)


def test_incomplete_activity_can_be_saved_then_generation_is_rejected_without_render(
    tmp_path: Path,
) -> None:
    data = tmp_path / "empty-activity"
    data.mkdir()
    empty = ActivityDiagram(Activity("incomplete", "Incomplete"))
    writer = ActivityCsvWriter(data)
    for table in ActivityTableKind:
        writer.save_table(table, empty)
    renderer = RecordingRenderer()
    controller = _controller(data, renderer)
    persisted = controller.load()
    draft = replace(
        persisted,
        nodes=(ActivityNode("loose", Kind.ACTION, "Unconnected action"),),
    )
    saved = controller.save_table(
        SaveActivityTableRequest(ActivityTableKind.NODES, draft, persisted)
    )
    before_generation = _hashes(data)
    with pytest.raises(ActivityValidationError):
        controller.generate(GenerateActivityDiagramRequest(draft))
    assert renderer.sources == []
    assert _hashes(data) == before_generation
    assert saved.persisted_model.nodes == draft.nodes


def test_plantuml_compatibility_failure_precedes_renderer_and_writes(tmp_path: Path) -> None:
    data = _copy(FIXTURE, tmp_path / "data")
    renderer = RecordingRenderer()
    controller = _controller(data, renderer)
    model = controller.load()
    mixed = replace(
        model,
        nodes=tuple(
            replace(node, partition_id=None) if node.id == "receive" else node
            for node in model.nodes
        ),
    )
    before = _hashes(data)
    with pytest.raises(ActivityPlantUmlCompatibilityError):
        controller.generate(GenerateActivityDiagramRequest(mixed))
    assert renderer.sources == []
    assert _hashes(data) == before


def test_renderer_failure_through_controller_does_not_change_csv_files(
    tmp_path: Path,
) -> None:
    data = _copy(FIXTURE, tmp_path / "data")
    controller = _controller(
        data,
        RecordingRenderer(error=PlantUmlRenderingError("simulated PlantUML failure")),
    )
    model = controller.load()
    before = _hashes(data)
    with pytest.raises(ActivityRenderingError, match="simulated PlantUML failure"):
        controller.generate(GenerateActivityDiagramRequest(model))
    assert _hashes(data) == before


def test_repeated_generation_through_controller_is_deterministic_and_stateless(
    tmp_path: Path,
) -> None:
    data = _copy(FIXTURE, tmp_path / "data")

    class SequentialRenderer:
        def __init__(self):
            self.calls = 0

        def render(self, source: str) -> bytes:
            self.calls += 1
            return f"controller-png-{self.calls}".encode()

    controller = _controller(data, SequentialRenderer())
    model = controller.load()
    first = controller.generate(GenerateActivityDiagramRequest(model))
    second = controller.generate(GenerateActivityDiagramRequest(model))
    assert first.plantuml_source == second.plantuml_source
    assert first.png_bytes == b"controller-png-1"
    assert second.png_bytes == b"controller-png-2"


def test_two_headless_controllers_use_independent_datasets(tmp_path: Path) -> None:
    first_dir = _copy(FIXTURE, tmp_path / "first")
    second_dir = _copy(SAMPLE, tmp_path / "second")
    first = _controller(first_dir, RecordingRenderer(b"first-png"))
    second = _controller(second_dir, RecordingRenderer(b"second-png"))
    first_model = first.load()
    second_model = second.load()
    assert first_model.activity.name == "Process Request"
    assert second_model.activity.name == "Authenticate User"

    revised = replace(first_model, activity=replace(first_model.activity, name="First Only"))
    first.save_table(
        SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, revised, first_model)
    )
    assert first.load().activity.name == "First Only"
    assert second.load().activity.name == "Authenticate User"
    second_result = second.generate(GenerateActivityDiagramRequest(second_model))
    assert second_result.png_bytes == b"second-png"
    assert "Authenticate User" in second_result.plantuml_source
