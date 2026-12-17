# src/gui/streamlit/screens/pca_model/inputs/subsection_inputs_pca_time_distributions.py

from collections.abc import Mapping
from decimal import Decimal
from types import MappingProxyType

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    to_decimal_type,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_expander_pca_distribution
)
from uml_diagrams.infrastructure.visualization.plotly.triangular_distribution_renderer import (
    PlotlyTriangularDistributionRenderer
)
from uml_diagrams.interface_adapters.view_models.common.charts_view_model import (
    TriangularDistributionViewModel
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import (
    DistributionInputs,
    PCA_DEFAULT_INPUTS,
)

_CAPTIONS_LOOKUP: Mapping[str, str] = MappingProxyType({
    "caption_1":
        "Session counts are sampled from a continuous triangular shape, "
        "then rounded to the nearest integer using half-up rounding and "
        "constrained to the entered bounds. Session durations are drawn "
        "independently for every session and retained as continuous minutes; "
        "random draws are quantized to 0.001 minute for accumulation, while "
        "fixed equal-endpoint values are returned exactly.",

    "caption_2":
        "The charts reflect current draft assumptions. Results below reflect "
        "the last successfully submitted request. Each trial fills one PCA’s "
        "monthly budget sequentially; the first complete patient-month that "
        "does not fit stops admission, so unused time may remain.",
})


def render_distributions(
        title: str,
) -> tuple[DistributionInputs, DistributionInputs]:
    # st.markdown("**PCA Time Allocation**")

    format_expander_pca_distribution()

    with st.expander(
            label=title,
            expanded=False,
            key="pca_time_distribution_expander",
    ):
        count = _render_distribution(
            title="Sessions per Patient per Month",
            axis_label="Sessions",
            minimum_key="pca_min_count_interactions",
            mode_key="pca_mode_count_interactions",
            maximum_key="pca_max_count_interactions",
            default_minimum=int(PCA_DEFAULT_INPUTS.session_count_distribution.minimum),
            default_mode=int(PCA_DEFAULT_INPUTS.session_count_distribution.mode),
            default_maximum=int(PCA_DEFAULT_INPUTS.session_count_distribution.maximum),
            chart_key="pca_interactions_triangle_chart",
            integer_values=True,
        )
        duration = _render_distribution(
            title="Minutes per Patient-Session",
            axis_label="Minutes",
            minimum_key="pca_min_session_minutes",
            mode_key="pca_mode_session_minutes",
            maximum_key="pca_max_session_minutes",
            default_minimum=int(PCA_DEFAULT_INPUTS.session_duration_distribution.minimum),
            default_mode=int(PCA_DEFAULT_INPUTS.session_duration_distribution.mode),
            default_maximum=int(PCA_DEFAULT_INPUTS.session_duration_distribution.maximum),
            chart_key="pca_session_duration_triangle_chart",
            integer_values=False,
        )
        st.caption(_CAPTIONS_LOOKUP["caption_1"])
        st.caption(_CAPTIONS_LOOKUP["caption_2"])

        return count, duration


def _render_distribution(
        *,
        title: str,
        axis_label: str,
        minimum_key: str,
        mode_key: str,
        maximum_key: str,
        default_minimum: int,
        default_mode: int,
        default_maximum: int,
        chart_key: str,
        integer_values: bool,
) -> DistributionInputs:
    title_slot = st.empty()

    # st.markdown(f"**{title}**")
    input_col, chart_col = st.columns(
        [1, 2],
        gap="small",
    )
    with input_col:
        if integer_values:
            minimum = to_decimal_type(
                st.number_input(
                    "Minimum",
                    min_value=0,
                    value=default_minimum,
                    step=1,
                    key=minimum_key,
                ))
            mode = to_decimal_type(
                st.number_input(
                    "Mode",
                    min_value=0,
                    value=default_mode,
                    step=1,
                    key=mode_key,
                ))
            maximum = to_decimal_type(
                st.number_input(
                    "Maximum",
                    min_value=0,
                    value=default_maximum,
                    step=1,
                    key=maximum_key,
                ))
        else:
            minimum = to_decimal_type(
                st.number_input(
                    "Minimum",
                    min_value=0.0,
                    value=float(default_minimum),
                    step=1.,  # 0.1,
                    key=minimum_key,
                ))
            mode = to_decimal_type(
                st.number_input(
                    "Mode",
                    min_value=0.0,
                    value=float(default_mode),
                    step=1.,  # 0.1,
                    key=mode_key,
                ))
            maximum = to_decimal_type(
                st.number_input(
                    "Maximum",
                    min_value=0.0,
                    value=float(default_maximum),
                    step=1.,  # 0.1,
                    key=maximum_key,
                ))

        distribution = DistributionInputs(minimum, mode, maximum)
        if not distribution.is_ordered:
            st.error("Use minimum ≤ mode ≤ maximum.")

    mean: Decimal = (minimum + mode + maximum) / 3
    # st.markdown(f"_Average: **`{mean:,.1f}`**_")
    title_slot.markdown(f"**{title}** (Average: **`{mean:,.1f}`**)")

    with chart_col:
        if distribution.is_ordered:
            figure = PlotlyTriangularDistributionRenderer().render(
                TriangularDistributionViewModel(
                    title=title,
                    x_axis_label=axis_label,
                    minimum=float(minimum),
                    mode=float(mode),
                    maximum=float(maximum),
                ))
            st.plotly_chart(
                figure,
                width="stretch",
                key=chart_key,
                config={"displayModeBar": False},
            )

        else:
            st.info("Correct the parameter order to display the chart.")
    return distribution
