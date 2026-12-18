from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from uml_diagrams.composition_root.compose_app import APP_TITLE
from uml_diagrams.diagrams.component.gui.streamlit.render_component_page import (
    DRAFTS_KEY,
    PERSISTED_KEY,
    PREVIEW_KEY,
    PREVIEW_STALE_KEY,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_component_tables import (
    ComponentCsvWriter,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
UNIFIED_ENTRY = REPOSITORY_ROOT / "src" / "main" / "main.py"


@pytest.fixture(autouse=True)
def _use_isolated_application_data(isolated_application_data, request) -> None:
    request.module.APP_TEST_DATA = isolated_application_data


def _app() -> AppTest:
    app = AppTest.from_file(str(UNIFIED_ENTRY), default_timeout=30).run()
    component_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Component Diagram"
    )
    app._page_hash = component_hash
    return app.run()


def _button(app: AppTest, key: str):
    return next(button for button in app.button if button.key == key)


def _csv_hashes() -> dict[str, bytes]:
    return {
        path.name: sha256(path.read_bytes()).digest()
        for path in APP_TEST_DATA.component_directory.glob("*.csv")
    }


def _png_bytes() -> bytes:
    output = BytesIO()
    Image.new("RGB", (2, 2), color="white").save(output, format="PNG")
    return output.getvalue()


def test_component_page_renders_five_editors_and_independent_save_controls() -> None:
    app = _app()

    assert not app.exception
    assert app.title[0].value == "Component Diagram"
    assert [item.label for item in app.expander] == [
        "Components",
        "Interfaces",
        "Component Interfaces",
        "Assembly Connectors",
        "Component Dependencies",
    ]
    assert len(app.data_editor) == 5
    assert all(editor.key.startswith("component:") for editor in app.data_editor)
    assert [tuple(editor.value.columns) for editor in app.data_editor] == [
        ("id", "name", "package_name"),
        ("id", "name", "description"),
        ("id", "component_id", "interface_id", "direction"),
        ("id", "required_assignment_id", "provided_assignment_id", "label"),
        (
            "id",
            "client_component_id",
            "supplier_component_id",
            "dependency_kind",
            "label",
        ),
    ]
    assert sum(button.label == "Save Changes" for button in app.button) == 5
    assert len(app.session_state[PERSISTED_KEY].components) == 5
    assert app.session_state[DRAFTS_KEY]["component_dependencies"].empty


def test_column_configuration_uses_controlled_enum_options() -> None:
    from uml_diagrams.diagrams.component.gui.streamlit.render_tables_screen import (
        _column_config,
    )

    direction = _column_config("component_interfaces")["direction"]
    dependency_kind = _column_config("component_dependencies")["dependency_kind"]
    assert direction["type_config"]["options"] == ["provided", "required"]
    assert dependency_kind["type_config"]["options"] == ["dependency", "usage"]


def test_empty_dependency_table_accepts_dynamic_row_edits() -> None:
    app = _app()
    app.session_state["component:component_dependencies:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "mobile-uses-web",
                "client_component_id": "MobileApp",
                "supplier_component_id": "WebApp",
                "dependency_kind": "usage",
                "label": "client usage",
            }
        ],
        "deleted_rows": [],
    }
    app.run()

    assert not app.exception
    draft = app.session_state[DRAFTS_KEY]["component_dependencies"]
    assert len(draft) == 1
    assert draft.iloc[0]["dependency_kind"] == "usage"


def test_dynamic_component_row_deletion_updates_the_draft() -> None:
    app = _app()
    original_count = len(app.session_state[DRAFTS_KEY]["components"])
    app.session_state["component:components:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [0],
    }
    app.run()

    assert not app.exception
    assert len(app.session_state[DRAFTS_KEY]["components"]) == original_count - 1


def test_selected_table_save_uses_controller_and_only_requested_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved: list[str] = []
    monkeypatch.setattr(
        ComponentCsvWriter,
        "save_table",
        lambda self, table_name, data: saved.append(table_name),
    )
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Edited Mobile App"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    component_draft = app.session_state[DRAFTS_KEY]["components"].copy(deep=True)
    _button(app, "component:components:save").click().run()

    assert not app.exception
    assert saved == ["components"]
    assert any("Saved components" in item.value for item in app.success)


def test_persisted_integrity_requires_referenced_component_to_be_saved_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved: list[str] = []
    monkeypatch.setattr(
        ComponentCsvWriter,
        "save_table",
        lambda self, table_name, data: saved.append(table_name),
    )
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {"id": "draft-component", "name": "Draft Component", "package_name": ""}
        ],
        "deleted_rows": [],
    }
    app.session_state["component:component_interfaces:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-assignment",
                "component_id": "draft-component",
                "interface_id": "IHttpApi",
                "direction": "required",
            }
        ],
        "deleted_rows": [],
    }
    app.run()

    _button(app, "component:component_interfaces:save").click().run()
    assert not app.exception
    assert saved == []
    assert any("Save referenced records first" in item.value for item in app.error)

    _button(app, "component:components:save").click().run()
    assert not app.exception
    assert saved == ["components"]
    _button(app, "component:component_interfaces:save").click().run()
    assert not app.exception
    assert saved == ["components", "component_interfaces"]


def test_invalid_draft_blocks_save_and_generation_without_losing_edits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        ComponentCsvWriter,
        "save_table",
        lambda self, table_name, data: calls.append("save"),
    )
    monkeypatch.setattr(
        PlantUmlPngRenderer,
        "render",
        lambda self, source: calls.append("render") or _png_bytes(),
    )
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"id": ""}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()

    _button(app, "component:components:save").click().run()
    assert not app.exception
    assert not calls
    assert app.error
    assert app.session_state[DRAFTS_KEY]["components"].iloc[0]["id"] == ""
    assert any("edited component diagram contains invalid data" in item.value for item in app.error)
    assert not any("persisted component diagram invalid" in item.value for item in app.error)

    _button(app, "component:show-diagram").click().run()
    assert not app.exception
    assert not calls
    assert app.error
    assert app.session_state[DRAFTS_KEY]["components"].iloc[0]["id"] == ""


def test_writer_failure_reports_persistence_error_and_retains_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed_write(self, table_name, data):
        raise OSError("simulated disk error")

    monkeypatch.setattr(ComponentCsvWriter, "save_table", failed_write)
    app = _app()
    persisted_before = app.session_state[PERSISTED_KEY]
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Retained after write failure"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    draft_before_save = app.session_state[DRAFTS_KEY]["components"].copy(deep=True)

    _button(app, "component:components:save").click().run()

    assert not app.exception
    assert any("could not be saved" in item.value for item in app.error)
    assert any("Your edits have been retained" in item.value for item in app.error)
    assert "simulated disk error" in app.error[0].value
    assert app.session_state[PERSISTED_KEY] is persisted_before
    pd.testing.assert_frame_equal(
        app.session_state[DRAFTS_KEY]["components"], draft_before_save
    )


def test_generation_uses_unsaved_drafts_and_never_writes_csv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import streamlit as st

    png_bytes = _png_bytes()
    sources: list[str] = []
    download_calls: list[dict] = []
    hashes_before = _csv_hashes()
    original_download = st.download_button

    def render(self, source: str) -> bytes:
        sources.append(source)
        return png_bytes

    def unexpected_save(*args, **kwargs):
        raise AssertionError("Diagram generation must not save component CSV data.")

    def record_download(**kwargs):
        download_calls.append(kwargs)
        return original_download(**kwargs)

    monkeypatch.setattr(PlantUmlPngRenderer, "render", render)
    monkeypatch.setattr(ComponentCsvWriter, "save_table", unexpected_save)
    monkeypatch.setattr(st, "download_button", record_download)
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Unsaved Mobile App"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    _button(app, "component:show-diagram").click().run()

    assert not app.exception
    assert 'component "Unsaved Mobile App"' in sources[0]
    assert app.session_state[PREVIEW_KEY]["png"] == png_bytes
    assert app.session_state[PREVIEW_KEY]["tables"]["components"].iloc[0]["name"] == (
        "Unsaved Mobile App"
    )
    assert app.get("image")
    download_elements = app.get("download_button")
    assert {element.label for element in download_elements} == {
        "Download Diagram",
        "Download PlantUML",
    }
    assert [call["file_name"] for call in download_calls] == [
        "component-diagram.png",
        "component-diagram.puml",
    ]
    assert [call["mime"] for call in download_calls] == ["image/png", "text/plain"]
    assert download_calls[0]["data"] == app.session_state[PREVIEW_KEY]["png"]
    assert download_calls[1]["data"] == app.session_state[PREVIEW_KEY][
        "plantuml_source"
    ].encode("utf-8")
    assert _csv_hashes() == hashes_before


def test_edit_after_preview_invalidates_preview_and_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(PlantUmlPngRenderer, "render", lambda self, source: _png_bytes())
    app = _app()
    _button(app, "component:show-diagram").click().run()
    assert app.session_state[PREVIEW_KEY] is not None

    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Changed after preview"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()

    assert not app.exception
    assert app.session_state[PREVIEW_KEY] is None
    assert app.session_state[PREVIEW_STALE_KEY] is True
    assert any("preview was cleared" in item.value for item in app.warning)
    assert not app.get("image")
    assert not app.get("download_button")


def test_component_drafts_and_unchanged_preview_survive_navigation() -> None:
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Keep component draft"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    draft_before = app.session_state[DRAFTS_KEY]["components"].copy(deep=True)
    app.session_state[PREVIEW_KEY] = {
        "png": _png_bytes(),
        "tables": {name: table.copy(deep=True) for name, table in app.session_state[DRAFTS_KEY].items()},
        "plantuml_source": "verified source",
    }

    deployment_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Deployment Diagram"
    )
    app._page_hash = deployment_hash
    app.run()
    assert not app.exception
    component_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Component Diagram"
    )
    app._page_hash = component_hash
    app.run()

    assert not app.exception
    pd.testing.assert_frame_equal(app.session_state[DRAFTS_KEY]["components"], draft_before)
    assert app.session_state[DRAFTS_KEY]["components"].iloc[0]["name"] == (
        "Keep component draft"
    )
    assert app.session_state[PREVIEW_KEY]["plantuml_source"] == "verified source"
    assert app.get("image")
    assert {button.label for button in app.get("download_button")} == {
        "Download Diagram",
        "Download PlantUML",
    }


def test_navigation_does_not_save_or_generate_and_states_remain_independent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        ComponentCsvWriter,
        "save_table",
        lambda self, table_name, data: calls.append(f"save:{table_name}"),
    )
    monkeypatch.setattr(
        PlantUmlPngRenderer,
        "render",
        lambda self, source: calls.append("render") or _png_bytes(),
    )
    app = _app()
    app.session_state["component:components:editor"] = {
        "edited_rows": {0: {"name": "Unsaved across navigation"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    component_draft = app.session_state[DRAFTS_KEY]["components"].copy(deep=True)

    deployment_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Deployment Diagram"
    )
    app._page_hash = deployment_hash
    app.run()

    assert calls == []
    assert "nodes" in app.session_state["deployment:drafts"]
    assert DRAFTS_KEY in app.session_state
    pd.testing.assert_frame_equal(
        app.session_state[DRAFTS_KEY]["components"], component_draft
    )
    assert app.session_state[DRAFTS_KEY]["components"].iloc[0]["name"] == (
        "Unsaved across navigation"
    )


def test_component_page_configuration_remains_owned_by_unified_shell(monkeypatch):
    import streamlit as st

    original = st.set_page_config
    calls = []

    def record(**kwargs):
        calls.append(kwargs)
        return original(**kwargs)

    monkeypatch.setattr(st, "set_page_config", record)
    app = _app()

    assert not app.exception
    assert APP_TITLE == "Software Architecture Diagram Studio"
    assert len(calls) == 2  # One unified-shell call for each AppTest rerun.
