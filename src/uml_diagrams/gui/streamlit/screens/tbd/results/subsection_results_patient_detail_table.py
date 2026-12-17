# src/gui/streamlit/screens/pca_model/model/results/subsection_results_patient_detail_table.py

import csv
import io
import json

import streamlit as st

from uml_diagrams.interface_adapters.view_models.pca_patient_sessions_view_model import (
    PatientSessionDetailViewModel,
    PcaPatientSessionsViewModel,
)


def _code_units_json(row: PatientSessionDetailViewModel) -> str:
    return json.dumps(
        {item.code: format(item.units, "f") for item in row.modeled_code_units},
        separators=(",", ":"),
    )


def _build_csv(presentation: PcaPatientSessionsViewModel) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow((
        "Selected trial number",
        "Simulated patient ID",
        "Session count",
        "Individual session durations in minutes (JSON array)",
        "Duration detail complete",
        "Total monthly session minutes",
        "Qualifying management minutes",
        "Modeled CPT code units (JSON object)",
        "Reference reimbursement in USD",
        "Expected management collections in USD",
    ))
    for row in presentation.patients:
        patient = row.patient
        writer.writerow((
            presentation.selected_trial_number,
            patient.patient_id,
            patient.session_count,
            json.dumps([format(value, "f") for value in patient.session_minutes]),
            row.session_duration_detail_complete,
            format(patient.total_session_minutes, "f"),
            patient.qualifying_management_minutes,
            _code_units_json(row),
            format(patient.reference_reimbursement, "f"),
            format(patient.expected_management_collections, "f"),
        ))
    return buffer.getvalue()


def _format_code_units(row: PatientSessionDetailViewModel) -> str:
    return "; ".join(
        f"{item.code}: {item.units:g}"
        for item in row.modeled_code_units
    ) or "No modeled code"


def render_patient_detail_table(
    presentation: PcaPatientSessionsViewModel,
) -> None:
    with st.expander(
        "Patient Detail Table",
        expanded=False,
        key="pca_patient_detail_table_expander",
    ):
        if presentation.selected_trial_number is None:
            st.info("No reproducible trial detail is available to export.")
            return

        st.caption(
            "One PCA is modeled, so a separate PCA identifier is not applicable. "
            "The table and CSV use retained patient records and duration values; "
            "they do not fill missing durations or infer missing patients."
        )
        rows = []
        for row in presentation.patients:
            patient = row.patient
            durations = ", ".join(
                f"{value:.3f}" for value in patient.session_minutes
            ) or "No durations stored"
            if not row.session_duration_detail_complete:
                durations += (
                    f" (partial: {len(patient.session_minutes)} of "
                    f"{patient.session_count} retained)"
                )
            rows.append({
                "Simulated patient ID": patient.patient_id,
                "Session count": patient.session_count,
                "Individual session durations (minutes)": durations,
                "Total monthly session minutes": patient.total_session_minutes,
                "Qualifying management minutes": patient.qualifying_management_minutes,
                "Modeled CPT codes / units": _format_code_units(row),
                "Reference reimbursement": patient.reference_reimbursement,
                "Expected management collections": (
                    patient.expected_management_collections
                ),
            })

        if rows:
            st.dataframe(rows, hide_index=True, width="stretch")
        else:
            st.info("This reproducible trial has no admitted simulated patients.")

        if presentation.detail_truncated or any(
            not row.session_duration_detail_complete
            for row in presentation.patients
        ):
            st.warning(
                "The selected-trial detail is bounded. This export contains "
                "only the available patient rows and duration values, not "
                "necessarily the full trial."
            )

        st.download_button(
            "Download available patient detail (CSV)",
            data=_build_csv(presentation),
            file_name=(
                f"pca_patient_session_detail_trial_"
                f"{presentation.selected_trial_number}.csv"
            ),
            mime="text/csv",
            key="pca_patient_session_detail_csv_download",
        )
