# /src/deployment/gui/streamlit/sections_tables/render_table_components.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentComponent
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import ComponentsRawColumns


def _build_dataframe_components(
        data: tuple[DeploymentComponent, ...],
        columns: type[ComponentsRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.TYPE: node.type,
            columns.ITEM_ID: node.id,
            columns.NAME: node.name,
            columns.DOMAIN: node.domain,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_components(
        data: tuple[DeploymentComponent, ...] | pd.DataFrame,
        columns: type[ComponentsRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_components(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )
    return edited_df
