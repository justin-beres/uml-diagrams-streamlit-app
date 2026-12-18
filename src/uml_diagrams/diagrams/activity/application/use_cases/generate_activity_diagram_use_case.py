from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort
from uml_diagrams.diagrams.activity.application.activity_dtos import (
    GenerateActivityDiagramRequest,
    GenerateActivityDiagramResult,
)
from uml_diagrams.diagrams.activity.application.errors import ActivityRenderingError
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)


class GenerateActivityDiagramUseCase:
    def __init__(
        self,
        source_generator: ActivityPlantUmlSourceGenerator,
        renderer: PlantUmlRendererPort,
    ) -> None:
        self._source_generator = source_generator
        self._renderer = renderer

    def execute(
        self,
        request: GenerateActivityDiagramRequest,
    ) -> GenerateActivityDiagramResult:
        source = self._source_generator.generate(request.model)
        try:
            png_bytes = self._renderer.render(source)
        except Exception as exc:
            # This boundary translates renderer-port failures while retaining
            # the original cause for logs and diagnostics.
            raise ActivityRenderingError(
                f"Could not render the generated activity diagram: {exc}"
            ) from exc
        return GenerateActivityDiagramResult(
            plantuml_source=source,
            png_bytes=png_bytes,
        )
