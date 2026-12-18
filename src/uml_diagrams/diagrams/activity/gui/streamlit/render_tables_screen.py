from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
import streamlit as st

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind,
    ControlStructureKind,
)
from uml_diagrams.diagrams.activity.gui.streamlit.table_definitions import (
    ACTIVITY_TABLE_COLUMNS,
    ACTIVITY_TABLE_SPECS,
)
from uml_diagrams.gui.streamlit.shared import render_data_editor


def render_tables_screen(
    drafts: Mapping[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], set[ActivityTableKind], bool]:
    st.subheader("Activity Data")
    edited_tables: dict[str, pd.DataFrame] = {}
    save_requests: set[ActivityTableKind] = set()

    for table, title, dynamic_rows in ACTIVITY_TABLE_SPECS:
        key = table.value
        with st.expander(title, expanded=False):
            edited_tables[key] = render_data_editor(
                drafts[key],
                key=f"activity:{key}:editor",
                num_rows="dynamic" if dynamic_rows else "fixed",
                column_config=_column_config(table),
            )
            if st.button("Save Changes", key=f"activity:{key}:save"):
                save_requests.add(table)

    show_diagram = st.button("Show Diagram", key="activity:show-diagram")
    return edited_tables, save_requests, show_diagram


def _column_config(table: ActivityTableKind) -> dict[str, object]:
    columns = ACTIVITY_TABLE_COLUMNS[table.value]
    if table == ActivityTableKind.NODES:
        return {
            "id": st.column_config.TextColumn("ID"),
            "label": st.column_config.TextColumn("Label"),
            "node_kind": st.column_config.SelectboxColumn(
                "Node Kind",
                options=[kind.value for kind in ActivityNodeKind],
                required=True,
            ),
            "partition_id": st.column_config.TextColumn("Partition ID"),
        }
    if table == ActivityTableKind.CONTROL_NODE_PAIRS:
        return {
            "id": st.column_config.TextColumn("ID"),
            "structure_kind": st.column_config.SelectboxColumn(
                "Structure Kind",
                options=[kind.value for kind in ControlStructureKind],
                required=True,
            ),
            "opening_node_id": st.column_config.TextColumn("Opening Node ID"),
            "closing_node_id": st.column_config.TextColumn("Closing Node ID"),
        }
    if table == ActivityTableKind.PARTITIONS:
        return {
            "id": st.column_config.TextColumn("ID"),
            "name": st.column_config.TextColumn("Name"),
            "display_order": st.column_config.NumberColumn(
                "Display Order", format="%d", step=1
            ),
        }
    if table == ActivityTableKind.EDGES:
        return {
            "id": st.column_config.TextColumn("ID"),
            "source_node_id": st.column_config.TextColumn("Source Node ID"),
            "target_node_id": st.column_config.TextColumn("Target Node ID"),
            "guard": st.column_config.TextColumn("Guard"),
            "branch_order": st.column_config.NumberColumn(
                "Branch Order", format="%d", step=1
            ),
        }
    labels = {"id": "ID", "name": "Name", "description": "Description"}
    return {
        column: st.column_config.TextColumn(labels[column])
        for column in columns
    }
