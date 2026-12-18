import streamlit as st

from uml_diagrams.diagrams.activity.gui.streamlit.render_activity_page import (
    render_activity_page,
)


def render(controller=None) -> None:
    """Render the operational activity page when composed; retain a clear error otherwise."""
    if controller is None:
        st.title("Activity Diagram")
        st.error("Activity diagram dependencies are unavailable.")
        return
    render_activity_page(controller)
