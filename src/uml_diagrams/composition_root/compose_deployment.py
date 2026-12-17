from uml_diagrams.diagrams.deployment.composition_root.compose_app_diagram_image import (
    build_app_diagram_image_controller,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_load_tables import (
    build_app_load_tables_controller,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_puml_script import (
    build_app_generate_puml_script_controller,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_app_save_tables import (
    build_app_save_tables_controller,
)
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_models import (
    AppConfig,
)
from uml_diagrams.composition_root.app_container import DeploymentDependencies


def compose_deployment(config: AppConfig) -> DeploymentDependencies:
    """Build deployment dependencies without loading, saving, or rendering data."""
    load_tables_controller = build_app_load_tables_controller(config=config)
    save_tables_controller = build_app_save_tables_controller(config=config)
    generate_script_controller = build_app_generate_puml_script_controller()
    diagram_image_controller = build_app_diagram_image_controller(
        config=config,
        script_controller=generate_script_controller,
    )

    return DeploymentDependencies(
        config=config,
        load_tables_controller=load_tables_controller,
        save_tables_controller=save_tables_controller,
        generate_script_controller=generate_script_controller,
        diagram_image_controller=diagram_image_controller,
    )
