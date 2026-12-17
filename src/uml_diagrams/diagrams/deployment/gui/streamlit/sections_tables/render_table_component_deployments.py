# /src/deployment/gui/streamlit/sections_tables/render_table_component_deployments.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import ComponentDeployment
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import ComponentDeploymentsRawColumns


def _build_dataframe_component_deploy(
        data: tuple[ComponentDeployment, ...],
        columns: type[ComponentDeploymentsRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.COMPONENT: node.component_id,
            columns.NODE: node.node_id,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_component_deployments(
        data: tuple[ComponentDeployment, ...] | pd.DataFrame,
        columns: type[ComponentDeploymentsRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_component_deploy(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
