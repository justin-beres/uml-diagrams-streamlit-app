# src/deployment/gui/streamlit/shared_streamlit_utils.py

import streamlit as st

CREATE_DEPLOYMENT_DIAGRAM_BUTTON_KEY: str = "create_deployment_diagram_button"

GREEN_DARK: str = "#2e7d32"
GREEN_LIGHT: str = "#f4fbf5"
GREEN_SAGE: str = "#e3f2e6"
GREEN_BRIGHT: str = "#4caf50"

WHITE: str = "#ffffff"

BUTTON_FONT_SIZE = 1.15


# --- BUTTONS

def format_button_auth_sign_in() -> None:
    st.html(
        f"""
        <style>
        .st-key-{CREATE_DEPLOYMENT_DIAGRAM_BUTTON_KEY} button {{
            background-color: {GREEN_DARK};
            color: {WHITE};
            border-color: {GREEN_DARK};
        }}

        .st-key-{CREATE_DEPLOYMENT_DIAGRAM_BUTTON_KEY} button p {{
            font-size: {BUTTON_FONT_SIZE}rem;
            font-weight: 600;
            color: {WHITE};
        }}
        </style>
        """
    )
