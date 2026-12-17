# src/gui/streamlit/screens/pca_model/model/results/subsection_results_pca_performance.py

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_dtos import (
    PcaAnalysisResponse,
)

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    COUNT_METRICS,
    TIME_METRICS,
    PCA_RESULTS_TEXT_NOTES_LOOKUP,
    format_metric_value,
    extract_metric_value,
    metric_summaries_to_tables_rows,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_results_pca_workload,
    format_expander_pca_results_pca_workload2,
    format_metric_card_peach2,
    format_metric_card_peach3,
)


def _render_pca_capacity_inputs_and_outputs(
        result: PcaAnalysisResponse,
        metric_sessions: str,
        metric_qualifying_patient_count: str,
        metric_qualifying_minutes: str,
        metric_pca_capacity_utilization: str,
        metric_sessions_per_patient: str,
        metric_minutes_per_session: str,
):
    st.caption(PCA_RESULTS_TEXT_NOTES_LOOKUP["pca_results_caption_3"])

    st.markdown("###### Patients & Sessions")

    qualifying_cols = st.columns(4)

    with qualifying_cols[0]:
        format_metric_card_peach2()
        with st.container(key="pca_model-peach-metrics-pca_model-performance"):
            st.metric(
                "Patients with Qualifying Activity",
                format_metric_value(
                    metric_qualifying_patient_count,
                    decimal_places=1,
                ),
                border=True,
            )

    qualifying_cols[1].metric(
        "Qualifying Management Minutes",
        format_metric_value(
            metric_qualifying_minutes,
            decimal_places=1,
        ),
        border=True,
    )

    patient_session_cols = st.columns(4)
    patient_session_cols[0].metric(
        "Patient Sessions Logged",
        format_metric_value(
            metric_sessions,
            decimal_places=1,
        ),
        border=True,
    )

    with patient_session_cols[1]:
        format_metric_card_peach3()
        with st.container(key="pca_model-peach-metrics-pca_model-sessions-per-patient"):
            st.metric(
                "Sessions per Patient",
                format_metric_value(
                    metric_sessions_per_patient,
                    decimal_places=1,
                ),
                border=True,
            )

    patient_session_cols[2].metric(
        "Minutes per Session",
        format_metric_value(
            metric_minutes_per_session,
            decimal_places=1,
        ),
        border=True,
    )

    x = float(metric_minutes_per_session) * float(metric_sessions_per_patient)

    patient_session_cols[3].metric(
        "Minutes per Patient",
        format_metric_value(
            x,
            decimal_places=1,
        ),
        border=True,
    )

    st.write("")
    st.markdown("###### PCA Paid Time")

    paid_cols = st.columns(4)
    paid_cols[0].metric(
        "Paid Hours",
        format_metric_value(
            result.paid_hours,
            decimal_places=1,
        ),
        border=True,
    )
    paid_cols[1].metric(
        "Paid Minutes",
        format_metric_value(
            result.paid_minutes,
            decimal_places=0,
        ),
        border=True,
    )

    st.write("")
    st.markdown("###### PCA Capacity Utilization")

    productivity_cols = st.columns(4)
    productivity_cols[0].metric(
        "PCA Capacity Utilization",
        format_metric_value(
            metric_pca_capacity_utilization,
            decimal_places=1,
        ),
        border=True,
    )
    productivity_cols[1].metric(
        "Productive Minutes",
        format_metric_value(
            result.productive_minutes,
            decimal_places=0,
        ),
        border=True,
    )
    productivity_cols[2].metric(
        "Available Patient-Session Minutes",
        format_metric_value(
            result.available_patient_minutes,
            decimal_places=0,
        ),
        border=True,
    )


def _render_pca_deliverd_workload(
        count_metrics: list[dict[str, str | int]],
        time_metrics: list[dict[str, str | int]],
):
    # st.subheader("Workload Analysis")

    st.dataframe(
        count_metrics,
        hide_index=True,
        width="stretch")

    st.write("")

    st.dataframe(
        time_metrics,
        hide_index=True,
        width="stretch",
    )
    st.write("")

    st.caption(PCA_RESULTS_TEXT_NOTES_LOOKUP["pca_results_caption_1"])


def _lookup_pca_metrics(
        table_count_metrics: list[dict[str, str | int]],
        table_time_metrics: list[dict[str, str | int]],
) -> tuple[str, ...]:
    metric_sessions_mean: str = extract_metric_value(
        rows=table_count_metrics,
        metric_name="Patient sessions delivered",
        metric_value_label="Mean",
    )

    metric_qualifying_patient_count_mean: str = extract_metric_value(
        rows=table_count_metrics,
        metric_name="Patients with qualifying management activity",
        metric_value_label="Mean",
    )

    metric_qualifying_minutes_mean: str = extract_metric_value(
        rows=table_count_metrics,
        metric_name="Qualifying management minutes",
        metric_value_label="Mean",
    )

    metric_pca_time_capacity_utilization_mean: str = extract_metric_value(
        rows=table_time_metrics,
        metric_name="Capacity utilization",
        metric_value_label="Mean",
    )

    metric_sessions_per_patient_mean: str = extract_metric_value(
        rows=table_time_metrics,
        metric_name="Realized sessions per admitted patient",
        metric_value_label="Mean",
    )

    metric_minutes_per_session_mean: str = extract_metric_value(
        rows=table_time_metrics,
        metric_name="Realized minutes per session",
        metric_value_label="Mean",
    )

    return (
        metric_sessions_mean,
        metric_qualifying_patient_count_mean,
        metric_qualifying_minutes_mean,
        metric_pca_time_capacity_utilization_mean,
        metric_sessions_per_patient_mean,
        metric_minutes_per_session_mean,
    )


def render_pca_results_pca_performance(
        result: PcaAnalysisResponse,
):
    format_expander_pca_results_pca_workload()

    with st.expander(
            label="PCA Capacity & Workload",
            expanded=False,
            key="pca_results_pca_performance_expander",

    ):
        table_count_metrics: list[dict[str, str | int]] = (
            metric_summaries_to_tables_rows(
                dict(result.summaries),
                COUNT_METRICS,
            )
        )

        # --- EXTRACT METRICS TABLES

        table_time_metrics: list[dict[str, str | int]] = (
            metric_summaries_to_tables_rows(
                dict(result.summaries),
                TIME_METRICS,
                percent_fields={"utilization"},
            )
        )

        metrics_results: tuple[str, ...] = _lookup_pca_metrics(
            table_count_metrics=table_count_metrics,
            table_time_metrics=table_time_metrics,
        )

        # --- RENDER COMBINED CAPACITY & WORKLOAD DELIVERED METRICS

        _render_pca_capacity_inputs_and_outputs(
            result=result,
            metric_sessions=metrics_results[0],
            metric_qualifying_patient_count=metrics_results[1],
            metric_qualifying_minutes=metrics_results[2],
            metric_pca_capacity_utilization=metrics_results[3],
            metric_sessions_per_patient=metrics_results[4],
            metric_minutes_per_session=metrics_results[5],
        )

        format_expander_pca_results_pca_workload2()

        with st.expander(
                "Workload Analysis Details",
                expanded=False,
                key="pca_results_workload-details_expander",
        ):
            _render_pca_deliverd_workload(
                count_metrics=table_count_metrics,
                time_metrics=table_time_metrics,
            )
