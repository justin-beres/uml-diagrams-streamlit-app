from uml_diagrams.diagrams.activity.application.activity_dtos import (
    GenerateActivityDiagramRequest,
    GenerateActivityDiagramResult,
    SaveActivityTableRequest,
    SaveActivityTableResult,
)
from uml_diagrams.diagrams.activity.application.use_cases.generate_activity_diagram_use_case import (
    GenerateActivityDiagramUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.load_activity_use_case import (
    LoadActivityUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.save_activity_table_use_case import (
    SaveActivityTableUseCase,
)
from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram


class ActivityController:
    """Stateless in-process adapter for activity application operations."""

    def __init__(
        self,
        load_use_case: LoadActivityUseCase,
        save_use_case: SaveActivityTableUseCase,
        generate_use_case: GenerateActivityDiagramUseCase,
    ) -> None:
        self._load_use_case = load_use_case
        self._save_use_case = save_use_case
        self._generate_use_case = generate_use_case

    def load(self) -> ActivityDiagram:
        return self._load_use_case.execute()

    def save_table(
        self,
        request: SaveActivityTableRequest,
    ) -> SaveActivityTableResult:
        return self._save_use_case.execute(request)

    def generate(
        self,
        request: GenerateActivityDiagramRequest,
    ) -> GenerateActivityDiagramResult:
        return self._generate_use_case.execute(request)
