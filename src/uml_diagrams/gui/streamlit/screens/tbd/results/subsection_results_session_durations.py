# src/gui/streamlit/screens/pca_model/model/results/subsection_results_session_durations.py

import streamlit as st

from uml_diagrams.infrastructure.visualization.plotly.session_duration_stacked_bar_renderer import (
    MAX_SESSION_SEGMENTS,
    PlotlySessionDurationStackedBarRenderer,
)
from uml_diagrams.interface_adapters.view_models.pca_patient_sessions_view_model import (
    PatientSessionDetailViewModel,
    PcaPatientSessionsViewModel,
    SessionDurationStackedBarChartViewModel,
)

PATIENTS_PER_PAGE = 20
PATIENT_PAGE_KEY = "pca_patient_sessions_detail_page"


def _normalize_patient_page(patient_count: int) -> tuple[int, int] | None:
    page_count = (patient_count + PATIENTS_PER_PAGE - 1) // PATIENTS_PER_PAGE
    if page_count == 0:
        st.session_state.pop(PATIENT_PAGE_KEY, None)
        return None

    valid_pages = range(1, page_count + 1)
    selected_page = st.session_state.get(PATIENT_PAGE_KEY)
    if type(selected_page) is not int or selected_page not in valid_pages:
        selected_page = 1
        st.session_state[PATIENT_PAGE_KEY] = selected_page
    return selected_page, page_count


def _code_units_label(row: PatientSessionDetailViewModel) -> str:
    return "; ".join(
        f"{item.code}: {item.units:g}"
        for item in row.modeled_code_units
    ) or "No modeled code"


def render_session_duration_detail(
    presentation: PcaPatientSessionsViewModel,
) -> None:
    with st.expander(
        "Session Duration Detail",
        expanded=False,
        key="pca_session_duration_detail_expander",
    ):
        rows = presentation.patients
        if not rows:
            st.info("No simulated patient sessions are available to chart.")
            return
        if presentation.selected_trial_number is None:
            st.info("No reproducible trial is available to chart.")
            return

        page_state = _normalize_patient_page(len(rows))
        if page_state is None:
            st.info("No simulated patient sessions are available to chart.")
            return
        page_number, page_count = page_state
        start_index = (page_number - 1) * PATIENTS_PER_PAGE
        page_rows = rows[start_index:start_index + PATIENTS_PER_PAGE]
        first_patient = page_rows[0].patient.patient_id
        last_patient = page_rows[-1].patient.patient_id
        st.selectbox(
            "Patient page",
            options=tuple(range(1, page_count + 1)),
            key=PATIENT_PAGE_KEY,
            format_func=lambda page: (
                f"Patient records {min((page - 1) * PATIENTS_PER_PAGE + 1, len(rows))}–"
                f"{min(page * PATIENTS_PER_PAGE, len(rows))}"
            ),
            help="Pages contain up to 20 patients in reproducible-trial order.",
        )
        st.caption(
            f"Showing patient IDs {first_patient}–{last_patient} from selected "
            f"trial {presentation.selected_trial_number}. Session colors repeat "
            "every eight sequence positions; hover shows each exact session number."
        )

        partial_count = sum(
            not row.session_duration_detail_complete for row in page_rows
        )
        if presentation.detail_truncated or partial_count:
            st.warning(
                "Bars show only retained duration values. A partial bar is not "
                "the full patient-month total; omitted durations are not treated "
                "as zero. The patient table retains all available detail."
            )
        if any(
            len(row.patient.session_minutes) > MAX_SESSION_SEGMENTS
            for row in page_rows
        ):
            st.caption(
                f"For readability, the chart shows at most the first "
                f"{MAX_SESSION_SEGMENTS} stored session segments per patient. "
                "The patient table and CSV include all retained durations."
            )

        figure = PlotlySessionDurationStackedBarRenderer().render(
            SessionDurationStackedBarChartViewModel(
                selected_trial_number=presentation.selected_trial_number,
                patients=page_rows,
            )
        )
        st.plotly_chart(
            figure,
            width="stretch",
            key="pca_patient_session_duration_stacked_bar",
            config={"displayModeBar": False},
        )
        st.caption(
            "Code assignment lookup is keyed by simulated patient ID; its rows "
            "are not vertically aligned with the chart."
        )
        st.dataframe(
            [
                {
                    "Simulated patient ID": row.patient.patient_id,
                    "Modeled CPT codes / units": _code_units_label(row),
                }
                for row in page_rows
            ],
            hide_index=True,
            width="stretch",
            height=min(560, max(160, 38 * len(page_rows) + 38)),
        )
