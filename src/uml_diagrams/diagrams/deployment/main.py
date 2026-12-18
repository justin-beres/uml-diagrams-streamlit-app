# /src/deployment/main.py

"""
Terminal shell call:

python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py

"""

from pathlib import Path

from uml_diagrams.diagrams.deployment.gui.streamlit.app import run_app

from uml_diagrams.infrastructure.config.application_settings import (
    load_application_settings,
)
from uml_diagrams.composition_root.compose_deployment import (
    compose_deployment,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


def run_standalone_app(*, project_root: Path) -> None:
    settings = load_application_settings(
        project_root=project_root,
        include_component=False,
        include_activity=False,
    )
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=settings.plantuml.jar_path,
    )
    dependencies = compose_deployment(
        config=settings.deployment,
        renderer=renderer,
    )

    run_app(
        project_root=settings.project_root,
        dependencies=dependencies,
        project_title=None,
        favicon_path_file=None,
    )


def main() -> None:
    project_root = Path(__file__).resolve().parents[4]
    run_standalone_app(project_root=project_root)


if __name__ == "__main__":
    main()
