# /src/deployment/application/deployment_data_validation.py

import re

from uml_diagrams.diagrams.deployment.application.deployment_diagram_dtos import DeploymentData


def validate_deployment_data(data: DeploymentData) -> None:
    nodes = {node.id: node for node in data.nodes}
    artifacts = {artifact.id: artifact for artifact in data.artifacts}
    components = {component.id: component for component in data.components}
    ids = (
        [node.id for node in data.nodes]
        + [artifact.id for artifact in data.artifacts]
        + [component.id for component in data.components]
    )

    for item_id in ids:
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item_id) is None:
            raise ValueError(
                f"ID {item_id!r} must start with a letter or underscore and "
                "contain only letters, numbers, and underscores."
            )

    for node in data.nodes:
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", node.kind) is None:
            raise ValueError(
                f"Node kind {node.kind!r} must contain only letters, numbers, "
                "and underscores, and start with a letter or underscore."
            )

    if len(ids) != len(set(ids)):
        raise ValueError("Node, artifact, and component IDs must be unique.")

    for node in data.nodes:
        visited = {node.id}
        parent_id = node.parent_node_id
        while parent_id is not None:
            if parent_id not in nodes or parent_id in visited:
                raise ValueError(f"Invalid parent chain for node {node.id!r}.")
            visited.add(parent_id)
            parent_id = nodes[parent_id].parent_node_id

    for artifact in data.artifacts:
        if artifact.deployed_to_node_id not in nodes:
            raise ValueError(f"Unknown deployment node for {artifact.id!r}.")

    for path in data.communication_paths:
        if path.source_node_id not in nodes or path.target_node_id not in nodes:
            raise ValueError(f"Unknown communication path endpoint: {path!r}.")

    for placement in data.component_deployments:
        if placement.node_id not in nodes or placement.component_id not in components:
            raise ValueError(f"Invalid component placement: {placement!r}.")

    for relation in data.manifestations:
        if relation.artifact_id not in artifacts or relation.component_id not in components:
            raise ValueError(f"Invalid manifestation: {relation!r}.")

    known_ids = set(nodes) | set(artifacts) | set(components)
    for dependency in data.node_dependencies:
        if dependency.source_id not in known_ids or dependency.target_id not in known_ids:
            raise ValueError(f"Invalid dependency: {dependency!r}.")

    for dependency in data.component_dependencies:
        if (
                dependency.source_component_id not in components
                or dependency.target_component_id not in components
        ):
            raise ValueError(
                f"Unknown component dependency endpoint: {dependency!r}"
            )
