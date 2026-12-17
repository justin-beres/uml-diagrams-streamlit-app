# src/gui/streamlit/screens/pca_model/inputs/subsection_inputs_simulation.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    to_decimal_type
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_simulation
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import PCA_DEFAULT_INPUTS


def render_simulation_inputs(
        title: str,
) -> tuple[int, int, Decimal, Decimal]:
    format_expander_pca_simulation()

    with st.expander(
            label=title,
            expanded=False,
            key="simulation_inputs_expander",
    ):
        col, _ = st.columns([1, 3])

        with col:
            random_seed = int(
                st.number_input(
                    "Random Seed",
                    min_value=0,
                    max_value=2_147_483_647,
                    value=PCA_DEFAULT_INPUTS.random_seed,
                    step=1,
                    key="pca_random_seed",
                    help=
                    "Same request and seed reproduce the same trial streams.",
                ))
            simulation_trials = int(
                st.number_input(
                    "Simulation Trials",
                    min_value=1,
                    max_value=5000,
                    value=PCA_DEFAULT_INPUTS.simulation_trials,
                    step=1,
                    key="pca_simulation_trials",
                    help="Summaries are empirical simulation percentiles, "
                         "not confidence intervals.",
                ))
            # fee_col, wage_col = st.columns(2)
            # with fee_col:
            fee = to_decimal_type(st.number_input(
                "CCC Fee per Patient-Month ($)",
                min_value=0.0,
                value=float(PCA_DEFAULT_INPUTS.bundled_fee_per_patient_month),
                step=0.01,
                key="pca_ccc_fee",
                help=
                "Proposed CCC fee per active patient-month. Compared as an alternative to percentage-based CCC receipts; "
                "the two structures are not added together.",
            ))
            # with wage_col:
            pca_hourly_wage = to_decimal_type(st.number_input(
                "PCA Hourly Wage ($)",
                min_value=0.0,
                value=float(PCA_DEFAULT_INPUTS.pca_hourly_wage),
                step=0.50,
                key="pca_hourly_wage",
                help="Assumed value; not a verified market wage.",
            ))
            return (
                random_seed,
                simulation_trials,
                fee,
                pca_hourly_wage,
            )
