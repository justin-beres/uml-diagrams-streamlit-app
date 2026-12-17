# main/generate_plantuml_file.py

from dataclasses import dataclass
from pathlib import Path

from application.generate_puml_file_service import (
    generate_puml
)
from infrastructure.read_csv_files import (
    ComponentsCsvReader,
    InterfacesCsvReader,
)
from infrastructure.puml_writer import (
    PumlFileWriter,
)
from infrastructure.puml_png_renderer import (
    PumlPngRenderer
)

PLANTUML_JAR = Path(
    r"C:\Tools\PlantUML\plantuml-mit-1.2026.10.jar"
)

_DATA_DIR: Path = Path(
    r"C:\Users\jbere\Documents\Python\misc\utilities_and_demos"
    r"\demo_apps\charts\uml\sa-u-alberta\assignment-3-1"
    r"\data"
)

_OUT_FILE_STEN: str = "assignment-3-1-00"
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
    output_path_puml=_DATA_DIR / f"{_OUT_FILE_NAME_PUML}",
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
