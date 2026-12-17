# /src/deployment/gui/streamlit/sections_tables/render_table_artifacts.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentArtifact
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import ArtifactsRawColumns


def _build_dataframe_artifacts(
        data: tuple[DeploymentArtifact, ...],
        columns: type[ArtifactsRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.ITEM_ID: node.id,
            columns.NAME: node.name,
            columns.DEPLOYED_TO_NODE: node.deployed_to_node_id,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_artifacts_table(
        data: tuple[DeploymentArtifact, ...] | pd.DataFrame,
        columns: type[ArtifactsRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_artifacts(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
