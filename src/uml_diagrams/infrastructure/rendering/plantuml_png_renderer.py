import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

from uml_diagrams.application.ports.plantuml_renderer import PlantUmlRendererPort


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class PlantUmlRenderingError(RuntimeError):
    """Raised when PlantUML cannot produce a valid PNG image."""


class PlantUmlPngRenderer(PlantUmlRendererPort):
    """Stateless adapter that renders PlantUML source in an isolated temp dir."""

    def __init__(
        self,
        *,
        plantuml_jar_path: Path,
        timeout_seconds: int = 120,
    ) -> None:
        self._plantuml_jar_path = plantuml_jar_path
        self._timeout_seconds = timeout_seconds

    def render(self, source: str) -> bytes:
        if not source.strip():
            raise PlantUmlRenderingError("PlantUML source is empty.")
        if not self._plantuml_jar_path.is_file():
            raise FileNotFoundError(
                f"PlantUML JAR was not found: {self._plantuml_jar_path}"
            )

        try:
            with tempfile.TemporaryDirectory(prefix="uml-plantuml-") as directory:
                source_path = Path(directory) / "diagram.puml"
                source_path.write_text(source, encoding="utf-8", newline="\n")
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
                    raise PlantUmlRenderingError(
                        "Java was not found. Install a Java runtime and make "
                        "`java` available on PATH."
                    ) from exc
                except subprocess.TimeoutExpired as exc:
                    raise PlantUmlRenderingError(
                        f"PlantUML rendering timed out after "
                        f"{self._timeout_seconds} seconds."
                    ) from exc
                except subprocess.CalledProcessError as exc:
                    details = (exc.stderr or exc.stdout or "").strip()
                    message = f"PlantUML failed with exit code {exc.returncode}."
                    if details:
                        message = f"{message} {details}"
                    raise PlantUmlRenderingError(message) from exc
                except OSError as exc:
                    raise PlantUmlRenderingError(
                        f"Could not start PlantUML rendering: {exc}"
                    ) from exc

                png_path = source_path.with_suffix(".png")
                if not png_path.is_file():
                    raise PlantUmlRenderingError(
                        "PlantUML completed without creating a PNG output."
                    )
                try:
                    png_bytes = png_path.read_bytes()
                except OSError as exc:
                    raise PlantUmlRenderingError(
                        f"Could not read PlantUML PNG output: {exc}"
                    ) from exc
                if not _is_valid_png(png_bytes):
                    raise PlantUmlRenderingError(
                        "PlantUML output is not a valid PNG file."
                    )
                return png_bytes
        except PlantUmlRenderingError:
            raise
        except OSError as exc:
            raise PlantUmlRenderingError(
                f"Could not use a temporary PlantUML rendering directory: {exc}"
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
