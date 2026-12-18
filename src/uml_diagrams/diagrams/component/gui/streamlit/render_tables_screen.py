from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
import streamlit as st

from uml_diagrams.diagrams.component.infrastructure.persistence.csv_schemas import (
    COMPONENT_TABLE_COLUMNS,
)


TABLE_SPECS = (
    ("components", "Components"),
    ("interfaces", "Interfaces"),
    ("component_interfaces", "Component Interfaces"),
    ("assembly_connectors", "Assembly Connectors"),
    ("component_dependencies", "Component Dependencies"),
)


def render_tables_screen(
    drafts: Mapping[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], set[str]]:
    st.subheader("Component Data")
    edited_tables: dict[str, pd.DataFrame] = {}
    save_requests: set[str] = set()

    for table_name, title in TABLE_SPECS:
        with st.expander(title, expanded=False):
            edited_tables[table_name] = st.data_editor(
                drafts[table_name],
                key=f"component:{table_name}:editor",
                num_rows="dynamic",
                width="stretch",
                hide_index=True,
                column_config=_column_config(table_name),
            )
            if st.button(
                "Save Changes",
                key=f"component:{table_name}:save",
            ):
                save_requests.add(table_name)

    return edited_tables, save_requests


def _column_config(table_name: str) -> dict[str, object]:
    columns = COMPONENT_TABLE_COLUMNS[table_name]
    if table_name == "component_interfaces":
        return {
            "id": st.column_config.TextColumn("ID"),
            "component_id": st.column_config.TextColumn("Component ID"),
            "interface_id": st.column_config.TextColumn("Interface ID"),
            "direction": st.column_config.SelectboxColumn(
                "Direction",
                options=["provided", "required"],
                required=True,
            ),
        }
    if table_name == "component_dependencies":
        return {
            "id": st.column_config.TextColumn("ID"),
            "client_component_id": st.column_config.TextColumn("Client Component ID"),
            "supplier_component_id": st.column_config.TextColumn("Supplier Component ID"),
            "dependency_kind": st.column_config.SelectboxColumn(
                "Dependency Kind",
                options=["dependency", "usage"],
                required=True,
            ),
            "label": st.column_config.TextColumn("Label"),
        }
    labels = {
        "id": "ID",
        "name": "Name",
        "package_name": "Package Name",
        "description": "Description",
        "required_assignment_id": "Required Assignment ID",
        "provided_assignment_id": "Provided Assignment ID",
        "label": "Label",
    }
    return {
        column: st.column_config.TextColumn(labels[column])
        for column in columns
    }
