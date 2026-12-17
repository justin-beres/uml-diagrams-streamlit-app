# src/gui/streamlit/screens/pca_model/model/service_fee/section_pca_service_fee_results.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_service_fee_dtos import (
    PcaServiceFeeAssessmentResponse,
    PcaServiceFeeMetricSummary,
)
from uml_diagrams.infrastructure.visualization.plotly.pca_service_fee_renderer import (
    PlotlyPcaServiceFeeRenderer,
)
from uml_diagrams.interface_adapters.presenters.pca_service_fee_csv_exporter import (
    build_pca_service_fee_csv,
)
from uml_diagrams.interface_adapters.view_models.pca_service_fee_view_model import (
    PcaServiceFeeViewModel,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_SERVICE_FEE_COMPARISON_CHART_KEY,
    PCA_SERVICE_FEE_CSV_BUTTON_KEY,
    PCA_SERVICE_FEE_HISTOGRAM_KEY,
    PCA_SERVICE_FEE_RESULTS_EXPANDER_KEY,
    PCA_SERVICE_FEE_TABLE_EXPANDER_KEY,
)


def _money(value: Decimal | None) -> str:
    if value is None:
        return "Unavailable"
    return f"-${abs(value):,.2f}" if value < 0 else f"${value:,.2f}"


def _percent(value: Decimal | None) -> str:
    return "Unavailable" if value is None else f"{value:.1%}"


def _summary_text(summary: PcaServiceFeeMetricSummary | None, *, money: bool = True) -> str:
    if summary is None:
        return "Unavailable"
    formatter = _money if money else lambda value: f"{value:.1%}"
    return (
        f"Mean {formatter(summary.mean)} • Median {formatter(summary.median)} • "
        f"Simulation P10–P90 {formatter(summary.p10)}–{formatter(summary.p90)} • "
        f"Min–max {formatter(summary.minimum)}–{formatter(summary.maximum)} "
        f"(n={summary.sample_count})"
    )


def render_pca_service_fee_results(
    view_model: PcaServiceFeeViewModel | None,
) -> None:
    with st.expander(
        "PCA Service Fee Assessment Results",
        expanded=False,
        key=PCA_SERVICE_FEE_RESULTS_EXPANDER_KEY,
    ):
        if view_model is None:
            st.info("Run the PCA model and select Assess fee to create this assessment.")
            return
        result: PcaServiceFeeAssessmentResponse = view_model.response
        request = result.request
        st.caption(
            f"Management-collections basis • Source simulation {result.source_simulation_id} • "
            f"seed {request.source_simulation_random_seed}; "
            f"{result.valid_source_trial_count} of "
            f"{request.source_simulation_requested_trial_count} trials valid; "
            f"{result.incomplete_source_trial_count} incomplete trials excluded. "
            "The patient denominator is patients admitted in each simulation trial."
        )
        if result.valid_source_trial_count == 0:
            st.info("The source PCA simulation has no valid trials to assess.")
        st.caption(
            "The source simulation used a CCC benchmark of "
            f"{_money(request.source_simulation_fee_benchmark)} per patient-month; "
            f"this assessment tests {_money(request.proposed_ccc_fee_per_patient)}."
        )

        missing_ccc = []
        if request.labor_burden_fraction is None:
            missing_ccc.append("labor burden")
        if request.other_ccc_variable_cost_per_patient is None:
            missing_ccc.append("other CCC variable cost")
        if request.other_ccc_fixed_monthly_cost is None:
            missing_ccc.append("other CCC fixed cost")
        if missing_ccc:
            st.info(
                "Additional costs not estimated: " + ", ".join(missing_ccc)
                + ". Wage-only results are shown; CCC profitability is not claimed."
            )
        if (
            request.alerta_delivery_cost_per_patient is None
            or request.alerta_required_contribution_per_patient is None
        ):
            st.info("AF costs/contribution not estimated; no affordable ceiling is claimed.")

        summaries = result.metric_summaries
        st.markdown("**Cost basis and proposed fee**")
        st.write(
            "PCA wage expense across source trials: "
            + _summary_text(summaries.get("wage_expense"))
        )
        st.write(
            "Wage-only cost per admitted patient: "
            + _summary_text(summaries.get("wage_only_cost_per_patient"))
        )
        st.write(
            "Proposed fee minus wage-only cost per patient: "
            + _summary_text(
                summaries.get("proposed_fee_minus_wage_only_cost_per_patient")
            )
        )
        if request.ccc_target_margin == Decimal(1):
            cost_supported_label = "Unavailable at a 100% target margin"
        elif missing_ccc:
            cost_supported_label = "Additional costs not estimated"
        else:
            cost_supported_label = _summary_text(summaries.get("ccc_cost_supported_fee"))
        st.write(
            "Fully modeled CCC cost per patient: "
            + (
                "Additional costs not estimated"
                if missing_ccc
                else _summary_text(summaries.get("ccc_cost_per_patient"))
            )
        )
        st.write(f"Fully cost-supported fee: {cost_supported_label}")
        st.write(
            "Proposed fee minus cost-supported fee: "
            + (
                "Additional costs not estimated"
                if missing_ccc
                else _summary_text(summaries.get("proposed_fee_minus_cost_supported_fee"))
            )
        )
        st.write(f"Proposed CCC fee: {_money(request.proposed_ccc_fee_per_patient)} per patient-month")
        st.write(
            "CCC fee receipts at the proposed fee: "
            + _summary_text(summaries.get("proposed_fee_receipts"))
        )
        st.write(
            "Proposed-fee receipts per paid PCA hour: "
            + _summary_text(summaries.get("proposed_fee_receipts_per_paid_hour"))
        )
        st.write(
            "Receipts after PCA wages: "
            + _summary_text(summaries.get("receipts_after_wages"))
        )
        if not missing_ccc:
            st.write(
                "Total modeled CCC cost: "
                + _summary_text(summaries.get("ccc_total_cost"))
            )
            st.write(
                "CCC modeled contribution (entered costs only): "
                + _summary_text(summaries.get("ccc_contribution"))
            )
            st.write(
                "CCC contribution margin: "
                + _summary_text(summaries.get("ccc_contribution_margin"), money=False)
            )

        st.markdown("**Post-practitioner receipts available to AF**")
        st.write(
            "Post-practitioner pool per admitted patient: "
            + _summary_text(summaries.get("post_practitioner_pool_per_patient"))
        )
        if request.alerta_delivery_cost_per_patient is None or request.alerta_required_contribution_per_patient is None:
            st.write("AF affordable ceiling: AF costs/contribution not estimated")
        else:
            st.write(
                "AF affordable ceiling: "
                + _summary_text(summaries.get("alerta_affordable_fee"))
            )
            st.write(
                "Proposed fee minus AF affordable ceiling: "
                + _summary_text(summaries.get("proposed_fee_minus_alerta_affordable_fee"))
            )
        st.write(
            "AF residual after the proposed fee and entered delivery cost: "
            + _summary_text(summaries.get("alerta_residual_after_proposed_fee"))
        )

        st.markdown("**Simulated scenario frequencies**")
        frequency_columns = st.columns(5)
        frequency_columns[0].metric(
            "Proposed fee covers CCC costs", _percent(result.ccc_cost_coverage_percentage),
            help=f"Eligible trials: {result.eligible_trial_counts.get('fee_covers_ccc_costs', 0)}.",
        )
        frequency_columns[1].metric(
            "Meets CCC target margin", _percent(result.ccc_target_margin_percentage),
            help=f"Eligible trials: {result.eligible_trial_counts.get('proposed_fee_meets_ccc_target_margin', 0)}.",
        )
        frequency_columns[2].metric(
            "Leaves AF required contribution", _percent(result.alerta_contribution_percentage),
            help=f"Eligible trials: {result.eligible_trial_counts.get('proposed_fee_leaves_alerta_contribution', 0)}.",
        )
        frequency_columns[3].metric(
            "Cost-supported fee within AF ceiling",
            _percent(result.cost_supported_fee_within_alerta_ceiling_percentage),
            help=(
                "Trial-level pca_comparison of CCC's cost-supported fee with AF's "
                "affordable ceiling. Eligible trials: "
                f"{result.eligible_trial_counts.get('cost_supported_fee_within_alerta_ceiling', 0)}."
            ),
        )
        frequency_columns[4].metric(
            "Meets both modeled requirements",
            _percent(result.both_parties_requirements_percentage),
            help=f"Eligible trials: {result.both_parties_eligible_trial_count}.",
        )
        st.caption(
            "These are simulated scenario frequencies, not validated probabilities "
            "of commercial success. Percentage summaries use each eligible trial's "
            "own patient count and collections. P10/P90 are simulation percentiles, "
            "not confidence intervals."
        )
        if result.undefined_denominator_counts:
            exclusion_lines = [
                f"{name.replace('_', ' ')}: {count} undefined"
                for name, count in result.undefined_denominator_counts.items()
                if count
            ]
            if exclusion_lines:
                st.caption("Undefined-denominator exclusions — " + "; ".join(exclusion_lines) + ".")
        unavailable_lines = [
            f"{name.replace('_', ' ')}: {count} unavailable because assumptions were not entered"
            for name, count in result.unavailable_assumption_counts.items()
            if count
        ]
        if unavailable_lines:
            st.caption("Unestimated-cost exclusions — " + "; ".join(unavailable_lines) + ".")

        renderer = PlotlyPcaServiceFeeRenderer()
        if view_model.cost_supported_fees:
            st.plotly_chart(
                renderer.render_cost_supported_fee_histogram(view_model),
                width="stretch",
                key=PCA_SERVICE_FEE_HISTOGRAM_KEY,
                config={"displayModeBar": False},
            )
        elif not missing_ccc:
            st.info(
                "No finite cost-supported fee values are available for the histogram "
                "(for example, there may be no positive-patient trials or the target margin is 100%)."
            )
        if view_model.alerta_affordable_fees:
            st.plotly_chart(
                renderer.render_fee_comparison(view_model),
                width="stretch",
                key=PCA_SERVICE_FEE_COMPARISON_CHART_KEY,
                config={"displayModeBar": False},
            )

        with st.expander(
            "Trial-level fee assessment and CSV",
            expanded=False,
            key=PCA_SERVICE_FEE_TABLE_EXPANDER_KEY,
        ):
            rows = [
                {
                    "Trial": item.trial_id,
                    "Patients admitted": item.patients_admitted,
                    "Paid PCA hours": str(item.paid_pca_hours),
                    "Management collections": _money(item.expected_management_collections),
                    "Practitioner share": _percent(item.practitioner_share),
                    "PCA hourly wage": _money(request.pca_hourly_wage),
                    "Labor burden fraction": (
                        "Not estimated" if request.labor_burden_fraction is None
                        else str(request.labor_burden_fraction)
                    ),
                    "Other CCC variable cost / patient": _money(
                        request.other_ccc_variable_cost_per_patient
                    ),
                    "Other CCC fixed monthly cost": _money(
                        request.other_ccc_fixed_monthly_cost
                    ),
                    "CCC target margin": _percent(request.ccc_target_margin),
                    "Proposed CCC fee / patient": _money(
                        request.proposed_ccc_fee_per_patient
                    ),
                    "AF delivery cost / patient": _money(
                        request.alerta_delivery_cost_per_patient
                    ),
                    "AF required contribution / patient": _money(
                        request.alerta_required_contribution_per_patient
                    ),
                    "Post-practitioner pool": _money(item.post_practitioner_pool),
                    "Wage expense": _money(item.wage_expense),
                    "Wage-only cost / patient": _money(item.wage_only_cost_per_patient),
                    "Proposed fee minus wage-only cost": _money(
                        item.proposed_fee_minus_wage_only_cost_per_patient
                    ),
                    "CCC total cost": _money(item.ccc_total_cost),
                    "CCC cost / patient": _money(item.ccc_cost_per_patient),
                    "Cost-supported fee": _money(item.cost_supported_fee),
                    "Proposed fee minus cost-supported fee": _money(
                        item.proposed_fee_minus_cost_supported_fee
                    ),
                    "Proposed-fee receipts": _money(item.proposed_fee_receipts),
                    "Receipts / paid hour": _money(item.proposed_fee_receipts_per_paid_hour),
                    "CCC contribution": _money(item.ccc_contribution),
                    "CCC margin": _percent(item.ccc_contribution_margin),
                    "AF affordable fee": _money(item.alerta_affordable_fee),
                    "Proposed fee minus AF affordable fee": _money(
                        item.proposed_fee_minus_alerta_affordable_fee
                    ),
                    "AF residual after fee": _money(item.alerta_residual_after_proposed_fee),
                    "Fee covers CCC costs": item.fee_covers_ccc_costs,
                    "Meets CCC target": item.proposed_fee_meets_ccc_target_margin,
                    "Leaves AF contribution": item.proposed_fee_leaves_alerta_contribution,
                    "CCC fee within AF ceiling": item.cost_supported_fee_within_alerta_ceiling,
                    "Status": item.status,
                }
                for item in result.trial_assessments
            ]
            st.dataframe(rows, hide_index=True, width="stretch")
            st.download_button(
                "Download trial-level fee assessment (CSV)",
                data=build_pca_service_fee_csv(result),
                file_name="pca_service_fee_assessment.csv",
                mime="text/csv",
                key=PCA_SERVICE_FEE_CSV_BUTTON_KEY,
            )

        st.caption(
            "CCC contribution reflects only costs entered here; it is not total company "
            "profit or EBITDA. The fee and collection-share arrangements are alternatives. "
            "RTM management collections exclude device and setup reimbursement."
        )
