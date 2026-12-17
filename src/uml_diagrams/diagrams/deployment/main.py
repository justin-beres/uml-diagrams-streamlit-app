# /src/deployment/main.py

"""
Terminal shell call:

python -m streamlit run src/deployment/main.py

"""

from pathlib import Path

from uml_diagrams.diagrams.deployment.gui.streamlit.app import run_app

from uml_diagrams.diagrams.deployment.composition_root.compose_root_config import (
    DeploymentRuntimeConfiguration,
    load_runtime_config,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_load_tables import (
    build_app_load_tables
)

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentData
from uml_diagrams.diagrams.deployment.composition_root.compose_app_save_tables import (
    build_app_save_tables_controller,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    SaveTablesController,
)


def run_standalone_app(*, project_root: Path) -> None:
    runtime: DeploymentRuntimeConfiguration = (
        load_runtime_config(
            project_root=project_root,
        )
    )
    # --- BUILD APP

    load_data_app: DeploymentData = (
        build_app_load_tables(
            config=runtime.app_config,
        )
    )
    save_tables_controller: SaveTablesController = (
        build_app_save_tables_controller(config=runtime.app_config)
    )

    # --- RENDER APP

    run_app(
        project_root=project_root,
        config=runtime.app_config,
        load_tables_app=load_data_app,
        save_tables_controller=save_tables_controller,
        favicon_path_file=None,
        project_title=None,
    )


def main() -> None:
    project_root = Path(__file__).resolve().parents[4]
    run_standalone_app(project_root=project_root)


if __name__ == "__main__":
    main()
