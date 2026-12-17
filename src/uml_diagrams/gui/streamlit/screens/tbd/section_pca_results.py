# src/gui/streamlit/screens/pca_model/model/section_pca_results.py

import streamlit as st

from uml_diagrams.gui.streamlit.screens.pca_shared.pca_shared import (
    PCA_RESULTS_TEXT_NOTES_LOOKUP,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_pca_performance import (
    render_pca_results_pca_performance
)

from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_rtm_activity import (
    render_patient_rtm_activity
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_collections_sharing import (
    render_rtm_collections_sharing
)
# from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_ccc_fee_analysis import (
    # render_ccc_fee_analysis
# )
from uml_diagrams.gui.streamlit.screens.pca_model.service_fee.section_pca_ccc_fee_funding import (
    render_ccc_fee_funding_analysis,
)
from uml_diagrams.gui.streamlit.screens.pca_model.section_pca_patient_sessions import (
    render_patient_sessions_section,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_simulation_status import (
    render_results_simulation_status
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_results_pca_wages_fee import (
    render_pca_wages_fee_section,
)
from uml_diagrams.gui.streamlit.screens.pca_model.results.subsection_pca_collection_splits_ppm import (
    render_pca_collection_splits_section,
)

from uml_diagrams.interface_adapters.view_models.pca_analysis_view_model import (
    PcaAnalysisViewModel,
)


def render_results_section(
        view_model: PcaAnalysisViewModel | None) -> None:
    st.subheader(":material/arrow_circle_left: Results")

    if view_model is None:
        st.info(PCA_RESULTS_TEXT_NOTES_LOOKUP["pca_results_info_1"])
        return

    render_results_simulation_status(result=view_model.response)

    render_rtm_collections_sharing(
        result=view_model.response,
        device_service=view_model.device_service,
    )

    render_patient_rtm_activity(
        result=view_model.response,
        device_service=view_model.device_service,
    )

    render_pca_results_pca_performance(
        result=view_model.response,
    )

    render_patient_sessions_section(
        result=view_model.response,
    )

    # render_ccc_fee_analysis(
    # result=view_model.response,
    # )

    render_ccc_fee_funding_analysis(
        view_model.ccc_fee_funding,
        view_model.device_service,
    )

    render_pca_wages_fee_section(
        view_model.wage_fee_comparison
    )

    render_pca_collection_splits_section(view_model.collection_splits)
