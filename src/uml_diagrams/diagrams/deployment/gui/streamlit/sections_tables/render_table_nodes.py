# /src/deployment/gui/streamlit/sections_tables/render_table_nodes.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentNode
)
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import NodesRawColumns


def _build_dataframe_nodes(
        data: tuple[DeploymentNode, ...],
        columns: type[NodesRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.ITEM_ID: node.id,
            columns.NAME: node.name,
            columns.KIND: node.kind,
            columns.PARENT_NODE: node.parent_node_id,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_nodes_table(
        data: tuple[DeploymentNode, ...] | pd.DataFrame,
        columns: type[NodesRawColumns],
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
