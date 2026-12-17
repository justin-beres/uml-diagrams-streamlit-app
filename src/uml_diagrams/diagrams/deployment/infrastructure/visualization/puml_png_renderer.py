# /src/deployment/infrastructure/visualization/puml_png_renderer.py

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
        if not self._plantuml_jar.is_file():
            raise FileNotFoundError(
                f"PlantUML JAR was not found: {self._plantuml_jar}"
            )
        if not puml_path.is_file():
            raise FileNotFoundError(f"PlantUML source was not found: {puml_path}")

        png_path = puml_path.with_suffix(".png")
        png_path.unlink(missing_ok=True)

        try:
            subprocess.run(
                [
                    "java",
                    "-jar",
                    str(self._plantuml_jar),
                    "-tpng",
                    str(puml_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "Java was not found. Install a Java runtime and make `java` "
                "available on PATH."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                "PlantUML rendering timed out after 120 seconds."
            ) from exc
        except subprocess.CalledProcessError as exc:
            details = (exc.stderr or exc.stdout or "").strip()
            message = f"PlantUML failed with exit code {exc.returncode}."
            if details:
                message = f"{message} {details}"
            raise RuntimeError(message) from exc

        if not png_path.is_file():
            raise RuntimeError(
                f"PlantUML completed without creating the PNG: {png_path}"
            )
        return png_path
