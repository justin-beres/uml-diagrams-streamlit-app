# /src/deployment/gui/streamlit/sections_tables/render_table_communication_paths.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import CommunicationPath
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import CommunicationPathsRawColumns


def _build_dataframe_comm_paths(
        data: tuple[CommunicationPath, ...],
        columns: type[CommunicationPathsRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.SOURCE_NODE: node.source_node_id,
            columns.TARGET_NODE: node.target_node_id,
            columns.PROTOCOL: node.protocol,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_comm_paths(
        data: tuple[CommunicationPath, ...] | pd.DataFrame,
        columns: type[CommunicationPathsRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_comm_paths(data=data, columns=columns)
    )
    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
