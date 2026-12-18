# application/deployment_diagram_dtos.py

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeDependency:
    source_id: str
    target_id: str
    label: str


@dataclass(frozen=True)
class ComponentDependency:
    source_component_id: str
    target_component_id: str
    relationship: str
    label: str


@dataclass(frozen=True)
class DeploymentNode:
    id: str
    name: str
    kind: str
    parent_node_id: str | None = None


@dataclass(frozen=True)
class DeploymentArtifact:
    id: str
    name: str
    deployed_to_node_id: str


@dataclass(frozen=True)
class DeploymentComponent:
    id: str
    name: str
    type: str
    domain: str


@dataclass(frozen=True)
class ComponentDeployment:
    component_id: str
    node_id: str


@dataclass(frozen=True)
class Manifestation:
    artifact_id: str
    component_id: str


@dataclass(frozen=True)
class CommunicationPath:
    source_node_id: str
    target_node_id: str
    protocol: str | None = None


@dataclass(frozen=True)
class DeploymentData:
    nodes: tuple[DeploymentNode, ...]
    artifacts: tuple[DeploymentArtifact, ...]
    communication_paths: tuple[CommunicationPath, ...]
    components: tuple[DeploymentComponent, ...] = ()
    component_deployments: tuple[ComponentDeployment, ...] = ()
    manifestations: tuple[Manifestation, ...] = ()
    node_dependencies: tuple[NodeDependency, ...] = ()
    component_dependencies: tuple[ComponentDependency, ...] = ()


@dataclass(frozen=True)
class LoadRelationshipTablesResult:
    deployment_data: DeploymentData


@dataclass(frozen=True)
class SaveRelationshipTablesRequest:
    table_name: str
    deployment_data: DeploymentData
    persisted_deployment_data: DeploymentData


@dataclass(frozen=True)
class SaveRelationshipTablesResult:
    table_name: str
    persisted_deployment_data: DeploymentData


@dataclass(frozen=True)
class DeploymentDiagramRequest:
    deployment_data: DeploymentData


@dataclass(frozen=True)
class DeploymentDiagramResult:
    plan_uml_script: str
    png_bytes: bytes


@dataclass(frozen=True)
class DeploymentPumlScriptResult:
    plan_uml_script: str
