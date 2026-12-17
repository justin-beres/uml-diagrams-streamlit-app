# src/gui/streamlit/screens/pca_model/model/results/subsection_results_simulation_status.py

import streamlit as st

from uml_diagrams.application.use_cases.pca import (
    PcaAnalysisResponse,
)

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    PCA_RESULTS_TEXT_NOTES_LOOKUP,
)


def render_results_simulation_status(
        result: PcaAnalysisResponse,
):
    if result.zero_workload_assumption and result.available_patient_minutes > 0:
        st.warning(PCA_RESULTS_TEXT_NOTES_LOOKUP["pca_results_warning_1"])

    if result.valid_trial_count == 0:
        st.info("No valid trial summaries are available for this request.")
        return

    trials = f"{result.valid_trial_count} / {result.requested_trial_count}"

    if result.simulation_status == "Complete":
        msg: str = (f"Simulation Completed Successfully"
                    f"   •   Valid Trials: {trials}"
                    f"   •   Incomplete Safety-limited Trials: {result.incomplete_trial_count}")
        st.success(msg)
    else:
        st.warning(f"Simulation Status: {result.simulation_status}")


def render_results_simulation_status2(
        result: PcaAnalysisResponse,
):
    if result.zero_workload_assumption and result.available_patient_minutes > 0:
        st.warning(PCA_RESULTS_TEXT_NOTES_LOOKUP["pca_results_warning_1"])

    if result.valid_trial_count == 0:
        st.info("No valid trial summaries are available for this request.")
        return

    trials = f"{result.valid_trial_count} / {result.requested_trial_count}"

    sim_status_cols = st.columns(4)
    sim_status_cols[0].metric(
        "Simulation Status",
        value=result.simulation_status,
    )
    sim_status_cols[1].metric(
        "Valid Trials",
        value=trials,
    )

    sim_status_cols[2].metric(
        "Incomplete Safety-limited Trials",
        value=result.incomplete_trial_count,
    )

    st.write("")
    st.write("")
