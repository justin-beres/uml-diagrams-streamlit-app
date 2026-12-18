from uml_diagrams.diagrams.component.application.dtos import (
    GenerateComponentDiagramRequest,
    GenerateComponentDiagramResult,
    LoadComponentTablesResult,
    SaveComponentTableRequest,
    SaveComponentTableResult,
)
from uml_diagrams.diagrams.component.application.use_cases.generate_component_diagram import (
    GenerateComponentDiagramUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.load_component_tables import (
    LoadComponentTablesUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.save_component_table import (
    SaveComponentTableUseCase,
)


class LoadComponentTablesController:
    def __init__(self, use_case: LoadComponentTablesUseCase) -> None:
        self._use_case = use_case

    def execute(self) -> LoadComponentTablesResult:
        return self._use_case.execute()


class SaveComponentTableController:
    def __init__(self, use_case: SaveComponentTableUseCase) -> None:
        self._use_case = use_case

    def execute(self, request: SaveComponentTableRequest) -> SaveComponentTableResult:
        return self._use_case.execute(request)


class GenerateComponentDiagramController:
    def __init__(self, use_case: GenerateComponentDiagramUseCase) -> None:
        self._use_case = use_case

    def execute(
        self,
        request: GenerateComponentDiagramRequest,
    ) -> GenerateComponentDiagramResult:
        return self._use_case.execute(request)
