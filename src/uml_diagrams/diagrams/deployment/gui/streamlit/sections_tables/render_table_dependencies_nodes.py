# /src/deployment/gui/streamlit/sections_tables/render_table_dependencies_nodes.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import NodeDependency
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import NodeDependenciesRawColumns


def _build_dataframe_dependencies_nodes(
        data: tuple[NodeDependency, ...],
        columns: type[NodeDependenciesRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.SOURCE_ID: node.source_id,
            columns.TARGET_ID: node.target_id,
            columns.LABEL: node.label,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_dependencies_nodes(
        data: tuple[NodeDependency, ...] | pd.DataFrame,
        columns: type[NodeDependenciesRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_dependencies_nodes(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
