from dataclasses import FrozenInstanceError

import pytest

from uml_diagrams.diagrams.activity.domain.entities import (
    Activity,
    ActivityDiagram,
    ActivityNode,
    ActivityPartition,
    ControlFlow,
    ControlNodePair,
)
from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind as K,
    ControlStructureKind as S,
)
from uml_diagrams.diagrams.activity.domain.validation import (
    ActivityValidationError,
    validate_generation_readiness,
    validate_persistence_integrity,
)


def test_activity_entities_and_aggregate_are_immutable() -> None:
    activity = Activity("auth", "Authenticate")
    diagram = ActivityDiagram(activity, (ActivityNode("start", K.INITIAL),))
    with pytest.raises(FrozenInstanceError):
        activity.name = "changed"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        diagram.nodes = ()  # type: ignore[misc]
    with pytest.raises(AttributeError):
        diagram.nodes.append(ActivityNode("later", K.ACTION, "Later"))  # type: ignore[attr-defined]


def test_aggregate_copies_mutable_collection_inputs_to_tuples() -> None:
    nodes = [ActivityNode("start", K.INITIAL)]
    diagram = ActivityDiagram(Activity("a", "Draft"), nodes=nodes)  # type: ignore[arg-type]
    nodes.append(ActivityNode("later", K.ACTION, "Later"))
    assert isinstance(diagram.nodes, tuple)
    assert len(diagram.nodes) == 1


def test_empty_and_incomplete_drafts_pass_persistence_but_not_generation() -> None:
    diagram = ActivityDiagram(Activity("a", "Draft"))
    validate_persistence_integrity(diagram)
    with pytest.raises(ActivityValidationError) as error:
        validate_generation_readiness(diagram)
    assert {issue.rule_id for issue in error.value.issues} >= {
        "ACT-GEN-INITIAL-COUNT",
        "ACT-GEN-FINAL-MISSING",
    }


def test_enumerations_contain_only_the_approved_mvp_kinds() -> None:
    assert [kind.value for kind in K] == [
        "initial", "action", "decision", "merge", "fork", "join", "activity_final"
    ]
    assert [kind.value for kind in S] == ["decision_merge", "fork_join"]


def test_persistence_validation_allows_nodes_without_any_flows() -> None:
    validate_persistence_integrity(ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("action", K.ACTION, "Pending action"),),
    ))


def test_persistence_validation_rejects_dangling_edge_references() -> None:
    diagram = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("start", K.INITIAL),),
        edges=(ControlFlow("edge", "start", "missing", 10),),
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(diagram)
    assert any(issue.rule_id == "ACT-EDGE-TARGET-REFERENCE" for issue in error.value.issues)


def test_persistence_validation_rejects_duplicate_order_and_control_pair_conflict() -> None:
    diagram = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(
            ActivityNode("d1", K.DECISION, "First?"),
            ActivityNode("d2", K.DECISION, "Second?"),
            ActivityNode("m1", K.MERGE),
            ActivityNode("m2", K.MERGE),
        ),
        edges=(
            ControlFlow("e1", "d1", "m1", 10),
            ControlFlow("e2", "d1", "m2", 10),
        ),
        control_pairs=(
            ControlNodePair("p1", S.DECISION_MERGE, "d1", "m1"),
            ControlNodePair("p2", S.DECISION_MERGE, "d2", "m1"),
        ),
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(diagram)
    assert "ACT-ORDER-DUPLICATE" in {issue.rule_id for issue in error.value.issues}
    assert "ACT-PAIR-CONFLICT" in {issue.rule_id for issue in error.value.issues}


def test_control_flow_guard_is_invalid_on_non_decision_source() -> None:
    diagram = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("action", K.ACTION, "Do"),),
        edges=(ControlFlow("edge", "action", "action", 10, "condition"),),
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(diagram)
    assert {issue.rule_id for issue in error.value.issues} >= {
        "ACT-EDGE-SELF-LOOP", "ACT-GUARD-SOURCE"
    }


def test_persistence_validation_allows_missing_initial_final_and_pairing() -> None:
    diagram = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(
            ActivityNode("decision", K.DECISION, "Ready?"),
            ActivityNode("branch", K.ACTION, "Work"),
            ActivityNode("fork", K.FORK),
        ),
    )
    validate_persistence_integrity(diagram)


def test_invalid_association_kind_is_rejected_as_referential_integrity_error() -> None:
    diagram = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("fork", K.FORK), ActivityNode("join", K.JOIN)),
        control_pairs=(ControlNodePair("p", S.DECISION_MERGE, "fork", "join"),),
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(diagram)
    assert "ACT-PAIR-KINDS" in {issue.rule_id for issue in error.value.issues}


def test_invalid_enum_order_and_partition_references_are_rejected() -> None:
    invalid_kind = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("n", "unknown", "Action"),),  # type: ignore[arg-type]
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(invalid_kind)
    assert "ACT-NODE-KIND" in {issue.rule_id for issue in error.value.issues}

    invalid_order = ActivityDiagram(
        Activity("a", "Draft"),
        nodes=(ActivityNode("n", K.ACTION, "Action", "missing"),),
        edges=(ControlFlow("edge", "n", "n", 0),),
    )
    with pytest.raises(ActivityValidationError) as error:
        validate_persistence_integrity(invalid_order)
    assert {"ACT-PARTITION-REFERENCE", "ACT-EDGE-ORDER", "ACT-EDGE-SELF-LOOP"} <= {
        issue.rule_id for issue in error.value.issues
    }

