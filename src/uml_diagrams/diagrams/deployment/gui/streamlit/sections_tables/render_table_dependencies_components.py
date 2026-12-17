# /src/deployment/gui/streamlit/sections_tables/render_table_dependencies_components.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    ComponentDependency
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import ComponentDependenciesRawColumns


def _build_dataframe_nodes(
        data: tuple[ComponentDependency, ...],
        columns: type[ComponentDependenciesRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.SOURCE_COMPONENT_ID: node.source_component_id,
            columns.TARGET_COMPONENT_ID: node.target_component_id,
            columns.RELATIONSHIP: node.relationship,
            columns.LABEL: node.label,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_component_dependencies(
        data: tuple[ComponentDependency, ...] | pd.DataFrame,
        columns: type[ComponentDependenciesRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_nodes(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
