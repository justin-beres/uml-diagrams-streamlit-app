# src/gui/streamlit/app.py

from pathlib import Path

import streamlit as st

from uml_diagrams.gui.streamlit.routing.router import (
    run_router
)
from uml_diagrams.gui.streamlit.screens.ccc_model.ccc_business_model_page import (
    CCCBusinessModelPage
)
from uml_diagrams.gui.streamlit.screens.partnership.partnership_model_page import (
    PartnershipModelPage
)
from uml_diagrams.gui.streamlit.screens.pca_model.pca_model_page import PcaAnalysisModelPage
from uml_diagrams.gui.streamlit.screens.pca_comparison.page_pca_comparison import (
    PcaScenarioComparisonPage,
)


class StreamlitApp:
    def __init__(
            self,
            *,
            app_name: str,
            ccc_page: CCCBusinessModelPage,
            partnership_page: PartnershipModelPage,
            pca_analysis_page: PcaAnalysisModelPage,
            pca_scenario_comparison_page: PcaScenarioComparisonPage,
            default_page_id: str,
            path_file_favicon: Path,
    ) -> None:
        self.app_name = app_name
        self._ccc_page = ccc_page
        self._partnership_page = partnership_page
        self._pca_analysis_page = pca_analysis_page
        self._pca_scenario_comparison_page = pca_scenario_comparison_page
        self._default_page_id = default_page_id
        self._path_file_favicon = path_file_favicon

    def run(self) -> None:
        self._configure_page()

        run_router(
            default_page_id=self._default_page_id,
            ccc_page=self._ccc_page,
            partnership_page=self._partnership_page,
            pca_analysis_page=self._pca_analysis_page,
            pca_scenario_comparison_page=self._pca_scenario_comparison_page,
        )

    def _configure_page(self) -> None:
        st.set_page_config(
            page_title=self.app_name,
            page_icon=self._path_file_favicon,
            layout="wide",
            initial_sidebar_state="expanded",
        )
