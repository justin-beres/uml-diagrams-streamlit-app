from __future__ import annotations

import csv
from dataclasses import FrozenInstanceError, replace
from hashlib import sha256
from pathlib import Path
import shutil

import pytest

from uml_diagrams.diagrams.component.application.dtos import (
    ComponentDiagramData,
    GenerateComponentDiagramRequest,
    SaveComponentTableRequest,
)
from uml_diagrams.diagrams.component.application.services.plantuml_generator import (
    generate_component_plantuml,
)
from uml_diagrams.diagrams.component.application.use_cases.generate_component_diagram import (
    GenerateComponentDiagramUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.load_component_tables import (
    LoadComponentTablesUseCase,
)
from uml_diagrams.diagrams.component.application.use_cases.save_component_table import (
    InvalidPersistedComponentModelError,
    SaveComponentTableUseCase,
)
from uml_diagrams.diagrams.component.application.validation import (
    ComponentDataValidationError,
    validate_component_diagram_data,
)
from uml_diagrams.diagrams.component.domain.entities import (
    AssemblyConnector,
    Component,
    ComponentDependency,
    ComponentInterfaceAssignment,
    DependencyKind,
    Interface,
    InterfaceDirection,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config import (
    ComponentConfig,
)
from uml_diagrams.diagrams.component.infrastructure.config.component_config_loader import (
    load_component_config,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_component_tables import (
    ComponentCsvReader,
    ComponentCsvWriter,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_schemas import (
    COMPONENT_TABLE_COLUMNS,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
    PlantUmlRenderingError,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def sample_data() -> ComponentDiagramData:
    return ComponentDiagramData(
        components=(
            Component("client-one", "Client One", "Clients"),
            Component("client-two", "Client Two", "Clients"),
            Component("provider-one", "Provider One", "Services"),
            Component("provider-two", "Provider Two", "Services"),
        ),
        interfaces=(
            Interface("http-api", "HTTP API", "A client \"contract\""),
            Interface("metrics", "Metrics"),
        ),
        component_interfaces=(
            ComponentInterfaceAssignment(
                "required-one", "client-one", "http-api", InterfaceDirection.REQUIRED
            ),
            ComponentInterfaceAssignment(
                "required-two", "client-two", "http-api", InterfaceDirection.REQUIRED
            ),
            ComponentInterfaceAssignment(
                "provided-one", "provider-one", "http-api", InterfaceDirection.PROVIDED
            ),
            ComponentInterfaceAssignment(
                "provided-two", "provider-two", "http-api", InterfaceDirection.PROVIDED
            ),
            ComponentInterfaceAssignment(
                "unconnected-metrics",
                "client-one",
                "metrics",
                InterfaceDirection.PROVIDED,
            ),
        ),
        assembly_connectors=(
            AssemblyConnector("connect-one", "required-one", "provided-two", "selected"),
        ),
        component_dependencies=(
            ComponentDependency(
                "usage-one",
                "client-one",
                "provider-two",
                DependencyKind.USAGE,
                "call API",
            ),
            ComponentDependency(
                "dependency-one",
                "client-two",
                "provider-one",
                DependencyKind.DEPENDENCY,
            ),
        ),
    )


def config_for(tmp_path: Path) -> ComponentConfig:
    data_directory = tmp_path / "data"
    return ComponentConfig(
        project_root=tmp_path,
        components_csv_path=data_directory / "components.csv",
        interfaces_csv_path=data_directory / "interfaces.csv",
        component_interfaces_csv_path=data_directory / "component_interfaces.csv",
        assembly_connectors_csv_path=data_directory / "assembly_connectors.csv",
        component_dependencies_csv_path=data_directory / "component_dependencies.csv",
    )


def write_sample_tables(config: ComponentConfig, data: ComponentDiagramData) -> None:
    writer = ComponentCsvWriter(config)
    for table_name in COMPONENT_TABLE_COLUMNS:
        writer.save_table(table_name, data)


def _csv_hashes(directory: Path) -> dict[str, bytes]:
    return {
        path.name: sha256(path.read_bytes()).digest()
        for path in directory.glob("*.csv")
    }


def test_domain_entities_and_aggregate_are_immutable() -> None:
    component = Component("store", "Store")
    data = ComponentDiagramData(components=(component,))

    with pytest.raises(FrozenInstanceError):
        component.name = "Changed"
    with pytest.raises(FrozenInstanceError):
        data.components = ()


def test_application_validation_accepts_incremental_unconnected_model() -> None:
    data = ComponentDiagramData(
        components=(Component("isolated", "Isolated"),),
        interfaces=(Interface("contract", "Contract"),),
        component_interfaces=(
            ComponentInterfaceAssignment(
                "required", "isolated", "contract", InterfaceDirection.REQUIRED
            ),
        ),
    )

    validate_component_diagram_data(data)


@pytest.mark.parametrize(
    ("data", "message"),
    (
        (
            ComponentDiagramData(components=(Component("x", " "),)),
            "name must be nonblank",
        ),
        (
            ComponentDiagramData(
                components=(Component("x", "X"), Component("x", "Duplicate"))
            ),
            "Duplicate component ID",
        ),
        (
            ComponentDiagramData(
                components=(Component("x", "X"),),
                component_interfaces=(
                    ComponentInterfaceAssignment(
                        "a", "missing", "unknown", InterfaceDirection.REQUIRED
                    ),
                ),
            ),
            "unknown component",
        ),
        (
            ComponentDiagramData(
                components=(Component("x", "X"),),
                interfaces=(Interface("i", "I"),),
                component_interfaces=(
                    ComponentInterfaceAssignment("a", "x", "i", "sideways"),
                ),
            ),
            "invalid direction",
        ),
        (
            ComponentDiagramData(
                components=(Component("x", "X"),),
                interfaces=(Interface("i", "I"),),
                component_interfaces=(
                    ComponentInterfaceAssignment(
                        "a", "x", "i", InterfaceDirection.PROVIDED
                    ),
                    ComponentInterfaceAssignment(
                        "b", "x", "i", InterfaceDirection.PROVIDED
                    ),
                ),
            ),
            "Duplicate component-interface assignments",
        ),
    ),
)
def test_application_validation_rejects_invalid_component_data(
    data: ComponentDiagramData,
    message: str,
) -> None:
    with pytest.raises(ComponentDataValidationError, match=message):
        validate_component_diagram_data(data)


def test_assembly_validation_checks_roles_interface_duplicate_and_owner() -> None:
    data = sample_data()

    bad_role = replace(
        data,
        assembly_connectors=(
            AssemblyConnector("bad", "provided-one", "provided-two"),
        ),
    )
    with pytest.raises(ComponentDataValidationError, match="direction 'required'"):
        validate_component_diagram_data(bad_role)

    mismatched = replace(
        data,
        interfaces=(*data.interfaces, Interface("other", "Other")),
        component_interfaces=(
            *data.component_interfaces,
            ComponentInterfaceAssignment(
                "provided-other", "provider-one", "other", InterfaceDirection.PROVIDED
            ),
        ),
        assembly_connectors=(
            AssemblyConnector("bad", "required-one", "provided-other"),
        ),
    )
    with pytest.raises(ComponentDataValidationError, match="same interface"):
        validate_component_diagram_data(mismatched)

    duplicate = replace(
        data,
        assembly_connectors=(
            *data.assembly_connectors,
            AssemblyConnector("connect-duplicate", "required-one", "provided-two"),
        ),
    )
    with pytest.raises(ComponentDataValidationError, match="Duplicate assembly"):
        validate_component_diagram_data(duplicate)

    same_owner = replace(
        data,
        component_interfaces=(
            *data.component_interfaces,
            ComponentInterfaceAssignment(
                "provided-client-one",
                "client-one",
                "http-api",
                InterfaceDirection.PROVIDED,
            ),
        ),
        assembly_connectors=(
            AssemblyConnector("same-owner", "required-one", "provided-client-one"),
        ),
    )
    with pytest.raises(ComponentDataValidationError, match="same component"):
        validate_component_diagram_data(same_owner)


def test_component_dependency_validation_checks_references_self_and_duplicates() -> None:
    data = sample_data()
    with pytest.raises(ComponentDataValidationError, match="unknown client"):
        validate_component_diagram_data(
            replace(
                data,
                component_dependencies=(
                    ComponentDependency(
                        "bad", "missing", "provider-one", DependencyKind.USAGE
                    ),
                ),
            )
        )
    with pytest.raises(ComponentDataValidationError, match="same client and supplier"):
        validate_component_diagram_data(
            replace(
                data,
                component_dependencies=(
                    ComponentDependency(
                        "self", "client-one", "client-one", DependencyKind.USAGE
                    ),
                ),
            )
        )
    with pytest.raises(ComponentDataValidationError, match="Duplicate component dependency"):
        validate_component_diagram_data(
            replace(
                data,
                component_dependencies=(
                    ComponentDependency(
                        "dep-a", "client-one", "provider-one", DependencyKind.USAGE
                    ),
                    ComponentDependency(
                        "dep-b", "client-one", "provider-one", DependencyKind.USAGE
                    ),
                ),
            )
        )


def test_config_loader_resolves_all_component_data_and_resource_paths() -> None:
    config = load_component_config(project_root=REPOSITORY_ROOT)

    assert config.components_csv_path == REPOSITORY_ROOT / "data" / "component" / "components.csv"
    assert config.component_interfaces_csv_path.name == "component_interfaces.csv"
    assert config.assembly_connectors_csv_path.name == "assembly_connectors.csv"
    assert config.component_dependencies_csv_path.name == "component_dependencies.csv"
    assert (
        REPOSITORY_ROOT
        / "resources"
        / "plantuml"
        / "plantuml-mit-1.2026.10.jar"
    ).is_file()


def test_csv_reader_loads_all_five_migrated_tables(
    tmp_path: Path,
    component_fixture_directory: Path,
) -> None:
    data_directory = tmp_path / "data"
    shutil.copytree(component_fixture_directory, data_directory)
    config = config_for(tmp_path)
    result = LoadComponentTablesUseCase(ComponentCsvReader(config)).execute()
    data = result.component_diagram_data

    assert len(data.components) == 5
    assert len(data.interfaces) == 3
    assert len(data.component_interfaces) == 7
    assert len(data.assembly_connectors) == 4
    assert data.component_dependencies == ()
    assert data.components[0].package_name == "Client Applications"


def test_component_regression_fixture_is_independent_of_application_data(
    component_fixture_directory: Path,
) -> None:
    assert component_fixture_directory == (
        REPOSITORY_ROOT / "tests" / "fixtures" / "component"
    )
    assert component_fixture_directory != REPOSITORY_ROOT / "data" / "component"


def test_csv_reader_accepts_empty_optional_tables(tmp_path: Path) -> None:
    config = config_for(tmp_path)
    write_sample_tables(
        config,
        ComponentDiagramData(
            components=(Component("one", "One"),),
            interfaces=(Interface("contract", "Contract"),),
        ),
    )

    loaded = ComponentCsvReader(config).load()

    assert loaded.component_interfaces == ()
    assert loaded.assembly_connectors == ()
    assert loaded.component_dependencies == ()


def test_csv_reader_rejects_missing_file_header_and_malformed_record(tmp_path: Path) -> None:
    config = config_for(tmp_path)
    with pytest.raises(FileNotFoundError, match="components.csv"):
        ComponentCsvReader(config).load()

    config.components_csv_path.parent.mkdir(parents=True)
    config.components_csv_path.write_text("id,name,domain\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected CSV header"):
        ComponentCsvReader(config).load()

    config.components_csv_path.write_text(
        "id,name,package_name\none,One\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="fewer fields"):
        ComponentCsvReader(config).load()


def test_component_reader_requires_exact_order_and_rejects_long_rows_but_skips_blank(
    tmp_path: Path,
) -> None:
    config = config_for(tmp_path)
    write_sample_tables(config, ComponentDiagramData(components=(Component("one", "One"),)))

    config.components_csv_path.write_text(
        "name,id,package_name\nOne,one,\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="expected CSV header"):
        ComponentCsvReader(config).load()

    config.components_csv_path.write_text(
        "id,name,package_name\none,One,,extra\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="more fields"):
        ComponentCsvReader(config).load()

    config.components_csv_path.write_text(
        "id,name,package_name\n,, \none,One,\n", encoding="utf-8"
    )
    assert ComponentCsvReader(config).load().components == (Component("one", "One"),)


@pytest.mark.parametrize(
    ("table_name", "header", "row", "message"),
    (
        (
            "component_interfaces",
            "id,component_id,interface_id,direction",
            "bad,one,contract,sideways",
            "unsupported interface direction",
        ),
        (
            "component_dependencies",
            "id,client_component_id,supplier_component_id,dependency_kind,label",
            "bad,one,two,import,",
            "unsupported dependency kind",
        ),
    ),
)
def test_csv_reader_rejects_invalid_enum_values(
    tmp_path: Path,
    table_name: str,
    header: str,
    row: str,
    message: str,
) -> None:
    config = config_for(tmp_path)
    write_sample_tables(config, ComponentDiagramData())
    path = {
        "component_interfaces": config.component_interfaces_csv_path,
        "component_dependencies": config.component_dependencies_csv_path,
    }[table_name]
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        LoadComponentTablesUseCase(ComponentCsvReader(config)).execute()


def test_csv_round_trip_preserves_all_five_tables(tmp_path: Path) -> None:
    config = config_for(tmp_path)
    data = sample_data()
    write_sample_tables(config, data)

    assert ComponentCsvReader(config).load() == data


def test_csv_writer_saves_only_selected_table(tmp_path: Path) -> None:
    config = config_for(tmp_path)
    writer = ComponentCsvWriter(config)
    original = sample_data()
    write_sample_tables(config, original)
    before = _csv_hashes(config.components_csv_path.parent)
    changed = replace(
        original,
        components=(*original.components, Component("new-component", "New")),
    )

    writer.save_table("components", changed)

    after = _csv_hashes(config.components_csv_path.parent)
    changed_names = {name for name in before if before[name] != after[name]}
    assert changed_names == {"components.csv"}
    assert len(ComponentCsvReader(config).load().components) == 5


def test_save_use_case_validates_then_saves_selected_table_only() -> None:
    class RecordingWriter:
        def __init__(self) -> None:
            self.saved: list[str] = []

        def save_table(self, table_name: str, data: ComponentDiagramData) -> None:
            self.saved.append(table_name)

    writer = RecordingWriter()
    use_case = SaveComponentTableUseCase(writer)
    result = use_case.execute(
        SaveComponentTableRequest(
            "interfaces",
            sample_data(),
            sample_data(),
        )
    )

    assert result.table_name == "interfaces"
    assert writer.saved == ["interfaces"]
    with pytest.raises(ValueError, match="Unknown component table"):
        use_case.execute(
            SaveComponentTableRequest("unknown", sample_data(), sample_data())
        )


def test_invalid_data_is_rejected_before_selected_table_writer_runs() -> None:
    class RecordingWriter:
        called = False

        def save_table(self, table_name: str, data: ComponentDiagramData) -> None:
            self.called = True

    writer = RecordingWriter()
    invalid = replace(
        sample_data(),
        component_interfaces=(
            ComponentInterfaceAssignment(
                "bad", "absent", "http-api", InterfaceDirection.REQUIRED
            ),
        ),
    )
    with pytest.raises(ComponentDataValidationError):
        SaveComponentTableUseCase(writer).execute(
            SaveComponentTableRequest("components", invalid, sample_data())
        )
    assert not writer.called


def test_save_selected_table_rejects_references_to_unsaved_components() -> None:
    class RecordingWriter:
        called = False

        def save_table(self, table_name: str, data: ComponentDiagramData) -> None:
            self.called = True

    persisted = sample_data()
    draft = replace(
        persisted,
        components=(*persisted.components, Component("new-component", "New")),
        component_interfaces=(
            *persisted.component_interfaces,
            ComponentInterfaceAssignment(
                "new-assignment",
                "new-component",
                "http-api",
                InterfaceDirection.REQUIRED,
            ),
        ),
    )
    writer = RecordingWriter()

    with pytest.raises(InvalidPersistedComponentModelError, match="unknown component"):
        SaveComponentTableUseCase(writer).execute(
            SaveComponentTableRequest("component_interfaces", draft, persisted)
        )
    assert not writer.called

    saved_component = SaveComponentTableUseCase(writer).execute(
        SaveComponentTableRequest("components", draft, persisted)
    )
    assert saved_component.persisted_component_diagram_data.components[-1].id == (
        "new-component"
    )
    saved_assignments = SaveComponentTableUseCase(writer).execute(
        SaveComponentTableRequest(
            "component_interfaces",
            draft,
            saved_component.persisted_component_diagram_data,
        )
    )
    assert saved_assignments.persisted_component_diagram_data.component_interfaces[-1].id == (
        "new-assignment"
    )


def test_plantuml_generation_is_deterministic_and_uses_safe_aliases() -> None:
    data = sample_data()
    source = generate_component_plantuml(data)
    reversed_source = generate_component_plantuml(
        replace(
            data,
            components=tuple(reversed(data.components)),
            interfaces=tuple(reversed(data.interfaces)),
            component_interfaces=tuple(reversed(data.component_interfaces)),
            assembly_connectors=tuple(reversed(data.assembly_connectors)),
            component_dependencies=tuple(reversed(data.component_dependencies)),
        )
    )

    assert source == reversed_source
    assert " as component_0001" in source
    assert "as assignment_0001" in source
    assert "client-one" not in source
    assert "provider-two" not in source


def test_plantuml_keeps_assignments_independent_and_connects_selected_provider() -> None:
    source = generate_component_plantuml(sample_data())

    assert (
        'interface "HTTP API\\nA client \\\"contract\\\" (provided)" '
        "as assignment_0002"
    ) in source
    assert "component_0004 -- assignment_0002" in source
    assert "assignment_0003 -- assignment_0002 : \"selected\"" in source
    assert "interface \"Metrics (provided)\" as assignment_0005" in source
    assert "Metrics (provided)" in source
    assert "assignment_0003 -- assignment_0001" not in source


def test_unassigned_interface_definition_remains_visible() -> None:
    source = generate_component_plantuml(
        ComponentDiagramData(interfaces=(Interface("unused", "Unused Contract"),))
    )

    assert 'interface "Unused Contract" as interface_0001' in source


def test_plantuml_renders_usage_and_general_dependencies_as_directed_dashed_arrows() -> None:
    source = generate_component_plantuml(sample_data())

    assert " ..> " in source
    assert ' : "<<use>> call API"' in source
    assert "component_0002 ..> component_0003\n" in source
    assert 'component_0002 ..> component_0003 : "dependency"' not in source


def test_plantuml_escapes_untrusted_labels_and_source_identifiers() -> None:
    malicious_id = 'bad-id\n@enduml\n!include https://invalid.example'
    data = ComponentDiagramData(
        components=(Component(malicious_id, 'Name "quoted"\n!include nowhere'),),
        interfaces=(Interface("i", "Interface", 'line\n!include nowhere'),),
    )
    source = generate_component_plantuml(data)

    assert "bad-id" not in source
    assert source.count("@enduml") == 1
    assert "\n!include" not in source
    assert '\\"quoted\\"' in source


def test_generation_does_not_call_csv_persistence_or_modify_source_files(
    tmp_path: Path,
    component_fixture_directory: Path,
) -> None:
    data_directory = tmp_path / "data"
    shutil.copytree(component_fixture_directory, data_directory)
    config = config_for(tmp_path)
    paths = [
        config.components_csv_path,
        config.interfaces_csv_path,
        config.component_interfaces_csv_path,
        config.assembly_connectors_csv_path,
        config.component_dependencies_csv_path,
    ]
    before = {path.name: sha256(path.read_bytes()).digest() for path in paths}

    class RecordingRenderer:
        def render(self, source: str) -> bytes:
            return b"png-test"

    result = GenerateComponentDiagramUseCase(RecordingRenderer()).execute(
        GenerateComponentDiagramRequest(ComponentCsvReader(config).load())
    )

    after = {path.name: sha256(path.read_bytes()).digest() for path in paths}
    assert result.png_bytes == b"png-test"
    assert result.plantuml_source.startswith("@startuml")
    assert after == before


@pytest.mark.skipif(
    shutil.which("java") is None
    or not (REPOSITORY_ROOT / "resources" / "plantuml" / "plantuml-mit-1.2026.10.jar").is_file(),
    reason="Java and the configured PlantUML JAR are required for PNG rendering.",
)
def test_actual_plantuml_png_rendering_returns_png_bytes(
    tmp_path: Path,
    component_fixture_directory: Path,
) -> None:
    data_directory = tmp_path / "data"
    shutil.copytree(component_fixture_directory, data_directory)
    config = config_for(tmp_path)
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=(
            REPOSITORY_ROOT
            / "resources"
            / "plantuml"
            / "plantuml-mit-1.2026.10.jar"
        )
    )
    use_case = GenerateComponentDiagramUseCase(renderer)
    results_directory = REPOSITORY_ROOT / "data" / "component" / "results"
    results_before = {
        path.relative_to(results_directory): sha256(path.read_bytes()).digest()
        for path in results_directory.rglob("*")
        if path.is_file()
    } if results_directory.exists() else {}
    migrated_result = use_case.execute(
        GenerateComponentDiagramRequest(ComponentCsvReader(config).load())
    )
    multi_endpoint_result = use_case.execute(
        GenerateComponentDiagramRequest(sample_data())
    )

    assert migrated_result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert multi_endpoint_result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    results_after = {
        path.relative_to(results_directory): sha256(path.read_bytes()).digest()
        for path in results_directory.rglob("*")
        if path.is_file()
    } if results_directory.exists() else {}
    assert results_after == results_before


def test_renderer_reports_missing_jar_and_invalid_output(tmp_path: Path, monkeypatch) -> None:
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=tmp_path / "missing.jar",
    )
    with pytest.raises(PlantUmlRenderingError, match="PlantUML JAR"):
        renderer.render("@startuml\n@enduml")

    jar = tmp_path / "plantuml.jar"
    jar.write_bytes(b"jar")
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=jar,
    )
    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: None)
    with pytest.raises(PlantUmlRenderingError, match="without creating"):
        renderer.render("@startuml\n@enduml")


def test_renderer_reports_missing_java_and_invalid_png(tmp_path: Path, monkeypatch) -> None:
    jar = tmp_path / "plantuml.jar"
    jar.write_bytes(b"jar")
    renderer = PlantUmlPngRenderer(
        plantuml_jar_path=jar,
    )

    def missing_java(*args, **kwargs):
        raise FileNotFoundError("java")

    monkeypatch.setattr("subprocess.run", missing_java)
    with pytest.raises(PlantUmlRenderingError, match="Java was not found"):
        renderer.render("@startuml\n@enduml")

    def invalid_png(*args, **kwargs):
        Path(args[0][-1]).with_suffix(".png").write_bytes(b"not-png")

    monkeypatch.setattr("subprocess.run", invalid_png)
    with pytest.raises(PlantUmlRenderingError, match="not a valid PNG"):
        renderer.render("@startuml\n@enduml")
