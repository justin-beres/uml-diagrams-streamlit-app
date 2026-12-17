# src/gui/streamlit/screens/pca_model/inputs/subsection_inputs_revenue_shares.py

from decimal import Decimal

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    PCA_INPUTS_TEXT_NOTES_LOOKUP,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_revenue_sharing
)
from uml_diagrams.infrastructure.visualization.plotly.collection_share_donut_renderer import (
    PlotlyCollectionShareDonutRenderer,
)
from uml_diagrams.interface_adapters.view_models.common.charts_view_model import (
    CollectionShareDonutViewModel,
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import (
    PCA_DEFAULT_INPUTS
)

PRACTITIONER_MINUTES_SHARE_KEY = "pca_practitioner_minutes_share_pct"
CCC_MINUTES_SHARE_KEY = "pca_ccc_minutes_share_pct"
PRACTITIONER_MINUTES_LOCK_KEY = "pca_practitioner_minutes_share_locked"
CCC_MINUTES_LOCK_KEY = "pca_ccc_minutes_share_locked"
MINUTES_SHARE_DONUT_CHART_KEY = "pca_rtm_minutes_share_donut"

PRACTITIONER_DEVICE_SHARE_KEY = "pca_practitioner_device_monitoring_share_pct"
CCC_DEVICE_SHARE_KEY = "pca_ccc_device_monitoring_share_pct"
PRACTITIONER_DEVICE_LOCK_KEY = "pca_practitioner_device_monitoring_share_locked"
CCC_DEVICE_LOCK_KEY = "pca_ccc_device_monitoring_share_locked"
DEVICE_SHARE_DONUT_CHART_KEY = "pca_rtm_device_monitoring_share_donut"
_DEVICE_ALLOCATION_ACTIVE_KEY = "pca_device_allocation_widgets_active"

_DEVICE_DRAFT_STATE_KEYS = (
    (PRACTITIONER_DEVICE_SHARE_KEY, "pca_saved_practitioner_device_share_pct"),
    (CCC_DEVICE_SHARE_KEY, "pca_saved_ccc_device_share_pct"),
    (PRACTITIONER_DEVICE_LOCK_KEY, "pca_saved_practitioner_device_share_lock"),
    (CCC_DEVICE_LOCK_KEY, "pca_saved_ccc_device_share_lock"),
)


def _restore_device_allocation_draft() -> None:
    state = st.session_state
    for widget_key, saved_key in _DEVICE_DRAFT_STATE_KEYS:
        if saved_key in state:
            state[widget_key] = state[saved_key]


def _save_device_allocation_draft() -> None:
    state = st.session_state
    for widget_key, saved_key in _DEVICE_DRAFT_STATE_KEYS:
        state[saved_key] = state[widget_key]


def _whole_percentage(value: object, default: int) -> int:
    try:
        parsed = Decimal(str(value))
    except (ValueError, TypeError, ArithmeticError):
        return default
    if not parsed.is_finite() or parsed != parsed.to_integral_value():
        return default
    return min(100, max(0, int(parsed)))


def _initialize_allocation_state(
        p_share_key: str,
        p_lock_key: str,
        c_share_key: str,
        c_lock_key: str,
        practitioner_default: int = 50,
        ccc_default: int = 25,
) -> None:
    """Initialize missing state and repair invalid state before widget creation.
    Non-finite or non-integral values reset to the existing defaults; integral
    values are clamped to 0–100. If the total is overallocated, a sole locked
    share is preserved; otherwise Practitioner is preserved and CCC is capped
    at the remainder.
    """
    state = st.session_state
    state.setdefault(p_share_key, practitioner_default)
    state.setdefault(c_share_key, ccc_default)
    state.setdefault(p_lock_key, False)
    state.setdefault(c_lock_key, False)

    if not isinstance(state[p_lock_key], bool):
        state[p_lock_key] = False
    if not isinstance(state[c_lock_key], bool):
        state[c_lock_key] = False

    practitioner = _whole_percentage(state[p_share_key], practitioner_default)
    ccc = _whole_percentage(state[c_share_key], ccc_default)
    if practitioner + ccc > 100:
        practitioner_locked = state[p_lock_key]
        ccc_locked = state[c_lock_key]
        if practitioner_locked and not ccc_locked:
            ccc = 100 - practitioner
        elif ccc_locked and not practitioner_locked:
            practitioner = 100 - ccc
        else:
            # Invalid legacy state is recovered deterministically: retain
            # Practitioner first, then cap CCC at the remaining percentage.
            ccc = 100 - practitioner

    if type(state[p_share_key]) is not int or state[
        p_share_key
    ] != practitioner:
        state[p_share_key] = practitioner
    if type(state[c_share_key]) is not int or state[c_share_key] != ccc:
        state[c_share_key] = ccc


def _reconcile_practitioner_change(
        p_share_key: str,
        c_share_key: str,
        c_lock_key: str,
) -> None:
    state = st.session_state
    practitioner = int(state[p_share_key])
    ccc = int(state[c_share_key])
    if practitioner + ccc > 100:
        if state[c_lock_key]:
            practitioner = 100 - ccc
        else:
            ccc = 100 - practitioner
    state[p_share_key] = practitioner
    state[c_share_key] = ccc


def _reconcile_ccc_change(
        p_share_key: str,
        p_lock_key: str,
        c_share_key: str,
) -> None:
    state = st.session_state
    practitioner = int(state[p_share_key])
    ccc = int(state[c_share_key])
    if practitioner + ccc > 100:
        if state[p_lock_key]:
            ccc = 100 - practitioner
        else:
            practitioner = 100 - ccc
    state[p_share_key] = practitioner
    state[c_share_key] = ccc


def _render_minutes_allocation_donut_chart(
        practitioner_percent: int,
        ccc_percent: int,
        alerta_percent: int,
        share_donut_chart_key: str
):
    figure = PlotlyCollectionShareDonutRenderer().render(
        CollectionShareDonutViewModel(
            practitioner_percent=practitioner_percent,
            ccc_percent=ccc_percent,
            alerta_family_percent=alerta_percent,
        )
    )
    st.plotly_chart(
        figure,
        width="stretch",
        key=share_donut_chart_key,  # MINUTES_SHARE_DONUT_CHART_KEY,
        config={"displayModeBar": False},
    )


def _render_rtm_management_minutes_allocations(
        p_share_key: str,
        p_lock_key: str,
        c_share_key: str,
        c_lock_key: str,
        share_donut_chart_key: str,
) -> tuple[int, int, int]:
    col1, col2, col3 = st.columns(3, gap="small")

    with col1:
        st.slider(
            "Practitioner Share (%)",
            min_value=0,
            max_value=100,
            key=p_share_key,
            disabled=st.session_state[p_lock_key],
            on_change=_reconcile_practitioner_change,
            args=(p_share_key, c_share_key, c_lock_key),
            help=PCA_INPUTS_TEXT_NOTES_LOOKUP["help_practitioner_rev_share"],
        )
        st.checkbox(
            "Lock practitioner share",
            key=p_lock_key,
            help="Keep this allocation fixed while adjusting the other share.",
        )

    with col2:
        st.slider(
            "CCC Share (%)",
            min_value=0,
            max_value=100,
            key=c_share_key,
            disabled=st.session_state[c_lock_key],
            on_change=_reconcile_ccc_change,
            args=(p_share_key, p_lock_key, c_share_key),
            help=PCA_INPUTS_TEXT_NOTES_LOOKUP["help_ccc_rev_share"],
        )
        # with ccc_lock_col:
        st.checkbox(
            "Lock CCC share",
            key=c_lock_key,
            help="Keep this allocation fixed while adjusting the other share.",
        )

    practitioner_percent = int(st.session_state[p_share_key])
    ccc_percent = int(st.session_state[c_share_key])
    alerta_percent = 100 - practitioner_percent - ccc_percent

    with col3:
        st.metric(
            "Alerta Family Share (%)",
            f"{alerta_percent}%",
        )

    st.write("")

    _render_minutes_allocation_donut_chart(
        practitioner_percent,
        ccc_percent,
        alerta_percent,
        share_donut_chart_key,
    )

    return practitioner_percent, ccc_percent, alerta_percent


def render_rtm_revenue_percent_allocations(
        title: str,
        include_device_monitoring: bool,
) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal, Decimal]:
    if include_device_monitoring:
        if not st.session_state.get(_DEVICE_ALLOCATION_ACTIVE_KEY, False):
            _restore_device_allocation_draft()
        st.session_state[_DEVICE_ALLOCATION_ACTIVE_KEY] = True
    else:
        if st.session_state.get(_DEVICE_ALLOCATION_ACTIVE_KEY, False):
            _save_device_allocation_draft()
        st.session_state[_DEVICE_ALLOCATION_ACTIVE_KEY] = False

    _initialize_allocation_state(
        p_share_key=PRACTITIONER_MINUTES_SHARE_KEY,
        p_lock_key=PRACTITIONER_MINUTES_LOCK_KEY,
        c_share_key=CCC_MINUTES_SHARE_KEY,
        c_lock_key=CCC_MINUTES_LOCK_KEY,
        practitioner_default=int(
            PCA_DEFAULT_INPUTS.practitioner_minutes_collection_share * 100
        ),
        ccc_default=int(PCA_DEFAULT_INPUTS.ccc_minutes_collection_share * 100),
    )

    _initialize_allocation_state(
        p_share_key=PRACTITIONER_DEVICE_SHARE_KEY,
        p_lock_key=PRACTITIONER_DEVICE_LOCK_KEY,
        c_share_key=CCC_DEVICE_SHARE_KEY,
        c_lock_key=CCC_DEVICE_LOCK_KEY,
        practitioner_default=int(
            PCA_DEFAULT_INPUTS.practitioner_device_collection_share * 100
        ),
        ccc_default=int(
            PCA_DEFAULT_INPUTS.ccc_device_collection_share * 100
        ),
    )
    if include_device_monitoring:
        _save_device_allocation_draft()
    elif not any(saved_key in st.session_state for _, saved_key in _DEVICE_DRAFT_STATE_KEYS):
        _save_device_allocation_draft()

    format_expander_pca_revenue_sharing()
    with st.expander(
            label=title,
            expanded=False,
            key="rtm_allocation_expander",
    ):
        st.markdown("##### RTM Management Minutes")

        allocations_rtm_minutes: tuple[int, int, int] = (
            _render_rtm_management_minutes_allocations(
                p_share_key=PRACTITIONER_MINUTES_SHARE_KEY,
                p_lock_key=PRACTITIONER_MINUTES_LOCK_KEY,
                c_share_key=CCC_MINUTES_SHARE_KEY,
                c_lock_key=CCC_MINUTES_LOCK_KEY,
                share_donut_chart_key=MINUTES_SHARE_DONUT_CHART_KEY,
            )
        )
        practitioner_minutes_percent = allocations_rtm_minutes[0]
        ccc_minutes_percent = allocations_rtm_minutes[1]
        alerta_minutes_percent = allocations_rtm_minutes[2]

        st.write("")
        st.divider()
        st.write("")

        st.markdown("##### RTM Device Monitoring Collections")
        if include_device_monitoring:
            allocations_rtm_device_monitoring: tuple[int, int, int] = (
                _render_rtm_management_minutes_allocations(
                    p_share_key=PRACTITIONER_DEVICE_SHARE_KEY,
                    p_lock_key=PRACTITIONER_DEVICE_LOCK_KEY,
                    c_share_key=CCC_DEVICE_SHARE_KEY,
                    c_lock_key=CCC_DEVICE_LOCK_KEY,
                    share_donut_chart_key=DEVICE_SHARE_DONUT_CHART_KEY,
                )
            )
            practitioner_device_percent = allocations_rtm_device_monitoring[0]
            ccc_device_percent = allocations_rtm_device_monitoring[1]
            alerta_device_percent = allocations_rtm_device_monitoring[2]
        else:
            practitioner_device_percent = 0
            ccc_device_percent = 0
            alerta_device_percent = 0
            st.info("Device-service scenario excluded; submitted device allocations are 0%.")

    return (
        Decimal(practitioner_minutes_percent) / Decimal(100),
        Decimal(ccc_minutes_percent) / Decimal(100),
        Decimal(alerta_minutes_percent) / Decimal(100),

        Decimal(practitioner_device_percent) / Decimal(100),
        Decimal(ccc_device_percent) / Decimal(100),
        Decimal(alerta_device_percent) / Decimal(100),
    )
