from collections.abc import Callable, Mapping

import streamlit as st


DEFAULT_PAGE_ID = "deployment-diagram"
PAGE_SPECS: tuple[tuple[str, str], ...] = (
    ("deployment-diagram", "Deployment Diagram"),
    ("component-diagram", "Component Diagram"),
    ("activity-diagram", "Activity Diagram"),
    ("sequence-diagram", "Sequence Diagram"),
    ("quality-attribute-utility-tree", "Quality Attribute Utility Tree"),
)


def run_router(
    *,
    page_renderers: Mapping[str, Callable[[], None]],
    default_page_id: str = DEFAULT_PAGE_ID,
) -> None:
    valid_ids = {page_id for page_id, _ in PAGE_SPECS}
    if default_page_id not in valid_ids:
        raise ValueError(
            f"Unknown default page {default_page_id!r}; expected one of "
            f"{sorted(valid_ids)}."
        )

    missing_renderers = valid_ids - page_renderers.keys()
    if missing_renderers:
        raise ValueError(
            f"Missing page renderers for: {', '.join(sorted(missing_renderers))}."
        )

    pages = [
        st.Page(
            page_renderers[page_id],
            title=title,
            url_path=page_id,
            default=page_id == default_page_id,
        )
        for page_id, title in PAGE_SPECS
    ]
    selected_page = st.navigation(pages, position="sidebar")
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
    selected_page.run()
