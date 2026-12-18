import subprocess
import struct
import tempfile
import zlib
from pathlib import Path


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ComponentDiagramRenderingError(RuntimeError):
    """Raised when PlantUML cannot produce a valid component PNG."""


class PlantUmlPngRenderer:
    def __init__(
        self,
        *,
        plantuml_jar_path: Path,
        output_directory: Path,
        timeout_seconds: int = 120,
    ) -> None:
        self._plantuml_jar_path = plantuml_jar_path
        self._output_directory = output_directory
        self._timeout_seconds = timeout_seconds

    def render(self, plantuml_source: str) -> bytes:
        if not plantuml_source.strip():
            raise ComponentDiagramRenderingError("PlantUML source is empty.")
        if not self._plantuml_jar_path.is_file():
            raise FileNotFoundError(
                f"PlantUML JAR was not found: {self._plantuml_jar_path}"
            )

        self._output_directory.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.TemporaryDirectory(
                prefix="component-render-",
                dir=self._output_directory,
            ) as temp_directory:
                source_path = Path(temp_directory) / "component-diagram.puml"
                source_path.write_text(plantuml_source, encoding="utf-8")
                try:
                    subprocess.run(
                        [
                            "java",
                            "-jar",
                            str(self._plantuml_jar_path),
                            "-tpng",
                            str(source_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=self._timeout_seconds,
                    )
                except FileNotFoundError as exc:
                    raise ComponentDiagramRenderingError(
                        "Java was not found. Install a Java runtime and make "
                        "`java` available on PATH."
                    ) from exc
                except subprocess.TimeoutExpired as exc:
                    raise ComponentDiagramRenderingError(
                        f"PlantUML rendering timed out after "
                        f"{self._timeout_seconds} seconds."
                    ) from exc
                except subprocess.CalledProcessError as exc:
                    details = (exc.stderr or exc.stdout or "").strip()
                    message = f"PlantUML failed with exit code {exc.returncode}."
                    if details:
                        message = f"{message} {details}"
                    raise ComponentDiagramRenderingError(message) from exc
                except OSError as exc:
                    raise ComponentDiagramRenderingError(
                        f"Could not start PlantUML rendering: {exc}"
                    ) from exc

                png_path = source_path.with_suffix(".png")
                if not png_path.is_file():
                    raise ComponentDiagramRenderingError(
                        "PlantUML completed without creating a PNG output."
                    )
                png_bytes = png_path.read_bytes()
                if not _is_valid_png(png_bytes):
                    raise ComponentDiagramRenderingError(
                        "PlantUML output is not a valid PNG file."
                    )
                return png_bytes
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot use component diagram output directory "
                f"{self._output_directory}."
            ) from exc


def _is_valid_png(content: bytes) -> bool:
    if not content.startswith(PNG_SIGNATURE):
        return False

    offset = len(PNG_SIGNATURE)
    has_header = False
    has_image_data = False
    while offset + 12 <= len(content):
        length = struct.unpack(">I", content[offset : offset + 4])[0]
        chunk_type = content[offset + 4 : offset + 8]
        chunk_end = offset + 12 + length
        if chunk_end > len(content):
            return False
        chunk_data = content[offset + 8 : offset + 8 + length]
        expected_crc = struct.unpack(">I", content[offset + 8 + length : chunk_end])[0]
        if zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF != expected_crc:
            return False
        if not has_header:
            if chunk_type != b"IHDR" or length != 13:
                return False
            has_header = True
        if chunk_type == b"IDAT":
            has_image_data = True
        if chunk_type == b"IEND":
            return length == 0 and chunk_end == len(content) and has_image_data
        offset = chunk_end
    return False
