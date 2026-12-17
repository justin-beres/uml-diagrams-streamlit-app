# /src/deployment/gui/streamlit/sections_tables/render_table_manifestations.py

import pandas as pd

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import Manifestation
from uml_diagrams.diagrams.deployment.gui.streamlit.sections_tables.utils_table_rendering import (
    normalize_column_headers,
    render_streamlit_table,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import ManifestationsRawColumns


def _build_dataframe_manifestations(
        data: tuple[Manifestation, ...],
        columns: type[ManifestationsRawColumns],
) -> pd.DataFrame:
    headers = columns.ORDER

    rows = [
        {
            columns.ARTIFACT: node.artifact_id,
            columns.COMPONENT: node.component_id,
        }
        for node in data
    ]

    df = pd.DataFrame.from_records(rows, columns=headers)
    df.columns = normalize_column_headers(headers)

    return df


def render_table_manifestations(
        data: tuple[Manifestation, ...] | pd.DataFrame,
        columns: type[ManifestationsRawColumns],
        title: str,
) -> pd.DataFrame:
    df = (
        data.copy()
        if isinstance(data, pd.DataFrame)
        else _build_dataframe_manifestations(data=data, columns=columns)
    )

    edited_df: pd.DataFrame = render_streamlit_table(
        title=title,
        df=df,
    )

    return edited_df
