from uml_diagrams.composition_root.app_container import DeploymentDependencies
from uml_diagrams.diagrams.deployment.gui.streamlit.render_deployment_page import (
    render_deployment_page,
)


def render(dependencies: DeploymentDependencies) -> None:
    """Render the deployment capability inside the unified application shell."""
    render_deployment_page(dependencies)
