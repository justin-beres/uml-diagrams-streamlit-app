from __future__ import annotations

import ast
from pathlib import Path

from uml_diagrams.diagrams.component.gui.streamlit.table_definitions import (
    COMPONENT_TABLE_COLUMNS as COMPONENT_PRESENTATION_COLUMNS,
)
from uml_diagrams.diagrams.component.infrastructure.persistence.csv_schemas import (
    COMPONENT_TABLE_COLUMNS as COMPONENT_CSV_COLUMNS,
)
from uml_diagrams.diagrams.activity.gui.streamlit.table_definitions import (
    ACTIVITY_TABLE_COLUMNS as ACTIVITY_PRESENTATION_COLUMNS,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_schemas import (
    ACTIVITY_TABLE_COLUMNS as ACTIVITY_CSV_COLUMNS,
)
from uml_diagrams.diagrams.deployment.gui.streamlit.table_definitions import (
    ArtifactsTableColumns,
    CommunicationPathsTableColumns,
    ComponentDependenciesTableColumns,
    ComponentDeploymentsTableColumns,
    ComponentsTableColumns,
    ManifestationsTableColumns,
    NodeDependenciesTableColumns,
    NodesTableColumns,
)
from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    ComponentDependenciesRawColumns,
    ComponentDeploymentsRawColumns,
    ComponentsRawColumns,
    ManifestationsRawColumns,
    NodeDependenciesRawColumns,
    NodesRawColumns,
)


ROOT = Path(__file__).resolve().parents[1]


def test_feature_presentation_modules_do_not_import_infrastructure() -> None:
    presentation_roots = (
        ROOT / "src/uml_diagrams/diagrams/deployment/gui",
        ROOT / "src/uml_diagrams/diagrams/component/gui",
        ROOT / "src/uml_diagrams/diagrams/activity/gui",
    )
    offenders: list[str] = []
    for presentation_root in presentation_roots:
        for path in presentation_root.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if ".infrastructure" in module:
                        offenders.append(f"{path.relative_to(ROOT)}: {module}")
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if ".infrastructure" in alias.name:
                            offenders.append(
                                f"{path.relative_to(ROOT)}: {alias.name}"
                            )
    assert offenders == []


def test_presentation_columns_match_existing_persistence_headers() -> None:
    assert COMPONENT_PRESENTATION_COLUMNS == COMPONENT_CSV_COLUMNS
    assert {
        next(kind for kind in ACTIVITY_CSV_COLUMNS if kind.value == table):
        columns
        for table, columns in ACTIVITY_PRESENTATION_COLUMNS.items()
    } == ACTIVITY_CSV_COLUMNS
    for presentation, persistence in (
        (ArtifactsTableColumns, ArtifactsRawColumns),
        (CommunicationPathsTableColumns, CommunicationPathsRawColumns),
        (ComponentDependenciesTableColumns, ComponentDependenciesRawColumns),
        (ComponentDeploymentsTableColumns, ComponentDeploymentsRawColumns),
        (ComponentsTableColumns, ComponentsRawColumns),
        (ManifestationsTableColumns, ManifestationsRawColumns),
        (NodeDependenciesTableColumns, NodeDependenciesRawColumns),
        (NodesTableColumns, NodesRawColumns),
    ):
        assert presentation.ORDER == persistence.ORDER
