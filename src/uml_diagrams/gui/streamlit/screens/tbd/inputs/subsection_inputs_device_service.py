# src/gui/streamlit/screens/pca_model/inputs/subsection_inputs_device_service.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_device_monitoring_included
)

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_DEVICE_SERVICE_SCENARIO_EXPANDER,
    DEVICE_SCENARIO_INCLUDED_KEY,
    DEVICE_0_1_WEIGHT_KEY,
    DEVICE_2_15_WEIGHT_KEY,
    DEVICE_ELIGIBILITY_KEY,

)
from uml_diagrams.infrastructure.config.app_config import PCA_SCENARIO_COMPARISON_SETTINGS
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import PCA_DEFAULT_INPUTS

ZERO = Decimal("0")
EXCLUDED_DEVICE_WEIGHTS = (ZERO, ZERO, ZERO)


def _render_day_period_weight():
    left, middle, right = st.columns(3, gap="large")
    with left:
        weight_0_1_pct = st.number_input(
            "0–1 Days (%)",
            min_value=0,
            max_value=100,
            value=int(PCA_SCENARIO_COMPARISON_SETTINGS.device_day_band_weights[0] * 100),
            step=1,
            disabled=False,
            key=DEVICE_0_1_WEIGHT_KEY,
        )
    with middle:
        weight_2_15_pct = st.number_input(
            "2–15 Days (%)",
            min_value=0,
            max_value=100,
            value=int(PCA_SCENARIO_COMPARISON_SETTINGS.device_day_band_weights[1] * 100),
            step=1,
            disabled=False,
            key=DEVICE_2_15_WEIGHT_KEY,
        )

    weight_16_30_pct = 100 - int(weight_0_1_pct) - int(weight_2_15_pct)

    with right:
        st.metric(
            label="16–30 Days (%)",
            value=f"{weight_16_30_pct}%",
        )

    if weight_16_30_pct < 0:
        st.error("The 0–1 and 2–15 day weights cannot total more than 100%.")

    weights = (
        Decimal(weight_0_1_pct) / 100,
        Decimal(weight_2_15_pct) / 100,
        Decimal(weight_16_30_pct) / 100,
    )

    return weights


def _render_device_eligibility():
    left, right = st.columns([2, 1], gap="large")

    with left:
        eligibility_pct = st.slider(
            "Device Service Eligibility (%)",
            min_value=0,
            max_value=100,
            value=int(PCA_SCENARIO_COMPARISON_SETTINGS.device_service_eligibility * 100),
            step=1,
            disabled=False,
            key=DEVICE_ELIGIBILITY_KEY,
            help=(
                "Provisional scenario assumption, separate from management "
                "eligibility and live-interaction eligibility."
            ),
        )
        eligibility = Decimal(eligibility_pct) / 100
    return eligibility


def render_device_service_assumptions(
        title: str,
) -> tuple[bool, tuple[Decimal, Decimal, Decimal], Decimal]:
    weights = EXCLUDED_DEVICE_WEIGHTS
    eligibility = ZERO

    format_expander_pca_device_monitoring_included()

    with st.expander(
            label=title,
            expanded=False,
            key=PCA_DEVICE_SERVICE_SCENARIO_EXPANDER,
    ):
        include = st.checkbox(
            "Include RTM Device Monitoring in Model",
            value=PCA_DEFAULT_INPUTS.include_device_service_scenario,
            key=DEVICE_SCENARIO_INCLUDED_KEY,
            help=("Unchecked excludes device units, collections, and device allocations from model"
                  " and includes services only for management time activity"),
        )

        if include:
            with st.container(border=False):
                st.write("")
                st.markdown("**Period Duration Distribution Weights**")
                weights = _render_day_period_weight()

                st.write("")
                st.markdown("**Device Eligibility**")

                eligibility = _render_device_eligibility()

                st.write("")
                st.markdown("**Notes**")

                st.caption(
                    "Provisional 30-day patient-month planning weights, consistent with "
                    "the current Partnership Model scenario: 0–1 days (no code), "
                    "2–15 days (candidate 98985), and 16–30 days (candidate 98977). "
                    "These assumptions are not sensor evidence and are not inferred "
                    "from PCA sessions or conversation minutes."
                )

                st.write("")

                st.caption(
                    "Expected units = admitted patients × band weight. Reference amounts "
                    "are adjusted first by device-service eligibility, then by collection "
                    "realization. Each patient-month is assigned to at most one device band."
                )

    return include, weights, eligibility
