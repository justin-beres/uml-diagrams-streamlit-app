"""Derived, validated structured-flow view for the supported activity subset.

This is not persisted and is not a general UML graph compiler. It proves that
the authored graph can be consumed as nested decision and fork/join regions.
"""

from dataclasses import dataclass

from uml_diagrams.diagrams.activity.domain.entities import (
    ActivityDiagram,
    ActivityNode,
    ControlFlow,
)
from uml_diagrams.diagrams.activity.domain.enums import ActivityNodeKind
from uml_diagrams.diagrams.activity.domain.validation_errors import (
    ActivityValidationIssue,
    IssueSeverity,
    ValidationProfile,
)


@dataclass(frozen=True, slots=True)
class ActionStep:
    node: ActivityNode


@dataclass(frozen=True, slots=True)
class FinalStep:
    node: ActivityNode


@dataclass(frozen=True, slots=True)
class DecisionBranch:
    edge: ControlFlow
    steps: tuple["StructuredStep", ...]


@dataclass(frozen=True, slots=True)
class DecisionStep:
    node: ActivityNode
    branches: tuple[DecisionBranch, ...]
    merge: ActivityNode | None


@dataclass(frozen=True, slots=True)
class ForkBranch:
    edge: ControlFlow
    steps: tuple["StructuredStep", ...]


@dataclass(frozen=True, slots=True)
class ForkStep:
    node: ActivityNode
    branches: tuple[ForkBranch, ...]
    join: ActivityNode


StructuredStep = ActionStep | FinalStep | DecisionStep | ForkStep


@dataclass(frozen=True, slots=True)
class StructuredActivity:
    steps: tuple[StructuredStep, ...]
    consumed_node_ids: frozenset[str]
    consumed_edge_ids: frozenset[str]


class _StructureProblem(Exception):
    def __init__(self, rule_id: str, entity_type: str, entity_id: str | None,
                 message: str, guidance: str,
                 related_ids: tuple[str, ...] = ()) -> None:
        self.issue = ActivityValidationIssue(
            rule_id=rule_id,
            profile=ValidationProfile.GENERATION,
            severity=IssueSeverity.ERROR,
            entity_type=entity_type,
            entity_id=entity_id,
            message=message,
            guidance=guidance,
            related_ids=related_ids,
        )


class _ActivityStructureBuilder:
    def __init__(self, diagram: ActivityDiagram) -> None:
        self.diagram = diagram
        self.nodes = {node.id: node for node in diagram.nodes}
        self.outgoing: dict[str, list[ControlFlow]] = {}
        for edge in diagram.edges:
            self.outgoing.setdefault(edge.source_node_id, []).append(edge)
        for edges in self.outgoing.values():
            edges.sort(key=lambda edge: (edge.branch_order, edge.id))
        self.pairs = {pair.opening_node_id: pair for pair in diagram.control_pairs}
        self.used_nodes: set[str] = set()
        self.used_edges: set[str] = set()

    def build(self, initial_id: str) -> StructuredActivity:
        initial = self.nodes[initial_id]
        self.used_nodes.add(initial.id)
        edge = self.outgoing[initial.id][0]
        self._use_edge(edge)
        steps, terminal = self._walk(edge.target_node_id, boundary=None)
        if not terminal:
            self._fail("ACT-GEN-TERMINATION", "activity", self.diagram.activity.id,
                       "The modeled flow does not terminate at an activity final.",
                       "Connect every supported path to an activity final node.")
        expected_nodes = set(self.nodes)
        expected_edges = {edge.id for edge in self.diagram.edges}
        missing_nodes = expected_nodes - self.used_nodes
        missing_edges = expected_edges - self.used_edges
        if missing_nodes or missing_edges:
            self._fail("ACT-GEN-GRAPH-CONSUMPTION", "activity", self.diagram.activity.id,
                       f"Structured translation did not consume nodes {sorted(missing_nodes)!r} "
                       f"and edges {sorted(missing_edges)!r}.",
                       "Connect all nodes into supported structured regions and remove "
                       "unsupported cross-region flows.",
                       tuple(sorted(missing_nodes | missing_edges)))
        return StructuredActivity(tuple(steps), frozenset(self.used_nodes),
                                  frozenset(self.used_edges))

    def _walk(self, current_id: str, boundary: str | None,
              *, fork_branch: bool = False) -> tuple[list[StructuredStep], bool]:
        steps: list[StructuredStep] = []
        while True:
            if current_id == boundary:
                return steps, False
            node = self.nodes[current_id]
            if node.id in self.used_nodes:
                self._fail("ACT-GEN-CROSSING-REGION", "node", node.id,
                           "A node is reached more than once while traversing structured branches.",
                           "Remove shared or crossing branch paths; use an explicit paired "
                           "merge or join for convergence.")
            self.used_nodes.add(node.id)
            if node.kind == ActivityNodeKind.ACTION:
                steps.append(ActionStep(node))
                edge = self._only_outgoing(node)
                self._use_edge(edge)
                current_id = edge.target_node_id
            elif node.kind == ActivityNodeKind.ACTIVITY_FINAL:
                if fork_branch:
                    self._fail("ACT-GEN-FINAL-IN-FORK", "node", node.id,
                               "Activity final nodes are unsupported inside fork regions.",
                               "Route each concurrent branch to its associated join.")
                steps.append(FinalStep(node))
                return steps, True
            elif node.kind == ActivityNodeKind.DECISION:
                decision, next_id, terminal = self._decision(
                    node, boundary=boundary, fork_branch=fork_branch
                )
                steps.append(decision)
                if terminal:
                    return steps, True
                current_id = next_id
            elif node.kind == ActivityNodeKind.FORK:
                if fork_branch:
                    self._fail("ACT-GEN-NESTED-FORK", "node", node.id,
                               "Nested fork/join regions are outside the MVP.",
                               "Flatten concurrent regions or model a sequential subflow.")
                fork, next_id = self._fork(node)
                steps.append(fork)
                current_id = next_id
            else:
                self._fail("ACT-GEN-UNEXPECTED-CONTROL", "node", node.id,
                           f"Unexpected {node.kind.value} outside its associated region boundary.",
                           "Correct the control-node association or branch topology.")

    def _decision(self, node: ActivityNode, *, boundary: str | None, fork_branch: bool
                   ) -> tuple[DecisionStep, str | None, bool]:
        branches = self.outgoing.get(node.id, [])
        pair = self.pairs.get(node.id)
        merge_id = pair.closing_node_id if pair is not None else None
        built: list[DecisionBranch] = []
        branch_node_sets: list[set[str]] = []
        branch_terminates: list[bool] = []
        for edge in branches:
            self._use_edge(edge)
            before = set(self.used_nodes)
            branch_steps, terminal = self._walk(
                edge.target_node_id,
                boundary=merge_id if merge_id is not None else boundary,
                fork_branch=fork_branch,
            )
            if merge_id is not None:
                if terminal:
                    self._fail("ACT-GEN-DECISION-MERGE-PATH", "edge", edge.id,
                               "A branch of a converging decision terminates before its associated merge.",
                               "Route both alternatives to the explicit merge, or remove the "
                               "merge association and terminate each alternative independently.")
                covered = set(self.used_nodes) - before
                branch_node_sets.append(covered)
            elif not terminal and boundary is None:
                self._fail("ACT-GEN-DECISION-TERMINATION", "edge", edge.id,
                           "An unpaired decision branch must terminate at its own activity final.",
                           "Add an explicit merge for convergence, or terminate this branch.")
            built.append(DecisionBranch(edge, tuple(branch_steps)))
            branch_terminates.append(terminal)
        if merge_id is not None:
            if branch_node_sets and any(
                left & right for index, left in enumerate(branch_node_sets)
                for right in branch_node_sets[index + 1:]
            ):
                self._fail("ACT-GEN-DECISION-CROSSING", "node", merge_id,
                           "Decision alternatives share a node before their associated merge.",
                           "Keep branch paths disjoint until the modeled merge.")
            merge = self.nodes[merge_id]
            if merge.id in self.used_nodes:
                self._fail("ACT-GEN-DECISION-MERGE-REUSED", "node", merge.id,
                           "Merge node is already consumed by another region.",
                           "Use one explicit merge association for this control node.")
            self.used_nodes.add(merge.id)
            continuation = self._only_outgoing(merge)
            self._use_edge(continuation)
            step = DecisionStep(node, tuple(built), merge)
            return step, continuation.target_node_id, False
        if boundary is not None:
            if branch_terminates.count(True) == 2:
                return DecisionStep(node, tuple(built), None), None, True
            if branch_terminates.count(False) == 2:
                self._fail("ACT-GEN-DECISION-IMPLICIT-MERGE", "node", node.id,
                           "Both alternatives reach the enclosing region boundary without "
                           "an explicit merge association.",
                           "Add a distinct merge node and decision_merge association.")
            step = DecisionStep(node, tuple(built), None)
            return step, boundary, False
        return DecisionStep(node, tuple(built), None), None, True

    def _fork(self, node: ActivityNode) -> tuple[ForkStep, str]:
        pair = self.pairs[node.id]
        join_id = pair.closing_node_id
        branches: list[ForkBranch] = []
        branch_node_sets: list[set[str]] = []
        for edge in self.outgoing.get(node.id, []):
            self._use_edge(edge)
            before = set(self.used_nodes)
            branch_steps, terminal = self._walk(
                edge.target_node_id,
                boundary=join_id,
                fork_branch=True,
            )
            if terminal:
                self._fail("ACT-GEN-FORK-TERMINATION", "edge", edge.id,
                           "Concurrent branch terminates before its associated join.",
                           "Connect every concurrent branch to the associated join.")
            branch_node_sets.append(set(self.used_nodes) - before)
            branches.append(ForkBranch(edge, tuple(branch_steps)))
        if any(left & right for index, left in enumerate(branch_node_sets)
               for right in branch_node_sets[index + 1:]):
            self._fail("ACT-GEN-FORK-CROSSING", "node", join_id,
                       "Concurrent branches share nodes before their associated join.",
                       "Keep concurrent branches disjoint until the join.")
        join = self.nodes[join_id]
        if join.id in self.used_nodes:
            self._fail("ACT-GEN-JOIN-REUSED", "node", join.id,
                       "Join node is already consumed by another region.",
                       "Use one explicit fork/join association for this control node.")
        self.used_nodes.add(join.id)
        continuation = self._only_outgoing(join)
        self._use_edge(continuation)
        return ForkStep(node, tuple(branches), join), continuation.target_node_id

    def _only_outgoing(self, node: ActivityNode) -> ControlFlow:
        edges = self.outgoing.get(node.id, [])
        if len(edges) != 1:
            self._fail("ACT-GEN-IMPLICIT-BRANCH", "node", node.id,
                       f"{node.kind.value} has {len(edges)} outgoing flows; a structured "
                       "branch requires an explicit DecisionNode or ForkNode.",
                       "Add the appropriate explicit control node.")
        return edges[0]

    def _use_edge(self, edge: ControlFlow) -> None:
        if edge.id in self.used_edges:
            self._fail("ACT-GEN-EDGE-REUSED", "edge", edge.id,
                       "Control flow is consumed more than once by structured traversal.",
                       "Remove crossing or duplicated branch relationships.")
        self.used_edges.add(edge.id)

    @staticmethod
    def _fail(rule_id: str, entity_type: str, entity_id: str | None,
              message: str, guidance: str, related_ids: tuple[str, ...] = ()) -> None:
        raise _StructureProblem(rule_id, entity_type, entity_id, message,
                                guidance, related_ids)


def build_structured_activity(diagram: ActivityDiagram,
                             initial_id: str) -> StructuredActivity:
    try:
        return _ActivityStructureBuilder(diagram).build(initial_id)
    except _StructureProblem as exc:
        from uml_diagrams.diagrams.activity.domain.validation_errors import ActivityValidationError
        raise ActivityValidationError((exc.issue,)) from exc
