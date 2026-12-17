# src/gui/streamlit/screens/pca_model/model/results/subsection_results_collections_sharing.py

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_dtos import (
    PcaAnalysisResponse,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_collection_splits import (
    extract_component_collection_splits,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_results_collections_share,
    format_metric_card_peach,
)
from uml_diagrams.interface_adapters.view_models.pca_device_service_view_model import (
    PcaDeviceServiceViewModel,
)


def _mean_money(response, key: str) -> str:
    summary = response.summaries.get(key)
    if summary is None:
        return "Unavailable"
    return f"${summary.mean:,.2f}"


def format_green_metric_card() -> None:
    st.html(
        """
        <style>
        .st-key-pca_model-total-net-collections [data-testid="stMetric"] {
            background-color: #EAF6EE;
        }
        </style>
        """
    )


def _render_collection_totals(response) -> None:

    columns = st.columns(4)

    with columns[0]:
        format_metric_card_peach()
        with st.container(key="pca_model-peach-metrics"):
            st.metric(
                "Total Net RTM Collections",
                _mean_money(response, "combined_expected_collections"),
                border=True,
            )

    with columns[1]:
        st.metric(
            "Management Time Activity",
            _mean_money(response, "management_expected_collections"),
            border=True,
        )

    with columns[2]:
        st.metric(
            "Device Monitoring",
            _mean_money(response, "device_expected_collections"),
            border=True,
        )


def _render_party_receipts(
        response,
        *,
        component: str,
        heading: str,
) -> None:
    # st.markdown(f"**{heading}**")
    columns = st.columns(4)

    parties = (
        ("practitioner", "Practitioner Share"),
        ("ccc", "CCC Share"),
        ("alerta", "Alerta Family Share"),
    )

    help_text: str = ("RTM collections only; excludes any agreed "
                      "fees between the parties.")

    for index, (party_key, label) in enumerate(parties):
        columns[index].metric(
            label,
            _mean_money(
                response,
                f"{component}_{party_key}_receipts"),
            border=True,
            help=help_text,
        )

    # columns[3] is available for a future metric.


def render_rtm_collections_sharing(
        result: PcaAnalysisResponse,
        device_service: PcaDeviceServiceViewModel,
) -> None:
    response = device_service.response
    component_rows = extract_component_collection_splits(
        result,
        response,
    )

    format_expander_pca_results_collections_share()

    with st.expander(
            "Monthly Collection Splits",
            expanded=False,
            key="pca_results_collections_sharing_expander",
    ):
        st.markdown("##### RTM Collections by Type (Total: Management Time + Device Monitoring)")
        _render_collection_totals(response)
        st.write("")

        st.markdown("###### RTM Collections by Recipient")
        _render_party_receipts(
            response,
            component="combined",
            heading="Combined receipts",
        )
        st.write("")

        st.markdown("###### RTM Management Time Activity Collections")
        _render_party_receipts(
            response,
            component="management",
            heading="Management-minute receipts",
        )
        st.write("")

        st.markdown("###### RTM Device Monitoring Collections")
        _render_party_receipts(
            response,
            component="device",
            heading="Device-service receipts",
        )
        st.write("")

        st.markdown("##### Collection Details")
        st.dataframe(
            component_rows,
            hide_index=True,
            width="stretch",
        )
