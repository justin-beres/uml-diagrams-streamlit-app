from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from uml_diagrams.composition_root.app_container import (
    ActivityDependencies,
    ApplicationContainer,
)
from uml_diagrams.composition_root.compose_activity import compose_activity
from uml_diagrams.composition_root.compose_app import compose_app
from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    GenerateActivityDiagramRequest,
    SaveActivityTableRequest,
)
from uml_diagrams.diagrams.activity.application.errors import ActivityReadError
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)
from uml_diagrams.diagrams.activity.infrastructure.config.activity_config import (
    ActivityConfig,
)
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
    ApplicationConfigurationError,
    load_application_settings,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
PLANTUML_JAR = ROOT / "resources" / "plantuml" / "plantuml-mit-1.2026.10.jar"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _write_config(root: Path, *, deployment: Path, component: Path, activity: Path) -> Path:
    config_path = root / "config" / "config.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(
            {
                "deployment": {"data_directory": str(deployment)},
                "component": {"data_directory": str(component)},
                "activity": {"data_directory": str(activity)},
                "plantuml": {"jar_file": str(PLANTUML_JAR)},
            }
        ),
        encoding="utf-8",
    )
    return config_path


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.glob("*.csv")
    }


def test_activity_factory_uses_supplied_config_and_renderer_without_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import uml_diagrams.diagrams.activity.application.services.plantuml_generator as generator_module

    data_directory = tmp_path / "not-created" / "activity"
    config = ActivityConfig(data_directory=data_directory)

    def unexpected_execution(*args, **kwargs):
        raise AssertionError("Activity composition must construct, not execute, dependencies.")

    monkeypatch.setattr(ActivityCsvReader, "load", unexpected_execution)
    monkeypatch.setattr(ActivityCsvWriter, "save_table", unexpected_execution)
    monkeypatch.setattr(ActivityPlantUmlSourceGenerator, "generate", unexpected_execution)
    monkeypatch.setattr(PlantUmlPngRenderer, "render", unexpected_execution)
    renderer = object()

    dependencies = compose_activity(config, renderer)

    assert isinstance(dependencies, ActivityDependencies)
    assert isinstance(dependencies.activity_controller, ActivityController)
    controller = dependencies.activity_controller
    assert controller._load_use_case._reader._data_directory == data_directory
    assert controller._save_use_case._writer._data_directory == data_directory
    assert controller._generate_use_case._renderer is renderer
    assert not data_directory.exists()
    assert generator_module.ActivityPlantUmlSourceGenerator is ActivityPlantUmlSourceGenerator


def test_unified_composition_constructs_one_renderer_shared_by_three_features(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deployment = tmp_path / "data" / "deployment"
    component = tmp_path / "data" / "component"
    activity = tmp_path / "data" / "activity"
    config_path = _write_config(
        tmp_path,
        deployment=deployment,
        component=component,
        activity=activity,
    )
    import uml_diagrams.composition_root.compose_app as compose_module

    constructed = []
    renderer_type = compose_module.PlantUmlPngRenderer

    def construct_renderer(**kwargs):
        renderer = renderer_type(**kwargs)
        constructed.append(renderer)
        return renderer

    monkeypatch.setattr(compose_module, "PlantUmlPngRenderer", construct_renderer)
    container = compose_app(project_root=tmp_path, config_path=config_path)

    assert isinstance(container, ApplicationContainer)
    assert isinstance(container.activity, ActivityDependencies)
    assert isinstance(container.activity.activity_controller, ActivityController)
    assert len(constructed) == 1
    shared = constructed[0]
    assert container.deployment.generate_diagram_controller._use_case._renderer is shared
    assert container.component.generate_diagram_controller._use_case._renderer is shared
    assert container.activity.activity_controller._generate_use_case._renderer is shared
    assert not deployment.exists()
    assert not component.exists()
    assert not activity.exists()


def test_unified_production_composition_load_save_and_generate_use_configured_activity(
    tmp_path: Path,
) -> None:
    deployment = shutil.copytree(FIXTURES / "deployment", tmp_path / "data" / "deployment")
    component = shutil.copytree(FIXTURES / "component", tmp_path / "data" / "component")
    activity = shutil.copytree(FIXTURES / "activity", tmp_path / "data" / "activity")
    config_path = _write_config(
        tmp_path,
        deployment=deployment,
        component=component,
        activity=activity,
    )
    activity_before = _hashes(activity)

    container = compose_app(project_root=tmp_path, config_path=config_path)

    assert isinstance(container, ApplicationContainer)
    assert container.activity.config.data_directory == activity.resolve()
    assert _hashes(activity) == activity_before
    loaded = container.activity.activity_controller.load()
    assert loaded.activity.name == "Process Request"
    assert _hashes(activity) == activity_before

    generated = container.activity.activity_controller.generate(
        GenerateActivityDiagramRequest(loaded)
    )
    assert generated.plantuml_source.startswith("@startuml\ntitle Process Request")
    assert generated.png_bytes.startswith(PNG_SIGNATURE)
    assert len(generated.png_bytes) > 500
    assert _hashes(activity) == activity_before
    assert not list(activity.glob("*.puml"))
    assert not list(activity.glob("*.png"))

    draft = replace(loaded, activity=replace(loaded.activity, description="Configured save"))
    saved = container.activity.activity_controller.save_table(
        SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, draft, loaded)
    )
    assert saved.persisted_model.activity.description == "Configured save"
    after_save = _hashes(activity)
    assert after_save["activities.csv"] != activity_before["activities.csv"]
    for filename in activity_before.keys() - {"activities.csv"}:
        assert after_save[filename] == activity_before[filename]


def test_missing_activity_data_is_not_checked_until_explicit_load(tmp_path: Path) -> None:
    deployment = tmp_path / "data" / "deployment"
    component = tmp_path / "data" / "component"
    activity = tmp_path / "missing" / "activity"
    config_path = _write_config(
        tmp_path,
        deployment=deployment,
        component=component,
        activity=activity,
    )
    settings = load_application_settings(project_root=tmp_path, config_path=config_path)
    assert settings.activity is not None
    assert not activity.exists()

    container = compose_app(project_root=tmp_path, config_path=config_path)
    assert not activity.exists()
    with pytest.raises(ActivityReadError, match="activities.csv"):
        container.activity.activity_controller.load()


def test_unified_composition_rejects_malformed_activity_settings_before_renderer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_path = _write_config(
        tmp_path,
        deployment=tmp_path / "deployment",
        component=tmp_path / "component",
        activity=tmp_path / "activity",
    )
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw["activity"] = {"data_directory": "  "}
    config_path.write_text(json.dumps(raw), encoding="utf-8")
    import uml_diagrams.composition_root.compose_app as compose_module

    def unexpected_renderer(**kwargs):
        raise AssertionError("Invalid configuration must fail before renderer construction.")

    monkeypatch.setattr(compose_module, "PlantUmlPngRenderer", unexpected_renderer)
    with pytest.raises(ApplicationConfigurationError, match="activity.data_directory"):
        compose_app(project_root=tmp_path, config_path=config_path)


def test_two_unified_compositions_resolve_independent_activity_paths(tmp_path: Path) -> None:
    first_root = tmp_path / "first"
    second_root = tmp_path / "second"
    (first_root / "data").mkdir(parents=True)
    (second_root / "data").mkdir(parents=True)
    first_activity = shutil.copytree(FIXTURES / "activity", first_root / "data" / "activity")
    second_activity = shutil.copytree(FIXTURES / "activity", second_root / "data" / "activity")
    (second_activity / "activities.csv").write_text(
        "id,name,description\nsecond,Second Activity,independent\n", encoding="utf-8"
    )
    first_config = _write_config(
        first_root,
        deployment=first_root / "data" / "deployment",
        component=first_root / "data" / "component",
        activity=first_activity,
    )
    second_config = _write_config(
        second_root,
        deployment=second_root / "data" / "deployment",
        component=second_root / "data" / "component",
        activity=second_activity,
    )

    first = compose_app(project_root=first_root, config_path=first_config)
    second = compose_app(project_root=second_root, config_path=second_config)

    assert first.activity.activity_controller.load().activity.name == "Process Request"
    assert second.activity.activity_controller.load().activity.name == "Second Activity"
    assert first.activity.config.data_directory != second.activity.config.data_directory
    assert first.deployment.generate_diagram_controller._use_case._renderer is not second.deployment.generate_diagram_controller._use_case._renderer
