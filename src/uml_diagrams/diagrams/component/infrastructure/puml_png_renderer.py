# infrastructure/puml_png_renderer.py

from pathlib import Path

import subprocess


class PumlPngRenderer:
    def __init__(
            self,
            plantuml_jar: Path,
    ) -> None:
        self._plantuml_jar = plantuml_jar

    def render(
            self,
            puml_path: Path,
    ) -> Path:
        subprocess.run(
            [
                "java",
                "-jar",
                str(self._plantuml_jar),
                "-tpng",
                str(puml_path),
            ],
            check=True,
        )

        return puml_path.with_suffix(".png")
