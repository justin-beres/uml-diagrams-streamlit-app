# src/gui/streamlit/screens/pca_model/model/service_fee/section_pca_ccc_fee_funding.py

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_ccc_fee_funding,
    format_metric_card_pink,
    format_metric_card_white,
    format_metric_card_green,
)

from uml_diagrams.infrastructure.visualization.plotly.ccc_fee_funding_renderer import (
    PlotlyCccFeeFundingRenderer,
)
from uml_diagrams.interface_adapters.view_models.pca_ccc_fee_funding_view_model import (
    PcaCccFeeFundingViewModel,
)
from uml_diagrams.interface_adapters.view_models.pca_device_service_view_model import (
    PcaDeviceServiceViewModel,
)


def _money(value) -> str:
    return f"${value:,.2f}"


def _percent(value) -> str:
    return f"{value:.1%}"


def _render_required_allocation(result) -> None:
    positive_trials = result.positive_patient_trial_count
    summary = result.required_allocation_summary

    if positive_trials == 0:
        st.metric(
            "Median required CCC allocation",
                  "Unavailable",
                  )
        return

    if summary is None:
        st.metric(
            "Median required CCC allocation",
                  "Unavailable",
                  )
        return

    st.metric(
        "Median required CCC allocation",
        ("Unbounded"
         if summary.median is None else _percent(summary.median)
         ),

        help="Calculated per trial as fee × admitted patients ÷ post-practitioner pool.",

        border=True,
    )

    def allocation_label(value):
        return "Unbounded" if value is None else _percent(value)

    percentile_text = (
        "Trial-level required allocation P10–P90: "
        f"{allocation_label(summary.p10)}–{allocation_label(summary.p90)} "
        f"({summary.finite_trial_count + summary.unbounded_trial_count} trials: "
        f"{summary.finite_trial_count} finite, "
        f"{summary.unbounded_trial_count} unbounded)."
    )
    if summary.unbounded_trial_count:
        percentile_text += (
            f" Unbounded in {summary.unbounded_trial_count} trials; selected "
            "percentiles include those trials as unbounded values."
        )
    st.caption(percentile_text + " Values above 100% exceed the available pool.")


def _render_section_basis(
        result
):
    # basis_columns = st.columns(3)

    st.metric(
        "CCC Fee",
        f"{_money(result.fee_per_patient_month)}",
        help="Configured CCC fee benchmark per patient month.",
        border=True,
    )

    st.write("")

    st.metric(
        "Valid Trials",
        result.positive_patient_trial_count,
        help="Valid positive-patient trials. Funding denominator "
             "includes every valid trial with one "
             "or more admitted patients, including zero-pool trials.",
        border=True,
    )

    st.write("")

    st.metric(
        "Fundable %",
        (
            _percent(result.fundable_trial_percentage)
            if result.fundable_trial_percentage is not None
            else "Unavailable"
        ),
        help=(
            f"Fundable at 100% of remaining pool "
            f"{result.fundable_trial_count} of "
            f"{result.positive_patient_trial_count} positive-patient trials."
        ),
        border=True,
    )

    st.write("")

    st.caption(
        "Fee basis: admitted patients in each trial (used by the existing "
        "fixed-fee calculation; a separate contractual active-patient "
        "definition is not modeled). Available-pool percentage uses "
        "management collections remaining after practitioner receipts."
    )


def _render_section_result(
        result,
):
    if result.zero_patient_trial_count:
        st.caption(
            f"Excluded from per-patient metrics: "
            f"{result.zero_patient_trial_count} valid trials with zero admitted patients."
        )
    if result.incomplete_trial_count:
        st.caption(
            f"Excluded incomplete trials: {result.incomplete_trial_count}."
        )

    # summary_columns = st.columns(2)
    available_summary = result.available_pool_per_patient_summary

    st.write("")

    st.metric(
        "Available Amount p Patient",
        _money(available_summary.median)
        if available_summary is not None
        else "Unavailable",

        border=True,

        help="Median post-practitioner pool per active patient"
    )

    st.write("")

    _render_required_allocation(result)


def _render_section_chart(
        trial_count,
        vm_chart,
):
    if trial_count == 0:
        st.info(
            "No usable positive-patient valid trials are "
            "available for this analysis."
        )

    else:

        st.markdown("**Management-only CCC fee funding curve**")

        figure = PlotlyCccFeeFundingRenderer().render(vm_chart)
        st.plotly_chart(
            figure,
            width="stretch",
            key="pca_ccc_fee_funding_analysis_chart",
            config={"displayModeBar": False},
        )
        st.caption(
            "This chart varies CCC's allocation of management-only collections "
            "after the management practitioner share; device allocations are separate. "
            "The shaded band shows P10–P90 simulation percentiles, not a "
            "confidence interval. The median line intersection with the "
            "fee is distinct from the median of trial-level required allocations."
        )

    st.caption(
        "At 100%, CCC receives all management collections remaining after "
        "the practitioner share, leaving Alerta zero from that pool. A fee "
        "requiring more than 100% exceeds the available pool under these "
        "modeled assumptions. This is a receipts pca_comparison; it does not "
        "include costs or establish profitability."
    )


def _render_difference(
        col,
        remainder,
):
    # columns[3].metric("Configured fixed fee / patient", _money(result.fee_per_patient_month))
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
            format_metric_card_pink()
            with st.container(key="pca_model-pink-metrics"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )
        elif remainder < 0:
            format_metric_card_white()
            with st.container(key="pca_model-white-metrics"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )
        else:
            format_metric_card_green()
            with st.container(key="pca_model-green-metrics"):
                st.metric(
                    label,
                    value,
                    help=help,
                    border=True
                )


def _render_component_pool_comparison(result, device_service) -> None:
    summaries = device_service.response.summaries
    device_pool = summaries.get("device_post_practitioner_pool_per_patient")
    combined_pool = summaries.get("combined_post_practitioner_pool_per_patient")
    management_pool = result.available_pool_per_patient_summary
    management_mean = management_pool.mean if management_pool is not None else None
    device_mean = device_pool.mean if device_pool is not None else None
    combined_mean = combined_pool.mean if combined_pool is not None else None
    remainder = (
        combined_mean - result.fee_per_patient_month
        if combined_mean is not None else None
    )

    st.markdown("##### Available Amounts per Admitted Patient (average values)")

    columns = st.columns(4)
    columns[0].metric(
        "Net Post-practitioner",
        _money(combined_mean) if combined_mean is not None else "Unavailable",
        border=True,
        help="Mean combined pool per admitted patient. Post-practitioner "
             "collections divided by number of patients with qualifying activity.",
    )
    columns[1].metric(
        "Management Time Activity",
        _money(management_mean) if management_mean is not None else "Unavailable",
        border=True,
        help="Mean management pool per admitted patient.",
    )

    columns[2].metric(
        "Device Monitoring",
        _money(device_mean) if device_mean is not None else "Unavailable",
        border=True,
        help="Mean device pool per admitted patient."
    )

    _render_difference(
        col=columns[3],
        remainder=remainder,
    )

    st.caption(
        "Pools are shown after the component-specific practitioner share. "
        f"The {_money(result.fee_per_patient_month)} fixed fee is compared "
        "with the combined pool as an alternative to CCC percentage allocations; "
        "percentage receipts are not deducted again."
    )
    if not device_service.response.include_device_service_scenario:
        st.caption("Device-service scenario excluded; "
                   "combined pool equals management-only pool.")


def render_ccc_fee_funding_analysis(
        view_model: PcaCccFeeFundingViewModel,
        device_service: PcaDeviceServiceViewModel,
) -> None:
    result = view_model.analysis

    format_expander_pca_ccc_fee_funding()

    with st.expander(
            "CCC Fee Funding",
            expanded=False,
            key="pca_ccc_fee_funding_analysis_expander",
    ):
        _render_component_pool_comparison(
            view_model.analysis,
            device_service,
        )
        col1, col2, col3 = st.columns(
            [1, 2, 1],
            # gap="large",
        )

        with col1:
            _render_section_result(view_model.analysis)

        with col2:
            _render_section_chart(
                result.positive_patient_trial_count,
                view_model.chart,
            )

        with col3:
            _render_section_basis(view_model.analysis)
