from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort
from uml_diagrams.diagrams.deployment.composition_root.compose_app_load_tables import (
    build_app_load_tables_controller,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_diagram import (
    build_app_generate_diagram_controller,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_save_tables import (
    build_app_save_tables_controller,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)
from uml_diagrams.composition_root.app_container import DeploymentDependencies


def compose_deployment(
    config: AppConfig,
    renderer: PlantUmlRendererPort,
) -> DeploymentDependencies:
    """Build deployment dependencies without loading, saving, or rendering data."""
    load_tables_controller = build_app_load_tables_controller(config=config)
    save_tables_controller = build_app_save_tables_controller(config=config)
    generate_diagram_controller = build_app_generate_diagram_controller(
        renderer=renderer
    )

    return DeploymentDependencies(
        config=config,
        load_tables_controller=load_tables_controller,
        save_tables_controller=save_tables_controller,
        generate_diagram_controller=generate_diagram_controller,
    )
