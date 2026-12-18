import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ACTIVITY = ROOT / "src" / "uml_diagrams" / "diagrams" / "activity"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_activity_domain_and_generator_have_clean_dependency_boundaries() -> None:
    domain_files = list((ACTIVITY / "domain").glob("*.py"))
    for path in domain_files:
        imports = _imports(path)
        assert not any(
            name.startswith(("streamlit", "pandas", "uml_diagrams.infrastructure",
                             "uml_diagrams.diagrams.deployment",
                             "uml_diagrams.diagrams.component"))
            for name in imports
        ), path

    for path in (ACTIVITY / "application").rglob("*.py"):
        imports = _imports(path)
        assert not any(
            name.startswith(("streamlit", "pandas", "uml_diagrams.infrastructure",
                             "uml_diagrams.diagrams.deployment",
                             "uml_diagrams.diagrams.component"))
            for name in imports
        ), path


def test_activity_feature_keeps_persistence_infrastructure_separate_from_application() -> None:
    modules = {path.relative_to(ACTIVITY).as_posix() for path in ACTIVITY.rglob("*.py")}
    assert "gui/streamlit/render_activity_page.py" in modules
    assert "gui/streamlit/activity_table_mapper.py" in modules
    assert "application/services/plantuml_generator.py" in modules
    assert "infrastructure/persistence/csv_activity_reader.py" in modules
    assert "infrastructure/persistence/csv_activity_writer.py" in modules

    for path in (ACTIVITY / "application").rglob("*.py"):
        imports = _imports(path)
        assert not any(
            name.startswith(("uml_diagrams.diagrams.activity.infrastructure", "pathlib", "pandas", "streamlit"))
            for name in imports
        ), path

    for path in (ACTIVITY / "infrastructure").rglob("*.py"):
        imports = _imports(path)
        assert not any(
            name.startswith(("streamlit", "pandas", "uml_diagrams.diagrams.deployment",
                             "uml_diagrams.diagrams.component"))
            for name in imports
        ), path


def test_activity_controller_and_generation_use_case_use_ports_not_adapters() -> None:
    controller = ACTIVITY / "interface_adapters" / "activity_controller.py"
    use_case = ACTIVITY / "application" / "use_cases" / "generate_activity_diagram_use_case.py"
    assert "uml_diagrams.application.ports.plantuml_renderer" in _imports(use_case)
    for path in (controller, use_case):
        imports = _imports(path)
        assert not any(
            name.startswith((
                "uml_diagrams.infrastructure",
                "streamlit",
                "pandas",
                "uml_diagrams.diagrams.deployment",
                "uml_diagrams.diagrams.component",
            ))
            for name in imports
        ), path
    assert "uml_diagrams.diagrams.activity.infrastructure" not in _imports(controller)

