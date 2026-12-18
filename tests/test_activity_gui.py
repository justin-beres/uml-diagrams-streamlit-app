from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityReadError,
    ActivityWriteError,
)
from uml_diagrams.diagrams.activity.domain.entities import (
    Activity,
    ActivityDiagram,
    ActivityNode,
    ActivityPartition,
    ControlFlow,
)
from uml_diagrams.diagrams.activity.domain.enums import ActivityNodeKind
from uml_diagrams.diagrams.activity.gui.streamlit.activity_table_mapper import (
    activity_model_from_tables,
    tables_from_activity_model,
)
from uml_diagrams.diagrams.activity.gui.streamlit.render_activity_page import (
    DRAFTS_KEY,
    PERSISTED_KEY,
    PREVIEW_KEY,
    PREVIEW_STALE_KEY,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


ROOT = Path(__file__).resolve().parents[1]
UNIFIED_ENTRY = ROOT / "src" / "main" / "main.py"


@pytest.fixture(autouse=True)
def _use_isolated_application_data(isolated_application_data, request) -> None:
    request.module.APP_TEST_DATA = isolated_application_data


def _app() -> AppTest:
    app = AppTest.from_file(str(UNIFIED_ENTRY), default_timeout=30).run()
    activity_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Activity Diagram"
    )
    app._page_hash = activity_hash
    return app.run()


def _button(app: AppTest, key: str):
    return next(button for button in app.button if button.key == key)


def _csv_hashes() -> dict[str, bytes]:
    return {
        path.name: sha256(path.read_bytes()).digest()
        for path in APP_TEST_DATA.activity_directory.glob("*.csv")
    }


def _png_bytes() -> bytes:
    output = BytesIO()
    Image.new("RGB", (2, 2), "white").save(output, format="PNG")
    return output.getvalue()


def _authentication_model() -> ActivityDiagram:
    return ActivityDiagram(
        activity=Activity(
            "authentication",
            "Authenticate User",
            "Validate credentials and establish a session",
        ),
        partitions=(
            ActivityPartition("user", "User", 10),
            ActivityPartition("application", "Streamlit Application", 20),
            ActivityPartition("firebase", "Firebase Authentication", 30),
        ),
        nodes=(
            ActivityNode("start", ActivityNodeKind.INITIAL, partition_id="user"),
            ActivityNode("submit", ActivityNodeKind.ACTION, "Submit credentials", "user"),
            ActivityNode(
                "authenticate",
                ActivityNodeKind.ACTION,
                "Authenticate credentials",
                "firebase",
            ),
            ActivityNode("valid", ActivityNodeKind.DECISION, "Credentials valid?", "application"),
            ActivityNode("success", ActivityNodeKind.ACTION, "Create session", "application"),
            ActivityNode("failure", ActivityNodeKind.ACTION, "Display error", "application"),
            ActivityNode("final_success", ActivityNodeKind.ACTIVITY_FINAL, partition_id="application"),
            ActivityNode("final_failure", ActivityNodeKind.ACTIVITY_FINAL, partition_id="application"),
        ),
        edges=(
            ControlFlow("e01", "start", "submit", 10),
            ControlFlow("e02", "submit", "authenticate", 10),
            ControlFlow("e03", "authenticate", "valid", 10),
            ControlFlow("e04", "valid", "success", 10, "valid credentials"),
            ControlFlow("e05", "valid", "failure", 20, "else"),
            ControlFlow("e06", "success", "final_success", 10),
            ControlFlow("e07", "failure", "final_failure", 10),
        ),
    )


def test_activity_page_loads_five_editors_and_uses_fixed_and_dynamic_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import uml_diagrams.diagrams.activity.gui.streamlit.render_tables_screen as screen

    original_editor = screen.render_data_editor
    row_modes: dict[str, str] = {}

    def record_editor(data, *, key: str, num_rows: str = "dynamic", **kwargs):
        row_modes[key] = num_rows
        return original_editor(data, key=key, num_rows=num_rows, **kwargs)

    monkeypatch.setattr(screen, "render_data_editor", record_editor)
    app = _app()

    assert not app.exception
    assert app.title[0].value == "Activity Diagram"
    assert [item.label for item in app.expander[-5:]] == [
        "01 Activity",
        "02 Activity Partitions",
        "03 Activity Nodes",
        "04 Control Node Pairs",
        "05 Activity Edges",
    ]
    assert len(app.data_editor) == 5
    assert [tuple(editor.value.columns) for editor in app.data_editor] == [
        ("id", "name", "description"),
        ("id", "name", "display_order"),
        ("id", "label", "node_kind", "partition_id"),
        ("id", "structure_kind", "opening_node_id", "closing_node_id"),
        ("id", "source_node_id", "target_node_id", "guard", "branch_order"),
    ]
    assert row_modes == {
        "activity:activities:editor": "fixed",
        "activity:activity_partitions:editor": "dynamic",
        "activity:activity_nodes:editor": "dynamic",
        "activity:control_node_pairs:editor": "dynamic",
        "activity:activity_edges:editor": "dynamic",
    }
    assert sum(button.label == "Save Changes" for button in app.button) == 5
    assert len(app.session_state[DRAFTS_KEY]) == 5
    assert len(app.session_state[PERSISTED_KEY].nodes) == 11


def test_initial_activity_load_occurs_only_when_activity_page_is_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
        ActivityCsvReader,
    )

    calls = []
    original_load = ActivityCsvReader.load

    def record_load(self):
        calls.append(self._data_directory)
        return original_load(self)

    monkeypatch.setattr(ActivityCsvReader, "load", record_load)
    app = AppTest.from_file(str(UNIFIED_ENTRY), default_timeout=30).run()
    assert not app.exception
    assert calls == []

    activity_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Activity Diagram"
    )
    app._page_hash = activity_hash
    app.run()
    assert len(calls) == 1
    app.run()
    assert len(calls) == 1


def test_activity_metadata_save_is_independent_and_keeps_other_drafts() -> None:
    app = _app()
    hashes_before = _csv_hashes()
    app.session_state["activity:activities:editor"] = {
        "edited_rows": {0: {"name": "Unsaved title"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {1: {"label": "Unsaved node label"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "activity:activities:save").click().run()

    assert not app.exception
    after = _csv_hashes()
    assert after["activities.csv"] != hashes_before["activities.csv"]
    assert all(after[name] == hashes_before[name] for name in hashes_before if name != "activities.csv")
    assert app.session_state[PERSISTED_KEY].activity.name == "Unsaved title"
    assert app.session_state[PERSISTED_KEY].nodes[1].label == "Receive request"
    assert app.session_state[DRAFTS_KEY]["activity_nodes"].iloc[1]["label"] == (
        "Unsaved node label"
    )


def test_node_save_is_rejected_until_new_partition_is_persisted_first() -> None:
    app = _app()
    hashes_before = _csv_hashes()
    app.session_state["activity:activity_partitions:editor"] = {
        "edited_rows": {},
        "added_rows": [{"id": "draft-lane", "name": "Draft Lane", "display_order": 40}],
        "deleted_rows": [],
    }
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-action",
                "label": "New draft action",
                "node_kind": "action",
                "partition_id": "draft-lane",
            }
        ],
        "deleted_rows": [],
    }
    _button(app, "activity:activity_nodes:save").click().run()

    assert not app.exception
    assert _csv_hashes() == hashes_before
    assert any("persisted activity invalid" in message.value for message in app.error)
    assert "draft-lane" in app.session_state[DRAFTS_KEY][
        "activity_partitions"
    ]["id"].tolist()
    assert "draft-action" in app.session_state[DRAFTS_KEY]["activity_nodes"]["id"].tolist()

    _button(app, "activity:activity_partitions:save").click().run()
    assert not app.exception
    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception
    assert "draft-lane" in APP_TEST_DATA.activity_directory.joinpath(
        "activity_partitions.csv"
    ).read_text(encoding="utf-8")
    assert "draft-action" in APP_TEST_DATA.activity_directory.joinpath(
        "activity_nodes.csv"
    ).read_text(encoding="utf-8")


def test_new_nodes_must_be_saved_before_an_edge_referencing_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    render_calls = []
    monkeypatch.setattr(
        PlantUmlPngRenderer,
        "render",
        lambda self, source: render_calls.append(source),
    )
    app = _app()
    hashes_before = _csv_hashes()
    persisted_before = app.session_state[PERSISTED_KEY]
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-source",
                "label": "Draft source action",
                "node_kind": "action",
                "partition_id": "service",
            },
            {
                "id": "draft-target",
                "label": "Draft target action",
                "node_kind": "action",
                "partition_id": "service",
            },
        ],
        "deleted_rows": [],
    }
    app.session_state["activity:activity_edges:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-edge",
                "source_node_id": "draft-source",
                "target_node_id": "draft-target",
                "guard": "",
                "branch_order": 10,
            }
        ],
        "deleted_rows": [],
    }

    _button(app, "activity:activity_edges:save").click().run()

    assert not app.exception
    assert _csv_hashes() == hashes_before
    assert app.session_state[PERSISTED_KEY] is persisted_before
    assert {"draft-source", "draft-target"}.issubset(
        set(app.session_state[DRAFTS_KEY]["activity_nodes"]["id"])
    )
    assert "draft-edge" in app.session_state[DRAFTS_KEY]["activity_edges"]["id"].tolist()
    displayed = "\n".join(str(item.value) for item in app.markdown)
    assert "ACT-EDGE-SOURCE-REFERENCE" in displayed
    assert "ACT-EDGE-TARGET-REFERENCE" in displayed
    assert any("Save referenced records first" in item.value for item in app.error)

    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception
    after_nodes = _csv_hashes()
    assert after_nodes["activity_nodes.csv"] != hashes_before["activity_nodes.csv"]
    assert all(
        after_nodes[name] == hashes_before[name]
        for name in hashes_before
        if name != "activity_nodes.csv"
    )
    assert {"draft-source", "draft-target"}.issubset(
        {node.id for node in app.session_state[PERSISTED_KEY].nodes}
    )
    assert app.session_state[PERSISTED_KEY] is not persisted_before
    assert "draft-edge" in app.session_state[DRAFTS_KEY]["activity_edges"]["id"].tolist()

    _button(app, "activity:activity_edges:save").click().run()
    assert not app.exception
    after_edges = _csv_hashes()
    assert after_edges["activity_edges.csv"] != after_nodes["activity_edges.csv"]
    assert all(
        after_edges[name] == after_nodes[name]
        for name in after_nodes
        if name != "activity_edges.csv"
    )
    assert "draft-edge" in {edge.id for edge in app.session_state[PERSISTED_KEY].edges}
    assert app.session_state.get(PREVIEW_KEY) is None
    assert render_calls == []


def test_new_control_pair_nodes_must_be_saved_before_the_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    render_calls = []
    monkeypatch.setattr(
        PlantUmlPngRenderer,
        "render",
        lambda self, source: render_calls.append(source),
    )
    app = _app()
    hashes_before = _csv_hashes()
    persisted_before = app.session_state[PERSISTED_KEY]
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-decision",
                "label": "Draft decision",
                "node_kind": "decision",
                "partition_id": "service",
            },
            {
                "id": "draft-merge",
                "node_kind": "merge",
                "partition_id": "service",
            },
        ],
        "deleted_rows": [],
    }
    app.session_state["activity:control_node_pairs:editor"] = {
        "edited_rows": {},
        "added_rows": [
            {
                "id": "draft-decision-region",
                "structure_kind": "decision_merge",
                "opening_node_id": "draft-decision",
                "closing_node_id": "draft-merge",
            }
        ],
        "deleted_rows": [],
    }

    _button(app, "activity:control_node_pairs:save").click().run()

    assert not app.exception
    assert _csv_hashes() == hashes_before
    assert app.session_state[PERSISTED_KEY] is persisted_before
    assert {"draft-decision", "draft-merge"}.issubset(
        set(app.session_state[DRAFTS_KEY]["activity_nodes"]["id"])
    )
    assert "draft-decision-region" in app.session_state[DRAFTS_KEY][
        "control_node_pairs"
    ]["id"].tolist()
    displayed = "\n".join(str(item.value) for item in app.markdown)
    assert "ACT-PAIR-REFERENCE" in displayed
    assert any("Save referenced records first" in item.value for item in app.error)

    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception
    after_nodes = _csv_hashes()
    assert after_nodes["activity_nodes.csv"] != hashes_before["activity_nodes.csv"]
    assert all(
        after_nodes[name] == hashes_before[name]
        for name in hashes_before
        if name != "activity_nodes.csv"
    )
    assert app.session_state[PERSISTED_KEY] is not persisted_before
    assert "draft-decision-region" in app.session_state[DRAFTS_KEY][
        "control_node_pairs"
    ]["id"].tolist()

    _button(app, "activity:control_node_pairs:save").click().run()
    assert not app.exception
    after_pairs = _csv_hashes()
    assert after_pairs["control_node_pairs.csv"] != after_nodes["control_node_pairs.csv"]
    assert all(
        after_pairs[name] == after_nodes[name]
        for name in after_nodes
        if name != "control_node_pairs.csv"
    )
    assert "draft-decision-region" in {
        pair.id for pair in app.session_state[PERSISTED_KEY].control_pairs
    }
    assert app.session_state.get(PREVIEW_KEY) is None
    assert render_calls == []


def test_writer_failure_preserves_current_draft_and_persisted_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed_write(self, table, model):
        raise ActivityWriteError("test write failure")

    monkeypatch.setattr(ActivityCsvWriter, "save_table", failed_write)
    app = _app()
    persisted = app.session_state[PERSISTED_KEY]
    app.session_state["activity:activities:editor"] = {
        "edited_rows": {0: {"name": "Draft retained after failure"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "activity:activities:save").click().run()

    assert not app.exception
    assert app.session_state[PERSISTED_KEY] is persisted
    assert app.session_state[DRAFTS_KEY]["activities"].iloc[0]["name"] == (
        "Draft retained after failure"
    )
    assert any("could not be saved" in item.value for item in app.error)
    assert not app.success


@pytest.mark.parametrize(
    ("table", "row", "column", "value", "filename"),
    [
        ("activities", 0, "name", "Edited metadata", "activities.csv"),
        (
            "activity_partitions",
            0,
            "name",
            "Edited partition",
            "activity_partitions.csv",
        ),
        ("activity_nodes", 1, "label", "Edited action", "activity_nodes.csv"),
        (
            "control_node_pairs",
            0,
            "id",
            "decision-region-edited",
            "control_node_pairs.csv",
        ),
        ("activity_edges", 5, "guard", "acceptable request", "activity_edges.csv"),
    ],
)
def test_each_save_control_writes_only_its_selected_table(
    table: str,
    row: int,
    column: str,
    value: str,
    filename: str,
) -> None:
    app = _app()
    before = _csv_hashes()
    key = f"activity:{table}:editor"
    app.session_state[key] = {
        "edited_rows": {row: {column: value}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, f"activity:{table}:save").click().run()

    assert not app.exception
    after = _csv_hashes()
    assert after[filename] != before[filename]
    assert all(after[name] == before[name] for name in before if name != filename)
    assert app.success


def test_referenced_node_deletion_requires_saving_its_edges_first() -> None:
    app = _app()
    before = _csv_hashes()
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [1],
    }
    app.session_state["activity:activity_edges:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [0, 1],
    }
    _button(app, "activity:activity_nodes:save").click().run()

    assert not app.exception
    assert _csv_hashes() == before
    assert any("persisted activity invalid" in item.value for item in app.error)
    _button(app, "activity:activity_edges:save").click().run()
    assert not app.exception
    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception
    assert "receive" not in APP_TEST_DATA.activity_directory.joinpath(
        "activity_nodes.csv"
    ).read_text(encoding="utf-8")


def test_referenced_partition_deletion_requires_node_assignment_save_first() -> None:
    app = _app()
    before = _csv_hashes()
    app.session_state["activity:activity_partitions:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [2],
    }
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {8: {"partition_id": ""}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "activity:activity_partitions:save").click().run()

    assert not app.exception
    assert _csv_hashes() == before
    assert any("persisted activity invalid" in item.value for item in app.error)
    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception
    _button(app, "activity:activity_partitions:save").click().run()
    assert not app.exception
    assert "audit" not in APP_TEST_DATA.activity_directory.joinpath(
        "activity_partitions.csv"
    ).read_text(encoding="utf-8")


def test_control_node_deletion_requires_saving_pair_removal_first() -> None:
    app = _app()
    app.session_state["activity:activity_edges:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [4, 5, 6],
    }
    app.session_state["activity:control_node_pairs:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [0],
    }
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {},
        "added_rows": [],
        "deleted_rows": [4],
    }
    _button(app, "activity:activity_edges:save").click().run()
    assert not app.exception

    before_rejected_save = _csv_hashes()
    _button(app, "activity:activity_nodes:save").click().run()

    assert not app.exception
    assert _csv_hashes() == before_rejected_save
    assert any("persisted activity invalid" in item.value for item in app.error)
    assert any("ACT-PAIR-REFERENCE" in str(element.value) for element in app.markdown)
    _button(app, "activity:control_node_pairs:save").click().run()
    assert not app.exception
    _button(app, "activity:activity_nodes:save").click().run()
    assert not app.exception


def test_load_failure_does_not_fabricate_activity_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
        ActivityCsvReader,
    )

    def fail_load(self):
        raise ActivityReadError("activity data unavailable")

    monkeypatch.setattr(ActivityCsvReader, "load", fail_load)
    app = _app()

    assert not app.exception
    assert any("Could not load activity source tables" in item.value for item in app.error)
    assert PERSISTED_KEY not in app.session_state
    assert DRAFTS_KEY not in app.session_state


def test_invalid_generation_displays_structured_issues_without_rendering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def unexpected_render(self, source):
        calls.append(source)
        raise AssertionError("Invalid activity must not reach rendering.")

    monkeypatch.setattr(PlantUmlPngRenderer, "render", unexpected_render)
    app = _app()
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {1: {"label": ""}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "activity:show-diagram").click().run()

    assert not app.exception
    assert calls == []
    assert any("cannot be generated" in item.value for item in app.error)
    assert any("Validation details" == item.label for item in app.expander)
    assert app.session_state.get(PREVIEW_KEY) is None


def test_show_diagram_uses_unsaved_values_and_downloads_match_preview(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    png_bytes = _png_bytes()
    rendered_sources: list[str] = []
    download_calls: list[dict] = []
    hashes_before = _csv_hashes()
    original_download = st.download_button

    def render(self, source: str) -> bytes:
        rendered_sources.append(source)
        return png_bytes

    def record_download(**kwargs):
        download_calls.append(kwargs)
        return original_download(**kwargs)

    monkeypatch.setattr(PlantUmlPngRenderer, "render", render)
    monkeypatch.setattr(st, "download_button", record_download)
    app = _app()
    persisted_before = app.session_state[PERSISTED_KEY]
    app.session_state["activity:activities:editor"] = {
        "edited_rows": {0: {"name": "Unsaved Authenticate"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {1: {"label": "Unsaved receive request"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    _button(app, "activity:show-diagram").click().run()

    assert not app.exception
    source = rendered_sources[0]
    assert "title Unsaved Authenticate" in source
    assert "Unsaved receive request" in source
    assert app.session_state[PREVIEW_KEY]["png"] == png_bytes
    assert app.session_state[PREVIEW_KEY]["plantuml_source"] == source
    assert app.session_state[PREVIEW_KEY]["tables"]["activities"].iloc[0]["name"] == (
        "Unsaved Authenticate"
    )
    assert app.session_state[PERSISTED_KEY] is persisted_before
    assert _csv_hashes() == hashes_before
    assert [call["file_name"] for call in download_calls] == [
        "activity-diagram.png",
        "activity-diagram.puml",
    ]
    assert [call["mime"] for call in download_calls] == ["image/png", "text/plain"]
    assert download_calls[0]["data"] == png_bytes
    assert download_calls[1]["data"] == source.encode("utf-8")
    assert app.get("image")


def test_changed_editor_data_invalidates_preview_and_both_downloads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(PlantUmlPngRenderer, "render", lambda self, source: _png_bytes())
    app = _app()
    _button(app, "activity:show-diagram").click().run()
    assert app.session_state[PREVIEW_KEY] is not None

    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {1: {"label": "Changed after preview"}},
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


def test_activity_draft_and_unchanged_preview_survive_page_navigation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(PlantUmlPngRenderer, "render", lambda self, source: _png_bytes())
    app = _app()
    app.session_state["activity:activity_nodes:editor"] = {
        "edited_rows": {1: {"label": "Keep this activity draft"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    _button(app, "activity:show-diagram").click().run()
    draft_before = app.session_state[DRAFTS_KEY]["activity_nodes"].copy(deep=True)

    component_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Component Diagram"
    )
    app._page_hash = component_hash
    app.run()
    activity_hash = next(
        page_hash
        for page_hash, page in app._registered_pages.items()
        if page["page_name"] == "Activity Diagram"
    )
    app._page_hash = activity_hash
    app.run()

    assert not app.exception
    pd.testing.assert_frame_equal(
        app.session_state[DRAFTS_KEY]["activity_nodes"], draft_before
    )
    assert app.session_state[PREVIEW_KEY] is not None
    assert app.get("image")
    assert {button.label for button in app.get("download_button")} == {
        "Download Diagram",
        "Download PlantUML",
    }
    assert "component:drafts" in app.session_state
    assert "deployment:drafts" in app.session_state


def test_successful_save_preserves_preview_when_editor_inputs_are_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(PlantUmlPngRenderer, "render", lambda self, source: _png_bytes())
    app = _app()
    _button(app, "activity:show-diagram").click().run()
    previous_preview = app.session_state[PREVIEW_KEY]

    _button(app, "activity:activities:save").click().run()

    assert not app.exception
    assert app.session_state[PREVIEW_KEY] == previous_preview
    assert app.get("image")
    assert len(app.get("download_button")) == 2


def test_failed_regeneration_keeps_previous_matching_preview(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def renderer(self, source):
        calls.append(source)
        if len(calls) == 1:
            return _png_bytes()
        from uml_diagrams.application.ports.plantuml_renderer import (
            PlantUmlRenderingError,
        )

        raise PlantUmlRenderingError("renderer unavailable")

    monkeypatch.setattr(PlantUmlPngRenderer, "render", renderer)
    app = _app()
    _button(app, "activity:show-diagram").click().run()
    previous_preview = app.session_state[PREVIEW_KEY]

    _button(app, "activity:show-diagram").click().run()

    assert not app.exception
    assert len(calls) == 2
    assert app.session_state[PREVIEW_KEY] == previous_preview
    assert any("could not render" in item.value.lower() for item in app.error)
    assert app.get("image")
    assert len(app.get("download_button")) == 2


@pytest.mark.parametrize(
    ("dataset", "expected_title", "expected_labels"),
    [
        ("canonical", "Process Request", ("Receive request", "Write audit record")),
        ("authentication", "Authenticate User", ("Submit credentials", "Display error")),
    ],
)
def test_actual_activity_rendering_through_unified_controller(
    dataset: str,
    expected_title: str,
    expected_labels: tuple[str, ...],
) -> None:
    if dataset == "authentication":
        writer = ActivityCsvWriter(APP_TEST_DATA.activity_directory)
        model = _authentication_model()
        for table in ActivityTableKind:
            writer.save_table(table, model)
    hashes_before = _csv_hashes()
    app = _app()
    _button(app, "activity:show-diagram").click().run()

    assert not app.exception
    preview = app.session_state[PREVIEW_KEY]
    assert f"title {expected_title}" in preview["plantuml_source"]
    assert all(label in preview["plantuml_source"] for label in expected_labels)
    assert preview["png"].startswith(b"\x89PNG\r\n\x1a\n")
    assert len(preview["png"]) > 500
    with Image.open(__import__("io").BytesIO(preview["png"])) as image:
        assert image.width > 0 and image.height > 0
    assert _csv_hashes() == hashes_before
