# src/gui/streamlit/screens/pca_model/inputs/section_pca_inputs.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    PCA_INPUTS_TEXT_NOTES_LOOKUP,
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_pca_availability import (
    render_pca_time_availability
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_pca_time_distributions import (
    render_distributions
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_simulation import (
    render_simulation_inputs
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_revenue_shares import (
    render_rtm_revenue_percent_allocations
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_device_service import (
    render_device_service_assumptions,
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.subsection_inputs_rtm_reimbursement import (
    render_rtm_reimbursement_assumptions
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import (
    PcaAnalysisInputs,
)


def render_inputs_section() -> PcaAnalysisInputs:
    st.subheader(":material/arrow_circle_right: Inputs")
    st.caption(PCA_INPUTS_TEXT_NOTES_LOOKUP["caption_1"])

    col1, col2 = st.columns(2, gap="medium")
    # col11, col12, col13, col14 = st.columns(4, gap="medium")

    with col1:
        # --- PCA AVAILABILITY

        time_inputs = render_pca_time_availability(
            title="01: PCA Availability",

        )

        # --- DEVICE MONITORING

        include_device, device_weights, device_eligibility = (
            render_device_service_assumptions(
                title="03: RTM Device Monitoring",
            )
        )

        # --- COLLECTIONS ALLOCATIONS

        share_allocations: tuple[Decimal, ...] = (
            render_rtm_revenue_percent_allocations(
                title="05: RTM Collections Allocation",
                include_device_monitoring=include_device,
            )
        )
        practitioner_minutes_share: Decimal = share_allocations[0]
        ccc_minutes_share: Decimal = share_allocations[1]
        alerta_minutes_share: Decimal = share_allocations[2]
        practitioner_device_monitoring_share: Decimal = share_allocations[3]
        ccc_device_monitoring_share: Decimal = share_allocations[4]
        alerta_device_monitoring_share: Decimal = share_allocations[5]

    with col2:
        # --- PCA TIME DISTRIBUTION

        count_dist, duration_dist = render_distributions(
            title="02: PCA Time Allocation",
        )

        # --- REIMBURSEMENT ASSUMPTIONS

        management_eligibility: Decimal
        live_eligibility: Decimal
        collection: Decimal
        qualifying_share: Decimal
        qualifying_share, management_eligibility, live_eligibility, collection = (
            render_rtm_reimbursement_assumptions(
                title="04: RTM Reimbursement Assumptions")
        )

        # --- SIMULATION

        random_seed: int
        simulation_trials: int
        fee: Decimal
        pca_hourly_wage: Decimal
        (random_seed, simulation_trials, fee, pca_hourly_wage) = (
            render_simulation_inputs(
                title='06: Simulation Inputs')
        )

    st.caption(PCA_INPUTS_TEXT_NOTES_LOOKUP["caption_2"])

    return PcaAnalysisInputs(
        weekly_paid_hours=time_inputs.weekly_paid_hours,
        weeks_per_month=time_inputs.weeks_per_month,
        productive_time_fraction=time_inputs.productive_time_fraction,
        coordination_time_fraction=time_inputs.coordination_time_fraction,
        session_count_distribution=count_dist,
        session_duration_distribution=duration_dist,
        random_seed=random_seed,
        simulation_trials=simulation_trials,
        bundled_fee_per_patient_month=fee,
        pca_hourly_wage=pca_hourly_wage,
        practitioner_minutes_collection_share=practitioner_minutes_share,
        ccc_minutes_collection_share=ccc_minutes_share,

        practitioner_device_collection_share=practitioner_device_monitoring_share,
        ccc_device_collection_share=ccc_device_monitoring_share,
        include_device_service_scenario=include_device,
        device_day_band_weights=device_weights,
        device_service_eligibility=device_eligibility,

        qualifying_management_time_share=qualifying_share,
        management_service_eligibility=management_eligibility,
        qualifying_live_interaction_eligibility=live_eligibility,
        collection_realization=collection,
    )
