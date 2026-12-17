# src/gui/streamlit/routing/router.py

import streamlit as st


def _validate_pages(
        default_page_id: str,
):
    valid_page_ids = {"component-page", "deployment-page"}

    if default_page_id not in valid_page_ids:
        raise ValueError(
            f"Unknown default_page_id: {default_page_id!r}. "
            f"Expected one of: {sorted(valid_page_ids)}"
        )


def _set_navigation_panel_formatting():
    return (
        st.markdown(
            """
            <style>
            [data-testid="stSidebarNav"] a p {
                font-size: 1.15rem;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
    )


def run_router(
        default_page_id: str,
        component_page,
        deployment_page,
):
    _validate_pages(default_page_id)

    selected_page = st.navigation(
        [
            st.Page(
                component_page.render,
                title="Component",
                url_path="component-diagram",
                default=default_page_id == "component-page",
            ),
            st.Page(
                deployment_page.render,
                title="Deployment",
                url_path="deployment-diagram",
                default=default_page_id == "deployment-page",
            ),
        ],
        position="sidebar",
    )

    _set_navigation_panel_formatting()

    selected_page.run()
