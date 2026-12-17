# src/gui/streamlit/screens/pca_model/inputs/subsection_inputs_pca_availability.py
from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    to_decimal_type,
    PcaTimeAvailabilityInputs,
    PCA_INPUTS_TEXT_NOTES_LOOKUP,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_availability,
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import PCA_DEFAULT_INPUTS


def render_pca_time_availability(
        title: str,
) -> PcaTimeAvailabilityInputs:
    # st.markdown("**PCA Availability**")

    format_expander_pca_availability()

    with st.expander(
        label=title,
            expanded=False,
            key="pca_time_availability_expander",
    ):
        col1, _ = st.columns(
            [1, 2],
            gap="medium",
        )

        with col1:
            weeks = to_decimal_type(
                st.number_input(
                    "Weeks per Month",
                    min_value=0.01,
                    value=float(PCA_DEFAULT_INPUTS.weeks_per_month),
                    step=0.1,
                    key="pca_weeks_per_month",
                    help=PCA_INPUTS_TEXT_NOTES_LOOKUP["pca_availability_weeks"],
                ))

        col3, col4 = st.columns(
            [1, 2],
            gap="medium",
        )

        with col3:
            paid_hours = to_decimal_type(
                st.number_input(
                    "Paid Hours per Week",
                    min_value=0.0,
                    value=float(PCA_DEFAULT_INPUTS.weekly_paid_hours),
                    step=1.0,
                    key="pca_paid_hours",
                    help=PCA_INPUTS_TEXT_NOTES_LOOKUP["pca_availability_paid_hours"],
                ))

        with col4:
            productivity = to_decimal_type(
                st.slider(
                    "Productive Time as %-of-Paid-Time",
                    0,
                    100,
                    int(PCA_DEFAULT_INPUTS.productive_time_fraction * 100),
                    key="pca_productivity_pct",
                    help=PCA_INPUTS_TEXT_NOTES_LOOKUP["pca_availability_productivity"],
                )) / Decimal(100)

            coordination = to_decimal_type(
                st.slider(
                    "Coordination with Practitioner as %-of-Paid-Time",
                    int(PCA_DEFAULT_INPUTS.coordination_time_fraction * 100),
                    100,
                    0,
                    key="pca_coordination_pct",
                    help=PCA_INPUTS_TEXT_NOTES_LOOKUP["pca_availability_coordination"],
                )) / Decimal(100)

    return PcaTimeAvailabilityInputs(
        weekly_paid_hours=paid_hours,
        weeks_per_month=weeks,
        productive_time_fraction=productivity,
        coordination_time_fraction=coordination,
    )
