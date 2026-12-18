from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import streamlit as st
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from uml_diagrams.composition_root.compose_app import APP_TITLE
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentDiagramResult,
    SaveRelationshipTablesResult,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    GenerateDeploymentDiagramController,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.render_deployment_page import (
    DRAFTS_KEY,
    PERSISTED_DATA_KEY,
    PREVIEW_KEY,
    PREVIEW_STALE_KEY,
)
from uml_diagrams.diagrams.deployment.infrastructure.services.write_csv_files import (
    DeploymentCsvWriter,
)
from uml_diagrams.diagrams.deployment.interface_adapters.deployment_controller import (
    SaveTablesController,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
UNIFIED_ENTRY = REPOSITORY_ROOT / "src" / "main" / "main.py"


@pytest.fixture(autouse=True)
def _use_isolated_application_data(isolated_application_data, request) -> None:
    request.module.APP_TEST_DATA = isolated_application_data


def _app() -> AppTest:
    return AppTest.from_file(str(UNIFIED_ENTRY), default_timeout=30).run()


def _button(app: AppTest, key: str):
    return next(button for button in app.button if button.key == key)


def _deployment_csv_hashes() -> dict[str, bytes]:
    return {
        path.name: sha256(path.read_bytes()).digest()
        for path in APP_TEST_DATA.deployment_directory.glob("*.csv")
    }


def _one_pixel_png() -> bytes:
    image = Image.new("RGB", (1, 1), color="white")
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def _saved_result(request):
    field = {
        "nodes": "nodes",
        "artifacts": "artifacts",
        "communication_paths": "communication_paths",
        "components": "components",
        "component_deployments": "component_deployments",
        "manifestations": "manifestations",
        "node_dependencies": "node_dependencies",
        "component_dependencies": "component_dependencies",
    }[request.table_name]
    return SaveRelationshipTablesResult(
        table_name=request.table_name,
        persisted_deployment_data=replace(
            request.persisted_deployment_data,
            **{field: getattr(request.deployment_data, field)},
        ),
    )


def test_unified_deployment_page_loads_all_editors_with_namespaced_keys() -> None:
    app = _app()

    assert not app.exception
    assert len(app.expander) == 8
    assert len(app.data_editor) == 8
    assert all(editor.key.startswith("deployment:") for editor in app.data_editor)
    assert sum(button.label == "Save Changes" for button in app.button) == 8
    assert app.title[0].value == "Deployment Diagram"


def test_selected_table_save_validates_and_saves_only_that_table(monkeypatch) -> None:
    saves: list[tuple[str, str]] = []

    def record_save(self, request):
        saves.append((request.table_name, request.deployment_data.nodes[0].name))
        return _saved_result(request)

    monkeypatch.setattr(SaveTablesController, "run_save_tables_use_case", record_save)
    app = _app()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Edited node"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "deployment:nodes:save").click().run()

    assert not app.exception
    assert saves == [("nodes", "Edited node")]
    assert any("Saved nodes to" in item.value for item in app.success)
    assert app.session_state[PERSISTED_DATA_KEY].nodes[0].name == "Edited node"


def test_successful_save_advances_only_persisted_selected_table_and_keeps_other_drafts(
    monkeypatch,
) -> None:
    def save_component_table(self, request):
        return _saved_result(request)

    monkeypatch.setattr(
        SaveTablesController, "run_save_tables_use_case", save_component_table
    )
    app = _app()
    persisted_nodes = app.session_state[PERSISTED_DATA_KEY].nodes
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Unpersisted node draft"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.session_state["deployment:components:editor"] = {
        "edited_rows": {"0": {"Name": "Saved component name"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "deployment:components:save").click().run()

    assert not app.exception
    assert app.session_state[PERSISTED_DATA_KEY].nodes == persisted_nodes
    assert app.session_state[PERSISTED_DATA_KEY].components[0].name == (
        "Saved component name"
    )
    assert app.session_state[DRAFTS_KEY]["nodes"].iloc[0]["Name"] == (
        "Unpersisted node draft"
    )


def test_invalid_persisted_candidate_keeps_draft_and_snapshot_and_explains_save_order():
    app = _app()
    persisted_before = app.session_state[PERSISTED_DATA_KEY]
    existing_node_id = persisted_before.nodes[0].id
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "ID": "draft_node",
                "Name": "Draft node",
                "Kind": "device",
                "Parent Node ID": None,
            }
        ],
        "deleted_rows": [],
    }
    app.session_state["deployment:node_dependencies:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "Source ID": existing_node_id,
                "Target ID": "draft_node",
                "Label": "draft relation",
            }
        ],
        "deleted_rows": [],
    }
    _button(app, "deployment:node_dependencies:save").click().run()

    assert not app.exception
    assert any("Save referenced nodes" in item.value for item in app.error)
    assert app.session_state[PERSISTED_DATA_KEY] == persisted_before
    assert any(
        node_id == "draft_node"
        for node_id in app.session_state[DRAFTS_KEY]["nodes"]["ID"].tolist()
    )
    assert "draft_node" in app.session_state[DRAFTS_KEY]["node_dependencies"][
        "Target ID"
    ].tolist()


def test_persistence_failure_keeps_previous_snapshot_and_current_draft(monkeypatch):
    def fail_save(self, request):
        raise OSError("temporary write failure")

    monkeypatch.setattr(SaveTablesController, "run_save_tables_use_case", fail_save)
    app = _app()
    persisted_before = app.session_state[PERSISTED_DATA_KEY]
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Draft survives writer error"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "deployment:nodes:save").click().run()

    assert not app.exception
    assert app.session_state[PERSISTED_DATA_KEY] == persisted_before
    assert app.session_state[DRAFTS_KEY]["nodes"].iloc[0]["Name"] == (
        "Draft survives writer error"
    )
    assert any("temporary write failure" in item.value for item in app.error)


def test_invalid_data_prevents_unified_save_and_generation(monkeypatch) -> None:
    saved = False
    generated = False

    def unexpected_save(self, *, table_name, data):
        nonlocal saved
        saved = True

    def unexpected_generation(self, request):
        nonlocal generated
        generated = True
        raise AssertionError("Invalid data must not reach generation.")

    monkeypatch.setattr(SaveTablesController, "run_save_tables_use_case", unexpected_save)
    monkeypatch.setattr(GenerateDeploymentDiagramController, "generate", unexpected_generation)
    app = _app()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"ID": "invalid id"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "deployment:nodes:save").click().run()
    assert not app.exception
    assert not saved
    assert app.error

    _button(app, "deployment:show-diagram").click().run()
    assert not app.exception
    assert not generated


def test_dynamic_rows_are_included_in_selected_table_save(monkeypatch) -> None:
    saved_component_ids: list[str] = []

    def record_save(self, request):
        assert request.table_name == "components"
        saved_component_ids.extend(
            component.id for component in request.deployment_data.components
        )
        return _saved_result(request)

    monkeypatch.setattr(SaveTablesController, "run_save_tables_use_case", record_save)
    app = _app()
    app.session_state["deployment:components:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "Type": "service",
                "ID": "new_component",
                "Name": "New Component",
                "Domain": "test",
            }
        ],
        "deleted_rows": [],
    }
    _button(app, "deployment:components:save").click().run()

    assert not app.exception
    assert "new_component" in saved_component_ids


def test_dynamic_row_deletion_is_included_in_selected_table_save(monkeypatch) -> None:
    saved_dependency_count: list[int] = []

    def record_save(self, request):
        assert request.table_name == "node_dependencies"
        saved_dependency_count.append(len(request.deployment_data.node_dependencies))
        return _saved_result(request)

    monkeypatch.setattr(SaveTablesController, "run_save_tables_use_case", record_save)
    app = _app()
    original_count = len(app.session_state[PERSISTED_DATA_KEY].node_dependencies)
    assert original_count > 0
    app.session_state["deployment:node_dependencies:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [0],
    }
    _button(app, "deployment:node_dependencies:save").click().run()

    assert not app.exception
    assert saved_dependency_count == [original_count - 1]


def test_generation_uses_current_edits_without_writing_csvs_and_displays_download(
    monkeypatch,
    tmp_path: Path,
) -> None:
    png_bytes = _one_pixel_png()
    generated_names: list[str] = []
    csv_before = _deployment_csv_hashes()
    download_calls: list[dict] = []
    original_download = st.download_button

    def render(self, request):
        generated_names.append(request.deployment_data.nodes[0].name)
        return DeploymentDiagramResult(
            plan_uml_script="@startuml\n' captured source\n@enduml",
            png_bytes=png_bytes,
        )

    def capture_download(**kwargs):
        download_calls.append(kwargs)
        return original_download(**kwargs)

    def unexpected_write(*args, **kwargs):
        raise AssertionError("Showing a diagram must not save source data.")

    monkeypatch.setattr(GenerateDeploymentDiagramController, "generate", render)
    monkeypatch.setattr(DeploymentCsvWriter, "save_table", unexpected_write)
    monkeypatch.setattr(st, "download_button", capture_download)
    app = _app()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Unsaved unified edit"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "deployment:show-diagram").click().run()

    assert not app.exception
    assert generated_names == ["Unsaved unified edit"]
    assert app.get("image")
    assert any(button.label == "Download Diagram" for button in app.get("download_button"))
    assert app.session_state[PREVIEW_KEY]["png"] == png_bytes
    assert [call["file_name"] for call in download_calls] == [
        "deployment-diagram.png",
        "deployment-diagram.puml",
    ]
    assert [call["mime"] for call in download_calls] == [
        "image/png",
        "text/plain",
    ]
    assert download_calls[0]["data"] == png_bytes
    assert download_calls[1]["data"] == (
        "@startuml\n' captured source\n@enduml".encode("utf-8")
    )
    assert app.session_state[PREVIEW_KEY]["plantuml_source"] == (
        "@startuml\n' captured source\n@enduml"
    )
    assert _deployment_csv_hashes() == csv_before


def test_editing_after_preview_clears_stale_preview_and_reports_reason(
    monkeypatch,
    tmp_path: Path,
) -> None:
    png_bytes = _one_pixel_png()
    monkeypatch.setattr(
        GenerateDeploymentDiagramController,
        "generate",
        lambda self, request: DeploymentDiagramResult(
            "@startuml\n@enduml", png_bytes
        ),
    )
    app = _app()
    _button(app, "deployment:show-diagram").click().run()
    assert app.session_state[PREVIEW_KEY] is not None

    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Changed after preview"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()

    assert not app.exception
    assert app.session_state[PREVIEW_KEY] is None
    assert app.session_state[PREVIEW_STALE_KEY] is True
    assert any("preview was cleared" in warning.value for warning in app.warning)
    assert not app.get("image")
    assert not app.get("download_button")


def test_unchanged_deployment_preview_and_both_exports_survive_navigation(
    monkeypatch,
) -> None:
    png_bytes = _one_pixel_png()
    generated = []

    def generate(self, request):
        generated.append(request)
        return DeploymentDiagramResult("@startuml\n@enduml", png_bytes)

    monkeypatch.setattr(GenerateDeploymentDiagramController, "generate", generate)
    app = _app()
    _button(app, "deployment:show-diagram").click().run()
    assert app.session_state[PREVIEW_KEY] is not None

    component_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Component Diagram"
    )
    app._page_hash = component_hash
    app.run()
    deployment_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Deployment Diagram"
    )
    app._page_hash = deployment_hash
    app.run()

    assert not app.exception
    assert len(generated) == 1
    assert app.session_state[PREVIEW_KEY]["png"] == png_bytes
    assert {button.label for button in app.get("download_button")} == {
        "Download Diagram",
        "Download PlantUML",
    }


def test_editor_drafts_remain_separate_from_widget_state() -> None:
    app = _app()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Draft before navigation"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()

    drafts = app.session_state[DRAFTS_KEY]
    assert drafts["nodes"].iloc[0]["Name"] == "Draft before navigation"
    assert len(drafts) == 8


def test_unsaved_drafts_survive_navigation_to_placeholder_and_back() -> None:
    app = _app()
    app.session_state["deployment:nodes:editor"] = {
        "edited_rows": {"0": {"Name": "Keep this unsaved"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()

    component_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Component Diagram"
    )
    app._page_hash = component_hash
    app.run()

    assert not app.exception
    assert app.title[0].value == "Component Diagram"
    assert app.session_state[DRAFTS_KEY]["nodes"].iloc[0]["Name"] == (
        "Keep this unsaved"
    )
    assert "deployment:nodes:editor" not in app.session_state

    deployment_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Deployment Diagram"
    )
    app._page_hash = deployment_hash
    app.run()

    assert not app.exception
    assert app.data_editor[0].value.iloc[0]["Name"] == "Keep this unsaved"


def test_unified_page_configuration_is_owned_by_one_application_shell(
    monkeypatch,
) -> None:
    calls: list[dict] = []
    original_set_page_config = st.set_page_config

    def record_set_page_config(**kwargs):
        calls.append(kwargs)
        return original_set_page_config(**kwargs)

    monkeypatch.setattr(st, "set_page_config", record_set_page_config)
    app = _app()

    assert APP_TITLE == "Software Architecture Diagram Studio"
    assert not app.exception
    assert len(app.expander) == 8
    assert len(calls) == 1
