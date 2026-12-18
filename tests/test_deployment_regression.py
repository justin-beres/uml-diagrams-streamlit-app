from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import shutil

import pytest

from uml_diagrams.diagrams.deployment.application.deployment_data_validation import (
    validate_deployment_data,
)
from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    ComponentDeployment,
    DeploymentNode,
    DeploymentArtifact,
    DeploymentComponent,
    DeploymentDiagramRequest,
    Manifestation,
    NodeDependency,
    SaveRelationshipTablesRequest,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram_use_case import (
    GenerateDeploymentPumlScriptUseCase,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_diagram import (
    GenerateDeploymentDiagramUseCase,
)
from uml_diagrams.diagrams.deployment.application.plant_uml.generate_deployment_uml_service import (
    GenerateDeploymentPlantUmlService,
)
from uml_diagrams.diagrams.deployment.application.tables.save_relationship_tables_use_case import (
    InvalidPersistedDeploymentModelError,
    SaveRelationshipTablesUseCase,
)
from uml_diagrams.diagrams.deployment.infrastructure.services.read_csv_files import DeploymentCsvReader
from uml_diagrams.diagrams.deployment.infrastructure.services.read_csv_files import _rows
from uml_diagrams.diagrams.deployment.infrastructure.services.write_csv_files import DeploymentCsvWriter
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_loader import (
    load_app_config,
)
from uml_diagrams.infrastructure.config.application_settings import (
    load_application_settings,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TABLE_FILENAMES = {
    "nodes": "nodes.csv",
    "artifacts": "artifacts.csv",
    "communication_paths": "communication_paths.csv",
    "components": "components.csv",
    "component_deployments": "component_deployments.csv",
    "manifestations": "manifestations.csv",
    "node_dependencies": "dependencies_nodes.csv",
    "component_dependencies": "dependencies_components.csv",
}


@pytest.fixture
def deployment_csvs(
    tmp_path: Path,
    deployment_fixture_directory: Path,
) -> dict[str, Path]:
    copied_paths: dict[str, Path] = {}
    for table_name, filename in TABLE_FILENAMES.items():
        destination = tmp_path / filename
        shutil.copy2(deployment_fixture_directory / filename, destination)
        copied_paths[table_name] = destination
    return copied_paths


def test_deployment_regression_fixture_is_independent_of_application_data(
    deployment_fixture_directory: Path,
    deployment_csvs: dict[str, Path],
) -> None:
    assert deployment_fixture_directory == (
        REPOSITORY_ROOT / "tests" / "fixtures" / "deployment"
    )
    assert deployment_fixture_directory != REPOSITORY_ROOT / "data" / "deployment"
    assert all(
        path.parent != REPOSITORY_ROOT / "data" / "deployment"
        for path in deployment_csvs.values()
    )


def _reader(paths: dict[str, Path]) -> DeploymentCsvReader:
    return DeploymentCsvReader(
        nodes_path=paths["nodes"],
        artifacts_path=paths["artifacts"],
        communication_paths_path=paths["communication_paths"],
        components_path=paths["components"],
        component_deployments_path=paths["component_deployments"],
        manifestations_path=paths["manifestations"],
        node_dependencies_path=paths["node_dependencies"],
        component_dependencies_path=paths["component_dependencies"],
    )


def _writer(paths: dict[str, Path]) -> DeploymentCsvWriter:
    return DeploymentCsvWriter(
        nodes_path=paths["nodes"],
        artifacts_path=paths["artifacts"],
        communication_paths_path=paths["communication_paths"],
        components_path=paths["components"],
        component_deployments_path=paths["component_deployments"],
        manifestations_path=paths["manifestations"],
        node_dependencies_path=paths["node_dependencies"],
        component_dependencies_path=paths["component_dependencies"],
    )


def _hashes(paths: dict[str, Path]) -> dict[str, str]:
    return {
        table_name: sha256(path.read_bytes()).hexdigest()
        for table_name, path in paths.items()
    }


def test_reader_loads_all_eight_deployment_tables(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()

    assert len(data.nodes) == 6
    assert len(data.artifacts) == 4
    assert len(data.communication_paths) == 3
    assert len(data.components) == 3
    assert len(data.component_deployments) == 1
    assert len(data.manifestations) == 0
    assert len(data.node_dependencies) == 2
    assert len(data.component_dependencies) == 0
    validate_deployment_data(data)


def test_validation_rejects_invalid_identifier(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    invalid_node = replace(data.nodes[0], id="not a valid alias")

    with pytest.raises(ValueError, match="must start with a letter"):
        validate_deployment_data(replace(data, nodes=(invalid_node, *data.nodes[1:])))


def test_validation_rejects_invalid_parent_chain(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    invalid_node = replace(data.nodes[0], parent_node_id="missing_parent")

    with pytest.raises(ValueError, match="Invalid parent chain"):
        validate_deployment_data(replace(data, nodes=(invalid_node, *data.nodes[1:])))


def test_validation_rejects_missing_relationship_reference(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    invalid_artifact = replace(data.artifacts[0], deployed_to_node_id="missing_node")

    with pytest.raises(ValueError, match="Unknown deployment node"):
        validate_deployment_data(
            replace(data, artifacts=(invalid_artifact, *data.artifacts[1:]))
        )


def test_validation_rejects_missing_component_relationship_reference(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    invalid_placement = replace(data.component_deployments[0], component_id="missing_component")

    with pytest.raises(ValueError, match="Invalid component placement"):
        validate_deployment_data(
            replace(
                data,
                component_deployments=(invalid_placement,),
            )
        )


def test_generation_creates_plantuml_for_deployment_data(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    use_case = GenerateDeploymentPumlScriptUseCase(
        GenerateDeploymentPlantUmlService()
    )

    result = use_case.execute(DeploymentDiagramRequest(deployment_data=data))

    assert result.plan_uml_script.startswith("@startuml")
    assert "as user_computer" in result.plan_uml_script
    assert "as pca_model_app" in result.plan_uml_script
    assert result.plan_uml_script.endswith("@enduml")


def test_csv_writer_saves_only_the_selected_table(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    before = _hashes(deployment_csvs)
    updated = replace(data, nodes=(*data.nodes, replace(data.nodes[0], id="extra_node")))

    _writer(deployment_csvs).save_table("nodes", updated)

    assert "extra_node" in deployment_csvs["nodes"].read_text(encoding="utf-8")
    after = _hashes(deployment_csvs)
    assert after["nodes"] != before["nodes"]
    assert {
        table_name: digest
        for table_name, digest in after.items()
        if table_name != "nodes"
    } == {
        table_name: digest
        for table_name, digest in before.items()
        if table_name != "nodes"
    }
    assert "extra_node" in {node.id for node in _reader(deployment_csvs).load().nodes}


def test_deployment_csv_round_trip_preserves_all_eight_tables(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    writer = _writer(deployment_csvs)

    for table_name in TABLE_FILENAMES:
        writer.save_table(table_name, data)

    assert _reader(deployment_csvs).load() == data


def test_deployment_reader_preserves_permissive_header_and_row_policies(
    tmp_path: Path,
) -> None:
    path = tmp_path / "deployment-extra-columns.csv"
    path.write_text(
        "extra,parent_node_id,kind,name,id\n"
        "ignored,,device,Device,device_one\n"
        "ignored,,device,Device two,device_two,extra-value\n"
        "ignored,,device,Device three\n",
        encoding="utf-8",
    )

    records = _rows(path, {"id", "name", "kind", "parent_node_id"})

    assert records[0]["id"] == "device_one"
    assert records[1]["id"] == "device_two"
    assert records[2]["id"] is None
    assert records[0]["parent_node_id"] == ""


def test_save_use_case_rejects_invalid_data_before_writing(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    invalid_node = replace(data.nodes[0], id="invalid id")

    class RecordingWriter:
        called = False

        def save_table(self, table_name, data):
            self.called = True

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)

    with pytest.raises(ValueError, match="must start with a letter"):
        use_case.execute(
            SaveRelationshipTablesRequest(
                table_name="nodes",
                deployment_data=replace(
                    data, nodes=(invalid_node, *data.nodes[1:])
                ),
                persisted_deployment_data=data,
            )
        )

    assert writer.called is False


def test_selected_table_save_rejects_candidate_with_unsaved_reference(
    deployment_csvs: dict[str, Path],
) -> None:
    persisted = _reader(deployment_csvs).load()
    new_node = DeploymentNode("new_node", "New node", "node")
    new_dependency = NodeDependency(
        persisted.nodes[0].id, "new_node", "draft-only reference"
    )
    draft = replace(
        persisted,
        nodes=(*persisted.nodes, new_node),
        node_dependencies=(*persisted.node_dependencies, new_dependency),
    )

    class RecordingWriter:
        called = False

        def save_table(self, table_name, data):
            self.called = True

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)

    with pytest.raises(InvalidPersistedDeploymentModelError, match="Invalid dependency"):
        use_case.execute(
            SaveRelationshipTablesRequest("node_dependencies", draft, persisted)
        )

    assert not writer.called


@pytest.mark.parametrize(
    ("table_name", "draft_change"),
    [
        (
            "component_deployments",
            "component",
        ),
        (
            "manifestations",
            "artifact",
        ),
    ],
)
def test_selected_table_save_rejects_unsaved_component_or_artifact_reference(
    deployment_csvs: dict[str, Path], table_name: str, draft_change: str
) -> None:
    persisted = _reader(deployment_csvs).load()
    if draft_change == "component":
        added_component = DeploymentComponent(
            "draft_component", "Draft component", "service", "test"
        )
        draft = replace(
            persisted,
            components=(*persisted.components, added_component),
            component_deployments=(
                *persisted.component_deployments,
                ComponentDeployment(added_component.id, persisted.nodes[0].id),
            ),
        )
    else:
        added_artifact = DeploymentArtifact(
            "draft_artifact", "Draft artifact", persisted.nodes[0].id
        )
        draft = replace(
            persisted,
            artifacts=(*persisted.artifacts, added_artifact),
            manifestations=(
                *persisted.manifestations,
                Manifestation(added_artifact.id, persisted.components[0].id),
            ),
        )

    class RecordingWriter:
        called = False

        def save_table(self, table_name, data):
            self.called = True

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)
    with pytest.raises(InvalidPersistedDeploymentModelError):
        use_case.execute(SaveRelationshipTablesRequest(table_name, draft, persisted))
    assert not writer.called


@pytest.mark.parametrize("entity_type", ["component", "artifact"])
def test_selected_table_delete_rejected_while_persisted_relationship_references_entity(
    deployment_csvs: dict[str, Path], entity_type: str
) -> None:
    persisted = _reader(deployment_csvs).load()
    if entity_type == "component":
        component = persisted.components[0]
        persisted = replace(
            persisted,
            component_deployments=(
                *persisted.component_deployments,
                ComponentDeployment(component.id, persisted.nodes[0].id),
            ),
        )
        draft = replace(
            persisted,
            components=tuple(
                item for item in persisted.components if item.id != component.id
            ),
            component_deployments=tuple(
                item
                for item in persisted.component_deployments
                if item.component_id != component.id
            ),
            manifestations=tuple(
                item
                for item in persisted.manifestations
                if item.component_id != component.id
            ),
            component_dependencies=tuple(
                item
                for item in persisted.component_dependencies
                if component.id
                not in (item.source_component_id, item.target_component_id)
            ),
        )
        table_name = "components"
    else:
        artifact = persisted.artifacts[0]
        component = persisted.components[0]
        persisted = replace(
            persisted,
            manifestations=(Manifestation(artifact.id, component.id),),
        )
        draft = replace(
            persisted,
            artifacts=tuple(
                item for item in persisted.artifacts if item.id != artifact.id
            ),
            manifestations=tuple(
                item
                for item in persisted.manifestations
                if item.artifact_id != artifact.id
            ),
            node_dependencies=tuple(
                item
                for item in persisted.node_dependencies
                if artifact.id not in (item.source_id, item.target_id)
            ),
        )
        table_name = "artifacts"

    class RecordingWriter:
        called = False

        def save_table(self, table_name, data):
            self.called = True

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)
    with pytest.raises(InvalidPersistedDeploymentModelError):
        use_case.execute(SaveRelationshipTablesRequest(table_name, draft, persisted))
    assert not writer.called


def test_referenced_entity_first_save_order_updates_snapshot_and_preserves_other_tables(
    deployment_csvs: dict[str, Path],
) -> None:
    persisted = _reader(deployment_csvs).load()
    original_persisted = persisted
    new_node = DeploymentNode("new_node", "New node", "node")
    new_dependency = NodeDependency(
        persisted.nodes[0].id, "new_node", "ordered save"
    )
    draft = replace(
        persisted,
        nodes=(*persisted.nodes, new_node),
        node_dependencies=(*persisted.node_dependencies, new_dependency),
    )

    class RecordingWriter:
        calls = []

        def save_table(self, table_name, data):
            self.calls.append((table_name, data))

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)
    with pytest.raises(InvalidPersistedDeploymentModelError):
        use_case.execute(
            SaveRelationshipTablesRequest("node_dependencies", draft, persisted)
        )

    node_result = use_case.execute(
        SaveRelationshipTablesRequest("nodes", draft, persisted)
    )
    assert [node.id for node in node_result.persisted_deployment_data.nodes][-1] == (
        "new_node"
    )
    assert node_result.persisted_deployment_data.node_dependencies == (
        original_persisted.node_dependencies
    )
    assert persisted == original_persisted

    dependency_result = use_case.execute(
        SaveRelationshipTablesRequest(
            "node_dependencies", draft, node_result.persisted_deployment_data
        )
    )
    assert dependency_result.persisted_deployment_data.node_dependencies[-1] == (
        new_dependency
    )
    assert [name for name, _ in writer.calls] == ["nodes", "node_dependencies"]
    assert writer.calls[0][1].node_dependencies == original_persisted.node_dependencies


def test_deleting_referenced_node_is_rejected_until_dependent_table_is_saved(
    deployment_csvs: dict[str, Path],
) -> None:
    persisted = _reader(deployment_csvs).load()
    referenced_node_id = persisted.artifacts[0].deployed_to_node_id
    deleted_node_ids = {referenced_node_id}
    changed = True
    while changed:
        descendants = {
            node.id
            for node in persisted.nodes
            if node.parent_node_id in deleted_node_ids
        }
        changed = not descendants.issubset(deleted_node_ids)
        deleted_node_ids.update(descendants)
    deleted_artifact_ids = {
        artifact.id
        for artifact in persisted.artifacts
        if artifact.deployed_to_node_id in deleted_node_ids
    }
    draft = replace(
        persisted,
        nodes=tuple(node for node in persisted.nodes if node.id not in deleted_node_ids),
        artifacts=tuple(
            artifact
            for artifact in persisted.artifacts
            if artifact.id not in deleted_artifact_ids
        ),
        communication_paths=tuple(
            path
            for path in persisted.communication_paths
            if not deleted_node_ids.intersection(
                (path.source_node_id, path.target_node_id)
            )
        ),
        node_dependencies=tuple(
            dependency
            for dependency in persisted.node_dependencies
            if not (deleted_node_ids | deleted_artifact_ids).intersection(
                (dependency.source_id, dependency.target_id)
            )
        ),
        component_deployments=tuple(
            placement
            for placement in persisted.component_deployments
            if placement.node_id not in deleted_node_ids
        ),
        manifestations=tuple(
            relation
            for relation in persisted.manifestations
            if relation.artifact_id not in deleted_artifact_ids
        ),
    )

    class RecordingWriter:
        calls = []

        def save_table(self, table_name, data):
            self.calls.append(table_name)

    writer = RecordingWriter()
    use_case = SaveRelationshipTablesUseCase(writer=writer)
    with pytest.raises(InvalidPersistedDeploymentModelError):
        use_case.execute(SaveRelationshipTablesRequest("nodes", draft, persisted))

    current = persisted
    for table_name in (
        "node_dependencies",
        "manifestations",
        "component_deployments",
        "communication_paths",
        "artifacts",
    ):
        if getattr(current, table_name) != getattr(draft, table_name):
            result = use_case.execute(
                SaveRelationshipTablesRequest(table_name, draft, current)
            )
            current = result.persisted_deployment_data
    assert current.artifacts == draft.artifacts
    nodes_result = use_case.execute(
        SaveRelationshipTablesRequest(
            "nodes", draft, current
        )
    )
    assert not deleted_node_ids.intersection({
        node.id for node in nodes_result.persisted_deployment_data.nodes
    })
    changed_tables = [
        name
        for name in (
            "node_dependencies",
            "manifestations",
            "component_deployments",
            "communication_paths",
            "artifacts",
        )
        if getattr(persisted, name) != getattr(draft, name)
    ]
    assert writer.calls == [*changed_tables, "nodes"]


def test_writer_failure_does_not_return_or_advance_persisted_snapshot(
    deployment_csvs: dict[str, Path],
) -> None:
    persisted = _reader(deployment_csvs).load()
    draft = replace(persisted, nodes=(*persisted.nodes, DeploymentNode(
        "new_node", "New node", "node"
    )))

    class FailingWriter:
        def save_table(self, table_name, data):
            raise OSError("disk unavailable")

    use_case = SaveRelationshipTablesUseCase(writer=FailingWriter())
    with pytest.raises(OSError, match="disk unavailable"):
        use_case.execute(SaveRelationshipTablesRequest("nodes", draft, persisted))

    assert persisted.nodes == _reader(deployment_csvs).load().nodes


def test_generation_does_not_modify_source_csvs(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()
    edited_data = replace(
        data,
        nodes=(replace(data.nodes[0], name="Unsaved test edit"), *data.nodes[1:]),
    )
    before = _hashes(deployment_csvs)
    use_case = GenerateDeploymentPumlScriptUseCase(
        GenerateDeploymentPlantUmlService()
    )

    result = use_case.execute(
        DeploymentDiagramRequest(deployment_data=edited_data)
    )

    assert '"Unsaved test edit"' in result.plan_uml_script
    assert _hashes(deployment_csvs) == before


def test_deployment_generation_returns_source_and_png_bytes(
    deployment_csvs: dict[str, Path],
) -> None:
    data = _reader(deployment_csvs).load()

    class RecordingRenderer:
        received_source = ""

        def render(self, source: str) -> bytes:
            self.received_source = source
            return b"generated-png-bytes"

    renderer = RecordingRenderer()
    use_case = GenerateDeploymentDiagramUseCase(
        plantuml_generator=GenerateDeploymentPlantUmlService(),
        renderer=renderer,
    )
    result = use_case.execute(DeploymentDiagramRequest(data))

    assert result.plan_uml_script.startswith("@startuml")
    assert result.png_bytes == b"generated-png-bytes"
    assert renderer.received_source == result.plan_uml_script


def test_deployment_configuration_resolves_repository_resources() -> None:
    config = load_app_config(REPOSITORY_ROOT)
    settings = load_application_settings(project_root=REPOSITORY_ROOT)

    assert config.nodes_csv_path == REPOSITORY_ROOT / "data" / "deployment" / "nodes.csv"
    assert settings.plantuml.jar_path == (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    )


def test_plantuml_renderer_returns_png_bytes() -> None:
    if shutil.which("java") is None:
        pytest.skip("Java is required for the PlantUML PNG renderer.")

    settings = load_application_settings(project_root=REPOSITORY_ROOT)
    png_bytes = PlantUmlPngRenderer(
        plantuml_jar_path=settings.plantuml.jar_path,
    ).render("@startuml\nAlice -> Bob: temporary verification\n@enduml\n")

    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.skipif(
    shutil.which("java") is None
    or not (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    ).is_file(),
    reason="Java and the configured PlantUML JAR are required for actual generation.",
)
def test_actual_deployment_generation_returns_png_bytes(
    deployment_csvs: dict[str, Path],
) -> None:
    settings = load_application_settings(project_root=REPOSITORY_ROOT)
    data = _reader(deployment_csvs).load()
    use_case = GenerateDeploymentDiagramUseCase(
        plantuml_generator=GenerateDeploymentPlantUmlService(),
        renderer=PlantUmlPngRenderer(
            plantuml_jar_path=settings.plantuml.jar_path
        ),
    )

    result = use_case.execute(DeploymentDiagramRequest(data))

    assert result.plan_uml_script.startswith("@startuml")
    assert result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
