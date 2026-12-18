from __future__ import annotations

import json
from pathlib import Path

import pytest

from uml_diagrams.composition_root.app_container import ApplicationContainer
from uml_diagrams.composition_root.compose_app import compose_app
from uml_diagrams.diagrams.deployment.main import run_standalone_app
from uml_diagrams.infrastructure.config.application_settings import (
    ApplicationConfigurationError,
    ApplicationSettings,
    PlantUmlSettings,
    load_application_settings,
)
from uml_diagrams.diagrams.activity.infrastructure.config.activity_config import (
    ActivityConfig,
)


def _write_config(
    root: Path,
    *,
    deployment_directory: str | Path = "data/deployment",
    component_directory: str | Path | None = "data/component",
    activity_directory: str | Path | None = "data/activity",
    jar_file: str | Path = "resources/plantuml/custom.jar",
) -> Path:
    config_directory = root / "config"
    config_directory.mkdir(parents=True, exist_ok=True)
    value = {
        "deployment": {"data_directory": str(deployment_directory)},
        "plantuml": {"jar_file": str(jar_file)},
    }
    if component_directory is not None:
        value["component"] = {"data_directory": str(component_directory)}
    if activity_directory is not None:
        value["activity"] = {"data_directory": str(activity_directory)}
    path = config_directory / "config.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_loader_returns_typed_settings_and_preserves_config_file_values(
    tmp_path: Path,
) -> None:
    _write_config(tmp_path)

    settings = load_application_settings(project_root=tmp_path)

    assert isinstance(settings, ApplicationSettings)
    assert isinstance(settings.plantuml, PlantUmlSettings)
    assert isinstance(settings.activity, ActivityConfig)
    assert settings.project_root == tmp_path.resolve()
    assert settings.config_path == (tmp_path / "config" / "config.json").resolve()
    assert settings.deployment.data_directory == (
        tmp_path / "data" / "deployment"
    ).resolve()
    assert settings.deployment.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()
    assert settings.component is not None
    assert settings.component.components_csv_path == (
        tmp_path / "data" / "component" / "components.csv"
    ).resolve()
    assert settings.activity.data_directory == (tmp_path / "data" / "activity").resolve()
    # Resource availability is checked when used, not while composing settings.
    assert settings.plantuml.jar_path == (
        tmp_path / "resources" / "plantuml" / "custom.jar"
    ).resolve()
    assert not settings.plantuml.jar_path.exists()


def test_loader_resolves_relative_config_path_from_project_root_and_ignores_cwd(
    tmp_path: Path, monkeypatch
) -> None:
    _write_config(tmp_path)
    unrelated_directory = tmp_path / "unrelated"
    unrelated_directory.mkdir()
    monkeypatch.chdir(unrelated_directory)

    settings = load_application_settings(
        project_root=tmp_path,
        config_path=Path("config/config.json"),
    )

    assert settings.project_root == tmp_path.resolve()
    assert settings.deployment.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()
    assert settings.activity.data_directory == (tmp_path / "data" / "activity").resolve()


def test_loader_preserves_absolute_feature_and_jar_paths(tmp_path: Path) -> None:
    absolute_deployment = tmp_path / "absolute-deployment"
    absolute_component = tmp_path / "absolute-component"
    absolute_activity = tmp_path / "absolute-activity"
    absolute_jar = tmp_path / "external" / "plantuml.jar"
    _write_config(
        tmp_path,
        deployment_directory=absolute_deployment,
        component_directory=absolute_component,
        activity_directory=absolute_activity,
        jar_file=absolute_jar,
    )

    settings = load_application_settings(project_root=tmp_path)

    assert settings.deployment.data_directory == absolute_deployment.resolve()
    assert settings.component is not None
    assert settings.component.components_csv_path == (
        absolute_component / "components.csv"
    ).resolve()
    assert settings.activity.data_directory == absolute_activity.resolve()
    assert settings.plantuml.jar_path == absolute_jar.resolve()


def test_loader_accepts_an_absolute_configuration_file_path(tmp_path: Path) -> None:
    config_path = _write_config(tmp_path)

    settings = load_application_settings(
        project_root=tmp_path / "different-root",
        config_path=config_path.resolve(),
    )

    assert settings.config_path == config_path.resolve()
    assert settings.project_root == (tmp_path / "different-root").resolve()
    assert settings.deployment.data_directory == (
        tmp_path / "different-root" / "data" / "deployment"
    ).resolve()


def test_standalone_settings_allow_missing_component_section(tmp_path: Path) -> None:
    _write_config(
        tmp_path,
        component_directory=None,
        activity_directory=None,
    )

    settings = load_application_settings(
        project_root=tmp_path,
        include_component=False,
        include_activity=False,
    )

    assert settings.component is None
    assert settings.activity is None
    assert settings.deployment.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (None, "not found"),
        ("{broken", "Invalid JSON"),
        ("[]", "JSON object"),
        ('{"plantuml": {"jar_file": "x"}}', "deployment"),
        ('{"deployment": {"data_directory": "x"}}', "plantuml"),
        (
            '{"deployment": {"data_directory": "x"}, '
            '"plantuml": {"jar_file": "x"}, "component": []}',
            "component.*object",
        ),
        (
            '{"deployment": {"data_directory": "x"}, '
            '"plantuml": {"jar_file": "x"}, "activity": []}',
            "activity.*object",
        ),
    ],
)
def test_loader_reports_missing_or_malformed_configuration(
    tmp_path: Path, contents: str | None, message: str
) -> None:
    config_path = tmp_path / "config" / "config.json"
    config_path.parent.mkdir(parents=True)
    if contents is not None:
        config_path.write_text(contents, encoding="utf-8")

    with pytest.raises(ApplicationConfigurationError, match=message):
        load_application_settings(project_root=tmp_path)


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("deployment", "data_directory", ""),
        ("deployment", "data_directory", 7),
        ("deployment", "data_directory", None),
        ("plantuml", "jar_file", " "),
        ("plantuml", "jar_file", 3),
        ("component", "data_directory", ""),
        ("component", "data_directory", False),
        ("activity", "data_directory", ""),
        ("activity", "data_directory", None),
        ("activity", "data_directory", 42),
        ("activity", "data_directory", "   "),
    ],
)
def test_loader_rejects_empty_or_incorrectly_typed_path_values(
    tmp_path: Path,
    section: str,
    key: str,
    value: object,
) -> None:
    config_path = _write_config(tmp_path)
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw[section][key] = value
    config_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ApplicationConfigurationError, match=section):
        load_application_settings(project_root=tmp_path)


@pytest.mark.parametrize(
    ("section", "key"),
    (
        ("deployment", "data_directory"),
        ("plantuml", "jar_file"),
        ("component", "data_directory"),
        ("activity", "data_directory"),
    ),
)
def test_loader_rejects_missing_required_path_settings(
    tmp_path: Path,
    section: str,
    key: str,
) -> None:
    config_path = _write_config(tmp_path)
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw[section].pop(key)
    config_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ApplicationConfigurationError, match=section):
        load_application_settings(project_root=tmp_path)


def test_loader_rejects_invalid_path_syntax(tmp_path: Path) -> None:
    config_path = _write_config(tmp_path)
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw["deployment"]["data_directory"] = "bad\x00path"
    config_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ApplicationConfigurationError, match="deployment.data_directory"):
        load_application_settings(project_root=tmp_path)


def test_loader_reports_unreadable_configuration_without_echoing_values(
    tmp_path: Path, monkeypatch
) -> None:
    config_path = _write_config(tmp_path)
    original_read_text = Path.read_text

    def deny_read(path, *args, **kwargs):
        if path == config_path:
            raise PermissionError("secret-like detail")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", deny_read)
    with pytest.raises(ApplicationConfigurationError) as error:
        load_application_settings(project_root=tmp_path)
    assert "secret-like detail" not in str(error.value)
    assert str(config_path) in str(error.value)


def test_unified_composition_parses_once_injects_typed_settings_and_shared_renderer(
    tmp_path: Path, monkeypatch
) -> None:
    _write_config(tmp_path)
    import uml_diagrams.infrastructure.config.application_settings as settings_module

    calls = []
    parse_calls = []
    original_load = settings_module.load_application_settings
    original_json_loads = settings_module.json.loads

    def count_parse(text, *args, **kwargs):
        parse_calls.append(text)
        return original_json_loads(text, *args, **kwargs)

    def count_load(**kwargs):
        calls.append(kwargs)
        return original_load(**kwargs)

    monkeypatch.setattr(
        "uml_diagrams.composition_root.compose_app.load_application_settings",
        count_load,
    )
    monkeypatch.setattr(settings_module.json, "loads", count_parse)
    monkeypatch.setattr(
        "uml_diagrams.diagrams.deployment.infrastructure.config.app_config_loader.load_application_settings",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("Deployment composition must not reload config.")
        ),
    )
    monkeypatch.setattr(
        "uml_diagrams.diagrams.component.infrastructure.config.component_config_loader.load_application_settings",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("Component composition must not reload config.")
        ),
    )

    container = compose_app(project_root=tmp_path)

    assert isinstance(container, ApplicationContainer)
    assert len(calls) == 1
    assert len(parse_calls) == 1
    assert container.deployment.config.project_root == tmp_path.resolve()
    assert container.component.config.project_root == tmp_path.resolve()
    assert container.deployment.config.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()
    assert container.component.config.components_csv_path == (
        tmp_path / "data" / "component" / "components.csv"
    ).resolve()
    assert container.activity.config.data_directory == (
        tmp_path / "data" / "activity"
    ).resolve()
    assert (
        container.deployment.generate_diagram_controller._use_case._renderer
        is container.component.generate_diagram_controller._use_case._renderer
    )
    assert (
        container.deployment.generate_diagram_controller._use_case._renderer
        is container.activity.activity_controller._generate_use_case._renderer
    )


def test_unified_composition_requires_component_settings(tmp_path: Path) -> None:
    _write_config(tmp_path, component_directory=None)

    with pytest.raises(ApplicationConfigurationError, match="component.*unified"):
        compose_app(project_root=tmp_path)


def test_unified_composition_requires_activity_settings(tmp_path: Path) -> None:
    _write_config(tmp_path, activity_directory=None)

    with pytest.raises(ApplicationConfigurationError, match="activity.*unified"):
        compose_app(project_root=tmp_path)


def test_standalone_composition_uses_central_config_without_component_construction(
    tmp_path: Path, monkeypatch
) -> None:
    _write_config(tmp_path, component_directory=None)
    captured = {}

    def capture_run_app(**kwargs):
        captured.update(kwargs)

    monkeypatch.setattr(
        "uml_diagrams.diagrams.deployment.main.run_app", capture_run_app
    )

    run_standalone_app(project_root=tmp_path)

    assert captured["dependencies"].config.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()
    assert captured["project_root"] == tmp_path.resolve()
    assert captured["project_title"] is None


def test_standalone_deployment_ignores_unrelated_invalid_component_section(
    tmp_path: Path, monkeypatch
) -> None:
    config_path = _write_config(tmp_path)
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw["component"] = []
    config_path.write_text(json.dumps(raw), encoding="utf-8")
    captured = {}
    monkeypatch.setattr(
        "uml_diagrams.diagrams.deployment.main.run_app",
        lambda **kwargs: captured.update(kwargs),
    )

    run_standalone_app(project_root=tmp_path)

    assert captured["dependencies"].config.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()


def test_standalone_deployment_ignores_unrelated_invalid_activity_section(
    tmp_path: Path, monkeypatch
) -> None:
    config_path = _write_config(tmp_path)
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    raw["activity"] = []
    config_path.write_text(json.dumps(raw), encoding="utf-8")
    captured = {}
    monkeypatch.setattr(
        "uml_diagrams.diagrams.deployment.main.run_app",
        lambda **kwargs: captured.update(kwargs),
    )

    run_standalone_app(project_root=tmp_path)

    assert captured["dependencies"].config.nodes_csv_path == (
        tmp_path / "data" / "deployment" / "nodes.csv"
    ).resolve()


def test_activity_configuration_does_not_require_directory_or_csv_availability(
    tmp_path: Path,
) -> None:
    missing_directory = tmp_path / "not-created" / "activity"
    _write_config(tmp_path, activity_directory=missing_directory)

    settings = load_application_settings(project_root=tmp_path)

    assert settings.activity is not None
    assert settings.activity.data_directory == missing_directory.resolve()
    assert not missing_directory.exists()
