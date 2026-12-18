from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import struct
import subprocess
from threading import Lock
from zlib import compress, crc32

import pytest

import uml_diagrams.infrastructure.rendering.plantuml_png_renderer as renderer_module
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
    PlantUmlRenderingError,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def _one_pixel_png() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        checksum = crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)

    return b"\x89PNG\r\n\x1a\n" + b"".join(
        (
            chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)),
            chunk(b"IDAT", compress(b"\x00\xff\xff\xff")),
            chunk(b"IEND", b""),
        )
    )


def _renderer(tmp_path: Path, *, timeout: int = 5) -> PlantUmlPngRenderer:
    jar = tmp_path / "plantuml.jar"
    jar.write_bytes(b"test jar")
    return PlantUmlPngRenderer(
        plantuml_jar_path=jar,
        timeout_seconds=timeout,
    )


def test_renderer_rejects_empty_source_and_missing_jar(tmp_path: Path) -> None:
    renderer = PlantUmlPngRenderer(plantuml_jar_path=tmp_path / "missing.jar")
    with pytest.raises(PlantUmlRenderingError, match="source is empty"):
        renderer.render(" \n")
    with pytest.raises(PlantUmlRenderingError, match="PlantUML JAR"):
        renderer.render("@startuml\n@enduml")


def test_renderer_converts_missing_java_to_actionable_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    renderer = _renderer(tmp_path)
    monkeypatch.setattr(
        renderer_module.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError("java")),
    )

    with pytest.raises(PlantUmlRenderingError, match="Java was not found"):
        renderer.render("@startuml\n@enduml")


def test_renderer_reports_subprocess_failure_and_timeout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    renderer = _renderer(tmp_path, timeout=7)
    failed_directories: list[Path] = []

    def failed(*args, **kwargs):
        failed_directories.append(Path(args[0][-1]).parent)
        raise subprocess.CalledProcessError(2, args[0], stderr="bad diagram")

    monkeypatch.setattr(renderer_module.subprocess, "run", failed)
    with pytest.raises(PlantUmlRenderingError, match="bad diagram"):
        renderer.render("@startuml\n@enduml")
    assert not failed_directories[0].exists()

    timed_out_directories: list[Path] = []

    def timed_out(*args, **kwargs):
        timed_out_directories.append(Path(args[0][-1]).parent)
        raise subprocess.TimeoutExpired(args[0], timeout=7)

    monkeypatch.setattr(renderer_module.subprocess, "run", timed_out)
    with pytest.raises(PlantUmlRenderingError, match="timed out after 7"):
        renderer.render("@startuml\n@enduml")
    assert not timed_out_directories[0].exists()


@pytest.mark.parametrize(
    ("write_output", "message"),
    (
        (lambda path: None, "without creating a PNG"),
        (lambda path: path.write_bytes(b"not a png"), "not a valid PNG"),
    ),
)
def test_renderer_rejects_missing_or_invalid_png_and_cleans_temp_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    write_output,
    message: str,
) -> None:
    renderer = _renderer(tmp_path)
    temp_directories: list[Path] = []

    def successful(*args, **kwargs):
        source_path = Path(args[0][-1])
        temp_directories.append(source_path.parent)
        write_output(source_path.with_suffix(".png"))
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(renderer_module.subprocess, "run", successful)
    with pytest.raises(PlantUmlRenderingError, match=message):
        renderer.render("@startuml\n@enduml")
    assert len(temp_directories) == 1
    assert not temp_directories[0].exists()


def test_temp_directory_is_removed_after_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    renderer = _renderer(tmp_path)
    temp_directories: list[Path] = []

    def successful(*args, **kwargs):
        source_path = Path(args[0][-1])
        temp_directories.append(source_path.parent)
        source_path.with_suffix(".png").write_bytes(_one_pixel_png())
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(renderer_module.subprocess, "run", successful)
    result = renderer.render("@startuml\n@enduml")

    assert result == _one_pixel_png()
    assert len(temp_directories) == 1
    assert not temp_directories[0].exists()


def test_concurrent_calls_use_distinct_temp_directories(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    renderer = _renderer(tmp_path)
    lock = Lock()
    directories: list[Path] = []

    def concurrent_success(*args, **kwargs):
        source_path = Path(args[0][-1])
        with lock:
            directories.append(source_path.parent)
        source_path.with_suffix(".png").write_bytes(_one_pixel_png())
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(renderer_module.subprocess, "run", concurrent_success)
    with ThreadPoolExecutor(max_workers=4) as pool:
        outputs = list(pool.map(renderer.render, ["@startuml\n@enduml"] * 4))

    assert outputs == [_one_pixel_png()] * 4
    assert len(set(directories)) == 4
    assert all(not path.exists() for path in directories)


@pytest.mark.skipif(
    shutil.which("java") is None
    or not (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    ).is_file(),
    reason="Java and the configured PlantUML JAR are required for actual rendering.",
)
def test_actual_java_plantuml_rendering_returns_valid_png_bytes() -> None:
    jar = (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    )
    result = PlantUmlPngRenderer(plantuml_jar_path=jar).render(
        "@startuml\nAlice -> Bob: shared renderer\n@enduml"
    )

    assert result.startswith(b"\x89PNG\r\n\x1a\n")
    assert renderer_module._is_valid_png(result)
