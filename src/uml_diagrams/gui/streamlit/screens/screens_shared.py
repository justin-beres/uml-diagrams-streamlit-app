from decimal import Decimal

import streamlit as st


def decimal_from_widget(value: object) -> Decimal:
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
        step=1.0,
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
