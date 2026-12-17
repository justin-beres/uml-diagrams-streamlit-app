# src/gui/streamlit/screens/pca_model/model/section_pca_references.py

import streamlit as st

from uml_diagrams.gui.streamlit.screens.screens_shared import (
    CODE_SOURCE,
    CODE_STATUS
)


def _format_expander() -> None:
    st.html(
        """
        <style>
        .st-key-pca_model_page_references_expander details {
            border: none;
        }
        .st-key-pca_model_page_references_expander details summary p {
            font-size: 1.25rem;
            font-weight: 500;
        }
        </style>
        """
    )


def render_sources_section(
        coordination_minutes,
        random_seed,
) -> None:
    st.subheader(":material/dictionary: References")

    _format_expander()

    with st.expander(
            "Notes & Sources",
            expanded=False,
            key="pca_model_page_references_expander"
    ):
        st.write(
            "Each trial is one PCA during one modeled month. Candidate patients arrive in generated order; this sequential admission method is not an optimal scheduling algorithm. "
            "Unused time is the residual after the first non-fitting complete patient-month and is not guaranteed to be small. "
            "Practitioner clinical-staff coordination consumes PCA capacity and remains separate practice labor. "
            "Simulation capacity does not establish that PCA work is professionally authorized, clinically appropriate, documented, covered, or eligible for reimbursement."
        )

        st.markdown(
            "- RTM management code selection and thresholds reuse the application’s canonical CY 2026 Partnership Model rules.\n"
            "- RTM reference prices are the configured application values for 98979, 98980, and 98981.\n"
            f"- Price source: {CODE_SOURCE}\n"
            f"- Price status: {CODE_STATUS}\n"
            "- Simulation uses the entered triangular distributions. Session counts are continuously sampled, rounded half-up to an integer, and bounded; durations are sampled independently per session. Random durations are accumulated at 0.001-minute precision, while fixed endpoints are returned exactly.\n"
            "- Monthly patient-session time is aggregated before canonical code selection. Qualifying fractional minutes are rounded down to whole minutes before applying thresholds.\n"
            "- Trials use independent seeded random streams. P10/P90 are empirical simulation percentiles, not confidence intervals.\n"
            "- A trial is incomplete if it exceeds 10,000 candidate patient-months or 100,000 session-duration draws. Repeated zero-workload candidates are admitted and counted until that finite safety limit is reached. Selected-trial detail is bounded to 500 patients and 5,000 durations.\n"
            "- Management-only reference reimbursement is not a guarantee, a legal maximum, an eligibility determination, or complete RTM collections."
        )

        st.caption(
            f"Coordination uses {coordination_minutes:,.3f} paid minutes. "
            f"Seed {random_seed}; summaries are for this one modeled month."
        )
