from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    SaveActivityTableRequest,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityReadError,
    ActivityWriteError,
    InvalidActivityDraftError,
    InvalidPersistedActivityModelError,
)
from uml_diagrams.diagrams.activity.application.use_cases.load_activity_use_case import (
    LoadActivityUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.save_activity_table_use_case import (
    SaveActivityTableUseCase,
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
    ActivityNodeKind as Kind,
    ControlStructureKind as PairKind,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "activity"


class WriterSpy:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[tuple[ActivityTableKind, ActivityDiagram]] = []
        self.error = error

    def save_table(self, table: ActivityTableKind, model: ActivityDiagram) -> None:
        self.calls.append((table, model))
        if self.error:
            raise self.error


class ReaderSpy:
    def __init__(self, model: ActivityDiagram | None = None, error=None) -> None:
        self.model = model
        self.error = error
        self.calls = 0

    def load(self) -> ActivityDiagram:
        self.calls += 1
        if self.error:
            raise self.error
        assert self.model is not None
        return self.model


def _load(path: Path = FIXTURE) -> ActivityDiagram:
    return LoadActivityUseCase(ActivityCsvReader(path)).execute()


def _save(writer, table, draft, persisted):
    return SaveActivityTableUseCase(writer).execute(
        SaveActivityTableRequest(table, draft, persisted)
    )


def test_load_use_case_accepts_persistence_valid_incomplete_activity() -> None:
    incomplete = ActivityDiagram(Activity("draft", "Draft"))
    reader = ReaderSpy(incomplete)
    loaded = LoadActivityUseCase(reader).execute()
    assert loaded is incomplete
    assert reader.calls == 1


def test_load_use_case_rejects_invalid_model_and_propagates_reader_errors() -> None:
    invalid = ActivityDiagram(Activity("bad", "Bad"), nodes=(ActivityNode("x", Kind.ACTION),))
    with pytest.raises(InvalidPersistedActivityModelError):
        LoadActivityUseCase(ReaderSpy(invalid)).execute()
    with pytest.raises(ActivityReadError, match="read failed"):
        LoadActivityUseCase(ReaderSpy(error=ActivityReadError("read failed"))).execute()


def test_save_rejects_invalid_draft_before_candidate_or_writer() -> None:
    persisted = _load()
    invalid_draft = replace(persisted, nodes=(ActivityNode("bad", Kind.ACTION),))
    writer = WriterSpy()
    with pytest.raises(InvalidActivityDraftError) as error:
        _save(writer, ActivityTableKind.NODES, invalid_draft, persisted)
    assert error.value.issues
    assert writer.calls == []


def test_save_rejects_candidate_integrity_error_separately() -> None:
    persisted = _load()
    draft = replace(
        persisted,
        partitions=persisted.partitions + (ActivityPartition("new", "New", 40),),
        nodes=persisted.nodes + (ActivityNode("new-node", Kind.ACTION, "New", "new"),),
    )
    writer = WriterSpy()
    with pytest.raises(InvalidPersistedActivityModelError) as error:
        _save(writer, ActivityTableKind.NODES, draft, persisted)
    assert error.value.issues
    assert writer.calls == []


def test_candidate_replaces_only_selected_field_and_keeps_inputs_immutable() -> None:
    persisted = _load()
    draft = replace(persisted, activity=replace(persisted.activity, name="Draft title"))
    writer = WriterSpy()
    result = _save(writer, ActivityTableKind.ACTIVITIES, draft, persisted)
    assert result.persisted_model.activity.name == "Draft title"
    assert result.persisted_model.nodes == persisted.nodes
    assert result.persisted_model.edges == persisted.edges
    assert result.persisted_model.partitions == persisted.partitions
    assert result.persisted_model.control_pairs == persisted.control_pairs
    assert persisted.activity.name == "Process Request"
    assert writer.calls == [(ActivityTableKind.ACTIVITIES, draft)]


def test_writer_failure_does_not_return_or_advance_persisted_snapshot() -> None:
    persisted = _load()
    draft = replace(persisted, activity=replace(persisted.activity, name="Changed"))
    with pytest.raises(ActivityWriteError):
        _save(WriterSpy(OSError("disk failure")), ActivityTableKind.ACTIVITIES, draft, persisted)
    assert persisted.activity.name == "Process Request"


def test_save_partition_before_referencing_node_order(
    tmp_path: Path,
) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    writer = ActivityCsvWriter(data)
    persisted = _load(data)
    draft = replace(
        persisted,
        partitions=persisted.partitions + (ActivityPartition("extra", "Extra", 40),),
        nodes=persisted.nodes + (ActivityNode("extra-node", Kind.ACTION, "Extra work", "extra"),),
    )
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.NODES, draft, persisted)
    after_partition = _save(writer, ActivityTableKind.PARTITIONS, draft, persisted).persisted_model
    after_node = _save(writer, ActivityTableKind.NODES, draft, after_partition).persisted_model
    assert after_node.nodes[-1].partition_id == "extra"
    assert _load(data) == after_node


def test_save_nodes_before_referencing_edge_order(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        nodes=persisted.nodes + (
            ActivityNode("spare-a", Kind.ACTION, "Spare A", "client"),
            ActivityNode("spare-b", Kind.ACTION, "Spare B", "client"),
        ),
        edges=persisted.edges + (ControlFlow("spare-flow", "spare-a", "spare-b", 10),),
    )
    writer = ActivityCsvWriter(data)
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.EDGES, draft, persisted)
    after_nodes = _save(writer, ActivityTableKind.NODES, draft, persisted).persisted_model
    after_edges = _save(writer, ActivityTableKind.EDGES, draft, after_nodes).persisted_model
    assert after_edges.edges[-1].id == "spare-flow"
    assert _load(data) == after_edges


def test_save_control_nodes_before_association_order(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    pair = ControlNodePair("extra-pair", PairKind.DECISION_MERGE, "extra-decision", "extra-merge")
    draft = replace(
        persisted,
        nodes=persisted.nodes + (
            ActivityNode("extra-decision", Kind.DECISION, "Ready?", "service"),
            ActivityNode("extra-merge", Kind.MERGE, partition_id="service"),
        ),
        control_pairs=persisted.control_pairs + (pair,),
    )
    writer = ActivityCsvWriter(data)
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.CONTROL_NODE_PAIRS, draft, persisted)
    after_nodes = _save(writer, ActivityTableKind.NODES, draft, persisted).persisted_model
    after_pairs = _save(writer, ActivityTableKind.CONTROL_NODE_PAIRS, draft, after_nodes).persisted_model
    assert after_pairs.control_pairs[-1] == pair


def test_save_referencing_node_changes_before_deleting_partition(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        partitions=tuple(part for part in persisted.partitions if part.id != "audit"),
        nodes=tuple(
            replace(node, partition_id=None) if node.partition_id == "audit" else node
            for node in persisted.nodes
        ),
    )
    writer = ActivityCsvWriter(data)
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.PARTITIONS, draft, persisted)
    after_nodes = _save(writer, ActivityTableKind.NODES, draft, persisted).persisted_model
    after_partitions = _save(writer, ActivityTableKind.PARTITIONS, draft, after_nodes).persisted_model
    assert all(node.partition_id != "audit" for node in after_partitions.nodes)


def test_save_dependent_edges_before_deleting_referenced_node(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        nodes=tuple(node for node in persisted.nodes if node.id != "receive"),
        edges=tuple(edge for edge in persisted.edges if "receive" not in (edge.source_node_id, edge.target_node_id)),
    )
    writer = ActivityCsvWriter(data)
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.NODES, draft, persisted)
    after_edges = _save(writer, ActivityTableKind.EDGES, draft, persisted).persisted_model
    after_nodes = _save(writer, ActivityTableKind.NODES, draft, after_edges).persisted_model
    assert all(node.id != "receive" for node in after_nodes.nodes)
    assert _load(data) == after_nodes


def test_save_association_removal_before_changing_associated_node_kind(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        nodes=tuple(
            replace(node, kind=Kind.ACTION, label="Parallel work")
            if node.id == "parallel" else node
            for node in persisted.nodes
        ),
        control_pairs=tuple(pair for pair in persisted.control_pairs if pair.id != "parallel-region"),
    )
    writer = ActivityCsvWriter(data)
    with pytest.raises(InvalidPersistedActivityModelError):
        _save(writer, ActivityTableKind.NODES, draft, persisted)
    after_pair = _save(writer, ActivityTableKind.CONTROL_NODE_PAIRS, draft, persisted).persisted_model
    after_node = _save(writer, ActivityTableKind.NODES, draft, after_pair).persisted_model
    assert next(node for node in after_node.nodes if node.id == "parallel").kind is Kind.ACTION


def test_node_deletion_referenced_by_persisted_control_pair_requires_pair_first(
    tmp_path: Path,
) -> None:
    import hashlib

    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        nodes=tuple(node for node in persisted.nodes if node.id != "merge"),
        edges=tuple(
            edge for edge in persisted.edges
            if edge.source_node_id != "merge" and edge.target_node_id != "merge"
        ),
        control_pairs=tuple(pair for pair in persisted.control_pairs if pair.id != "decision-region"),
    )

    # The full draft has removed all edge and pair references, so the candidate
    # node-save failure below isolates the still-persisted pair endpoint.
    from uml_diagrams.diagrams.activity.domain.validation import validate_persistence_integrity

    validate_persistence_integrity(draft)
    use_case = SaveActivityTableUseCase(ActivityCsvWriter(data))
    after_edges = use_case.execute(
        SaveActivityTableRequest(ActivityTableKind.EDGES, draft, persisted)
    ).persisted_model
    before_rejected_save = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in data.glob("*.csv")
    }

    with pytest.raises(InvalidPersistedActivityModelError) as error:
        use_case.execute(
            SaveActivityTableRequest(ActivityTableKind.NODES, draft, after_edges)
        )
    pair_issue = next(
        issue for issue in error.value.issues
        if issue.rule_id == "ACT-PAIR-REFERENCE"
    )
    assert pair_issue.entity_id == "decision-region"
    assert "merge" in pair_issue.related_ids
    after_rejected_save = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in data.glob("*.csv")
    }
    assert after_rejected_save == before_rejected_save

    after_pairs = use_case.execute(
        SaveActivityTableRequest(
            ActivityTableKind.CONTROL_NODE_PAIRS, draft, after_edges
        )
    ).persisted_model
    after_nodes = use_case.execute(
        SaveActivityTableRequest(ActivityTableKind.NODES, draft, after_pairs)
    ).persisted_model
    assert _load(data) == after_nodes
    assert all(node.id != "merge" for node in after_nodes.nodes)
    assert all(pair.id != "decision-region" for pair in after_nodes.control_pairs)


def test_activity_metadata_save_does_not_save_other_tables(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(persisted, activity=replace(persisted.activity, name="Revised Request"))
    before = {path.name: path.read_bytes() for path in data.glob("*.csv")}
    result = _save(ActivityCsvWriter(data), ActivityTableKind.ACTIVITIES, draft, persisted)
    assert result.persisted_model.activity.name == "Revised Request"
    for path in data.glob("*.csv"):
        if path.name != "activities.csv":
            assert path.read_bytes() == before[path.name]


def test_incomplete_persistence_valid_activity_can_be_saved_without_generation(
    tmp_path: Path,
) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = ActivityDiagram(Activity("draft", "Incomplete"), nodes=(ActivityNode("loose", Kind.ACTION, "Loose action"),))
    result = _save(ActivityCsvWriter(data), ActivityTableKind.ACTIVITIES, draft, persisted)
    assert result.persisted_model.activity.name == "Incomplete"
    assert result.persisted_model.nodes == persisted.nodes
    assert _load(data).activity == draft.activity


def test_sequential_save_results_become_next_persisted_snapshot(tmp_path: Path) -> None:
    data = tmp_path / "activity"
    shutil.copytree(FIXTURE, data)
    persisted = _load(data)
    draft = replace(
        persisted,
        activity=replace(persisted.activity, description="Updated"),
        partitions=(replace(persisted.partitions[0], name="Client App"), *persisted.partitions[1:]),
    )
    use_case = SaveActivityTableUseCase(ActivityCsvWriter(data))
    result1 = use_case.execute(SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, draft, persisted))
    result2 = use_case.execute(SaveActivityTableRequest(ActivityTableKind.PARTITIONS, draft, result1.persisted_model))
    assert result2.persisted_model.activity.description == "Updated"
    assert result2.persisted_model.partitions[0].name == "Client App"
    assert _load(data) == result2.persisted_model
