# src/deployment/application/generate_deployment_uml_service.py

"""
Render a system level deployment UML diagram as PlantUML `.puml`
"""

from collections import defaultdict

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import (
    DeploymentNode,
    DeploymentArtifact,
    DeploymentComponent,
    DeploymentData,
)


class GenerateDeploymentPlantUmlService:

    @staticmethod
    def generate(
            data: DeploymentData,
            title: str = "System-Level UML Deployment Diagram",
    ) -> str:
        children: dict[str | None, list[DeploymentNode]] = defaultdict(list)
        artifacts: dict[str, list[DeploymentArtifact]] = defaultdict(list)
        components: dict[str, list[DeploymentComponent]] = defaultdict(list)
        component_by_id = {item.id: item for item in data.components}

        for node in data.nodes:
            children[node.parent_node_id].append(node)
        for artifact in data.artifacts:
            artifacts[artifact.deployed_to_node_id].append(artifact)
        for placement in data.component_deployments:
            components[placement.node_id].append(component_by_id[placement.component_id])

        lines = [
            "@startuml",
            "skinparam nodesep 60",
            "skinparam ranksep 80",
            f'title "{_label(title)}"',
            "",
        ]

        def render_node(node: DeploymentNode, depth: int = 0) -> None:
            indent = "    " * depth
            kind = node.kind.lower()
            if kind == "database":
                header = f'{indent}database "{_label(node.name)}" as {node.id}'
            else:
                header = (
                    f'{indent}node "{_label(node.name)}" '
                    f'<<{node.kind}>> as {node.id}'
                )

            contents = children[node.id] or artifacts[node.id] or components[node.id]
            lines.append(f"{header} {{" if contents else header)
            if contents:
                for artifact in artifacts[node.id]:
                    lines.append(
                        f'{indent}    artifact "{_label(artifact.name)}" '
                        f'<<artifact>> as {artifact.id}'
                    )

                for component in components[node.id]:
                    lines.append(
                        f'{indent}    component "{_label(component.name)}" '
                        f'<<component>> as {component.id}'
                    )

                for child in children[node.id]:
                    render_node(child, depth + 1)
                lines.append(f"{indent}}}")

        for node in children[None]:
            render_node(node)
            lines.append("")

        for path in data.communication_paths:
            label = f" : {_label(path.protocol)}" if path.protocol else ""
            lines.append(f"{path.source_node_id} -- {path.target_node_id}{label}")

        for relation in data.manifestations:
            lines.append(
                f"{relation.artifact_id} ..> {relation.component_id} "
                ": <<manifest>>"
            )

        for dependency in data.node_dependencies:
            lines.append(
                f"{dependency.source_id} ..> {dependency.target_id}"
                f" : {_label(dependency.label)}"
            )

        for dep in data.component_dependencies:
            lines.append(
                f"{dep.source_component_id} ..> {dep.target_component_id}"
                f" : {_label(dep.label)}"
            )

        lines.append("@enduml")
        return "\n".join(lines)


def _label(value: str) -> str:
    return (value.replace(
        '\\', '\\\\')
            .replace('"', '\\"')
            .replace('\n', '\\n')
            )
