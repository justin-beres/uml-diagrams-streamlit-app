from functools import partial
from pathlib import Path

from uml_diagrams.composition_root.app_container import ApplicationContainer
from uml_diagrams.composition_root.compose_component import compose_component
from uml_diagrams.composition_root.compose_deployment import compose_deployment
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)
from uml_diagrams.diagrams.deployment.composition_root.compose_root_config import (
    load_runtime_config,
)
from uml_diagrams.gui.streamlit.app import StreamlitApp
from uml_diagrams.gui.streamlit.pages import (
    activity_page,
    component_page,
    deployment_page,
    sequence_page,
    utility_tree_page,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config_loader import (
    load_component_config,
)


APP_TITLE = "Software Architecture Diagram Studio"
DEFAULT_PAGE_ID = "deployment-diagram"
FAVICON_RELATIVE_PATH = Path(
    "src/uml_diagrams/diagrams/deployment/gui/streamlit/static/favicon/favicon.ico"
)


def compose_app(*, project_root: Path) -> ApplicationContainer:
    runtime = load_runtime_config(project_root=project_root)
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=runtime.app_config.jar_file,
    )
    deployment = compose_deployment(config=runtime.app_config, renderer=renderer)
    component_config = load_component_config(
        project_root=project_root,
        config_path=runtime.settings.config_path,
    )
    component = compose_component(config=component_config, renderer=renderer)

    page_renderers = {
        "deployment-diagram": partial(
            deployment_page.render,
            dependencies=deployment,
        ),
        "component-diagram": partial(
            component_page.render,
            dependencies=component,
        ),
        "activity-diagram": activity_page.render,
        "sequence-diagram": sequence_page.render,
        "quality-attribute-utility-tree": utility_tree_page.render,
    }
    streamlit_app = StreamlitApp(
        app_name=APP_TITLE,
        page_icon=project_root / FAVICON_RELATIVE_PATH,
        default_page_id=DEFAULT_PAGE_ID,
        page_renderers=page_renderers,
    )
    return ApplicationContainer(
        streamlit_app=streamlit_app,
        deployment=deployment,
        component=component,
    )
