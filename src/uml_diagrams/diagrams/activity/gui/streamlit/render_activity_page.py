from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
import streamlit as st

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    GenerateActivityDiagramRequest,
    SaveActivityTableRequest,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityMappingError,
    ActivityPlantUmlCompatibilityError,
    ActivityReadError,
    ActivityRenderingError,
    ActivityWriteError,
    InvalidActivityDraftError,
    InvalidPersistedActivityModelError,
)
from uml_diagrams.diagrams.activity.domain.validation_errors import (
    ActivityValidationError,
)
from uml_diagrams.diagrams.activity.gui.streamlit.activity_table_mapper import (
    ActivityPresentationMappingError,
    activity_model_from_tables,
    tables_from_activity_model,
)
from uml_diagrams.diagrams.activity.gui.streamlit.render_tables_screen import (
    render_tables_screen,
)
from uml_diagrams.gui.streamlit.shared import (
    copy_table_collection,
    initialize_table_drafts,
    render_diagram_preview,
    render_stale_preview_warning,
    store_table_drafts,
    table_collections_equal,
)


PERSISTED_KEY = "activity:persisted"
DRAFTS_KEY = "activity:drafts"
PREVIEW_KEY = "activity:preview"
PREVIEW_STALE_KEY = "activity:preview-stale"


def render_activity_page(controller) -> None:
    st.title("Activity Diagram")
    _render_authoring_guidance()

    if PERSISTED_KEY not in st.session_state:
        try:
            persisted = controller.load()
            st.session_state[PERSISTED_KEY] = persisted
        except (ActivityReadError, ActivityMappingError) as exc:
            st.error(f"Could not load activity source tables: {exc}")
            return
        except InvalidPersistedActivityModelError as exc:
            _show_validation_error(
                "The saved activity data is inconsistent and could not be loaded.",
                exc,
            )
            return

    drafts: dict[str, pd.DataFrame] = initialize_table_drafts(
        st.session_state,
        DRAFTS_KEY,
        lambda: tables_from_activity_model(st.session_state[PERSISTED_KEY]),
    )

    edited_tables, save_requests, show_requested = render_tables_screen(drafts)
    edited_tables = store_table_drafts(
        st.session_state,
        DRAFTS_KEY,
        edited_tables,
    )

    preview = st.session_state.get(PREVIEW_KEY)
    if preview is not None and not table_collections_equal(
        edited_tables, preview["tables"]
    ):
        st.session_state[PREVIEW_KEY] = None
        st.session_state[PREVIEW_STALE_KEY] = True
        preview = None

    if st.session_state.get(PREVIEW_STALE_KEY, False):
        render_stale_preview_warning("activity")

    _save_selected_tables(controller, edited_tables, save_requests)

    if show_requested:
        preview = _generate_preview(controller, edited_tables)

    if preview is not None:
        st.subheader("Generated Activity Diagram")
        render_diagram_preview(
            png_bytes=preview["png"],
            plantuml_source=preview["plantuml_source"],
            png_filename="activity-diagram.png",
            plantuml_filename="activity-diagram.puml",
            png_widget_key="activity:download-png",
            plantuml_widget_key="activity:download-plantuml",
        )


def _save_selected_tables(
    controller,
    edited_tables: Mapping[str, pd.DataFrame],
    save_requests: set[ActivityTableKind],
) -> None:
    if not save_requests:
        return
    try:
        draft_model = activity_model_from_tables(edited_tables)
    except ActivityPresentationMappingError as exc:
        st.error(f"The activity editor values could not be mapped: {exc}")
        return

    persisted_model = st.session_state[PERSISTED_KEY]
    for selected_table in sorted(save_requests, key=lambda item: item.value):
        try:
            result = controller.save_table(
                SaveActivityTableRequest(
                    selected_table=selected_table,
                    draft_model=draft_model,
                    persisted_model=persisted_model,
                )
            )
            persisted_model = result.persisted_model
            st.session_state[PERSISTED_KEY] = persisted_model
            st.success(f"Saved {selected_table.value.replace('_', ' ')}.")
        except InvalidActivityDraftError as exc:
            _show_validation_error(
                "The complete activity draft is invalid; this table was not saved.",
                exc,
            )
        except InvalidPersistedActivityModelError as exc:
            _show_validation_error(
                "Saving only this table would make the persisted activity invalid. "
                "Save referenced records first, or save dependent relationship "
                "changes before deleting referenced records.",
                exc,
            )
        except ActivityWriteError:
            st.error(
                f"The {selected_table.value.replace('_', ' ')} table could not be "
                "saved. Your edits have been retained."
            )


def _generate_preview(
    controller,
    edited_tables: Mapping[str, pd.DataFrame],
) -> dict[str, object] | None:
    try:
        draft_model = activity_model_from_tables(edited_tables)
    except ActivityPresentationMappingError as exc:
        st.error(f"The activity editor values could not be mapped: {exc}")
        return _preserved_preview(edited_tables)

    try:
        result = controller.generate(GenerateActivityDiagramRequest(draft_model))
    except InvalidPersistedActivityModelError as exc:
        _show_validation_error("The activity data is inconsistent.", exc)
        return _preserved_preview(edited_tables)
    except ActivityPlantUmlCompatibilityError as exc:
        _show_validation_error(
            "This activity uses a structure that cannot be represented by the "
            "supported PlantUML activity syntax.",
            exc,
        )
        return _preserved_preview(edited_tables)
    except ActivityValidationError as exc:
        _show_validation_error(
            "The activity is incomplete or contains unsupported behavior and "
            "cannot be generated.",
            exc,
        )
        return _preserved_preview(edited_tables)
    except ActivityRenderingError:
        st.error(
            "The activity is valid, but PlantUML could not render the diagram. "
            "Check the configured renderer and try again."
        )
        return _preserved_preview(edited_tables)

    preview = {
        "png": result.png_bytes,
        "plantuml_source": result.plantuml_source,
        "tables": copy_table_collection(edited_tables),
    }
    st.session_state[PREVIEW_KEY] = preview
    st.session_state[PREVIEW_STALE_KEY] = False
    return preview


def _preserved_preview(
    edited_tables: Mapping[str, pd.DataFrame],
) -> dict[str, object] | None:
    preview = st.session_state.get(PREVIEW_KEY)
    if preview is not None and table_collections_equal(
        edited_tables, preview["tables"]
    ):
        return preview
    return None


def _show_validation_error(summary: str, error: Exception) -> None:
    st.error(summary)
    issues = getattr(error, "issues", ())
    if not issues:
        st.error(str(error))
        return
    with st.expander("Validation details", expanded=True):
        for issue in issues:
            target = issue.entity_type
            if issue.entity_id is not None:
                target += f" {issue.entity_id}"
            if issue.field:
                target += f" · {issue.field}"
            st.markdown(
                f"**{issue.rule_id}** · {issue.severity.value} · {target}\n\n"
                f"{issue.message}\n\n"
                f"Corrective action: {issue.guidance}"
            )
            if issue.related_ids:
                st.caption("Related records: " + ", ".join(issue.related_ids))


def _render_authoring_guidance() -> None:
    st.caption(
        "Each Save Changes button writes only its table. Show Diagram uses all "
        "current editor values and never saves CSV data. Incomplete models can "
        "be saved when references are consistent; generation requires a complete "
        "supported activity."
    )
    with st.expander("Activity modeling guidance", expanded=False):
        st.markdown(
            """
            - Generation requires one initial node and reachable activity finals.
            - Decisions have two branches; order the descriptive guard before `else`.
              Independently terminating branches do not need a merge.
            - Branches that reconverge use an explicit decision/merge association.
            - Forks require an associated join, and every concurrent branch must
              reach it. Decisions are supported inside branches; nested forks are not.
            - Partitions set swimlane responsibility and order. Use either no
              partition assignments or assignments compatible with all nodes.
            - Loops, cyclic graphs, multiway decisions, flow finals, and unstructured
              crossing control flow are outside the supported subset.
            - Save referenced partitions or nodes before tables that refer to them.
              Save dependent relationships before deleting referenced records.
            """
        )
