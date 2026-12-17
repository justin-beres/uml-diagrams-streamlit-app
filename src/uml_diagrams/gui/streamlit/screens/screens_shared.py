# src/gui/streamlit/screens/screens_shared.py

from decimal import Decimal
from typing import Sequence

import streamlit as st

from uml_diagrams.application.use_cases.partnership.partnership_model_dtos import WeightedBand

CODE_SOURCE = (
    "CY 2026 Medicare PFS national non-facility non-QP reference, GPCI 1.0; "
    "editable scenario input."
)
CODE_STATUS = (
    "Reference only; payer, locality, QP status, coverage and contract"
    " rates vary; checked December 3, 2026."
)


def decimal_from_widget(
        value: object,
) -> Decimal:
    return Decimal(str(value))


def percentage_number_input(
        label: str,
        default_percent: Decimal | int,
        key: str,
) -> Decimal:
    value = st.number_input(
        label=label,
        min_value=0.0,
        max_value=100.0,
        value=float(default_percent),
        step=1.,
        format="%.2f",
        key=key,
    )
    return decimal_from_widget(value) / Decimal(100)


def percent_slider_input(
        label: str,
        default_percent: Decimal | int,
        min_value: float,
        max_value: float,
        key: str,
        step: float = 1,
) -> Decimal:
    value = st.slider(
        label=label,
        min_value=min_value,
        max_value=max_value,
        value=float(default_percent),
        step=step,
        key=key,
    )

    return decimal_from_widget(value) / Decimal(100)

# Render weights with each weight permanently paired to its own bounds.
def render_weighted_bands(
        label: str,
        default_bands: Sequence[WeightedBand],
        key_prefix: str,
        unit_of_time: str = "Minutes",
        show_label: bool = False,
) -> tuple[WeightedBand, ...]:
    if not default_bands:
        raise ValueError("At least one weighted band is required")


    if show_label:
        st.markdown(f"**{label}**")
    # columns = st.columns(len(default_bands))
    editable_weights: list[Decimal] = []
    for index, band in enumerate(default_bands[:-1]):
        editable_weights.append(
            percentage_number_input(
                f"{band.minimum} to {band.maximum} {unit_of_time} (%-of-total)",
                band.weight * Decimal(100),
                f"{key_prefix}_{index}",
            )
        )

    remainder = Decimal(1) - sum(editable_weights, Decimal(0))
    final_band = default_bands[-1]
    display_key = f"{key_prefix}_remainder"
    st.session_state[display_key] = (
        f"{remainder * Decimal(100):.2f}%" if remainder >= 0 else "Fix weights"
    )
    st.text_input(
        f"{final_band.minimum} to {final_band.maximum} {unit_of_time} (%-of-total) · calculated",
        key=display_key,
        disabled=True,
    )

    weights = (*editable_weights, remainder)
    return tuple(
        WeightedBand(band.minimum, band.maximum, weight)
        for band, weight in zip(default_bands, weights, strict=True)
    )


# Render weights with each weight permanently paired to its own bounds.
def render_weighted_bands_multi_column(
        label: str,
        default_bands: Sequence[WeightedBand],
        key_prefix: str,
) -> tuple[WeightedBand, ...]:
    if not default_bands:
        raise ValueError("At least one weighted band is required")

    st.markdown(f"**{label}**")
    columns = st.columns(len(default_bands))
    editable_weights: list[Decimal] = []
    for index, band in enumerate(default_bands[:-1]):
        with columns[index]:
            editable_weights.append(
                percentage_number_input(
                    f"{band.minimum}–{band.maximum} (%)",
                    band.weight * Decimal(100),
                    f"{key_prefix}_{index}",
                )
            )

    remainder = Decimal(1) - sum(editable_weights, Decimal(0))
    final_band = default_bands[-1]
    display_key = f"{key_prefix}_remainder"
    with columns[-1]:
        st.session_state[display_key] = (
            f"{remainder * Decimal(100):.2f}%" if remainder >= 0 else "Fix weights"
        )
        st.text_input(
            f"{final_band.minimum}–{final_band.maximum} (%) · calculated",
            key=display_key,
            disabled=True,
        )

    weights = (*editable_weights, remainder)
    return tuple(
        WeightedBand(band.minimum, band.maximum, weight)
        for band, weight in zip(default_bands, weights, strict=True)
    )
