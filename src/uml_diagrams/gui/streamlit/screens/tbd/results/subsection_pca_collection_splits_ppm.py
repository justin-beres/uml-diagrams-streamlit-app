# src/gui/streamlit/screens/pca_model/model/results/subsection_pca_collection_splits_ppm.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_MODEL_SPLITS_P_PM_EXPANDER_KEY
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_metric_card_pink_collections_per_unit,
    format_metric_card_green_collections_per_unit,
    format_expander_pca_model_collections_splits_ppm,
)
from uml_diagrams.interface_adapters.view_models.pca_collection_splits_view_model import (
    PcaCollectionSplitsViewModel,
)


def _money(value: Decimal | None) -> str:
    return "Unavailable" if value is None else f"${value:,.2f}"


def _alerta_balance(value: Decimal | None) -> str:
    if value is None:
        return "Unavailable"
    if value < 0:
        return f"Funding shortfall ${abs(value):,.2f}"
    return _money(value)


def _render_alerta_receipts(
        alerta_mean
):
    if alerta_mean <= 0:
        format_metric_card_pink_collections_per_unit()
        with st.container(key="pca_model-pink-metrics-collections_per_unit"):
            st.metric(
                "Alerta Family: Shortfall",
                _money(alerta_mean),  # alerta_value,
                border=True,
                help=(
                    "Available to Alerta Family per patient-month "
                    "before its costs. Includes RTM collection share "
                    "and any agreed fees. A negative value is a "
                    "funding shortfall."
                ),
            )
    else:
        format_metric_card_green_collections_per_unit()
        with st.container(key="pca_model-green-metrics-collections_per_unit"):
            st.metric(
                "Alerta Family Receipts",
                _money(alerta_mean),  # alerta_value,
                border=True,
                help=(
                    "Available to Alerta Family per patient-month before "
                    "its costs. A positive amount must cover "
                    "Alerta Family delivery costs and other expenses."
                ),
            )


def _render_metrics(
        view_model: PcaCollectionSplitsViewModel,
) -> None:
    response = view_model.response
    summaries = response.per_patient_summaries

    def mean(key: str) -> Decimal | None:
        summary = summaries.get(key)
        return summary.mean if summary is not None else None

    # --- RECEIPTS BY RECIPIENT

    first_row = st.columns(4, gap="small")
    first_row[0].metric(
        "Practitioner Receipts",
        _money(mean("practitioner_receipts")),
        border=True,
    )
    first_row[1].metric(
        "CCC Total Receipts",
        _money(mean("ccc_total_payment")),
        border=True,
        help="Includes RTM collection share and any agreed fees."
    )

    alerta_mean = mean("alerta_available_collections")
    # alerta_value = (
    # f"Funding shortfall {_money(abs(alerta_mean))}"
    # if alerta_mean is not None and alerta_mean < 0
    # else _money(alerta_mean)
    # )
    with first_row[2]:
        _render_alerta_receipts(alerta_mean)

    # first_row[2].metric(
    # "Alerta Family Receipts",
    # _money(alerta_mean),  # alerta_value,
    # border=True,
    # help=(
    #     "Available to Alerta before its costs. A negative value is a "
    #     "funding shortfall. Positive amounts must cover "
    #    "Alerta delivery costs and other expenses."
    # ),
    # )

    first_row[3].metric(
        "Total Receipts",
        _money(mean("combined_collections")),
        border=True,
    )

    # --- CCC DETAILS

    second_row = st.columns(4, gap="small")
    second_row[0].metric(
        "CCC Variable Receipts",
        _money(mean("ccc_variable_receipts")),
        border=True,
    )

    second_row[1].metric(
        "CCC Management Time",
        _money(mean("ccc_management_percentage_receipts")),
        border=True,
    )
    second_row[2].metric(
        "CCC Device Monitoring",
        _money(mean("ccc_device_percentage_receipts")),
        border=True,
    )
    second_row[3].metric(
        "Fixed CCC Fee",
        _money(mean("fixed_ccc_fee")),
        border=True,
    )

    # --- CCC FIXED PAYMENT

    ratio_summary = response.fixed_fee_pool_ratio_summary
    ratio_value = (
        "Unavailable"
        if ratio_summary is None
        else f"{ratio_summary.mean:.1%}"
    )

    third_row = st.columns(4, gap="small")

    third_row[0].metric(
        "Post-Practitioner Collections",
        _money(mean("post_practitioner_pool")),
        border=True,
    )

    third_row[1].metric(
        "CCC Fee / Post-Practitioner",
        ratio_value,
        border=True,
        help=(
            "Mean of trial-level ratios, calculated only where the admitted-patient "
            "denominator is positive and the post-practitioner pool is positive."
        ),
    )

    # --- NOTES

    st.caption(
        "Mean amounts per admitted patient-month. CCC receives its percentage "
        "allocations plus the submitted fixed fee."
    )

    if alerta_mean is not None and alerta_mean < 0:
        st.warning(
            f"Mean Alerta balance is a funding shortfall of "
            f"${abs(alerta_mean):,.2f} per admitted patient-month."
        )

    if ratio_summary is not None or response.fixed_fee_pool_ratio_excluded_trial_count:
        st.caption(
            f"Fee-to-pool ratio sample: "
            f"{ratio_summary.sample_count if ratio_summary else 0} trials; "
            f"{response.fixed_fee_pool_ratio_excluded_trial_count} positive-patient "
            "trials excluded for a zero or negative pool. Zero-patient trials are "
            f"reported separately ({response.zero_patient_trial_count})."
        )


def _render_reconciliation_table(
        view_model: PcaCollectionSplitsViewModel,
) -> None:
    st.dataframe(
        [{
            "Collection measure": row.label,
            "Mean per admitted patient-month": (
                _alerta_balance(row.mean_per_patient_month)
                if row.metric_key == "alerta_available_collections"
                else _money(row.mean_per_patient_month)
            ),
        } for row in view_model.table_rows],
        hide_index=True,
        width="stretch",
    )


def _render_distribution_details(
        view_model: PcaCollectionSplitsViewModel,
) -> None:
    with st.expander(
            "Trial distribution details",
            expanded=False,
            key="pca_additive_ccc_collection_splits_details_expander",
    ):
        st.caption(
            "Per-patient values are summarized across valid trials with at least "
            "one admitted patient. P10/P90 are empirical simulation percentiles."
        )
        st.dataframe(
            [{
                "Measure": row.label,
                "Mean": (
                    _alerta_balance(row.summary.mean)
                    if row.label.startswith("Available to Alerta") and row.summary
                    else _money(row.summary.mean if row.summary else None)
                ),
                "Median": (
                    _alerta_balance(row.summary.median)
                    if row.label.startswith("Available to Alerta") and row.summary
                    else _money(row.summary.median if row.summary else None)
                ),
                "Simulation P10": (
                    _alerta_balance(row.summary.p10)
                    if row.label.startswith("Available to Alerta") and row.summary
                    else _money(row.summary.p10 if row.summary else None)
                ),
                "Simulation P90": (
                    _alerta_balance(row.summary.p90)
                    if row.label.startswith("Available to Alerta") and row.summary
                    else _money(row.summary.p90 if row.summary else None)
                ),
                "Valid trials": row.summary.sample_count if row.summary else 0,
            } for row in view_model.distribution_rows],
            hide_index=True,
            width="stretch",
        )


def render_pca_collection_splits_section(
        view_model: PcaCollectionSplitsViewModel | None,
) -> None:
    format_expander_pca_model_collections_splits_ppm()
    with st.expander(
            "Collection Splits per Patient",
            expanded=False,
            key=PCA_MODEL_SPLITS_P_PM_EXPANDER_KEY,
    ):
        if view_model is None:
            st.info("Run PCA Analysis again to publish collection-split results.")
            return

        response = view_model.response
        if getattr(response, "fee_semantics", None) != "bundled_fee_per_patient_month":
            st.warning(
                "This saved collection-splits result predates the canonical fixed-fee "
                "calculation. Run PCA Analysis again to recalculate it using the "
                "submitted CCC fee."
            )
            return
        st.caption(
            f"Source simulation {response.source_simulation_id} · seed "
            f"{response.random_seed} · {response.valid_trial_count} valid trials · "
            f"{response.incomplete_trial_count} incomplete trials. "
            "Active-patient denominator: patients admitted in each valid trial."
        )
        if response.zero_patient_trial_count:
            st.caption(
                f"Per-patient amounts exclude {response.zero_patient_trial_count} "
                "valid zero-patient trial(s); monthly amounts for those trials remain "
                "available in the saved calculation."
            )
        if response.valid_trial_count == 0:
            st.info("No valid simulation trials are available for this calculation.")
            return

        _render_metrics(view_model)

        st.markdown("#### Mean per-patient reconciliation")
        _render_reconciliation_table(view_model)
        st.caption(
            "Available amounts to Alerta must cover its delivery costs and other "
            "expenses. A negative amount is a funding shortfall."
        )
        _render_distribution_details(view_model)
