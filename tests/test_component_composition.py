from pathlib import Path

from uml_diagrams.composition_root.app_container import ComponentDependencies
from uml_diagrams.composition_root.compose_app import compose_app
from uml_diagrams.composition_root.compose_component import compose_component
from uml_diagrams.diagrams.component.infrastructure.config.component_config_loader import (
    load_component_config,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_component_tables import (
    ComponentCsvReader,
    ComponentCsvWriter,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_component_composition_constructs_dependencies_without_use_case_execution(
    monkeypatch,
) -> None:
    def unexpected_execution(*args, **kwargs):
        raise AssertionError("Composition must only construct component dependencies.")

    monkeypatch.setattr(ComponentCsvReader, "load", unexpected_execution)
    monkeypatch.setattr(ComponentCsvWriter, "save_table", unexpected_execution)
    monkeypatch.setattr(PlantUmlPngRenderer, "render", unexpected_execution)

    dependencies = compose_component(
        load_component_config(project_root=REPOSITORY_ROOT),
        PlantUmlPngRenderer(
            plantuml_jar_path=(REPOSITORY_ROOT / "resources" / "plantuml" / "plantuml-mit-1.2026.10.jar")
        ),
    )

    assert isinstance(dependencies, ComponentDependencies)
    assert dependencies.config.components_csv_path == (
        REPOSITORY_ROOT / "data" / "component" / "components.csv"
    )
    assert dependencies.load_tables_controller is not None
    assert dependencies.save_table_controller is not None
    assert dependencies.generate_diagram_controller is not None


def test_unified_composition_includes_component_dependencies_without_loading_data(
    monkeypatch,
) -> None:
    def unexpected_execution(*args, **kwargs):
        raise AssertionError("Unified composition must not execute component use cases.")

    monkeypatch.setattr(ComponentCsvReader, "load", unexpected_execution)
    monkeypatch.setattr(ComponentCsvWriter, "save_table", unexpected_execution)
    monkeypatch.setattr(PlantUmlPngRenderer, "render", unexpected_execution)

    container = compose_app(project_root=REPOSITORY_ROOT)

    assert isinstance(container.component, ComponentDependencies)
    assert container.deployment.generate_diagram_controller is not None
