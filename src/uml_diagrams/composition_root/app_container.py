from dataclasses import dataclass

from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)
from uml_diagrams.diagrams.component.interface_adapters.component_controller import (
    GenerateComponentDiagramController,
    LoadComponentTablesController,
    SaveComponentTableController,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_diagram_image import (
    DeploymentDiagramImageController,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    GenerateScriptController,
    LoadTablesController,
    SaveTablesController,
)
from uml_diagrams.gui.streamlit.app import StreamlitApp


@dataclass(frozen=True, slots=True)
class DeploymentDependencies:
    config: AppConfig
    load_tables_controller: LoadTablesController
    save_tables_controller: SaveTablesController
    generate_script_controller: GenerateScriptController
    diagram_image_controller: DeploymentDiagramImageController


@dataclass(frozen=True, slots=True)
class ComponentDependencies:
    config: ComponentConfig
    load_tables_controller: LoadComponentTablesController
    save_table_controller: SaveComponentTableController
    generate_diagram_controller: GenerateComponentDiagramController


@dataclass(frozen=True, slots=True)
class ApplicationContainer:
    streamlit_app: StreamlitApp
    deployment: DeploymentDependencies
    component: ComponentDependencies
