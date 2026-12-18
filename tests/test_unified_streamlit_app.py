from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

import uml_diagrams.gui.streamlit.app as streamlit_app_module
import uml_diagrams.gui.streamlit.routing.router as router_module
from uml_diagrams.composition_root.app_container import ApplicationContainer
from uml_diagrams.composition_root.compose_app import APP_TITLE, compose_app
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from uml_diagrams.diagrams.deployment.infrastructure.services.read_csv_files import (
    DeploymentCsvReader,
)
from uml_diagrams.diagrams.deployment.infrastructure.services.write_csv_files import (
    DeploymentCsvWriter,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)
from uml_diagrams.gui.streamlit.pages import (
    activity_page,
    component_page,
    deployment_page,
    sequence_page,
    utility_tree_page,
)
from uml_diagrams.gui.streamlit.routing.router import DEFAULT_PAGE_ID, PAGE_SPECS


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_composition_returns_typed_container_without_executing_use_cases(
    monkeypatch,
) -> None:
    def unexpected_execution(*args, **kwargs):
        raise AssertionError("Composition must only construct dependencies.")

    monkeypatch.setattr(DeploymentCsvReader, "load", unexpected_execution)
    monkeypatch.setattr(DeploymentCsvWriter, "save_table", unexpected_execution)
    monkeypatch.setattr(
        GenerateDeploymentPlantUmlService,
        "generate",
        staticmethod(unexpected_execution),
    )
    monkeypatch.setattr(PlantUmlPngRenderer, "render", unexpected_execution)

    container = compose_app(project_root=REPOSITORY_ROOT)

    assert isinstance(container, ApplicationContainer)
    assert container.deployment.config.nodes_csv_path == (
        REPOSITORY_ROOT / "data" / "deployment" / "nodes.csv"
    )
    assert container.deployment.load_tables_controller is not None
    assert container.deployment.save_tables_controller is not None
    assert container.deployment.generate_diagram_controller is not None
    assert (
        container.deployment.generate_diagram_controller._use_case._renderer
        is container.component.generate_diagram_controller._use_case._renderer
    )
    assert container.deployment.generate_diagram_controller is not None


def test_streamlit_app_configures_metadata_and_routes_pages(monkeypatch) -> None:
    renderer = lambda: None
    page_renderers = {page_id: renderer for page_id, _ in PAGE_SPECS}
    calls = {}
    monkeypatch.setattr(
        streamlit_app_module.st,
        "set_page_config",
        lambda **kwargs: calls.update(page_config=kwargs),
    )
    monkeypatch.setattr(
        streamlit_app_module,
        "run_router",
        lambda **kwargs: calls.update(router=kwargs),
    )
    icon_path = REPOSITORY_ROOT / "test-icon.ico"
    app = streamlit_app_module.StreamlitApp(
        app_name=APP_TITLE,
        page_icon=icon_path,
        page_renderers=page_renderers,
    )

    app.run()

    assert calls["page_config"] == {
        "page_title": "Software Architecture Diagram Studio",
        "page_icon": icon_path,
        "layout": "wide",
        "initial_sidebar_state": "expanded",
    }
    assert calls["router"]["default_page_id"] == DEFAULT_PAGE_ID
    assert calls["router"]["page_renderers"] == page_renderers


def test_router_registers_five_stable_pages_and_defaults_to_deployment(
    monkeypatch,
) -> None:
    page_renderers = {page_id: (lambda: None) for page_id, _ in PAGE_SPECS}
    registered_pages = []
    selected_page_runs = []

    def fake_page(renderer, **kwargs):
        page = SimpleNamespace(renderer=renderer, **kwargs)
        registered_pages.append(page)
        return page

    def fake_navigation(pages, *, position):
        assert position == "sidebar"
        assert pages == registered_pages
        return SimpleNamespace(run=lambda: selected_page_runs.append(True))

    monkeypatch.setattr(router_module.st, "Page", fake_page)
    monkeypatch.setattr(router_module.st, "navigation", fake_navigation)
    monkeypatch.setattr(router_module.st, "markdown", lambda *args, **kwargs: None)

    router_module.run_router(page_renderers=page_renderers)

    assert [(page.url_path, page.title) for page in registered_pages] == list(PAGE_SPECS)
    assert [page.url_path for page in registered_pages if page.default] == [
        "deployment-diagram"
    ]
    assert len(selected_page_runs) == 1


@pytest.mark.parametrize(
    ("render", "title", "message"),
    (
        (activity_page.render, "Activity Diagram", "under development"),
        (sequence_page.render, "Sequence Diagram", "under development"),
        (
            utility_tree_page.render,
            "Quality Attribute Utility Tree",
            "under development",
        ),
    ),
)
def test_each_placeholder_page_renders_in_streamlit(
    render,
    title: str,
    message: str,
    tmp_path: Path,
) -> None:
    launcher = tmp_path / "page_test.py"
    launcher.write_text(
        f"from {render.__module__} import render\nrender()\n",
        encoding="utf-8",
    )
    app = AppTest.from_file(str(launcher), default_timeout=20).run()

    assert len(app.exception) == 0, [exception.message for exception in app.exception]
    assert app.title[0].value == title
    assert message in app.info[0].value


def test_unified_entry_point_runs_integrated_deployment_page(
    isolated_application_data,
) -> None:
    app = AppTest.from_file(
        str(REPOSITORY_ROOT / "src" / "main" / "main.py"),
        default_timeout=20,
    ).run()

    assert len(app.exception) == 0, [exception.message for exception in app.exception]
    assert app.title[0].value == "Deployment Diagram"
    assert len(app.expander) == 8
    assert len(app.data_editor) == 8
    assert sum(button.label == "Save Changes" for button in app.button) == 8


def test_legacy_pca_gui_cleanup_remains_in_place() -> None:
    screens = REPOSITORY_ROOT / "src" / "uml_diagrams" / "gui" / "streamlit" / "screens"

    assert not (screens / "tbd").exists()
    assert not (screens / "session_state_keys.py").exists()
    assert (screens / "screens_shared.py").is_file()
