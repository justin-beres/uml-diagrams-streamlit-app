# src/infrastructure/write_table.py

from pathlib import Path
from collections.abc import Iterable, Sequence

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    CommunicationPath,
    ComponentDeployment,
    DeploymentArtifact,
    DeploymentComponent,
    DeploymentData,
    DeploymentNode,
    Manifestation,
    NodeDependency,
    ComponentDependency
)

from uml_diagrams.diagrams.deployment.infrastructure.persistence.deployment_diagram_schema import (
    ArtifactsRawColumns,
    CommunicationPathsRawColumns,
    ComponentDeploymentsRawColumns,
    ComponentsRawColumns,
    ManifestationsRawColumns,
    NodesRawColumns,
    NodeDependenciesRawColumns,
    ComponentDependenciesRawColumns,
)


def _markdown_cell(value: object) -> str:
    return (str(value or "")
            .replace("|", r"\|")
            .replace("\n", "<br>"))


def _render_table(
        *,
        headers: tuple[str, ...] | Sequence[str],
        rows: Iterable[tuple[object, ...]],
) -> str:
    lines = [
        "",
        "| " + " | ".join(_markdown_cell(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]

    lines.extend(
        "| " + " | ".join(_markdown_cell(value) for value in row) + " |"
        for row in rows
    )

    return "\n".join(lines)


def _normalize_inline_code_for_markdown(value: str) -> str:
    return f"`{value}`"


def _normalize_column_headers(
        headers: Sequence[str],
) -> tuple[str, ...]:
    return tuple(
        header.title()
        .replace("_", " ")
        .replace("Id", "ID")
        .replace("To", "to")
        for header in headers
    )


def _normalize_return_string(
        title,
        sections
):
    return f'####  {title}\n\n' + "" + "\n\n".join(sections) + f'{"<br><br>"}'


def _build_markdown_table_nodes(
        rows: Sequence[DeploymentNode],
        col_headers: Sequence[str],
) -> str:
    title = "Nodes"

    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.id),
                    row.name,
                    row.kind,
                    _normalize_inline_code_for_markdown(row.parent_node_id) or "---",
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_artifacts(
        rows: Sequence[DeploymentArtifact],
        col_headers: Sequence[str],
) -> str:
    title = "Artifacts"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.id),
                    row.name,
                    _normalize_inline_code_for_markdown(row.deployed_to_node_id),
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_manifest(
        rows: Sequence[Manifestation],
        col_headers: Sequence[str],
) -> str:
    title = "Manifestations"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.artifact_id),
                    _normalize_inline_code_for_markdown(row.component_id),
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_components(
        rows: Sequence[DeploymentComponent],
        col_headers: Sequence[str],
) -> str:
    title = "Components"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    row.type,
                    _normalize_inline_code_for_markdown(row.id),
                    row.name,
                    row.domain
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_comp_deploy(
        rows: Sequence[ComponentDeployment],
        col_headers: Sequence[str],
) -> str:
    title = "Component Deployments"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.component_id),
                    _normalize_inline_code_for_markdown(row.node_id),
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_comm_paths(
        rows: Sequence[CommunicationPath],
        col_headers: Sequence[str],
) -> str:
    title = "Communication Paths"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.source_node_id),
                    _normalize_inline_code_for_markdown(row.target_node_id),
                    row.protocol
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_node_dependencies(
        rows: Sequence[NodeDependency],
        col_headers: Sequence[str],
) -> str:
    title = "Node Dependencies"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.source_id),
                    _normalize_inline_code_for_markdown(row.target_id),
                    row.label
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


def _build_markdown_table_component_dependencies(
        rows: Sequence[ComponentDependency],
        col_headers: Sequence[str],
) -> str:
    title = "Component Dependencies"
    sections = [
        _render_table(
            headers=_normalize_column_headers(col_headers),
            rows=(
                (
                    _normalize_inline_code_for_markdown(row.source_component_id),
                    _normalize_inline_code_for_markdown(row.target_component_id),
                    row.relationship,
                    row.label
                )
                for row in rows
            ),
        ),
    ]

    return _normalize_return_string(title, sections)


class MarkdownTableWriter:
    def __init__(
            self,
            output_path: Path,
            csv_data: DeploymentData,
    ):
        self._data = csv_data
        self._out_path: Path = output_path

    def write_file(self):
        a: str = _build_markdown_table_artifacts(
            rows=self._data.artifacts,
            col_headers=ArtifactsRawColumns.ORDER,
        )

        c_: str = _build_markdown_table_components(
            rows=self._data.components,
            col_headers=ComponentsRawColumns.ORDER,
        )

        cd: str = _build_markdown_table_comp_deploy(
            rows=self._data.component_deployments,
            col_headers=ComponentDeploymentsRawColumns.ORDER,
        )

        cp: str = _build_markdown_table_comm_paths(
            rows=self._data.communication_paths,
            col_headers=CommunicationPathsRawColumns.ORDER,
        )

        m: str = _build_markdown_table_manifest(
            rows=self._data.manifestations,
            col_headers=ManifestationsRawColumns.ORDER,
        )

        n: str = _build_markdown_table_nodes(
            rows=self._data.nodes,
            col_headers=NodesRawColumns.ORDER,
        )

        nd: str = _build_markdown_table_node_dependencies(
            rows=self._data.node_dependencies,
            col_headers=NodeDependenciesRawColumns.ORDER,
        )

        cd: str = _build_markdown_table_component_dependencies(
            rows=self._data.component_dependencies,
            col_headers=ComponentDependenciesRawColumns.ORDER,
        )

        content: str = "\n".join([n, cp, c_, cd, a, m, nd, cd])

        # --- WRITE TO .md FILE

        self._out_path.parent.mkdir(parents=True, exist_ok=True)
        self._out_path.write_text(content, encoding="utf-8")
