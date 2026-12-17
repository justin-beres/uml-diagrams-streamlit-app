# src/gui/streamlit/screens/pca_model/model/service_fee/section_pca_service_fee_assumptions.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.interface_adapters.controllers.pca_service_fee_inputs import (
    PcaServiceFeeAssumptions,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_SERVICE_FEE_AF_CONTRIBUTION_ENABLED_KEY,
    PCA_SERVICE_FEE_AF_CONTRIBUTION_WIDGET_KEY,
    PCA_SERVICE_FEE_AF_COST_ENABLED_KEY,
    PCA_SERVICE_FEE_AF_COST_WIDGET_KEY,
    PCA_SERVICE_FEE_ASSUMPTIONS_EXPANDER_KEY,
    PCA_SERVICE_FEE_BURDEN_ENABLED_KEY,
    PCA_SERVICE_FEE_BURDEN_WIDGET_KEY,
    PCA_SERVICE_FEE_FIXED_ENABLED_KEY,
    PCA_SERVICE_FEE_FIXED_WIDGET_KEY,
    PCA_SERVICE_FEE_PROPOSED_FEE_WIDGET_KEY,
    PCA_SERVICE_FEE_TARGET_MARGIN_WIDGET_KEY,
    PCA_SERVICE_FEE_VARIABLE_ENABLED_KEY,
    PCA_SERVICE_FEE_VARIABLE_WIDGET_KEY,
    PCA_SERVICE_FEE_WAGE_WIDGET_KEY,
)


def render_pca_service_fee_assumptions(
    source_fee_benchmark: Decimal | None,
) -> PcaServiceFeeAssumptions:
    default_fee = float(source_fee_benchmark if source_fee_benchmark is not None else Decimal("50"))
    defaults = {
        PCA_SERVICE_FEE_WAGE_WIDGET_KEY: 30.0,
        PCA_SERVICE_FEE_BURDEN_ENABLED_KEY: False,
        PCA_SERVICE_FEE_BURDEN_WIDGET_KEY: 0.0,
        PCA_SERVICE_FEE_VARIABLE_ENABLED_KEY: False,
        PCA_SERVICE_FEE_VARIABLE_WIDGET_KEY: 0.0,
        PCA_SERVICE_FEE_FIXED_ENABLED_KEY: False,
        PCA_SERVICE_FEE_FIXED_WIDGET_KEY: 0.0,
        PCA_SERVICE_FEE_TARGET_MARGIN_WIDGET_KEY: 20,
        PCA_SERVICE_FEE_PROPOSED_FEE_WIDGET_KEY: default_fee,
        PCA_SERVICE_FEE_AF_COST_ENABLED_KEY: False,
        PCA_SERVICE_FEE_AF_COST_WIDGET_KEY: 0.0,
        PCA_SERVICE_FEE_AF_CONTRIBUTION_ENABLED_KEY: False,
        PCA_SERVICE_FEE_AF_CONTRIBUTION_WIDGET_KEY: 0.0,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)

    with st.expander(
        "PCA service-fee assessment assumptions",
        expanded=False,
        key=PCA_SERVICE_FEE_ASSUMPTIONS_EXPANDER_KEY,
    ):
        st.caption(
            "Management-collections basis. These are fee-assessment assumptions; "
            "changing them does not rerun the PCA simulation. An unchecked cost "
            "is unknown, not zero."
        )
        left, right = st.columns(2, gap="medium")
        with left:
            wage = st.number_input(
                "PCA hourly wage ($)", min_value=0.0, step=1.0,
                key=PCA_SERVICE_FEE_WAGE_WIDGET_KEY,
                help="Provisional user assumption, not a verified market wage. Applied to all paid PCA hours.",
            )
            burden_enabled = st.checkbox(
                "Enter additional labor burden",
                key=PCA_SERVICE_FEE_BURDEN_ENABLED_KEY,
                help="Burden is a percentage of PCA wage expense.",
            )
            burden = st.number_input(
                "Labor burden (% of wage expense)", min_value=0.0,
                max_value=1000.0, step=1.0, disabled=not burden_enabled,
                key=PCA_SERVICE_FEE_BURDEN_WIDGET_KEY,
            )
            variable_enabled = st.checkbox(
                "Enter other CCC variable service cost",
                key=PCA_SERVICE_FEE_VARIABLE_ENABLED_KEY,
                help="Can include administration, billing preparation, supervision, and account management. Do not include PCA labor again.",
            )
            variable_cost = st.number_input(
                "Other CCC variable cost per patient-month ($)",
                min_value=0.0, step=0.5, disabled=not variable_enabled,
                key=PCA_SERVICE_FEE_VARIABLE_WIDGET_KEY,
            )
            fixed_enabled = st.checkbox(
                "Enter other CCC fixed monthly service cost",
                key=PCA_SERVICE_FEE_FIXED_ENABLED_KEY,
            )
            fixed_cost = st.number_input(
                "Other CCC fixed monthly service cost ($)",
                min_value=0.0, step=1.0, disabled=not fixed_enabled,
                key=PCA_SERVICE_FEE_FIXED_WIDGET_KEY,
            )
        with right:
            target_percent = st.number_input(
                "CCC target margin on fee revenue (%)", min_value=0,
                max_value=100, step=1,
                key=PCA_SERVICE_FEE_TARGET_MARGIN_WIDGET_KEY,
                help="Provisional target. A 100% target has no finite cost-supported fee.",
            )
            proposed_fee = st.number_input(
                "Proposed CCC fee per active RTM patient-month ($)",
                min_value=0.0, step=1.0,
                key=PCA_SERVICE_FEE_PROPOSED_FEE_WIDGET_KEY,
                help="Initially uses the fee benchmark from the last successful PCA simulation.",
            )
            af_cost_enabled = st.checkbox(
                "Enter Alerta Family (AF) delivery cost",
                key=PCA_SERVICE_FEE_AF_COST_ENABLED_KEY,
            )
            af_cost = st.number_input(
                "Alerta Family (AF) delivery cost per patient-month ($)", min_value=0.0,
                step=0.5, disabled=not af_cost_enabled,
                key=PCA_SERVICE_FEE_AF_COST_WIDGET_KEY,
            )
            af_contribution_enabled = st.checkbox(
                "Enter Alerta Family (AF) required contribution",
                key=PCA_SERVICE_FEE_AF_CONTRIBUTION_ENABLED_KEY,
            )
            af_contribution = st.number_input(
                "Alerta Family (AF) required contribution per patient-month ($)",
                min_value=0.0, step=0.5,
                disabled=not af_contribution_enabled,
                key=PCA_SERVICE_FEE_AF_CONTRIBUTION_WIDGET_KEY,
            )
        st.caption(
            "Other CCC costs may include administration, billing preparation, "
            "supervision, and account management. Do not enter costs already "
            "included in PCA labor a second time."
        )

    decimal = lambda value: Decimal(str(value))
    return PcaServiceFeeAssumptions(
        pca_hourly_wage=decimal(wage),
        labor_burden_fraction=(decimal(burden) / Decimal(100) if burden_enabled else None),
        other_ccc_variable_cost_per_patient=(decimal(variable_cost) if variable_enabled else None),
        other_ccc_fixed_monthly_cost=(decimal(fixed_cost) if fixed_enabled else None),
        ccc_target_margin=decimal(target_percent) / Decimal(100),
        proposed_ccc_fee_per_patient=decimal(proposed_fee),
        alerta_delivery_cost_per_patient=(decimal(af_cost) if af_cost_enabled else None),
        alerta_required_contribution_per_patient=(
            decimal(af_contribution) if af_contribution_enabled else None
        ),
    )
