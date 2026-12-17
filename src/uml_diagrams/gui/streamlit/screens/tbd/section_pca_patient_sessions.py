# src/gui/streamlit/screens/pca_model/model/section_pca_patient_sessions.py

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_dtos import PcaAnalysisResponse
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_patient_detail_table import (
    render_patient_detail_table,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_patient_overview import (
    render_patient_overview,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_session_durations import (
    render_session_duration_detail,
)
from uml_diagrams.interface_adapters.presenters.pca_patient_sessions_presenter import (
    PcaPatientSessionsPresenter,
)


def _set_expander_style() -> None:
    st.html(
        """
        <style>
        .st-key-pca_patient_sessions_expander details,
        .st-key-pca_patient_overview_expander details,
        .st-key-pca_session_duration_detail_expander details,
        .st-key-pca_patient_detail_table_expander details {
            border: 1px solid #D0D5DD;
            border-radius: 0.5rem;
        }
        .st-key-pca_patient_sessions_expander details summary p {
            font-size: 1.25rem;
            font-weight: 500;
        }
        .st-key-pca_patient_overview_expander details summary p,
        .st-key-pca_session_duration_detail_expander details summary p,
        .st-key-pca_patient_detail_table_expander details summary p {
            font-size: 1.1rem;
            font-weight: 500;
        }
        </style>
        """
    )


def _render_records_summary(
        represented_patients,
        represented_session_counts,
        stored_duration_values,
        partial_duration_patients,
        presentation,
):
    trial_metrics = st.columns(4)
    trial_metrics[0].metric(
        "Patient records represented",
        represented_patients,
        border=True,
    )
    trial_metrics[1].metric(
        "Sessions in represented patient records",
        represented_session_counts,
        border=True,
    )
    trial_metrics[2].metric(
        "Stored individual duration values",
        stored_duration_values,
        border=True,
    )
    st.caption(
        f"These views describe reproducible trial "
        f"{presentation.selected_trial_number}. The selected trial is "
        "the first valid trial in the seeded sequence and is not assumed "
        "to be statistically representative. Overall means and simulation "
        "percentiles elsewhere summarize all valid trials."
    )
    if presentation.detail_truncated or partial_duration_patients:
        st.warning(
            "Selected-trial detail is bounded or has partial duration "
            "lists. Counts above describe available records only; patient "
            "rows or individual duration values may have been omitted. "
            f"The response retains at most {presentation.patient_detail_limit} "
            "patient rows and "
            f"{presentation.session_duration_detail_limit} session-duration "
            "values. Missing durations are not zero."
        )


def render_patient_sessions_section(result: PcaAnalysisResponse) -> None:
    _set_expander_style()
    presentation = PcaPatientSessionsPresenter().present(result)

    with st.expander(
            "Patient Sessions & CPT Codes",
            expanded=False,
            key="pca_patient_sessions_expander",
    ):
        if presentation.selected_trial_number is None:
            st.info("No valid reproducible trial is available for patient detail.")
        else:
            represented_patients = len(presentation.patients)
            represented_session_counts = sum(
                row.patient.session_count for row in presentation.patients
            )
            stored_duration_values = sum(
                len(row.patient.session_minutes)
                for row in presentation.patients
            )
            partial_duration_patients = sum(
                not row.session_duration_detail_complete
                for row in presentation.patients
            )

            _render_records_summary(
                represented_patients,
                represented_session_counts,
                stored_duration_values,
                partial_duration_patients,
                presentation,
            )

        col1, col2 = st.columns(2)

        with col1:
            render_patient_overview(presentation)

        with col2:
            render_session_duration_detail(presentation)

        render_patient_detail_table(presentation)
