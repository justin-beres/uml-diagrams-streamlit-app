# /src/deployment/main.py

"""
Terminal shell call:

python -m streamlit run src/deployment/main.py

"""

from pathlib import Path

import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.deployment.gui.streamlit.app import run_app

from src.deployment.composition_root.compose_root_config import (
    DeploymentRuntimeConfiguration,
    load_runtime_config,
)
from src.deployment.composition_root.compose_app_load_tables import (
    build_app_load_tables
)

from src.deployment.application.deployment_diagram_dtos import DeploymentData
from src.deployment.composition_root.compose_app_save_tables import (
    build_app_save_tables_controller,
)
from src.deployment.interface_adapters.deployment_controller import (
    SaveTablesController,
)


def main():
    runtime: DeploymentRuntimeConfiguration = (
        load_runtime_config(
            project_root=PROJECT_ROOT,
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
        project_root=PROJECT_ROOT,
        config=runtime.app_config,
        load_tables_app=load_data_app,
        save_tables_controller=save_tables_controller,
        favicon_path_file=None,
        project_title=None,
    )


if __name__ == "__main__":
    main()
