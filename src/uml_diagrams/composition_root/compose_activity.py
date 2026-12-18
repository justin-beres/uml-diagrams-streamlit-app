from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort
from uml_diagrams.composition_root.app_container import ActivityDependencies
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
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
from uml_diagrams.diagrams.activity.infrastructure.config.activity_config import (
    ActivityConfig,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)
from uml_diagrams.diagrams.activity.interface_adapters.activity_controller import (
    ActivityController,
)


def compose_activity(
    config: ActivityConfig,
    renderer: PlantUmlRendererPort,
) -> ActivityDependencies:
    """Construct activity dependencies without executing application operations."""
    reader = ActivityCsvReader(config.data_directory)
    writer = ActivityCsvWriter(config.data_directory)
    source_generator = ActivityPlantUmlSourceGenerator()
    controller = ActivityController(
        load_use_case=LoadActivityUseCase(reader),
        save_use_case=SaveActivityTableUseCase(writer),
        generate_use_case=GenerateActivityDiagramUseCase(
            source_generator=source_generator,
            renderer=renderer,
        ),
    )
    return ActivityDependencies(
        config=config,
        activity_controller=controller,
    )
