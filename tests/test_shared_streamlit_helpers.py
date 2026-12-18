from __future__ import annotations

import pandas as pd
import streamlit as st

from uml_diagrams.gui.streamlit.shared import (
    copy_table_collection,
    get_table_drafts,
    initialize_table_drafts,
    render_data_editor,
    render_diagram_preview,
    render_stale_preview_warning,
    store_table_drafts,
    table_collections_equal,
)


def test_table_collection_copy_and_comparison_are_independent() -> None:
    source = {"nodes": pd.DataFrame({"id": ["one"]})}
    copied = copy_table_collection(source)

    assert table_collections_equal(source, copied)
    copied["nodes"].loc[0, "id"] = "draft"
    assert source["nodes"].loc[0, "id"] == "one"
    assert not table_collections_equal(source, copied)
    assert not table_collections_equal(source, {"other": source["nodes"]})


def test_session_draft_initialization_is_once_and_namespaced() -> None:
    state: dict[str, object] = {}
    calls: list[str] = []

    def source_factory():
        calls.append("loaded")
        return {"table": pd.DataFrame({"value": [1]})}

    first = initialize_table_drafts(state, "diagram:drafts", source_factory)
    first["table"].loc[0, "value"] = 2
    second = initialize_table_drafts(state, "diagram:drafts", source_factory)

    assert calls == ["loaded"]
    assert second["table"].loc[0, "value"] == 2
    assert get_table_drafts(state, "other:drafts") == {}


def test_storing_drafts_copies_frames_and_keeps_session_keys_independent() -> None:
    state: dict[str, object] = {}
    tables = {"table": pd.DataFrame({"value": ["draft"]})}
    stored = store_table_drafts(state, "deployment:drafts", tables)
    tables["table"].loc[0, "value"] = "changed later"

    assert stored["table"].loc[0, "value"] == "draft"
    assert get_table_drafts(state, "component:drafts") == {}


def test_data_editor_uses_common_options_and_passes_feature_configuration(
    monkeypatch,
) -> None:
    frame = pd.DataFrame({"id": ["one"]})
    column_config = {"id": st.column_config.TextColumn("ID")}
    calls: list[tuple[object, dict]] = []

    def data_editor(data, **kwargs):
        calls.append((data, kwargs))
        return data

    monkeypatch.setattr(st, "data_editor", data_editor)
    result = render_data_editor(
        frame,
        key="component:components:editor",
        column_config=column_config,
        disabled=["id"],
    )

    assert result is frame
    assert calls == [
        (
            frame,
            {
                "key": "component:components:editor",
                "num_rows": "dynamic",
                "width": "stretch",
                "hide_index": True,
                "disabled": ["id"],
                "column_config": column_config,
            },
        )
    ]


def test_shared_diagram_preview_renders_matching_download_payloads(monkeypatch) -> None:
    image_calls: list[bytes] = []
    download_calls: list[dict] = []
    monkeypatch.setattr(st, "image", lambda data, **kwargs: image_calls.append(data))
    monkeypatch.setattr(
        st,
        "download_button",
        lambda **kwargs: download_calls.append(kwargs),
    )
    png = b"png preview bytes"
    source = "@startuml\nA -> B\n@enduml"

    render_diagram_preview(
        png_bytes=png,
        plantuml_source=source,
        png_filename="deployment-diagram.png",
        plantuml_filename="deployment-diagram.puml",
        png_widget_key="deployment:download-diagram",
        plantuml_widget_key="deployment:download-plantuml",
    )

    assert image_calls == [png]
    assert [call["data"] for call in download_calls] == [png, source.encode("utf-8")]
    assert [call["file_name"] for call in download_calls] == [
        "deployment-diagram.png",
        "deployment-diagram.puml",
    ]
    assert [call["mime"] for call in download_calls] == ["image/png", "text/plain"]
    assert [call["key"] for call in download_calls] == [
        "deployment:download-diagram",
        "deployment:download-plantuml",
    ]


def test_shared_stale_preview_warning_includes_feature_name(monkeypatch) -> None:
    messages: list[str] = []
    monkeypatch.setattr(st, "warning", messages.append)

    render_stale_preview_warning("component")

    assert messages == [
        "The previous preview was cleared because component table data changed. "
        "Generate a new diagram to preview the current edits."
    ]
