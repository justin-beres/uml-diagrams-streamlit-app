from uml_diagrams.composition_root.app_container import ComponentDependencies
from uml_diagrams.diagrams.component.application.use_cases.generate_component_diagram import (
    GenerateComponentDiagramUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.load_component_tables import (
    LoadComponentTablesUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.save_component_table import (
    SaveComponentTableUseCase,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_component_tables import (
    ComponentCsvReader,
    ComponentCsvWriter,
)
from uml_diagrams.diagrams.component.infrastructure.visualization.puml_png_renderer import (
    PlantUmlPngRenderer,
)
from uml_diagrams.diagrams.component.interface_adapters.component_controller import (
    GenerateComponentDiagramController,
    LoadComponentTablesController,
    SaveComponentTableController,
)


def compose_component(config: ComponentConfig) -> ComponentDependencies:
    """Construct component adapters and controllers without executing use cases."""
    reader = ComponentCsvReader(config)
    writer = ComponentCsvWriter(config)
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=config.plantuml_jar_path,
        output_directory=config.results_directory,
    )
    return ComponentDependencies(
        config=config,
        load_tables_controller=LoadComponentTablesController(
            LoadComponentTablesUseCase(reader)
        ),
        save_table_controller=SaveComponentTableController(
            SaveComponentTableUseCase(writer)
        ),
        generate_diagram_controller=GenerateComponentDiagramController(
            GenerateComponentDiagramUseCase(renderer)
        ),
    )
