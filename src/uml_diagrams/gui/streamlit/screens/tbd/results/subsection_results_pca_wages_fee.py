# src/gui/streamlit/screens/pca_model/model/results/subsection_results_pca_wages_fee.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_model.results.pca_wage_fee_csv import (
    pca_wage_fee_csv
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_metric_card_pink_pca_wages_fee,
    format_metric_card_white_pca_wages_fee,
    format_metric_card_green_pca_wages_fee,
    # format_metric_card_peach_pca_wages_fee,
    format_expander_pca_wage_fee_section,
    format_metric_card_pink_pca_wages_fee2,
    format_metric_card_green_pca_wages_fee2
)
from uml_diagrams.infrastructure.visualization.plotly.pca_wage_fee_comparison_renderer import (
    render_pca_wage_fee_comparison,
)
from uml_diagrams.interface_adapters.view_models.pca_wage_fee_view_model import (
    PcaWageFeeComparisonViewModel,
)


def _money(value: Decimal | None) -> str:
    return "Unavailable" if value is None else f"${value:,.2f}"


def _mean(view_model: PcaWageFeeComparisonViewModel,
          metric: str) -> Decimal | None:
    summary = view_model.response.summaries.get(metric)
    return summary.mean if summary is not None else None


def _render_chart_pca_wage_fee_comparison(
        chart,
):
    st.plotly_chart(
        chart,
        key="pca_wage_fee_comparison_chart",
        width="stretch",
        config={"displayModeBar": False},
    )
    st.caption(
        "P10–P90 describes simulation outcomes under the entered assumptions."
    )


def _render_table_trial_details(response):
    with st.expander(
            "Trial Details",
            expanded=False,
            key="pca_wage_fee_details_expander",
    ):
        summary_rows = []
        for key, label in (
                ("wage_expense", "PCA wage expense"),
                ("proposed_fee_receipts", "CCC receipts at proposed fee"),
                ("receipts_after_wages", "Receipts remaining after wages"),
                ("wage_cost_per_patient",
                 "PCA wage cost per patient-month"),
                ("fee_minus_wage_cost_per_patient",
                 "Fee less wage cost per patient-month"),
                ("management_pool_per_patient",
                 "Management pool per admitted patient-month"),
                ("device_post_practitioner_pool",
                 "Device post-practitioner pool"),
                ("device_pool_per_patient",
                 "Device pool per admitted patient-month"),
                ("combined_post_practitioner_pool",
                 "Combined post-practitioner pool"),
                ("combined_pool_per_patient",
                 "Combined pool per admitted patient-month"),
                ("collections_remaining_after_fee_per_patient",
                 "Collections remaining after fee per patient-month"),
        ):
            summary = response.summaries.get(key)
            if summary is not None:
                summary_rows.append({
                    "Measure":
                        label,
                    "Median":
                        _money(summary.median),
                    "Minimum":
                        _money(summary.minimum),
                    "Maximum":
                        _money(summary.maximum),
                    "Eligible trials":
                        summary.sample_count,
                })
        if summary_rows:
            st.dataframe(summary_rows,
                         hide_index=True,
                         width="stretch", )
        rows = []
        for trial in response.trial_comparisons:
            rows.append({
                "Trial ID":
                    trial.trial_id,
                "Patients admitted":
                    trial.patients_admitted,
                "Zero-workload admitted patients":
                    trial.zero_workload_admitted_patients,
                "Paid PCA hours":
                    str(trial.paid_pca_hours),
                "Expected RTM management collections":
                    _money(trial.expected_management_collections),
                "Practitioner share":
                    f"{trial.practitioner_share:.1%}",
                "Assumed PCA hourly wage":
                    _money(response.wage),
                "Proposed fee":
                    _money(response.proposed_fee),
                "Wage expense":
                    _money(trial.wage_expense),
                "Wage cost / patient":
                    _money(trial.wage_cost_per_patient),
                "Fee receipts":
                    _money(trial.proposed_fee_receipts),
                "Fee less wages / patient":
                    _money(trial.fee_minus_wage_cost_per_patient),
                "Post-practitioner pool / patient":
                    _money(trial.pool_per_patient),
                "Management pool / patient":
                    _money(trial.management_pool_per_patient),
                "Device pool / patient":
                    _money(trial.device_pool_per_patient),
                "Combined pool / patient":
                    _money(trial.combined_pool_per_patient),
                "Collections remaining / patient":
                    _money(
                        trial.collections_remaining_after_fee_per_patient),
                "Fee covered by pool":
                    trial.fee_covered_by_post_practitioner_pool,
            })
        st.dataframe(
            rows,
            hide_index=True,
            width="stretch",
        )
        st.download_button(
            "Download trial pca_comparison CSV",
            data=pca_wage_fee_csv(response),
            file_name="pca_wage_fee_comparison.csv",
            mime="text/csv",
            key="pca_wage_fee_csv_download",
        )


def _render_difference(
        col,
        remainder,
):
    if remainder is None:
        help, value, label = (
            "Combined pool less fee",
            "Unavailable",
            "Combined Less Fee",
        )
    elif remainder < 0:
        help, value, label = (
            "Combined-pool funding shortfall / patient",
            _money(abs(remainder)),
            "Combined Funding Shortfall",
        )
    else:
        help, value, label = (
            "Combined pool remaining after fee / patient",
            _money(remainder),
            "Combined After Fee",
        )

    with col:
        if remainder < 0:
            format_metric_card_pink_pca_wages_fee()
            with st.container(key="pca_model-pink-metrics_pca_wages_fee"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )
        elif remainder < 0:
            format_metric_card_white_pca_wages_fee()
            with st.container(key="pca_model-white-metrics_pca_wages_fee"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )
        else:
            format_metric_card_green_pca_wages_fee()
            with st.container(key="pca_model-green-metrics_pca_wages_fee"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )


def _render_metric_card_pca_wage_fee(difference):
    if difference <= 0:
        format_metric_card_pink_pca_wages_fee2()
        with st.container(key="pca_model-pink-metrics-pca_model-wages-fee"):
            st.metric(
                "Net After Wages",
                _money(difference),
                border=True,
                help="Mean fixed service fee remaining after PCA average wage cost "
                     "per patient-month. Negative value means that "
                     "the fee is less than calculated average  "
                     "wage cost per patient-month.",
            )
    else:
        format_metric_card_green_pca_wages_fee2()
        with st.container(key="pca_model-green-metrics-pca_model-wages-fee"):
            st.metric(
                "Net After Wages",
                _money(difference),
                border=True,
                help="Mean fee remaining after wages per patient-month.",
            )


def _render_pca_wage_summary(
        view_model,
):
    response = view_model.response

    st.caption(
        "Wage-only pca_comparison. Amounts remaining after wages "
        "must cover CCC’s other service costs and profit."
    )
    cards = st.columns(4)
    cards[0].metric(
        "PCA Wage Cost per Patient-Month",
        _money(_mean(view_model, "wage_cost_per_patient")),
        border=True,
        help="Mean value. Total wages paid divided by the "
             "number of patients with qualifying activity.",
    )

    cards[1].metric(
        "Proposed CCC Fee per Patient-Month",
        _money(response.proposed_fee),
        border=True,
    )

    difference = _mean(view_model, "fee_minus_wage_cost_per_patient")

    with cards[2]:
        _render_metric_card_pca_wage_fee(difference)

    # --- TABLE

    table_rows = []
    for key, label in (
            ("wage_expense", "PCA wage expense"),
            ("proposed_fee_receipts", "CCC receipts at proposed fee"),
            ("ccc_receipts_per_paid_hour",
             "CCC receipts per paid PCA hour"),
            ("receipts_after_wages", "Receipts remaining after PCA wages"),
    ):
        summary = response.summaries.get(key)
        table_rows.append({
            "Monthly measure":
                label,
            "Mean":
                _money(summary.mean if summary else None),
            "Simulation P10":
                _money(summary.p10 if summary else None),
            "Simulation P90":
                _money(summary.p90 if summary else None),
        })
    st.dataframe(table_rows, hide_index=True, width="stretch")


def _render_post_practitioner_amounts_available(
        view_model,
):
    response = view_model.response

    st.caption(
        "One PCA-month; RTM management and modeled device-service collections. "
        "Other CCC and Alerta costs are outside this analysis."
    )

    management_pool = _mean(view_model, "management_pool_per_patient")
    device_pool = _mean(view_model, "device_pool_per_patient")
    combined_pool = _mean(view_model, "combined_pool_per_patient")
    residual = _mean(view_model,
                     "collections_remaining_after_fee_per_patient")

    st.write("")
    st.markdown("##### Amounts Available After Practitioner Share per Patient-Month (average values)")

    funding_cards = st.columns(4)
    funding_cards[0].metric(
        "Combined",
        _money(combined_pool),
        border=True,
        help="Mean combined post-practitioner pool per admitted patient-month",

    )
    funding_cards[1].metric(
        "Management Time Activity",
        _money(management_pool),
        border=True,
        help="Mean management post-practitioner pool per admitted patient-month",

    )
    funding_cards[2].metric(
        "Device Monitoring",
        _money(device_pool),
        border=True,
        help="Mean device post-practitioner pool per admitted patient-month",

    )

    _render_difference(
        col=funding_cards[3],
        remainder=residual,
    )

    if response.collection_fee_coverage_fraction is None:
        st.caption(
            "Fee coverage is unavailable because no valid trial had admitted patients."
        )
    else:
        percent = response.collection_fee_coverage_fraction * Decimal(
            100)
        st.caption(
            f"The full proposed fee was covered by the post-practitioner pool in "
            f"{response.collection_fee_covered_trial_count} of "
            f"{response.collection_fee_coverage_eligible_trial_count} positive-patient "
            f"valid trials ({percent:.1f}%). Zero-pool trials are included."
        )


def _render_header(
        response,
):
    st.caption(
        f"Source simulation {response.source_simulation_id} · seed {response.random_seed} · "
        f"{response.valid_trial_count} valid trials · "
        f"{response.incomplete_trial_count} incomplete trials. "
        "Patient denominator: patients admitted in each trial.")
    if response.zero_patient_trial_count or response.zero_workload_admitted_patient_total:
        st.caption(
            f"Zero-patient trials: {response.zero_patient_trial_count}; "
            f"zero-workload admitted patients across trials: "
            f"{response.zero_workload_admitted_patient_total}. "
            "Patient-based ratios are unavailable for zero-patient trials."
        )
    zero_hour_trials = response.undefined_denominator_counts.get(
        "paid_hour", 0)
    if zero_hour_trials:
        st.caption(
            f"Paid-hour ratios are unavailable in {zero_hour_trials} valid trial(s) with zero paid hours."
        )
    if response.valid_trial_count == 0:
        st.info(
            "No valid simulation trial is available for this pca_comparison."
        )


def render_pca_wages_fee_section(
        view_model: PcaWageFeeComparisonViewModel,
) -> None:
    format_expander_pca_wage_fee_section()

    with st.expander(
            "PCA Wages & Available Collections",
            expanded=False,
            key="pca_wage_fee_section_expander"
    ):
        _render_header(view_model.response)

        _render_pca_wage_summary(view_model)

        _render_post_practitioner_amounts_available(view_model)

        chart = render_pca_wage_fee_comparison(view_model)

        col11, col12 = st.columns([1, 1.5])

        with col11:
            _render_chart_pca_wage_fee_comparison(chart)

        with col12:
            _render_table_trial_details(response=view_model.response)
