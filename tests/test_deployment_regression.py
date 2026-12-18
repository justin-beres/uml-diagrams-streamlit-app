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
    DeploymentDiagramRequest,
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
    SaveRelationshipTablesUseCase,
)
from uml_diagrams.diagrams.deployment.infrastructure.services.read_csv_files import DeploymentCsvReader
from uml_diagrams.diagrams.deployment.infrastructure.services.write_csv_files import DeploymentCsvWriter
from uml_diagrams.diagrams.deployment.infrastructure.config.app_config_loader import (
    load_app_config,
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
def deployment_csvs(tmp_path: Path) -> dict[str, Path]:
    copied_paths: dict[str, Path] = {}
    source_directory = REPOSITORY_ROOT / "data" / "deployment"
    for table_name, filename in TABLE_FILENAMES.items():
        destination = tmp_path / filename
        shutil.copy2(source_directory / filename, destination)
        copied_paths[table_name] = destination
    return copied_paths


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
            table_name="nodes",
            data=replace(data, nodes=(invalid_node, *data.nodes[1:])),
        )

    assert writer.called is False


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

    assert config.nodes_csv_path == REPOSITORY_ROOT / "data" / "deployment" / "nodes.csv"
    assert config.jar_file == (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    )


def test_plantuml_renderer_returns_png_bytes() -> None:
    if shutil.which("java") is None:
        pytest.skip("Java is required for the PlantUML PNG renderer.")

    config = load_app_config(REPOSITORY_ROOT)
    png_bytes = PlantUmlPngRenderer(
        plantuml_jar_path=config.jar_file,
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
    config = load_app_config(REPOSITORY_ROOT)
    data = _reader(deployment_csvs).load()
    use_case = GenerateDeploymentDiagramUseCase(
        plantuml_generator=GenerateDeploymentPlantUmlService(),
        renderer=PlantUmlPngRenderer(plantuml_jar_path=config.jar_file),
    )

    result = use_case.execute(DeploymentDiagramRequest(data))

    assert result.plan_uml_script.startswith("@startuml")
    assert result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
