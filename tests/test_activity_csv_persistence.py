from __future__ import annotations

import csv
import hashlib
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from uml_diagrams.diagrams.activity.application.activity_dtos import ActivityTableKind
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityMappingError,
    ActivityReadError,
    ActivityWriteError,
)
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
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
from uml_diagrams.diagrams.activity.domain.validation import (
    validate_generation_readiness,
    validate_persistence_integrity,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_schemas import (
    ACTIVITIES_COLUMNS,
    ACTIVITY_EDGES_COLUMNS,
    ACTIVITY_NODES_COLUMNS,
    ACTIVITY_PARTITIONS_COLUMNS,
    ACTIVITY_TABLE_COLUMNS,
    ACTIVITY_TABLE_FILES,
    CONTROL_NODE_PAIRS_COLUMNS,
)
from uml_diagrams.infrastructure.config.application_settings import (
    load_application_settings,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)
from uml_diagrams.diagrams.activity.application.activity_dtos import (
    SaveActivityTableRequest,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ACTIVITY_TABLES = tuple(ActivityTableKind)


def _copy_dataset(source: Path, destination: Path) -> Path:
    shutil.copytree(source, destination)
    return destination


def _fixture_model(directory: Path):
    return LoadActivityUseCase(ActivityCsvReader(directory)).execute()


def _file_hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.glob("*.csv")
    }


def test_activity_schema_names_and_column_order_are_approved() -> None:
    assert ACTIVITY_TABLE_FILES == {
        ActivityTableKind.ACTIVITIES: "activities.csv",
        ActivityTableKind.PARTITIONS: "activity_partitions.csv",
        ActivityTableKind.NODES: "activity_nodes.csv",
        ActivityTableKind.EDGES: "activity_edges.csv",
        ActivityTableKind.CONTROL_NODE_PAIRS: "control_node_pairs.csv",
    }
    assert ACTIVITY_TABLE_COLUMNS == {
        ActivityTableKind.ACTIVITIES: ACTIVITIES_COLUMNS,
        ActivityTableKind.PARTITIONS: ACTIVITY_PARTITIONS_COLUMNS,
        ActivityTableKind.NODES: ACTIVITY_NODES_COLUMNS,
        ActivityTableKind.EDGES: ACTIVITY_EDGES_COLUMNS,
        ActivityTableKind.CONTROL_NODE_PAIRS: CONTROL_NODE_PAIRS_COLUMNS,
    }
    assert ACTIVITIES_COLUMNS == ("id", "name", "description")
    assert ACTIVITY_PARTITIONS_COLUMNS == ("id", "name", "display_order")
    assert ACTIVITY_NODES_COLUMNS == ("id", "label", "node_kind", "partition_id")
    assert ACTIVITY_EDGES_COLUMNS == (
        "id", "source_node_id", "target_node_id", "guard", "branch_order"
    )
    assert CONTROL_NODE_PAIRS_COLUMNS == (
        "id", "structure_kind", "opening_node_id", "closing_node_id"
    )


def test_canonical_fixture_loads_as_typed_generation_ready_aggregate(
    activity_fixture_directory: Path,
) -> None:
    model = _fixture_model(activity_fixture_directory)
    assert model.activity == Activity(
        "request-processing", "Process Request", "Validate and process a request"
    )
    assert len(model.partitions) == 3
    assert len(model.nodes) == 11
    assert len(model.edges) == 12
    assert len(model.control_pairs) == 2
    assert model.control_pairs[0].kind is PairKind.DECISION_MERGE
    assert model.control_pairs[1].kind is PairKind.FORK_JOIN
    assert [part.display_order for part in model.partitions] == [10, 30, 20]
    assert isinstance(model.edges[0].branch_order, int)
    validate_persistence_integrity(model)
    validate_generation_readiness(model)


def test_activity_regression_fixture_is_independent_of_mutable_sample_data(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    assert activity_fixture_directory == REPOSITORY_ROOT / "tests" / "fixtures" / "activity"
    assert activity_fixture_directory != REPOSITORY_ROOT / "data" / "activity"
    expected = _fixture_model(activity_fixture_directory)
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "activity-copy")
    (copied / "activities.csv").write_text(
        "id,name,description\nother,Changed,temporary\n", encoding="utf-8"
    )
    assert _fixture_model(activity_fixture_directory) == expected


def test_application_authentication_dataset_loads_and_is_generation_ready() -> None:
    sample = REPOSITORY_ROOT / "data" / "activity"
    model = _fixture_model(sample)
    assert model.activity.name == "Authenticate User"
    assert len(model.nodes) == 8
    assert len(model.edges) == 7
    assert len(model.partitions) == 3
    assert model.control_pairs == ()
    validate_generation_readiness(model)


@pytest.mark.parametrize(
    ("table", "header"),
    [
        (ActivityTableKind.ACTIVITIES, "name,id,description"),
        (ActivityTableKind.PARTITIONS, "id,name,display_order,unexpected"),
        (ActivityTableKind.NODES, "id,node_kind,label,partition_id"),
        (ActivityTableKind.EDGES, "id,source_node_id,target_node_id,branch_order,guard"),
        (
            ActivityTableKind.CONTROL_NODE_PAIRS,
            "id,structure_kind,opening_node_id,opening_node_id",
        ),
    ],
)
def test_reader_rejects_reordered_duplicate_or_extra_headers(
    activity_fixture_directory: Path,
    tmp_path: Path,
    table: ActivityTableKind,
    header: str,
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / ACTIVITY_TABLE_FILES[table]
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(header + "\n" + "\n".join(lines[1:]) + "\n", encoding="utf-8")
    with pytest.raises(ActivityReadError, match="expected CSV header"):
        ActivityCsvReader(copied).load()


def test_reader_rejects_short_and_long_rows(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    for row in ("bad,only-two", "bad,Process Request,description,extra"):
        copied = _copy_dataset(activity_fixture_directory, tmp_path / f"copy-{len(row)}")
        path = copied / "activities.csv"
        path.write_text("id,name,description\n" + row + "\n", encoding="utf-8")
        with pytest.raises(ActivityReadError, match="row has"):
            ActivityCsvReader(copied).load()


@pytest.mark.parametrize("value", ["", "10.5", "10.0", "1e2", "abc", "1_0"])
def test_integer_mapping_rejects_non_integer_text(
    activity_fixture_directory: Path, tmp_path: Path, value: str
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activity_partitions.csv"
    content = path.read_text(encoding="utf-8").replace("client,Client,10", f"client,Client,{value}")
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ActivityMappingError, match="display_order.*integer text"):
        ActivityCsvReader(copied).load()


@pytest.mark.parametrize(("text", "expected"), [("0", 0), ("-1", -1), (" +10 ", 10), ("20", 20)])
def test_integer_mapping_is_strict_but_leaves_range_validation_to_domain(
    activity_fixture_directory: Path,
    tmp_path: Path,
    text: str,
    expected: int,
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activity_partitions.csv"
    path.write_text(
        "id,name,display_order\nclient,Client," + text + "\n",
        encoding="utf-8",
    )
    model = ActivityCsvReader(copied).load()
    assert model.partitions[0].display_order == expected
    if expected <= 0:
        with pytest.raises(ValueError):
            validate_persistence_integrity(model)


def test_integer_mapping_rejects_blank_and_reports_path_line_and_field(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    (copied / "activity_edges.csv").write_text(
        "id,source_node_id,target_node_id,guard,branch_order\ne1,a,b,,\n",
        encoding="utf-8",
    )
    with pytest.raises(ActivityMappingError) as error:
        ActivityCsvReader(copied).load()
    message = str(error.value)
    assert "activity_edges.csv:2" in message
    assert "record 'e1'" in message
    assert "branch_order" in message


def test_reader_uses_exact_domain_enum_values_and_contextual_error(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activity_nodes.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("initial,client", "Initial,client"), encoding="utf-8")
    with pytest.raises(ActivityMappingError, match="node_kind.*initial"):
        ActivityCsvReader(copied).load()


def test_reader_accepts_bom_quoted_multiline_and_non_ascii_text(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activities.csv"
    path.write_text(
        "\ufeffid,name,description\nact,Authenticate,\"a comma, a quote \"\"x\"\",\n"
        "and café\"\n",
        encoding="utf-8",
        newline="",
    )
    model = ActivityCsvReader(copied).load()
    assert model.activity.description == 'a comma, a quote "x",\nand café'


def test_reader_preserves_nonblank_optional_text_and_maps_blank_to_none(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activities.csv"
    path.write_text("id,name,description\nact,Authenticate,  meaningful  \n", encoding="utf-8")
    model = ActivityCsvReader(copied).load()
    assert model.activity.description == "  meaningful  "
    assert all(
        node.label is None
        for node in model.nodes
        if node.kind not in (Kind.ACTION, Kind.DECISION)
    )
    assert next(edge for edge in model.edges if edge.id == "e01").guard is None


def test_reader_ignores_entirely_blank_records_but_rejects_partial_records(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = copied / "activity_partitions.csv"
    path.write_text(
        "id,name,display_order\n\n,Partially present,\nclient,Client,10\n",
        encoding="utf-8",
    )
    with pytest.raises(ActivityMappingError, match="id.*nonblank"):
        ActivityCsvReader(copied).load()


@pytest.mark.parametrize("metadata", ["id,name,description\n", "id,name,description\na,A,\nb,B,\n"])
def test_metadata_requires_exactly_one_record(
    activity_fixture_directory: Path, tmp_path: Path, metadata: str
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    (copied / "activities.csv").write_text(metadata, encoding="utf-8")
    with pytest.raises(ActivityMappingError, match="exactly one activity metadata"):
        ActivityCsvReader(copied).load()


def test_missing_file_and_blank_required_metadata_are_errors(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    copied = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    (copied / "activity_edges.csv").unlink()
    with pytest.raises(ActivityReadError, match="activity_edges.csv"):
        ActivityCsvReader(copied).load()

    copied = _copy_dataset(activity_fixture_directory, tmp_path / "other")
    (copied / "activities.csv").write_text(
        "id,name,description\n ,Process,\n", encoding="utf-8"
    )
    with pytest.raises(ActivityMappingError, match="field 'id'.*nonblank"):
        ActivityCsvReader(copied).load()


def test_adapters_require_explicit_absolute_data_directory() -> None:
    with pytest.raises(ValueError, match="absolute path"):
        ActivityCsvReader(Path("data/activity"))
    with pytest.raises(ValueError, match="absolute path"):
        ActivityCsvWriter(Path("data/activity"))


def test_writer_replaces_only_selected_table_and_preserves_serialization(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    model = _fixture_model(activity_fixture_directory)
    destination = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    before = _file_hashes(destination)
    changed = replace(
        model,
        activity=Activity(model.activity.id, 'Name, "quoted" café', "line one\nline two\\path"),
    )
    ActivityCsvWriter(destination).save_table(ActivityTableKind.ACTIVITIES, changed)
    after = _file_hashes(destination)
    assert after["activities.csv"] != before["activities.csv"]
    for filename in before.keys() - {"activities.csv"}:
        assert after[filename] == before[filename]
    reloaded = ActivityCsvReader(destination).load()
    assert reloaded.activity == changed.activity
    assert reloaded.nodes == model.nodes


def test_writer_supports_empty_collection_headers_and_order_gaps(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    model = _fixture_model(activity_fixture_directory)
    destination = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    empty = replace(model, partitions=(), nodes=(), edges=(), control_pairs=())
    writer = ActivityCsvWriter(destination)
    for table in ACTIVITY_TABLES[1:]:
        writer.save_table(table, empty)
        path = destination / ACTIVITY_TABLE_FILES[table]
        with path.open(encoding="utf-8", newline="") as source:
            assert next(csv.reader(source)) == list(ACTIVITY_TABLE_COLUMNS[table])
            assert list(csv.reader(source)) == []
    reloaded = ActivityCsvReader(destination).load()
    assert reloaded.partitions == reloaded.nodes == reloaded.edges == ()
    assert reloaded.control_pairs == ()


@pytest.mark.parametrize("table", ACTIVITY_TABLES)
def test_each_selected_table_round_trips_without_touching_other_files(
    activity_fixture_directory: Path,
    tmp_path: Path,
    table: ActivityTableKind,
) -> None:
    original = _fixture_model(activity_fixture_directory)
    destination = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    before = _file_hashes(destination)
    draft = _changed_table(original, table)
    result = SaveActivityTableUseCase(ActivityCsvWriter(destination)).execute(
        SaveActivityTableRequest(table, draft, original)
    )
    reloaded = _fixture_model(destination)
    assert reloaded == result.persisted_model
    after = _file_hashes(destination)
    selected_filename = ACTIVITY_TABLE_FILES[table]
    assert after[selected_filename] != before[selected_filename]
    for filename in before.keys() - {selected_filename}:
        assert after[filename] == before[filename]


def _changed_table(model: ActivityDiagram, table: ActivityTableKind) -> ActivityDiagram:
    if table is ActivityTableKind.ACTIVITIES:
        return replace(model, activity=replace(model.activity, name="Process Changed Request"))
    if table is ActivityTableKind.PARTITIONS:
        return replace(model, partitions=(replace(model.partitions[0], name="Client Side"), *model.partitions[1:]))
    if table is ActivityTableKind.NODES:
        return replace(
            model,
            nodes=(model.nodes[0], replace(model.nodes[1], label="Receive a request"), *model.nodes[2:]),
        )
    if table is ActivityTableKind.EDGES:
        return replace(model, edges=(replace(model.edges[0], branch_order=15), *model.edges[1:]))
    return replace(model, control_pairs=(replace(model.control_pairs[0], id="decision-pair-updated"), model.control_pairs[1]))


def test_writer_atomic_failure_preserves_destination_and_cleans_temp(
    activity_fixture_directory: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import uml_diagrams.infrastructure.persistence.csv_files as csv_files

    destination = _copy_dataset(activity_fixture_directory, tmp_path / "data")
    path = destination / "activities.csv"
    before = path.read_bytes()
    changed = replace(_fixture_model(destination), activity=Activity("x", "Changed"))

    def fail_replace(_source, _target):
        raise PermissionError("simulated replace failure")

    monkeypatch.setattr(csv_files.os, "replace", fail_replace)
    with pytest.raises(ActivityWriteError, match="activities"):
        ActivityCsvWriter(destination).save_table(ActivityTableKind.ACTIVITIES, changed)
    assert path.read_bytes() == before
    assert not list(destination.glob(".*.tmp"))


def test_complete_explicit_five_table_round_trip(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    original = _fixture_model(activity_fixture_directory)
    destination = tmp_path / "complete-round-trip"
    destination.mkdir()
    writer = ActivityCsvWriter(destination)
    for table in ACTIVITY_TABLES:
        writer.save_table(table, original)
    assert _fixture_model(destination) == original


def test_empty_collection_tables_load_as_empty_immutable_tuples(
    activity_fixture_directory: Path, tmp_path: Path
) -> None:
    original = _fixture_model(activity_fixture_directory)
    destination = tmp_path / "empty-collections"
    destination.mkdir()
    empty = replace(original, partitions=(), nodes=(), edges=(), control_pairs=())
    writer = ActivityCsvWriter(destination)
    writer.save_table(ActivityTableKind.ACTIVITIES, empty)
    for table in ACTIVITY_TABLES[1:]:
        writer.save_table(table, empty)
    loaded = _fixture_model(destination)
    assert loaded.activity == original.activity
    assert loaded.partitions == loaded.nodes == loaded.edges == ()
    assert loaded.control_pairs == ()


@pytest.mark.parametrize("dataset", ["fixture", "sample"])
def test_csv_round_trip_preserves_generation_source_and_renders_png(
    dataset: str,
    activity_fixture_directory: Path,
    tmp_path: Path,
) -> None:
    source_directory = (
        activity_fixture_directory
        if dataset == "fixture"
        else REPOSITORY_ROOT / "data" / "activity"
    )
    original = _fixture_model(source_directory)
    original_source = ActivityPlantUmlSourceGenerator().generate(original)
    destination = _copy_dataset(source_directory, tmp_path / dataset)
    model = _fixture_model(destination)
    for table in ACTIVITY_TABLES:
        ActivityCsvWriter(destination).save_table(table, model)
    reloaded = _fixture_model(destination)
    reloaded_source = ActivityPlantUmlSourceGenerator().generate(reloaded)
    assert reloaded_source == original_source

    settings = load_application_settings(project_root=REPOSITORY_ROOT)
    png = PlantUmlPngRenderer(
        plantuml_jar_path=settings.plantuml.jar_path
    ).render(reloaded_source)
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png) > 500


def test_application_sample_and_fixture_csvs_are_not_modified_by_reader(
    activity_fixture_directory: Path,
) -> None:
    sample = REPOSITORY_ROOT / "data" / "activity"
    sample_before = _file_hashes(sample)
    fixtures_before = _file_hashes(activity_fixture_directory)
    ActivityCsvReader(sample).load()
    ActivityCsvReader(activity_fixture_directory).load()
    assert _file_hashes(sample) == sample_before
    assert _file_hashes(activity_fixture_directory) == fixtures_before
