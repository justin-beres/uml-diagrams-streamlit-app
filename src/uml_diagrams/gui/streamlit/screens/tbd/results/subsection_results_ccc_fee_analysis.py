# src/gui/streamlit/screens/pca_model/model/results/subsection_results_ccc_fee_analysis.py

# ❌ this module is not used Dec 5, 2026; jberes

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_dtos import (
    PcaAnalysisResponse,
)

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    FEE_METRICS,
    metric_summaries_to_tables_rows,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_results_ccc_fee,
)


def _render_first_part(
        result,
):
    st.write({
        "Practitioner share":
            f"{result.practitioner_minutes_collection_share:.1%}",
        "CCC share":
            f"{result.ccc_minutes_collection_share:.1%}",
        "Alerta share (remainder)":
            f"{result.alerta_collection_share:.1%}",
        "Share total":
            f"{result.practitioner_minutes_collection_share
               + result.ccc_minutes_collection_share
               + result.alerta_collection_share:.1%}",
        "CCC fee benchmark":
            f"${result.bundled_fee_per_patient_month:,.2f} "
            f"per admitted active patient-month",
    })
    st.caption(
        "Percentage allocation and fixed fee are alternatives, "
        "not additive receipts. No profit or cost-coverage claim is made."
    )


def _render_fee_details(
        selected_trial_number,
        selected_trial_patients,
        selected_trial_detail_truncated,
):
    with st.expander(
            f"Patient Detail: Reproducible Trial {selected_trial_number}"
    ):
        st.caption(
            "The selected trial is the first valid trial in the seeded "
            "sequence. Detail is bounded to 500 patients and 5,000 "
            "session-duration values."
        )
        detail_rows = []
        for patient in selected_trial_patients:
            detail_rows.append({
                "PCA":
                    "PCA-1",
                "Patient ID":
                    patient.patient_id,
                "Sessions":
                    patient.session_count,
                "Session durations (minutes)":
                    ", ".join(f"{value:.3f}"
                              for value in patient.session_minutes),
                "Total monthly minutes":
                    f"{patient.total_session_minutes:.3f}",
                "Qualifying management minutes":
                    patient.qualifying_management_minutes,
                "Codes / units":
                    ", ".join(
                        f"{code}: {units:g}"
                        for code, units in patient.code_units.items()
                        if units),
                "Reference reimbursement":
                    f"${patient.reference_reimbursement:,.2f}",
                "Expected management collections":
                    f"${patient.expected_management_collections:,.2f}",
            })
        if detail_rows:
            st.dataframe(detail_rows, hide_index=True, width="stretch")
        if selected_trial_detail_truncated:
            st.warning(
                "Detail rows or stored session durations were "
                "truncated to keep output bounded."
            )


def _build_fee_table(
        summaries,
):
    return metric_summaries_to_tables_rows(
        dict(summaries),
        FEE_METRICS,
        money_fields={
            "fixed_fee_receipts",
            "ccc_receipts_difference",
            "post_practitioner_shortfall",
            "ccc_share_receipts_per_patient",
            "fixed_fee_receipts_per_patient",
            "ccc_share_receipts_per_paid_hour",
            "fixed_fee_receipts_per_paid_hour",
        },
        percent_fields={
            "required_ccc_share", "required_share_exceeds_pool"
        },
    )


def render_ccc_fee_analysis(
        result: PcaAnalysisResponse,
):
    format_expander_pca_results_ccc_fee()
    with st.expander(
            "Collection allocation and CCC fee pca_comparison",
            expanded=False,
            key="pca_results_ccc_fee_expander",
    ):
        # _render_first_part(result=result)

        rows = _build_fee_table(result.summaries)

        # primary key = "Measure"

        st.dataframe(
            rows,
            hide_index=True,
            width="stretch",
        )
