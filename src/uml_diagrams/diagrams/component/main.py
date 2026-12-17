# main/generate_plantuml_file.py

from dataclasses import dataclass
from pathlib import Path

from uml_diagrams.diagrams.component.application.generate_puml_file_service import (
    generate_puml
)
from uml_diagrams.diagrams.component.infrastructure.read_csv_files import (
    ComponentsCsvReader,
    InterfacesCsvReader,
)
from uml_diagrams.diagrams.component.infrastructure.puml_writer import (
    PumlFileWriter,
)
from uml_diagrams.diagrams.component.infrastructure.puml_png_renderer import (
    PumlPngRenderer
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
PLANTUML_JAR = PROJECT_ROOT / "resources" / "plantuml" / "plantuml-mit-1.2026.10.jar"
_DATA_DIR: Path = PROJECT_ROOT / "data" / "component"

_OUT_FILE_STEN: str = "component-diagram"
_OUT_FILE_NAME_PUML: str = f"{_OUT_FILE_STEN}.puml"
_OUT_FILE_NAME_PNG: str = f"{_OUT_FILE_STEN}.png"


@dataclass(frozen=True)
class AppConfig:
    components_csv_path: Path
    interfaces_csv_path: Path
    output_path_puml: Path


DEFAULT_CONFIG = AppConfig(
    components_csv_path=_DATA_DIR / "components.csv",
    interfaces_csv_path=_DATA_DIR / "interfaces.csv",
    output_path_puml=_DATA_DIR / "results" / f"{_OUT_FILE_NAME_PUML}",
)


def main(config: AppConfig = DEFAULT_CONFIG) -> None:
    components = ComponentsCsvReader(
        path=config.components_csv_path
    ).read_rows()

    interfaces = InterfacesCsvReader(
        path=config.interfaces_csv_path
    ).read_rows()

    puml_text = generate_puml(components, interfaces)

    PumlFileWriter().write(
        config.output_path_puml,
        puml_text,
    )

    png_path = PumlPngRenderer(PLANTUML_JAR).render(
        config.output_path_puml
    )

    print(f"Created: {png_path}")


if __name__ == "__main__":
    main()
