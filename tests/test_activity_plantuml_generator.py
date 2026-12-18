from dataclasses import replace
import json
from pathlib import Path

import pytest

from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)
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
from uml_diagrams.diagrams.activity.domain.validation import ActivityValidationError
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
    PNG_SIGNATURE,
)


GENERATOR = ActivityPlantUmlSourceGenerator()
ROOT = Path(__file__).resolve().parents[1]


def linear() -> ActivityDiagram:
    return ActivityDiagram(
        Activity("login", "User Authentication"),
        nodes=(
            ActivityNode("start", K.INITIAL),
            ActivityNode("receive", K.ACTION, "Receive request"),
            ActivityNode("validate", K.ACTION, "Validate input"),
            ActivityNode("final", K.ACTIVITY_FINAL),
        ),
        edges=(
            ControlFlow("e0", "start", "receive", 10),
            ControlFlow("e1", "receive", "validate", 10),
            ControlFlow("e2", "validate", "final", 10),
        ),
    )


def merge_decision() -> ActivityDiagram:
    return ActivityDiagram(
        Activity("auth", "Authentication"),
        nodes=(
            ActivityNode("start", K.INITIAL), ActivityNode("request", K.ACTION, "Request"),
            ActivityNode("decision", K.DECISION, "Authenticated?"),
            ActivityNode("yes", K.ACTION, "Create session"),
            ActivityNode("no", K.ACTION, "Record failure"),
            ActivityNode("merge", K.MERGE), ActivityNode("final", K.ACTIVITY_FINAL),
        ),
        edges=(
            ControlFlow("a", "start", "request", 10),
            ControlFlow("b", "request", "decision", 10),
            ControlFlow("c", "decision", "yes", 10, "credentials accepted"),
            ControlFlow("d", "decision", "no", 20, "else"),
            ControlFlow("e", "yes", "merge", 10),
            ControlFlow("f", "no", "merge", 10),
            ControlFlow("g", "merge", "final", 10),
        ),
        control_pairs=(ControlNodePair("pair", S.DECISION_MERGE, "decision", "merge"),),
    )


def terminal_decision(*, nested: bool = False) -> ActivityDiagram:
    nodes = [
        ActivityNode("start", K.INITIAL), ActivityNode("decision", K.DECISION, "Accepted?"),
        ActivityNode("no", K.ACTION, "Reject"), ActivityNode("final-no", K.ACTIVITY_FINAL),
    ]
    if not nested:
        nodes.extend((ActivityNode("yes", K.ACTION, "Continue"),
                      ActivityNode("final-yes", K.ACTIVITY_FINAL)))
        edges = [
            ControlFlow("a", "start", "decision", 10),
            ControlFlow("b", "decision", "yes", 10, "accepted"),
            ControlFlow("c", "decision", "no", 20, "else"),
            ControlFlow("d", "yes", "final-yes", 10),
            ControlFlow("e", "no", "final-no", 10),
        ]
    else:
        edges = []
    if nested:
        nodes.extend((
            ActivityNode("inner", K.DECISION, "Continue?"),
            ActivityNode("inner-yes", K.ACTION, "Process"),
            ActivityNode("inner-no", K.ACTION, "Cancel"),
            ActivityNode("inner-f1", K.ACTIVITY_FINAL),
            ActivityNode("inner-f2", K.ACTIVITY_FINAL),
        ))
        edges = [
            ControlFlow("a", "start", "decision", 10),
            ControlFlow("b", "decision", "inner", 10, "accepted"),
            ControlFlow("c", "decision", "no", 20, "else"),
            ControlFlow("d", "inner", "inner-yes", 10, "continue"),
            ControlFlow("e", "inner", "inner-no", 20, "else"),
            ControlFlow("f", "inner-yes", "inner-f1", 10),
            ControlFlow("g", "inner-no", "inner-f2", 10),
            ControlFlow("h", "no", "final-no", 10),
        ]
    return ActivityDiagram(Activity("auth", "Auth"), tuple(nodes), tuple(edges))


def fork_decision() -> ActivityDiagram:
    nodes = (
        ActivityNode("start", K.INITIAL), ActivityNode("fork", K.FORK),
        ActivityNode("d1", K.DECISION, "Cache hit?"), ActivityNode("hit", K.ACTION, "Read cache"),
        ActivityNode("miss", K.ACTION, "Query store"), ActivityNode("m1", K.MERGE),
        ActivityNode("audit", K.ACTION, "Write audit"), ActivityNode("notify", K.ACTION, "Notify"),
        ActivityNode("join", K.JOIN), ActivityNode("final", K.ACTIVITY_FINAL),
    )
    edges = (
        ControlFlow("a", "start", "fork", 10),
        ControlFlow("b", "fork", "d1", 10),
        ControlFlow("c", "fork", "audit", 20),
        ControlFlow("d", "fork", "notify", 30),
        ControlFlow("e", "d1", "hit", 10, "hit"),
        ControlFlow("f", "d1", "miss", 20, "else"),
        ControlFlow("g", "hit", "m1", 10), ControlFlow("h", "miss", "m1", 10),
        ControlFlow("i", "m1", "join", 10),
        ControlFlow("j", "audit", "join", 10),
        ControlFlow("k", "notify", "join", 10),
        ControlFlow("l", "join", "final", 10),
    )
    return ActivityDiagram(
        Activity("parallel", "Concurrent work"), nodes, edges,
        control_pairs=(
            ControlNodePair("decision-pair", S.DECISION_MERGE, "d1", "m1"),
            ControlNodePair("fork-pair", S.FORK_JOIN, "fork", "join"),
        ),
    )


def partitioned_linear() -> ActivityDiagram:
    base = linear()
    partitions = (
        ActivityPartition("web", "Web Application", 20),
        ActivityPartition("user", "User", 10),
        ActivityPartition("identity", "Identity Provider", 30),
    )
    assignment = {"start": "user", "receive": "web", "validate": "identity", "final": "user"}
    return replace(
        base,
        nodes=tuple(replace(node, partition_id=assignment[node.id]) for node in base.nodes),
        partitions=partitions,
    )


def nested_merge() -> ActivityDiagram:
    nodes = (
        ActivityNode("start", K.INITIAL), ActivityNode("outer", K.DECISION, "Trusted?"),
        ActivityNode("inner", K.DECISION, "MFA valid?"),
        ActivityNode("mfa-yes", K.ACTION, "Establish session"),
        ActivityNode("mfa-no", K.ACTION, "Retry challenge"),
        ActivityNode("inner-merge", K.MERGE),
        ActivityNode("audit", K.ACTION, "Audit authentication"),
        ActivityNode("untrusted", K.ACTION, "Reject credentials"),
        ActivityNode("outer-merge", K.MERGE), ActivityNode("final", K.ACTIVITY_FINAL),
    )
    edges = (
        ControlFlow("e1", "start", "outer", 10),
        ControlFlow("e2", "outer", "inner", 10, "trusted"),
        ControlFlow("e3", "outer", "untrusted", 20, "else"),
        ControlFlow("e4", "inner", "mfa-yes", 10, "valid"),
        ControlFlow("e5", "inner", "mfa-no", 20, "else"),
        ControlFlow("e6", "mfa-yes", "inner-merge", 10),
        ControlFlow("e7", "mfa-no", "inner-merge", 10),
        ControlFlow("e8", "inner-merge", "audit", 10),
        ControlFlow("e9", "audit", "outer-merge", 10),
        ControlFlow("e10", "untrusted", "outer-merge", 10),
        ControlFlow("e11", "outer-merge", "final", 10),
    )
    return ActivityDiagram(
        Activity("nested", "Nested Authentication"), nodes, edges,
        control_pairs=(
            ControlNodePair("outer-pair", S.DECISION_MERGE, "outer", "outer-merge"),
            ControlNodePair("inner-pair", S.DECISION_MERGE, "inner", "inner-merge"),
        ),
    )


def nested_partial_termination() -> ActivityDiagram:
    nodes = (
        ActivityNode("start", K.INITIAL), ActivityNode("outer", K.DECISION, "Trusted?"),
        ActivityNode("inner", K.DECISION, "MFA accepted?"),
        ActivityNode("deny", K.ACTION, "Reject challenge"),
        ActivityNode("final-deny", K.ACTIVITY_FINAL),
        ActivityNode("continue", K.ACTION, "Continue authentication"),
        ActivityNode("fallback", K.ACTION, "Reject credentials"),
        ActivityNode("merge", K.MERGE),
        ActivityNode("final-success", K.ACTIVITY_FINAL),
    )
    edges = (
        ControlFlow("e1", "start", "outer", 10),
        ControlFlow("e2", "outer", "inner", 10, "trusted"),
        ControlFlow("e3", "outer", "fallback", 20, "else"),
        ControlFlow("e4", "inner", "deny", 10, "rejected"),
        ControlFlow("e5", "inner", "continue", 20, "else"),
        ControlFlow("e6", "deny", "final-deny", 10),
        ControlFlow("e7", "continue", "merge", 10),
        ControlFlow("e8", "fallback", "merge", 10),
        ControlFlow("e9", "merge", "final-success", 10),
    )
    return ActivityDiagram(
        Activity("nested-partial", "Nested partial termination"), nodes, edges,
        control_pairs=(ControlNodePair("outer-pair", S.DECISION_MERGE, "outer", "merge"),),
    )
def terminating_and_longer_branch() -> ActivityDiagram:
    return ActivityDiagram(
        Activity("branch", "Branch"),
        nodes=(
            ActivityNode("start", K.INITIAL), ActivityNode("d", K.DECISION, "Valid?"),
            ActivityNode("a", K.ACTION, "Reject"), ActivityNode("b", K.ACTION, "Continue"),
            ActivityNode("c", K.ACTION, "Finish processing"),
            ActivityNode("f1", K.ACTIVITY_FINAL), ActivityNode("f2", K.ACTIVITY_FINAL),
        ),
        edges=(
            ControlFlow("e1", "start", "d", 10),
            ControlFlow("e2", "d", "a", 10, "no"),
            ControlFlow("e3", "d", "b", 20, "else"),
            ControlFlow("e4", "a", "f1", 10),
            ControlFlow("e5", "b", "c", 10),
            ControlFlow("e6", "c", "f2", 10),
        ),
    )
def partitioned_fork() -> ActivityDiagram:
    base = fork_decision()
    partitions = (
        ActivityPartition("web", "Web Application", 20),
        ActivityPartition("identity", "Identity: Provider", 10),
        ActivityPartition("audit", "Audit (non-ASCII café)", 30),
    )
    assignment = {
        "start": "identity", "fork": "identity", "d1": "web", "hit": "web",
        "miss": "web", "m1": "web", "audit": "audit", "notify": "audit",
        "join": "identity", "final": "identity",
    }
    return replace(
        base,
        nodes=tuple(replace(node, partition_id=assignment[node.id]) for node in base.nodes),
        partitions=partitions,
    )
def actual_renderer() -> PlantUmlPngRenderer:
    raw = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
    configured = Path(raw["plantuml"]["jar_file"])
    jar = configured if configured.is_absolute() else ROOT / configured
    if not jar.is_file():
        pytest.fail(f"Configured PlantUML JAR is missing: {jar}")
    return PlantUmlPngRenderer(plantuml_jar_path=jar)


def test_linear_source_has_title_order_and_exact_termination() -> None:
    source = GENERATOR.generate(linear())
    assert source == (
        '@startuml\ntitle User Authentication\nstart\n'
        ':Receive request;\n:Validate input;\nstop\n@enduml'
    )


def test_converging_decision_uses_one_if_and_implicit_merge() -> None:
    source = GENERATOR.generate(merge_decision())
    assert source.count("if (") == 1
    assert source.count("endif") == 1
    assert "then (credentials accepted)" in source
    assert "else (else)" in source
    assert source.index(":Create session;") < source.index("else (else)")
    assert source.index(":Record failure;") < source.index("endif")
    assert source.endswith("endif\nstop\n@enduml")
    assert ":merge;" not in source


def test_independently_terminating_alternatives_have_no_fictitious_merge() -> None:
    diagram = terminal_decision()
    source = GENERATOR.generate(diagram)
    assert "endif" in source
    assert source.count("stop") == 2
    assert "merge" not in source.lower()
    assert not diagram.control_pairs


def test_terminating_branch_and_longer_alternative_are_both_preserved() -> None:
    diagram = terminating_and_longer_branch()
    source = GENERATOR.generate(diagram)
    assert source.index(":Reject;") < source.index("else (else)")
    assert source.index(":Continue;") < source.index(":Finish processing;")
    assert source.count("stop") == 2
    assert "endif\nstop" not in source


def test_nested_independently_terminating_decisions_are_supported() -> None:
    source = GENERATOR.generate(terminal_decision(nested=True))
    assert source.count("if (") == 2
    assert source.count("endif") == 2
    assert source.count("stop") == 3
    assert source.index("if (Continue?)") > source.index("if (Accepted?)")


def test_decision_inside_fork_branch_is_nested_and_ordered() -> None:
    source = GENERATOR.generate(fork_decision())
    assert source.count("\nfork\n") == 1
    assert source.count("fork again") == 2
    assert source.count("end fork") == 1
    assert source.index("if (Cache hit?)") > source.index("fork\n")
    assert source.index("else (else)") < source.index("fork again")
    assert ":Write audit;" in source and ":Notify;" in source


def test_nested_converging_decisions_generate_nested_regions() -> None:
    source = GENERATOR.generate(nested_merge())
    assert source.count("if (") == 2
    assert source.count("endif") == 2
    assert source.index("if (MFA valid?)") > source.index("if (Trusted?)")
    assert source.index(":Audit authentication;") < source.rindex("else (else)")
    assert source.count("stop") == 1


def test_nested_decision_with_one_terminating_alternative_uses_outer_boundary() -> None:
    source = GENERATOR.generate(nested_partial_termination())
    assert source.count("if (") == 2
    assert source.count("endif") == 2
    assert source.index(":Reject challenge;") < source.index("else (else)")
    assert source.index(":Continue authentication;") < source.rindex("endif")
    assert source.count("stop") == 2


def test_branch_order_gaps_and_tuple_order_do_not_change_source() -> None:
    diagram = merge_decision()
    reordered = replace(
        diagram,
        nodes=tuple(reversed(diagram.nodes)),
        edges=tuple(reversed(diagram.edges)),
        control_pairs=tuple(reversed(diagram.control_pairs)),
    )
    assert GENERATOR.generate(diagram) == GENERATOR.generate(reordered)


def test_partition_lane_order_uses_explicit_order_not_first_action() -> None:
    source = GENERATOR.generate(partitioned_linear())
    assert source.index("|activity_lane_0002| User") < source.index("|activity_lane_0003| Web Application")
    assert source.index("|activity_lane_0003| Web Application") < source.index("|activity_lane_0001| Identity Provider")


def test_partitioned_fork_places_control_nodes_and_cross_lane_flows() -> None:
    source = GENERATOR.generate(partitioned_fork())
    assert source.index("|activity_lane_0002| Identity: Provider") < source.index("|activity_lane_0003| Web Application")
    assert "if (Cache hit?)" in source
    end_fork = source.index("end fork")
    assert "|activity_lane_0002|" in source[:end_fork]
    png = actual_renderer().render(source)
    assert png.startswith(PNG_SIGNATURE)


def test_duplicate_partition_names_are_distinct_and_mixed_assignment_is_rejected() -> None:
    diagram = partitioned_linear()
    duplicate = replace(
        diagram,
        partitions=(
            ActivityPartition("user", "Same", 10),
            ActivityPartition("web", "Same", 20),
            ActivityPartition("identity", "Identity Provider", 30),
        ),
    )
    duplicate_source = GENERATOR.generate(duplicate)
    assert duplicate_source.count(" Same\n") == 2
    assert "|activity_lane_0002| Same" in duplicate_source
    assert "|activity_lane_0003| Same" in duplicate_source
    assert actual_renderer().render(duplicate_source).startswith(PNG_SIGNATURE)

    mixed = replace(diagram, nodes=(diagram.nodes[0], *(
        replace(node, partition_id=None) if node.id == "receive" else node
        for node in diagram.nodes[1:]
    )))
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(mixed)
    assert "ACT-GEN-PARTITION-MIXED" in {i.rule_id for i in error.value.issues}


@pytest.mark.parametrize("mutator,rule", [
    (lambda d: replace(d, nodes=tuple(n for n in d.nodes if n.id != "start")), "ACT-EDGE-SOURCE-REFERENCE"),
    (lambda d: replace(d, nodes=d.nodes + (ActivityNode("start2", K.INITIAL),)), "ACT-GEN-INITIAL-COUNT"),
    (lambda d: replace(d, edges=()), "ACT-GEN-INITIAL-OUTGOING"),
])
def test_invalid_graphs_are_rejected(mutator, rule) -> None:
    diagram = mutator(linear())
    expected = rule
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(diagram)
    assert expected in {issue.rule_id for issue in error.value.issues}


def test_cycles_unreachable_nodes_and_implicit_branching_are_rejected() -> None:
    cyclic = ActivityDiagram(
        Activity("cycle", "Cycle"),
        nodes=(ActivityNode("s", K.INITIAL), ActivityNode("a", K.ACTION, "A"),
               ActivityNode("f", K.ACTIVITY_FINAL)),
        edges=(ControlFlow("1", "s", "a", 10), ControlFlow("2", "a", "a", 10),
               ControlFlow("3", "a", "f", 20)),
    )
    with pytest.raises(ActivityValidationError):
        GENERATOR.generate(cyclic)

    unreachable = replace(linear(), nodes=linear().nodes + (ActivityNode("orphan", K.ACTION, "Orphan"),))
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(unreachable)
    assert {"ACT-GEN-ACTION-IN", "ACT-GEN-ACTION-OUT"} & {
        i.rule_id for i in error.value.issues
    }


def test_activity_final_inside_fork_and_nested_fork_are_rejected() -> None:
    diagram = fork_decision()
    nodes = tuple(
        replace(node, kind=K.ACTIVITY_FINAL, label=None) if node.id == "audit" else node
        for node in diagram.nodes
    )
    edges = tuple(edge for edge in diagram.edges if edge.id != "j")
    from uml_diagrams.diagrams.activity.domain.structured_flow import build_structured_activity

    with pytest.raises(ActivityValidationError) as error:
        build_structured_activity(replace(diagram, nodes=nodes, edges=edges), "start")
    assert "ACT-GEN-FINAL-IN-FORK" in {i.rule_id for i in error.value.issues}

    nested_fork = ActivityDiagram(
        Activity("nested-fork", "Nested fork"),
        nodes=(
            ActivityNode("start", K.INITIAL), ActivityNode("outer-fork", K.FORK),
            ActivityNode("outer-work", K.ACTION, "Outer work"),
            ActivityNode("inner-fork", K.FORK), ActivityNode("inner-a", K.ACTION, "A"),
            ActivityNode("inner-b", K.ACTION, "B"), ActivityNode("inner-join", K.JOIN),
            ActivityNode("outer-join", K.JOIN), ActivityNode("final", K.ACTIVITY_FINAL),
        ),
        edges=(
            ControlFlow("a", "start", "outer-fork", 10),
            ControlFlow("b", "outer-fork", "outer-work", 10),
            ControlFlow("c", "outer-fork", "inner-fork", 20),
            ControlFlow("d", "inner-fork", "inner-a", 10),
            ControlFlow("e", "inner-fork", "inner-b", 20),
            ControlFlow("f", "inner-a", "inner-join", 10),
            ControlFlow("g", "inner-b", "inner-join", 10),
            ControlFlow("h", "inner-join", "outer-join", 10),
            ControlFlow("i", "outer-work", "outer-join", 10),
            ControlFlow("j", "outer-join", "final", 10),
        ),
        control_pairs=(
            ControlNodePair("outer", S.FORK_JOIN, "outer-fork", "outer-join"),
            ControlNodePair("inner", S.FORK_JOIN, "inner-fork", "inner-join"),
        ),
    )
    with pytest.raises(ActivityValidationError):
        GENERATOR.generate(nested_fork)


def test_terminating_inner_decision_cannot_satisfy_enclosing_merge() -> None:
    diagram = nested_partial_termination()
    nodes = diagram.nodes + (ActivityNode("final-continue", K.ACTIVITY_FINAL),)
    edges = tuple(
        replace(edge, target_node_id="final-continue") if edge.id == "e7" else edge
        for edge in diagram.edges
    )
    from uml_diagrams.diagrams.activity.domain.structured_flow import build_structured_activity

    with pytest.raises(ActivityValidationError) as error:
        build_structured_activity(replace(diagram, nodes=nodes, edges=edges), "start")
    assert "ACT-GEN-DECISION-MERGE-PATH" in {issue.rule_id for issue in error.value.issues}


def test_special_text_is_escaped_and_newlines_cannot_create_directives() -> None:
    diagram = ActivityDiagram(
        Activity("a", 'Login "x"\n!include evil'),
        nodes=(ActivityNode("s", K.INITIAL),
               ActivityNode("a", K.ACTION, 'Submit;:()[]\n!include evil café'),
               ActivityNode("f", K.ACTIVITY_FINAL)),
        edges=(ControlFlow("1", "s", "a", 10), ControlFlow("2", "a", "f", 10)),
    )
    source = GENERATOR.generate(diagram)
    assert "!include evil" in source
    assert source.count("@enduml") == 1
    assert "\\n" in source
    assert source.count("\n") == 5


def test_backslash_and_markup_are_rejected_with_contextual_validation_issues() -> None:
    diagram = linear()
    nodes = tuple(
        replace(node, label="C:\\temp") if node.id == "receive" else node
        for node in diagram.nodes
    )
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(replace(diagram, nodes=nodes))
    issue = next(issue for issue in error.value.issues if issue.rule_id == "ACT-GEN-TEXT-UNSAFE")
    assert issue.entity_id == "receive"
    assert issue.field == "label"

    nodes = tuple(
        replace(node, label="<b>formatted</b>") if node.id == "receive" else node
        for node in diagram.nodes
    )
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(replace(diagram, nodes=nodes))
    assert "ACT-GEN-TEXT-UNSAFE" in {issue.rule_id for issue in error.value.issues}


@pytest.mark.parametrize("diagram_factory", [
    linear, merge_decision, terminal_decision, fork_decision, partitioned_linear,
    nested_merge, nested_partial_termination, partitioned_fork, terminating_and_longer_branch,
    lambda: terminal_decision(nested=True),
])
def test_configured_plantuml_renders_activity_source_to_png(diagram_factory) -> None:
    png = actual_renderer().render(GENERATOR.generate(diagram_factory()))
    assert png.startswith(PNG_SIGNATURE)
    assert len(png) > 500


def test_special_text_source_renders_without_plantuml_directive_injection() -> None:
    diagram = ActivityDiagram(
        Activity("special", 'Login "x"\n!include evil'),
        nodes=(ActivityNode("s", K.INITIAL),
               ActivityNode("a", K.ACTION, 'Submit;:()[]\n!include evil café'),
               ActivityNode("f", K.ACTIVITY_FINAL)),
        edges=(ControlFlow("1", "s", "a", 10), ControlFlow("2", "a", "f", 10)),
    )
    source = GENERATOR.generate(diagram)
    png = actual_renderer().render(source)
    assert png.startswith(PNG_SIGNATURE)
    assert source.count("!include evil") == 2
    assert all(not line.startswith("!include") for line in source.splitlines())


def test_empty_partition_is_persistable_and_explicitly_rendered() -> None:
    diagram = partitioned_linear()
    diagram = replace(
        diagram,
        partitions=diagram.partitions + (ActivityPartition("empty", "Empty Lane", 40),),
    )
    source = GENERATOR.generate(diagram)
    assert "|activity_lane_0001| Empty Lane" in source
    assert actual_renderer().render(source).startswith(PNG_SIGNATURE)


def test_empty_partition_model_remains_persistence_valid() -> None:
    diagram = replace(
        partitioned_linear(),
        partitions=partitioned_linear().partitions + (ActivityPartition("empty", "Empty", 40),),
    )
    from uml_diagrams.diagrams.activity.domain.validation import validate_persistence_integrity

    validate_persistence_integrity(diagram)


def test_generation_rejects_multiway_decision_and_duplicate_else_guards() -> None:
    base = terminal_decision()
    multiway = replace(
        base,
        nodes=base.nodes + (ActivityNode("third", K.ACTION, "Third alternative"),
                            ActivityNode("third-final", K.ACTIVITY_FINAL)),
        edges=base.edges + (ControlFlow("extra-branch", "decision", "third", 30, "other"),
                            ControlFlow("extra-final", "third", "third-final", 10)),
    )
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(multiway)
    assert "ACT-GEN-DECISION-OUT" in {issue.rule_id for issue in error.value.issues}

    duplicate_else = replace(
        base,
        edges=tuple(
            replace(edge, guard=" ELSE ") if edge.id == "b" else edge
            for edge in base.edges
        ),
    )
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(duplicate_else)
    assert "ACT-GEN-DECISION-DEFAULT" in {issue.rule_id for issue in error.value.issues}


def test_unpaired_fork_is_persistence_valid_but_not_generation_ready() -> None:
    draft = ActivityDiagram(
        Activity("draft", "Draft"),
        nodes=(ActivityNode("fork", K.FORK), ActivityNode("join", K.JOIN)),
    )
    from uml_diagrams.diagrams.activity.domain.validation import validate_persistence_integrity

    validate_persistence_integrity(draft)
    with pytest.raises(ActivityValidationError) as error:
        GENERATOR.generate(draft)
    assert any("ACT-GEN-FORK-UNPAIRED" == issue.rule_id for issue in error.value.issues)

