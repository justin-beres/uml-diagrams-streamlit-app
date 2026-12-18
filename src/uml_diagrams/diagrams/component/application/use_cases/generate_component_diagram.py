from uml_diagrams.diagrams.component.application.dtos import (
    GenerateComponentDiagramRequest,
    GenerateComponentDiagramResult,
)
from uml_diagrams.diagrams.component.application.ports import (
    ComponentDiagramRendererPort,
)
from uml_diagrams.diagrams.component.application.services.plantuml_generator import (
    generate_component_plantuml,
)
from uml_diagrams.diagrams.component.application.validation import (
    validate_component_diagram_data,
)


class GenerateComponentDiagramUseCase:
    def __init__(self, renderer: ComponentDiagramRendererPort) -> None:
        self._renderer = renderer

    def execute(
        self,
        request: GenerateComponentDiagramRequest,
    ) -> GenerateComponentDiagramResult:
        validate_component_diagram_data(request.component_diagram_data)
        source = generate_component_plantuml(request.component_diagram_data)
        png_bytes = self._renderer.render(source)
        return GenerateComponentDiagramResult(
            plantuml_source=source,
            png_bytes=png_bytes,
        )
