from __future__ import annotations

import pandas as pd
import pytest

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.domain.entities import (
    Activity,
    ActivityDiagram,
    ActivityNode,
    ActivityPartition,
    ControlFlow,
)
from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind,
    ControlStructureKind,
)
from uml_diagrams.diagrams.activity.gui.streamlit.activity_table_mapper import (
    ActivityPresentationMappingError,
    activity_model_from_tables,
    tables_from_activity_model,
)
from uml_diagrams.diagrams.activity.gui.streamlit.render_tables_screen import (
    _column_config,
)
from uml_diagrams.diagrams.activity.gui.streamlit.table_definitions import (
    ACTIVITY_TABLE_COLUMNS,
    ACTIVITY_TABLE_SPECS,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
def _authentication_model() -> ActivityDiagram:
    return ActivityDiagram(
        activity=Activity(
            "authentication",
            "Authenticate User",
            "Validate credentials and establish a session",
        ),
        partitions=(
            ActivityPartition("user", "User", 10),
            ActivityPartition("application", "Streamlit Application", 20),
            ActivityPartition("firebase", "Firebase Authentication", 30),
        ),
        nodes=(
            ActivityNode("start", ActivityNodeKind.INITIAL, partition_id="user"),
            ActivityNode("submit", ActivityNodeKind.ACTION, "Submit credentials", "user"),
            ActivityNode("authenticate", ActivityNodeKind.ACTION, "Authenticate credentials", "firebase"),
            ActivityNode("valid", ActivityNodeKind.DECISION, "Credentials valid?", "application"),
            ActivityNode("success", ActivityNodeKind.ACTION, "Create session", "application"),
            ActivityNode("failure", ActivityNodeKind.ACTION, "Display error", "application"),
            ActivityNode("final_success", ActivityNodeKind.ACTIVITY_FINAL, partition_id="application"),
            ActivityNode("final_failure", ActivityNodeKind.ACTIVITY_FINAL, partition_id="application"),
        ),
        edges=(
            ControlFlow("e01", "start", "submit", 10),
            ControlFlow("e02", "submit", "authenticate", 10),
            ControlFlow("e03", "authenticate", "valid", 10),
            ControlFlow("e04", "valid", "success", 10, "valid credentials"),
            ControlFlow("e05", "valid", "failure", 20, "else"),
            ControlFlow("e06", "success", "final_success", 10),
            ControlFlow("e07", "failure", "final_failure", 10),
        ),
    )


def _fixture_model() -> ActivityDiagram:
    from pathlib import Path

    fixture = Path(__file__).parent / "fixtures" / "activity"
    return ActivityCsvReader(fixture).load()


def test_activity_presentation_columns_and_editor_order_match_approved_tables() -> None:
    assert tuple(table for table, _, _ in ACTIVITY_TABLE_SPECS) == (
        ActivityTableKind.ACTIVITIES,
        ActivityTableKind.PARTITIONS,
        ActivityTableKind.NODES,
        ActivityTableKind.CONTROL_NODE_PAIRS,
        ActivityTableKind.EDGES,
    )
    assert ACTIVITY_TABLE_COLUMNS == {
        "activities": ("id", "name", "description"),
        "activity_partitions": ("id", "name", "display_order"),
        "activity_nodes": ("id", "label", "node_kind", "partition_id"),
        "control_node_pairs": (
            "id",
            "structure_kind",
            "opening_node_id",
            "closing_node_id",
        ),
        "activity_edges": (
            "id",
            "source_node_id",
            "target_node_id",
            "guard",
            "branch_order",
        ),
    }
    assert _column_config(ActivityTableKind.NODES)["node_kind"]["type_config"][
        "options"
    ] == [kind.value for kind in ActivityNodeKind]
    assert _column_config(ActivityTableKind.CONTROL_NODE_PAIRS)["structure_kind"][
        "type_config"
    ]["options"] == [kind.value for kind in ControlStructureKind]


@pytest.mark.parametrize(
    "model",
    [
        _fixture_model(),
        _authentication_model(),
    ],
)
def test_activity_model_table_round_trip_preserves_domain_data(
    model: ActivityDiagram,
) -> None:
    mapped = activity_model_from_tables(tables_from_activity_model(model))

    assert mapped == model


def test_empty_collections_keep_ordered_editor_columns_and_numeric_types() -> None:
    model = ActivityDiagram(activity=Activity("draft", "Draft"))

    tables = tables_from_activity_model(model)

    assert tuple(tables["activity_partitions"].columns) == (
        "id",
        "name",
        "display_order",
    )
    assert tables["activity_partitions"].empty
    assert str(tables["activity_partitions"]["display_order"].dtype) == "Int64"
    assert tables["activity_nodes"].empty
    assert tables["control_node_pairs"].empty
    assert tables["activity_edges"].empty
    assert activity_model_from_tables(tables) == model


@pytest.mark.parametrize("row_count", [0, 2])
def test_metadata_mapper_requires_exactly_one_row(row_count: int) -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activities"] = tables["activities"].iloc[:row_count].copy()
    if row_count == 2:
        tables["activities"] = pd.concat(
            [tables["activities"], tables["activities"]], ignore_index=True
        )

    with pytest.raises(ActivityPresentationMappingError, match="Exactly one"):
        activity_model_from_tables(tables)


@pytest.mark.parametrize("value", [10.5, float("nan"), True, None, "10.0", "abc"])
def test_integer_mapping_rejects_fractional_boolean_missing_and_invalid_values(
    value: object,
) -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activity_partitions"]["display_order"] = tables[
        "activity_partitions"
    ]["display_order"].astype(object)
    tables["activity_partitions"].at[0, "display_order"] = value

    with pytest.raises(ActivityPresentationMappingError, match="display_order"):
        activity_model_from_tables(tables)


@pytest.mark.parametrize("value", [10, 10.0, " 10 "])
def test_integer_mapping_accepts_integral_values_without_renumbering(
    value: object,
) -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activity_partitions"]["display_order"] = tables[
        "activity_partitions"
    ]["display_order"].astype(object)
    tables["activity_partitions"].at[0, "display_order"] = value

    model = activity_model_from_tables(tables)

    assert model.partitions[0].display_order == 10
    assert [partition.display_order for partition in model.partitions[1:]] == [30, 20]


def test_mapper_preserves_ids_and_text_and_maps_optional_cells_to_none() -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activities"].at[0, "name"] = "Authenticate: user, securely"
    tables["activities"].at[0, "description"] = pd.NA
    tables["activity_nodes"].index = range(100, 100 + len(tables["activity_nodes"]))

    model = activity_model_from_tables(tables)

    assert model.activity.name == "Authenticate: user, securely"
    assert model.activity.description is None
    assert model.nodes[0].id == "start"
    assert model.edges[0].id == "e01"


def test_mapper_reports_nontext_optional_values_and_bad_enum_choices() -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activities"].at[0, "description"] = 42
    with pytest.raises(ActivityPresentationMappingError, match="description"):
        activity_model_from_tables(tables)

    tables = tables_from_activity_model(_fixture_model())
    tables["activity_nodes"].at[0, "node_kind"] = "unsupported"
    with pytest.raises(ActivityPresentationMappingError, match="node_kind"):
        activity_model_from_tables(tables)


def test_metadata_and_required_identifier_mapping_report_actionable_errors() -> None:
    tables = tables_from_activity_model(_fixture_model())
    tables["activities"].at[0, "id"] = ""

    with pytest.raises(ActivityPresentationMappingError, match="required") as error:
        activity_model_from_tables(tables)

    assert error.value.table == ActivityTableKind.ACTIVITIES
    assert error.value.column == "id"


def test_dynamic_blank_collection_row_is_ignored_but_partially_filled_row_is_not() -> None:
    tables = tables_from_activity_model(_fixture_model())
    empty = pd.DataFrame(
        [{"id": "", "name": "", "display_order": pd.NA}],
        columns=ACTIVITY_TABLE_COLUMNS["activity_partitions"],
    )
    tables["activity_partitions"] = pd.concat(
        [tables["activity_partitions"], empty], ignore_index=True
    )
    assert len(activity_model_from_tables(tables).partitions) == 3

    tables["activity_partitions"].at[3, "name"] = "Only a name"
    with pytest.raises(ActivityPresentationMappingError, match="id"):
        activity_model_from_tables(tables)
