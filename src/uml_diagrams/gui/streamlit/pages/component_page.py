from uml_diagrams.composition_root.app_container import ComponentDependencies
from uml_diagrams.diagrams.component.gui.streamlit.render_component_page import (
    render_component_page,
)


def render(dependencies: ComponentDependencies) -> None:
    """Render the component diagram capability within the unified app shell."""
    render_component_page(dependencies)
