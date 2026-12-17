# /src/deployment/main.py

"""
Terminal shell call:

python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py

"""

from pathlib import Path

from uml_diagrams.diagrams.deployment.gui.streamlit.app import run_app

from uml_diagrams.diagrams.deployment.composition_root.compose_root_config import (
    DeploymentRuntimeConfiguration,
    load_runtime_config,
)
from uml_diagrams.composition_root.compose_deployment import (
    compose_deployment,
)


def run_standalone_app(*, project_root: Path) -> None:
    runtime: DeploymentRuntimeConfiguration = (
        load_runtime_config(
            project_root=project_root,
        )
    )
    dependencies = compose_deployment(config=runtime.app_config)
    load_data = dependencies.load_tables_controller.run_load_tables_use_case()

    # --- RENDER APP

    run_app(
        project_root=project_root,
        config=runtime.app_config,
        load_tables_app=load_data,
        save_tables_controller=dependencies.save_tables_controller,
        diagram_image_controller=dependencies.diagram_image_controller,
        favicon_path_file=None,
        project_title=None,
    )


def main() -> None:
    project_root = Path(__file__).resolve().parents[4]
    run_standalone_app(project_root=project_root)


if __name__ == "__main__":
    main()
