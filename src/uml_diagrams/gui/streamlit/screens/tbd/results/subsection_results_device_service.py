# src/gui/streamlit/screens/pca_model/model/results/subsection_results_device_service.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.interface_adapters.view_models.pca_device_service_view_model import (
    PcaDeviceServiceViewModel,
)


def _money(value: Decimal | None) -> str:
    return "Unavailable" if value is None else f"${value:,.2f}"


def _amount(
        response,
        key: str,
) -> Decimal | None:
    summary = response.summaries.get(key)
    return summary.mean if summary is not None else None


def extract_device_monitoring_rows2(
        view_model: PcaDeviceServiceViewModel,
) -> list[dict]:
    response = view_model.response
    st.markdown("**RTM management and device-service code results**")
    if not response.include_device_service_scenario:
        st.caption("Device-service scenario excluded.")
    else:
        weights = response.device_day_band_weights
        st.caption(
            "Population-level device-day planning weights: "
            f"0–1 days {weights[0]:.0%}; 2–15 days {weights[1]:.0%}; "
            f"16–30 days {weights[2]:.0%}. These are not patient-level evidence. "
            "Expected collections apply device-service eligibility first, then "
            "collection realization."
        )

    rows = []
    for item in view_model.code_rows:
        units = item.expected_units
        reference = item.reference_amount
        collections = item.expected_collections
        rows.append({
            "CPT code": item.code,
            "Component": "Device service" if item.code in ("98985", "98977") else "Management minutes",
            "Expected units (mean)": "Unavailable" if units is None else f"{units.mean:,.3f}",
            "Reference amount (mean)": _money(reference.mean if reference else None),
            "Expected collections (mean)": _money(collections.mean if collections else None),
        })

    return rows

def extract_device_monitoring_rows(
    view_model: PcaDeviceServiceViewModel,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for item in view_model.code_rows:
        rows.append({
            "CPT code": item.code,
            "Component": (
                "Device service"
                if item.code in ("98985", "98977")
                else "Management minutes"
            ),
            "Expected units (mean)": (
                "Unavailable"
                if item.expected_units is None
                else f"{item.expected_units.mean:,.3f}"
            ),
            "Reference amount (mean)": (
                _money(item.reference_amount.mean)
                if item.reference_amount is not None
                else "Unavailable"
            ),
            "Expected collections (mean)": (
                _money(item.expected_collections.mean)
                if item.expected_collections is not None
                else "Unavailable"
            ),
        })

    return rows

def extract_total_rows(
        response,
):
    subtotals = [
        ("Management subtotal", "management_reference_amount", "management_expected_collections"),
        ("Device-service subtotal", "device_reference_amount", "device_expected_collections"),
        ("Combined RTM management + device", "combined_reference_amount", "combined_expected_collections"),
    ]
    total_rows = []
    for label, reference_key, collection_key in subtotals:
        total_rows.append({
            "Component": label,
            "Reference amount (mean)": _money(_amount(response, reference_key)),
            "Expected collections (mean)": _money(_amount(response, collection_key)),
        })

    return total_rows


def render_device_service_contributions(
        device_rows,
        total_rows,
) -> None:
    st.dataframe(device_rows, hide_index=True, width="stretch")

    st.dataframe(total_rows, hide_index=True, width="stretch")

