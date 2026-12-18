from __future__ import annotations

from binascii import crc32
from hashlib import sha256
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from zlib import compress

import pytest
from streamlit.testing.v1 import AppTest

import streamlit as st
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramResult,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    GenerateDeploymentDiagramController,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _use_isolated_application_data(isolated_application_data, request) -> None:
    request.module.APP_TEST_DATA = isolated_application_data


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    checksum = crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)


def _one_pixel_png() -> bytes:
    return b"\x89PNG\r\n\x1a\n" + b"".join(
        (
            _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)),
            _png_chunk(b"IDAT", compress(b"\x00\xff\xff\xff")),
            _png_chunk(b"IEND", b""),
        )
    )


def test_standalone_page_has_eight_editors_and_explicit_save_controls() -> None:
    app = AppTest.from_file(
        str(REPOSITORY_ROOT / "src" / "uml_diagrams" / "diagrams" / "deployment" / "main.py"),
        default_timeout=20,
    ).run()

    assert len(app.exception) == 0, [exception.message for exception in app.exception]
    assert len(app.expander) == 8
    assert len(app.data_editor) == 8
    assert sum(button.label == "Save Changes" for button in app.button) == 8
    assert sum(button.label == "Show Diagram" for button in app.button) == 1


def test_preview_shows_download_and_does_not_write_source_csvs(
    monkeypatch,
    tmp_path: Path,
) -> None:
    png_bytes = _one_pixel_png()
    generated_node_names: list[str] = []
    download_calls: list[dict] = []
    original_download = st.download_button

    def render_diagram(controller, request):
        generated_node_names.append(request.deployment_data.nodes[0].name)
        return DeploymentDiagramResult(
            "@startuml\n' standalone export\n@enduml",
            png_bytes,
        )

    def capture_download(**kwargs):
        download_calls.append(kwargs)
        return original_download(**kwargs)

    monkeypatch.setattr(
        GenerateDeploymentDiagramController,
        "generate",
        render_diagram,
    )
    monkeypatch.setattr(st, "download_button", capture_download)

    source_paths = sorted(APP_TEST_DATA.deployment_directory.glob("*.csv"))
    before = {path.name: sha256(path.read_bytes()).digest() for path in source_paths}
    result_paths = sorted(
        (APP_TEST_DATA.deployment_directory / "results").iterdir()
    )
    results_before = {
        path.name: sha256(path.read_bytes()).digest() for path in result_paths
    }
    app = AppTest.from_file(
        str(REPOSITORY_ROOT / "src" / "uml_diagrams" / "diagrams" / "deployment" / "main.py"),
        default_timeout=20,
    ).run()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Unsaved preview edit"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    next(
        button
        for button in app.button
        if button.key == "deployment:show-diagram"
    ).click().run()

    assert len(app.exception) == 0, [exception.message for exception in app.exception]
    assert {button.label for button in app.get("download_button")} == {
        "Download Diagram",
        "Download PlantUML",
    }
    assert generated_node_names == ["Unsaved preview edit"]
    assert [call["file_name"] for call in download_calls] == [
        "deployment-diagram.png",
        "deployment-diagram.puml",
    ]
    assert [call["mime"] for call in download_calls] == ["image/png", "text/plain"]
    assert download_calls[0]["data"] == png_bytes
    assert download_calls[1]["data"] == b"@startuml\n' standalone export\n@enduml"
    after = {path.name: sha256(path.read_bytes()).digest() for path in source_paths}
    assert after == before
    results_after = {
        path.name: sha256(path.read_bytes()).digest()
        for path in (APP_TEST_DATA.deployment_directory / "results").iterdir()
    }
    assert results_after == results_before


def test_invalid_editor_data_prevents_diagram_generation(monkeypatch) -> None:
    generation_called = False

    def render_diagram(controller, request):
        nonlocal generation_called
        generation_called = True
        raise AssertionError("Invalid editor data must not reach diagram rendering.")

    monkeypatch.setattr(
        GenerateDeploymentDiagramController,
        "generate",
        render_diagram,
    )
    app = AppTest.from_file(
        str(REPOSITORY_ROOT / "src" / "uml_diagrams" / "diagrams" / "deployment" / "main.py"),
        default_timeout=20,
    ).run()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"ID": "invalid id"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    next(
        button
        for button in app.button
        if button.key == "deployment:show-diagram"
    ).click().run()

    assert len(app.exception) == 0, [exception.message for exception in app.exception]
    assert not generation_called
    assert any("must start with a letter" in error.value for error in app.error)
