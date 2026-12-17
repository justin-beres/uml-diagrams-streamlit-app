# src/gui/streamlit/screens/pca_model/model/service_fee/section_pca_service_fee_assessment.py

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_dtos import (
    PcaAnalysisRequest,
    PcaAnalysisResponse,
)
from uml_diagrams.application.use_cases.pca.pca_service_fee_dtos import (
    PcaServiceFeeAssessmentRequest,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_SERVICE_FEE_ASSESS_BUTTON_KEY,
    PCA_SERVICE_FEE_LAST_REQUEST_KEY,
    PCA_SERVICE_FEE_LAST_SOURCE_ID_KEY,
    PCA_SERVICE_FEE_SECTION_EXPANDER_KEY,
)
from uml_diagrams.gui.streamlit.screens.pca_model.service_fee.section_pca_service_fee_assumptions import (
    render_pca_service_fee_assumptions,
)
from uml_diagrams.gui.streamlit.screens.pca_model.service_fee.section_pca_service_fee_results import (
    render_pca_service_fee_results,
)
from uml_diagrams.gui.streamlit.state.session_view_model_holder import (
    SessionViewModelHolder,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_button_pca_assess_fee
)
from uml_diagrams.interface_adapters.controllers.pca_service_fee_controller import (
    PcaServiceFeeController,
)
from uml_diagrams.interface_adapters.view_models.pca_service_fee_view_model import (
    PcaServiceFeeViewModel,
)


def render_pca_service_fee_assessment(
        controller: PcaServiceFeeController,
        view_model_holder: SessionViewModelHolder[PcaServiceFeeViewModel],
        source_response: PcaAnalysisResponse | None,
        source_request: PcaAnalysisRequest | None,
        current_request: PcaAnalysisRequest | None,
        source_simulation_id: int,
) -> None:
    with st.expander(
            "PCA Service Fee Assessment",
            expanded=False,
            key=PCA_SERVICE_FEE_SECTION_EXPANDER_KEY,
    ):
        _render_pca_service_fee_assessment_contents(
            controller,
            view_model_holder,
            source_response,
            source_request,
            current_request,
            source_simulation_id,
        )


def _render_pca_service_fee_assessment_contents(
        controller: PcaServiceFeeController,
        view_model_holder: SessionViewModelHolder[PcaServiceFeeViewModel],
        source_response: PcaAnalysisResponse | None,
        source_request: PcaAnalysisRequest | None,
        current_request: PcaAnalysisRequest | None,
        source_simulation_id: int,
) -> None:
    source_fee = (
        source_response.bundled_fee_per_patient_month
        if source_response is not None
        else None
    )
    assumptions = render_pca_service_fee_assumptions(source_fee)
    prepared_request: PcaServiceFeeAssessmentRequest | None = None
    errors: list[str] = []
    if source_response is not None and source_request is not None:
        try:
            prepared_request = controller.prepare_request(
                source_response,
                source_simulation_id,
                assumptions,
            )
        except (ValueError, ArithmeticError) as exc:
            errors.append(str(exc))
    for error in errors:
        st.error(error)

    if source_response is None or source_request is None:
        st.info("Run the PCA model successfully before assessing its service fee.")
    else:
        st.caption(
            f"Source: successful PCA simulation {source_simulation_id}, "
            f"seed {source_response.random_seed}, "
            f"{source_response.valid_trial_count} valid trials."
        )

    format_button_pca_assess_fee()

    clicked = st.button(
        "Assess Fee",
        type="primary",
        disabled=prepared_request is None or bool(errors),
        key=PCA_SERVICE_FEE_ASSESS_BUTTON_KEY,
    )
    if clicked and prepared_request is not None:
        try:
            controller.assess(prepared_request)
        except (ValueError, ArithmeticError) as exc:
            st.error(str(exc))
        else:
            st.session_state[PCA_SERVICE_FEE_LAST_REQUEST_KEY] = prepared_request
            st.session_state[PCA_SERVICE_FEE_LAST_SOURCE_ID_KEY] = source_simulation_id

    saved_request: PcaServiceFeeAssessmentRequest | None = st.session_state.get(
        PCA_SERVICE_FEE_LAST_REQUEST_KEY
    )
    saved_source_id = st.session_state.get(PCA_SERVICE_FEE_LAST_SOURCE_ID_KEY)
    workload_stale = (
            source_request is None
            or current_request is None
            or current_request != source_request
    )
    assessment_stale = (
            saved_request is not None
            and (
                    prepared_request != saved_request
                    or saved_source_id != source_simulation_id
                    or workload_stale
            )
    )
    if workload_stale and source_response is not None:
        st.warning(
            "Current PCA workload inputs differ from the submitted source simulation. "
            "This assessment uses only the last successful simulation results."
        )
    if assessment_stale:
        st.warning(
            "Fee assessment results are stale because fee assumptions or the source "
            "simulation changed. Select Assess fee to update them."
        )
    render_pca_service_fee_results(view_model_holder.get())
