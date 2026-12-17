# src/gui/streamlit/screens/pca_model/model/pca_model_page.py

import streamlit as st

from uml_diagrams.application.use_cases.pca.pca_analysis_use_case import (
    validate_request,
)
from uml_diagrams.application.use_cases.pca import (
    PcaAnalysisRequest,
)
from uml_diagrams.gui.streamlit.screens.pca_model.inputs.section_pca_inputs import (
    render_inputs_section,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    PCA_MODEL_PAGE_TEXT_NOTES_LOOKUP,
)
from uml_diagrams.gui.streamlit.screens.pca_model.section_pca_results import (
    render_results_section,
)
from uml_diagrams.gui.streamlit.screens.pca_model.section_pca_references import (
    render_sources_section,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.pca_state_keys import (
    PCA_ANALYSIS_RUN_ID_KEY,
)
from uml_diagrams.gui.streamlit.screens.session_state_keys import (
    PCA_ANALYSIS_LAST_REQUEST_KEY,
)
from uml_diagrams.gui.streamlit.state.session_view_model_holder import (
    SessionViewModelHolder,
)
from uml_diagrams.gui.streamlit.screens.pca_shared.utils_pca_format import (
    format_button_pca_run_model,
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_controller import (
    PcaAnalysisController,
)
from uml_diagrams.interface_adapters.controllers.pca_analysis_inputs import (
    PcaAnalysisInputs,
)
from uml_diagrams.interface_adapters.view_models.pca_analysis_view_model import (
    PcaAnalysisViewModel,
)


class PcaAnalysisModelPage:
    def __init__(
            self,
            controller: PcaAnalysisController,
            view_model_holder: SessionViewModelHolder[PcaAnalysisViewModel],
    ) -> None:
        self.controller = controller
        self.view_model_holder = view_model_holder

    def render(self) -> None:
        st.title(":material/headset_mic: PCA Analysis Model")
        st.caption(PCA_MODEL_PAGE_TEXT_NOTES_LOOKUP["pca_model_page_caption_1"])

        inputs: PcaAnalysisInputs = render_inputs_section()
        request: PcaAnalysisRequest | None = None
        try:
            request = self.controller.prepare_request(inputs)
            validate_request(request)
            errors = []
        except ValueError as exc:
            errors = [str(exc)]

        for error in errors:
            st.error(error)

        clicked: bool = self._render_button_run_model_pca(
            disabled=request is None or bool(errors),
        )

        if clicked:
            self._run_model(request, errors)

        previous_request = st.session_state.get(PCA_ANALYSIS_LAST_REQUEST_KEY)
        stale = previous_request != request

        view_model = self.view_model_holder.get()

        st.session_state.setdefault(PCA_ANALYSIS_RUN_ID_KEY, 0)

        if view_model is not None and st.session_state[PCA_ANALYSIS_RUN_ID_KEY] == 0:
            st.session_state[PCA_ANALYSIS_RUN_ID_KEY] = 1

        if view_model is not None:
            if stale:
                st.warning(PCA_MODEL_PAGE_TEXT_NOTES_LOOKUP["pca_model_page_warning_1"])

            # st.write("")
            st.divider()
            # st.write("")

            render_results_section(view_model)

            st.write("")

        if view_model is not None:
            st.write("")
            st.divider()
            st.write("")
            render_sources_section(
                view_model.response.coordination_minutes,
                view_model.response.random_seed,
            )

    def _run_model(
            self,
            request: PcaAnalysisRequest | None, errors: list[str]
    ) -> bool:
        if request is None or errors:
            return False

        try:
            current_run_id = int(st.session_state.get(PCA_ANALYSIS_RUN_ID_KEY, 0))
            source_simulation_id = max(1, current_run_id + 1)
            self.controller.calculate(request, source_simulation_id)

        except (ValueError, ArithmeticError) as exc:
            st.error(str(exc))
            return False

        st.session_state[PCA_ANALYSIS_LAST_REQUEST_KEY] = request
        st.session_state[PCA_ANALYSIS_RUN_ID_KEY] = source_simulation_id

        return True

    @staticmethod
    def _render_button_run_model_pca(
            *,
            disabled: bool,
    ) -> bool:

        format_button_pca_run_model()

        st.write("")
        st.write("")

        clicked: bool = st.button(
            "Run Model",
            type="primary",
            disabled=disabled,
            key="pca_run_model",
        )

        st.write("")
        st.write("")

        return clicked
