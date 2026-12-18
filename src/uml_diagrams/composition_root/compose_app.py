from functools import partial
from pathlib import Path

from uml_diagrams.composition_root.app_container import ApplicationContainer
from uml_diagrams.composition_root.compose_activity import compose_activity
from uml_diagrams.composition_root.compose_component import compose_component
from uml_diagrams.composition_root.compose_deployment import compose_deployment
from uml_diagrams.infrastructure.config.application_settings import (
    ApplicationConfigurationError,
    load_application_settings,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)
from uml_diagrams.gui.streamlit.app import StreamlitApp
from uml_diagrams.gui.streamlit.pages import (
    activity_page,
    component_page,
    deployment_page,
    sequence_page,
    utility_tree_page,
)


APP_TITLE = "Software Architecture Diagram Studio"
DEFAULT_PAGE_ID = "deployment-diagram"
FAVICON_RELATIVE_PATH = Path(
    "src/uml_diagrams/diagrams/deployment/gui/streamlit/static/favicon/favicon.ico"
)


def compose_app(
    *,
    project_root: Path,
    config_path: Path | None = None,
) -> ApplicationContainer:
    settings = load_application_settings(
        project_root=project_root,
        config_path=config_path,
    )
    if settings.component is None:
        raise ApplicationConfigurationError(
            "Configuration section 'component' is required for the unified application."
        )
    if settings.activity is None:
        raise ApplicationConfigurationError(
            "Configuration section 'activity' is required for the unified application."
        )
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=settings.plantuml.jar_path,
    )
    deployment = compose_deployment(
        config=settings.deployment,
        renderer=renderer,
    )
    component = compose_component(config=settings.component, renderer=renderer)
    activity = compose_activity(config=settings.activity, renderer=renderer)

    page_renderers = {
        "deployment-diagram": partial(
            deployment_page.render,
            dependencies=deployment,
        ),
        "component-diagram": partial(
            component_page.render,
            dependencies=component,
        ),
        "activity-diagram": partial(
            activity_page.render,
            controller=activity.activity_controller,
        ),
        "sequence-diagram": sequence_page.render,
        "quality-attribute-utility-tree": utility_tree_page.render,
    }
    streamlit_app = StreamlitApp(
        app_name=APP_TITLE,
        page_icon=settings.project_root / FAVICON_RELATIVE_PATH,
        default_page_id=DEFAULT_PAGE_ID,
        page_renderers=page_renderers,
    )
    return ApplicationContainer(
        streamlit_app=streamlit_app,
        deployment=deployment,
        component=component,
        activity=activity,
    )
