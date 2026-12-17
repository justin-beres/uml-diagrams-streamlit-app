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

    run_app(
        project_root=project_root,
        dependencies=dependencies,
        project_title=None,
        favicon_path_file=None,
    )


def main() -> None:
    project_root = Path(__file__).resolve().parents[4]
    run_standalone_app(project_root=project_root)


if __name__ == "__main__":
    main()
