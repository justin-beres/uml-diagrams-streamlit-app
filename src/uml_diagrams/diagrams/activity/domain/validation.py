from collections import Counter, defaultdict
from collections.abc import Iterable

from uml_diagrams.diagrams.activity.domain.entities import ActivityDiagram
from uml_diagrams.diagrams.activity.domain.enums import (
    ActivityNodeKind,
    ControlStructureKind,
)
from uml_diagrams.diagrams.activity.domain.validation_errors import (
    ActivityValidationError,
    ActivityValidationIssue,
    IssueSeverity,
    ValidationProfile,
)


def validate_persistence_integrity(diagram: ActivityDiagram) -> None:
    """Validate intrinsic and referential integrity while allowing drafts."""
    issues: list[ActivityValidationIssue] = []
    _required(issues, "ACT-ACTIVITY-ID", "activity", diagram.activity.id, "id")
    _required(issues, "ACT-ACTIVITY-NAME", "activity", diagram.activity.name, "name")
    _optional(issues, "ACT-ACTIVITY-DESCRIPTION", "activity", diagram.activity.id,
              diagram.activity.description, "description")

    collections = (
        ("node", (node.id for node in diagram.nodes)),
        ("edge", (edge.id for edge in diagram.edges)),
        ("partition", (part.id for part in diagram.partitions)),
        ("control association", (pair.id for pair in diagram.control_pairs)),
    )
    for entity_type, ids in collections:
        _unique_ids(issues, entity_type, ids)
    if any(
        not isinstance(identifier, str)
        for collection in (
            diagram.nodes, diagram.edges, diagram.partitions, diagram.control_pairs
        )
        for identifier in (collection_item.id for collection_item in collection)
    ):
        raise ActivityValidationError(tuple(issues))

    nodes = {node.id: node for node in diagram.nodes}
    partitions = {part.id: part for part in diagram.partitions}

    for node in diagram.nodes:
        _required(issues, "ACT-NODE-ID", "node", node.id, "id")
        if not isinstance(node.kind, ActivityNodeKind):
            _issue(issues, "ACT-NODE-KIND", "node", node.id,
                   f"Node kind {node.kind!r} is not supported.",
                   "Use one of the seven MVP ActivityNodeKind values.", field="kind")
            continue
        if node.kind in (ActivityNodeKind.ACTION, ActivityNodeKind.DECISION):
            _required(issues, "ACT-NODE-LABEL", "node", node.label,
                      "label", entity_id=node.id)
        elif node.label is not None:
            _issue(issues, "ACT-CONTROL-LABEL", "node", node.id,
                   f"Labels on {node.kind.value} control nodes are not rendered.",
                   "Remove this label; only action and decision labels are supported.",
                   field="label")
        _optional(issues, "ACT-NODE-LABEL-TYPE", "node", node.id,
                  node.label, "label")
        if node.partition_id is not None:
            _required(issues, "ACT-NODE-PARTITION-ID", "node", node.partition_id,
                      "partition_id", entity_id=node.id)
            if isinstance(node.partition_id, str) and node.partition_id not in partitions:
                _issue(issues, "ACT-PARTITION-REFERENCE", "node", node.id,
                       f"Unknown partition {node.partition_id!r}.",
                       "Add that partition or clear the node's partition assignment.",
                       related_ids=(node.partition_id,), field="partition_id")

    _unique_order(issues, "partition", diagram.partitions,
                  lambda part: part.display_order, "display_order")
    for part in diagram.partitions:
        _required(issues, "ACT-PARTITION-ID", "partition", part.id, "id")
        _required(issues, "ACT-PARTITION-NAME", "partition", part.name,
                  "name", entity_id=part.id)
        _positive_int(issues, "ACT-PARTITION-ORDER", "partition", part.id,
                      part.display_order, "display_order")

    _unique_order(issues, "edge branch", diagram.edges,
                  lambda edge: edge.branch_order, "branch_order",
                  grouping=lambda edge: edge.source_node_id
                  if isinstance(edge.source_node_id, str) else None)
    edge_keys: set[tuple[str, str]] = set()
    outgoing: dict[str, list] = defaultdict(list)
    for edge in diagram.edges:
        _required(issues, "ACT-EDGE-ID", "edge", edge.id, "id")
        _required(issues, "ACT-EDGE-SOURCE", "edge", edge.source_node_id,
                  "source_node_id", entity_id=edge.id)
        _required(issues, "ACT-EDGE-TARGET", "edge", edge.target_node_id,
                  "target_node_id", entity_id=edge.id)
        _positive_int(issues, "ACT-EDGE-ORDER", "edge", edge.id,
                      edge.branch_order, "branch_order")
        if not isinstance(edge.source_node_id, str) or not isinstance(edge.target_node_id, str):
            continue
        if edge.source_node_id not in nodes:
            _issue(issues, "ACT-EDGE-SOURCE-REFERENCE", "edge", edge.id,
                   f"Unknown source node {edge.source_node_id!r}.",
                   "Create the source node before saving this edge.",
                   related_ids=(edge.source_node_id,), field="source_node_id")
        if edge.target_node_id not in nodes:
            _issue(issues, "ACT-EDGE-TARGET-REFERENCE", "edge", edge.id,
                   f"Unknown target node {edge.target_node_id!r}.",
                   "Create the target node before saving this edge.",
                   related_ids=(edge.target_node_id,), field="target_node_id")
        if edge.source_node_id == edge.target_node_id:
            _issue(issues, "ACT-EDGE-SELF-LOOP", "edge", edge.id,
                   "Self-referencing control flows are outside the MVP.",
                   "Remove the edge; cyclic flows are deferred.",
                   related_ids=(edge.source_node_id,))
        key = (edge.source_node_id, edge.target_node_id)
        if key in edge_keys:
            _issue(issues, "ACT-EDGE-DUPLICATE", "edge", edge.id,
                   "Duplicate source/target control flow.",
                   "Keep one edge for this ordered pair of nodes.",
                   related_ids=key)
        edge_keys.add(key)
        if edge.source_node_id in nodes:
            outgoing[edge.source_node_id].append(edge)
            source = nodes[edge.source_node_id]
            if edge.guard is not None and source.kind != ActivityNodeKind.DECISION:
                _issue(issues, "ACT-GUARD-SOURCE", "edge", edge.id,
                       "Guards are supported only on decision alternatives.",
                       "Remove this guard or make the source a decision node.",
                       related_ids=(source.id,), field="guard")
        _optional(issues, "ACT-GUARD-TYPE", "edge", edge.id,
                  edge.guard, "guard")

    associated_nodes: dict[str, str] = {}
    for pair in diagram.control_pairs:
        _required(issues, "ACT-PAIR-ID", "control association", pair.id, "id")
        if not isinstance(pair.kind, ControlStructureKind):
            _issue(issues, "ACT-PAIR-KIND", "control association", pair.id,
                   f"Control structure kind {pair.kind!r} is not supported.",
                   "Use decision_merge or fork_join.", field="kind")
            continue
        _required(issues, "ACT-PAIR-OPENING", "control association",
                  pair.opening_node_id, "opening_node_id", entity_id=pair.id)
        _required(issues, "ACT-PAIR-CLOSING", "control association",
                  pair.closing_node_id, "closing_node_id", entity_id=pair.id)
        if not isinstance(pair.opening_node_id, str) or not isinstance(pair.closing_node_id, str):
            continue
        opening = nodes.get(pair.opening_node_id)
        closing = nodes.get(pair.closing_node_id)
        expected = (
            (ActivityNodeKind.DECISION, ActivityNodeKind.MERGE)
            if pair.kind == ControlStructureKind.DECISION_MERGE
            else (ActivityNodeKind.FORK, ActivityNodeKind.JOIN)
        )
        if opening is None or closing is None:
            missing = tuple(identifier for identifier, node in (
                (pair.opening_node_id, opening), (pair.closing_node_id, closing)
            ) if node is None)
            _issue(issues, "ACT-PAIR-REFERENCE", "control association", pair.id,
                   f"Association references unknown control node(s): {missing!r}.",
                   "Create both control nodes before saving this association.",
                   related_ids=missing)
            continue
        if opening.kind != expected[0] or closing.kind != expected[1]:
            _issue(issues, "ACT-PAIR-KINDS", "control association", pair.id,
                   f"{pair.kind.value} must associate {expected[0].value} with "
                   f"{expected[1].value}.",
                   "Correct the association endpoints or its kind.",
                   related_ids=(opening.id, closing.id))
        for node_id in (opening.id, closing.id):
            other = associated_nodes.get(node_id)
            if other is not None:
                _issue(issues, "ACT-PAIR-CONFLICT", "control association", pair.id,
                       f"Control node {node_id!r} already belongs to association {other!r}.",
                       "A control node may belong to only one explicit pair.",
                       related_ids=(node_id, other))
            else:
                associated_nodes[node_id] = pair.id
        if opening.id == closing.id:
            _issue(issues, "ACT-PAIR-SELF", "control association", pair.id,
                   "Opening and closing control nodes must differ.",
                   "Select distinct control nodes.", related_ids=(opening.id,))

    if issues:
        raise ActivityValidationError(tuple(issues))


def validate_generation_readiness(diagram: ActivityDiagram) -> None:
    """Validate persistence integrity and the supported structured subset."""
    validate_persistence_integrity(diagram)
    issues: list[ActivityValidationIssue] = []
    nodes = {node.id: node for node in diagram.nodes}
    outgoing: dict[str, list] = defaultdict(list)
    incoming: dict[str, list] = defaultdict(list)
    for edge in diagram.edges:
        outgoing[edge.source_node_id].append(edge)
        incoming[edge.target_node_id].append(edge)
    pairs_by_open = {pair.opening_node_id: pair for pair in diagram.control_pairs}
    pair_by_close = {pair.closing_node_id: pair for pair in diagram.control_pairs}
    initials = [node for node in diagram.nodes if node.kind == ActivityNodeKind.INITIAL]
    finals = [node for node in diagram.nodes if node.kind == ActivityNodeKind.ACTIVITY_FINAL]
    if len(initials) != 1:
        _issue(issues, "ACT-GEN-INITIAL-COUNT", "activity", diagram.activity.id,
               f"Generation requires exactly one initial node; found {len(initials)}.",
               "Add one initial node or remove extras.")
    if not finals:
        _issue(issues, "ACT-GEN-FINAL-MISSING", "activity", diagram.activity.id,
               "Generation requires at least one activity final node.",
               "Add a terminating activity final to every supported path.")

    if initials:
        initial = initials[0]
        if incoming[initial.id]:
            _issue(issues, "ACT-GEN-INITIAL-INCOMING", "node", initial.id,
                   "Initial node cannot have incoming flows.",
                   "Remove its incoming flow.",
                   related_ids=tuple(edge.id for edge in incoming[initial.id]))
        if len(outgoing[initial.id]) != 1:
            _issue(issues, "ACT-GEN-INITIAL-OUTGOING", "node", initial.id,
                   "Initial node requires exactly one outgoing flow.",
                   "Connect it to the first action or control structure.")
    for final in finals:
        if outgoing[final.id]:
            _issue(issues, "ACT-GEN-FINAL-OUTGOING", "node", final.id,
                   "Activity final nodes cannot have outgoing flows.",
                   "Remove outgoing flows from this final node.",
                   related_ids=tuple(edge.id for edge in outgoing[final.id]))
        if not incoming[final.id]:
            _issue(issues, "ACT-GEN-FINAL-INCOMING", "node", final.id,
                   "Activity final node must be reached by a control flow.",
                   "Connect a supported activity path to this final.")

    for node in diagram.nodes:
        if node.kind == ActivityNodeKind.FORK and node.id not in pairs_by_open:
            _issue(issues, "ACT-GEN-FORK-UNPAIRED", "node", node.id,
                   "A fork requires an explicit associated join.",
                   "Add a fork_join control association.")
        if node.kind in (ActivityNodeKind.MERGE, ActivityNodeKind.JOIN) and node.id not in pair_by_close:
            _issue(issues, "ACT-GEN-CONTROL-UNPAIRED", "node", node.id,
                   f"A {node.kind.value} requires an explicit opening control association.",
                   "Associate it with its decision or fork.")
        ins, outs = incoming[node.id], outgoing[node.id]
        counts = {
            ActivityNodeKind.ACTION: (1, 1),
            ActivityNodeKind.DECISION: (1, 2),
            ActivityNodeKind.MERGE: (2, 1),
            ActivityNodeKind.FORK: (1, None),
            ActivityNodeKind.JOIN: (None, 1),
        }
        if node.kind in counts:
            in_count, out_count = counts[node.kind]
            if ((in_count is not None and len(ins) != in_count) or
                    (in_count is None and len(ins) < 2)):
                expected_in = f"at least {in_count or 2}" if in_count is None else str(in_count)
                _issue(issues, f"ACT-GEN-{node.kind.name}-IN", "node", node.id,
                       f"{node.kind.value} requires {expected_in} incoming flow(s); found {len(ins)}.",
                       "Correct the incoming control-flow cardinality.",
                       related_ids=tuple(edge.id for edge in ins))
            if (out_count is not None and len(outs) != out_count) or (
                out_count is None and len(outs) < 2
            ):
                expected = f"at least {out_count or 2}" if out_count is None else str(out_count)
                _issue(issues, f"ACT-GEN-{node.kind.name}-OUT", "node", node.id,
                       f"{node.kind.value} requires {expected} outgoing flow(s); found {len(outs)}.",
                       "Correct the outgoing control-flow cardinality.",
                       related_ids=tuple(edge.id for edge in outs))
        if node.kind == ActivityNodeKind.DECISION and len(outs) == 2:
            _validate_decision_guards(node.id, outs, issues)
        elif node.kind != ActivityNodeKind.DECISION:
            for edge in outs:
                if edge.guard is not None:
                    _issue(issues, "ACT-GEN-GUARD-NONDECISION", "edge", edge.id,
                           "A guard is unsupported on this control flow.",
                           "Remove the guard; only decision alternatives have guards.")

    if issues:
        raise ActivityValidationError(tuple(issues))
    if not initials:
        return

    # Structural traversal detects cycles, crossing regions, shared branch
    # subpaths, implicit forks/merges, and nodes/edges omitted by translation.
    try:
        from uml_diagrams.diagrams.activity.domain.structured_flow import (
            build_structured_activity,
        )
        build_structured_activity(diagram, initials[0].id)
    except ActivityValidationError as exc:
        issues.extend(exc.issues)
    if issues:
        raise ActivityValidationError(tuple(issues))


def _validate_decision_guards(node_id: str, edges: list, issues: list) -> None:
    ordered = sorted(edges, key=lambda edge: (edge.branch_order, edge.id))
    guards = [edge.guard.strip() if isinstance(edge.guard, str) else "" for edge in ordered]
    else_indices = [index for index, guard in enumerate(guards) if guard.casefold() == "else"]
    if len(else_indices) != 1:
        _issue(issues, "ACT-GEN-DECISION-DEFAULT", "node", node_id,
               "A binary decision requires exactly one default `else` guard.",
               "Mark the last branch guard as `else`.",
               related_ids=tuple(edge.id for edge in ordered))
    elif else_indices[0] != len(ordered) - 1:
        _issue(issues, "ACT-GEN-DECISION-ELSE-ORDER", "node", node_id,
               "The default `else` branch must have the greatest branch_order.",
               "Assign the `else` edge a greater branch_order than the descriptive guard.",
               related_ids=tuple(edge.id for edge in ordered))
    descriptive = [guard for guard in guards if guard and guard.casefold() != "else"]
    if len(descriptive) != 1:
        _issue(issues, "ACT-GEN-DECISION-GUARD", "node", node_id,
               "A binary decision requires one nonblank descriptive guard and one `else`.",
               "Provide a human-readable guard on the first alternative.",
               related_ids=tuple(edge.id for edge in ordered))


def _unique_ids(issues: list, entity_type: str, identifiers: Iterable[str]) -> None:
    seen: set[str] = set()
    for identifier in identifiers:
        if not isinstance(identifier, str):
            _issue(issues, "ACT-ID-TYPE", entity_type, None,
                   "Stable identifiers must be text.", "Provide a string identifier.", field="id")
        elif not identifier.strip():
            _issue(issues, "ACT-ID-REQUIRED", entity_type, None,
                   "Stable identifiers must be nonblank text.",
                   "Provide a nonblank stable ID.", field="id")
        elif identifier != identifier.strip():
            _issue(issues, "ACT-ID-WHITESPACE", entity_type, identifier,
                   "Identifiers cannot have leading or trailing whitespace.",
                   "Trim the identifier.", field="id")
        elif identifier in seen:
            _issue(issues, "ACT-ID-DUPLICATE", entity_type, identifier,
                   f"Duplicate {entity_type} identifier.",
                   "Assign a unique stable identifier.", field="id")
        if isinstance(identifier, str):
            seen.add(identifier)


def _required(issues: list, rule: str, entity_type: str, value: object,
              field: str, entity_id: str | None = None) -> None:
    if not isinstance(value, str) or not value.strip():
        _issue(issues, rule, entity_type, entity_id,
               f"{field} must be nonblank text.", f"Provide {field}.", field=field)
    elif value != value.strip():
        _issue(issues, rule + "-WHITESPACE", entity_type, entity_id,
               f"{field} cannot have leading or trailing whitespace.",
               f"Trim {field}.", field=field)


def _optional(issues: list, rule: str, entity_type: str, entity_id: str | None,
              value: object, field: str) -> None:
    if value is not None and not isinstance(value, str):
        _issue(issues, rule, entity_type, entity_id,
               f"{field} must be text or None.", f"Provide text or leave {field} empty.",
               field=field)


def _positive_int(issues: list, rule: str, entity_type: str, entity_id: str,
                  value: object, field: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        _issue(issues, rule, entity_type, entity_id,
               f"{field} must be a positive integer.", "Use an integer greater than zero.",
               field=field)


def _unique_order(issues: list, entity_type: str, records: Iterable,
                  value_of, field: str, grouping=lambda _record: None) -> None:
    groups: dict[object, list] = defaultdict(list)
    for record in records:
        value = value_of(record)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            continue
        groups[grouping(record)].append((value, record))
    for group in groups.values():
        counts = Counter(value for value, _ in group)
        for value, record in group:
            if counts[value] > 1:
                _issue(issues, "ACT-ORDER-DUPLICATE", entity_type, record.id,
                       f"{field} value {value} is duplicated within its ordering scope.",
                       "Assign a unique positive order value; gaps are allowed.", field=field)


def _issue(issues: list, rule: str, entity_type: str, entity_id: str | None,
           message: str, guidance: str, *, related_ids: tuple[str, ...] = (),
           field: str | None = None) -> None:
    profile = ValidationProfile.PERSISTENCE if rule.startswith("ACT-") and not rule.startswith("ACT-GEN-") else ValidationProfile.GENERATION
    issues.append(ActivityValidationIssue(
        rule_id=rule,
        profile=profile,
        severity=IssueSeverity.ERROR,
        entity_type=entity_type,
        entity_id=entity_id,
        message=message,
        guidance=guidance,
        related_ids=related_ids,
        field=field,
    ))


