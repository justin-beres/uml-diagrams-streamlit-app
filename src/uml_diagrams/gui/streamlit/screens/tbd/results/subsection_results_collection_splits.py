# src/gui/streamlit/screens/pca_model/model/results/subsection_results_collection_splits.py

import streamlit as st

from uml_diagrams.interface_adapters.view_models.pca_device_service_view_model import (
    PcaDeviceServiceViewModel,
)


def _money(response, key: str) -> str:
    summary = response.summaries.get(key)
    return "Unavailable" if summary is None else f"${summary.mean:,.2f}"


def extract_component_collection_splits(
        result,
        response,
) -> list:
    rows = []
    for label, party_prefix in (
            ("Management-minute receipts", "management"),
            ("Device-service receipts", "device"),
            ("Combined RTM receipts", "combined"),
    ):
        if party_prefix == "management":
            share_text = (
                f"Practitioner {result.practitioner_collection_share:.0%}; "
                f"CCC {result.ccc_collection_share:.0%}; "
                f"Alerta {result.alerta_collection_share:.0%}"
            )
        elif party_prefix == "device":
            share_text = (
                f"Practitioner {response.practitioner_device_collection_share:.0%}; "
                f"CCC {response.ccc_device_collection_share:.0%}; "
                f"Alerta {response.alerta_device_collection_share:.0%}"
            )
        else:
            share_text = (
                "Shares are component-specific: management and device rows above"
            )
        rows.append({
            "Collection component":
                label,
            "Allocation shares":
                share_text,
            "Practitioner receipts":
                _money(response, f"{party_prefix}_practitioner_receipts"),
            "CCC receipts":
                _money(response, f"{party_prefix}_ccc_receipts"),
            "Alerta receipts":
                _money(response, f"{party_prefix}_alerta_receipts"),
            "Component total":
                _money(response, f"{party_prefix}_expected_collections"),
        })
    return rows
