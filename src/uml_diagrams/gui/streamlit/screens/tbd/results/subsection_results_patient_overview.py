# src/gui/streamlit/screens/pca_model/model/results/subsection_results_patient_overview.py

import streamlit as st

from uml_diagrams.infrastructure.visualization.plotly.patient_sessions_scatter_renderer import (
    PlotlyPatientSessionsScatterRenderer,
)
from uml_diagrams.interface_adapters.view_models.pca_patient_sessions_view_model import (
    PatientOverviewScatterChartViewModel,
    PcaPatientSessionsViewModel,
)


def render_patient_overview(
    presentation: PcaPatientSessionsViewModel,
) -> None:
    with st.expander(
        "Patient Overview",
        expanded=False,
        key="pca_patient_overview_expander",
    ):
        if not presentation.patients:
            st.info("No simulated patient detail is available for this trial.")
            return
        if presentation.selected_trial_number is None:
            st.info("No reproducible trial is available for this result.")
            return

        st.caption(
            "Each point is one simulated patient. X uses the exact session "
            "count; Y uses the full modeled monthly session total, including "
            "patients whose individual duration list is partial. No jitter is "
            "applied. Hover for patient and reimbursement detail."
        )
        figure = PlotlyPatientSessionsScatterRenderer().render(
            PatientOverviewScatterChartViewModel(
                selected_trial_number=presentation.selected_trial_number,
                patients=presentation.patients,
            )
        )
        st.plotly_chart(
            figure,
            width="stretch",
            key="pca_patient_sessions_overview_scatter",
            config={"displayModeBar": False},
        )
