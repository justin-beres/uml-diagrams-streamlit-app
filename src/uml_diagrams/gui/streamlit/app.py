from collections.abc import Callable, Mapping
from pathlib import Path

import streamlit as st

from uml_diagrams.gui.streamlit.routing.router import (
    DEFAULT_PAGE_ID,
    run_router,
)


class StreamlitApp:
    def __init__(
        self,
        *,
        app_name: str,
        page_icon: Path,
        page_renderers: Mapping[str, Callable[[], None]],
        default_page_id: str = DEFAULT_PAGE_ID,
    ) -> None:
        self._app_name = app_name
        self._page_icon = page_icon
        self._page_renderers = dict(page_renderers)
        self._default_page_id = default_page_id

    def run(self) -> None:
        st.set_page_config(
            page_title=self._app_name,
            page_icon=self._page_icon,
            layout="wide",
            initial_sidebar_state="expanded",
        )
        run_router(
            page_renderers=self._page_renderers,
            default_page_id=self._default_page_id,
        )
