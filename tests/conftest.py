from __future__ import annotations

import importlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

from uml_diagrams.infrastructure.config.application_settings import (
    ApplicationSettings,
    load_application_settings,
)


TESTS_ROOT = Path(__file__).resolve().parent
REPOSITORY_ROOT = TESTS_ROOT.parent
FIXTURES_ROOT = TESTS_ROOT / "fixtures"


@dataclass(frozen=True)
class IsolatedApplicationData:
    root: Path
    deployment_directory: Path
    component_directory: Path
    activity_directory: Path
    settings: ApplicationSettings


@pytest.fixture
def deployment_fixture_directory() -> Path:
    """Stable deployment data, independent of the editable application CSVs."""
    return FIXTURES_ROOT / "deployment"


@pytest.fixture
def component_fixture_directory() -> Path:
    """Stable component data, independent of the editable application CSVs."""
    return FIXTURES_ROOT / "component"


@pytest.fixture
def activity_fixture_directory() -> Path:
    """Stable activity test data, independent of the editable application CSVs."""
    return FIXTURES_ROOT / "activity"


@pytest.fixture
def isolated_application_data(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> IsolatedApplicationData:
    """Copy test datasets to a per-test app root and redirect Streamlit composition."""
    deployment_directory = tmp_path / "data" / "deployment"
    component_directory = tmp_path / "data" / "component"
    activity_directory = tmp_path / "data" / "activity"
    deployment_directory.parent.mkdir(parents=True)
    shutil.copytree(FIXTURES_ROOT / "deployment", deployment_directory)
    shutil.copytree(FIXTURES_ROOT / "component", component_directory)
    shutil.copytree(FIXTURES_ROOT / "activity", activity_directory)
    (deployment_directory / "results").mkdir()

    config_path = tmp_path / "config" / "config.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps(
            {
                "deployment": {"data_directory": str(deployment_directory)},
                "component": {"data_directory": str(component_directory)},
                "activity": {"data_directory": str(activity_directory)},
                "plantuml": {
                    "jar_file": str(
                        REPOSITORY_ROOT
                        / "resources"
                        / "plantuml"
                        / "plantuml-mit-1.2026.10.jar"
                    )
                },
            }
        ),
        encoding="utf-8",
    )
    settings = load_application_settings(
        project_root=tmp_path,
        config_path=config_path,
    )

    def load_test_settings(**kwargs):
        return load_application_settings(
            project_root=tmp_path,
            config_path=config_path,
            include_component=kwargs.get("include_component", True),
            include_activity=kwargs.get("include_activity", True),
        )

    compose_app_module = importlib.import_module(
        "uml_diagrams.composition_root.compose_app"
    )
    deployment_main_module = importlib.import_module(
        "uml_diagrams.diagrams.deployment.main"
    )

    monkeypatch.setattr(
        compose_app_module,
        "load_application_settings",
        load_test_settings,
    )
    monkeypatch.setattr(
        deployment_main_module,
        "load_application_settings",
        load_test_settings,
    )

    return IsolatedApplicationData(
        root=tmp_path,
        deployment_directory=deployment_directory,
        component_directory=component_directory,
        activity_directory=activity_directory,
        settings=settings,
    )
