# infrastructure/persistence/deployment_diagram_schema.py

class ArtifactsRawColumns:
    ITEM_ID = "id"
    NAME = "name"
    DEPLOYED_TO_NODE = "deployed_to_node_id"
    ORDER: tuple[str, ...] = (
        ITEM_ID,
        NAME,
        DEPLOYED_TO_NODE,
    )


class CommunicationPathsRawColumns:
    SOURCE_NODE = "source_node_id"
    TARGET_NODE = "target_node_id"
    PROTOCOL = "protocol"
    ORDER: tuple[str, ...] = (
        SOURCE_NODE,
        TARGET_NODE,
        PROTOCOL,
    )


class ComponentDeploymentsRawColumns:
    COMPONENT = "component_id"
    NODE = "node_id"
    ORDER: tuple[str, ...] = (
        COMPONENT,
        NODE,
    )


class ComponentsRawColumns:
    TYPE = "type"
    ITEM_ID = "id"
    NAME = "name"
    DOMAIN = "domain"
    ORDER: tuple[str, ...] = (
        TYPE,
        ITEM_ID,
        NAME,
        DOMAIN,
    )


class NodeDependenciesRawColumns:
    SOURCE_ID = "source_id"
    TARGET_ID = "target_id"
    LABEL = "label"
    ORDER: tuple[str, ...] = (
        SOURCE_ID,
        TARGET_ID,
        LABEL,
    )


class ComponentDependenciesRawColumns:
    SOURCE_COMPONENT_ID = "source_component_id"
    TARGET_COMPONENT_ID = "target_component_id"
    RELATIONSHIP = "relationship"
    LABEL = "label"
    ORDER: tuple[str, ...] = (
        SOURCE_COMPONENT_ID,
        TARGET_COMPONENT_ID,
        RELATIONSHIP,
        LABEL,
    )


class ManifestationsRawColumns:
    ARTIFACT = "artifact_id"
    COMPONENT = "component_id"
    ORDER: tuple[str, ...] = (
        ARTIFACT,
        COMPONENT,
    )


class NodesRawColumns:
    ITEM_ID = "id"
    NAME = "name"
    KIND = "kind"
    PARENT_NODE = "parent_node_id"
    ORDER: tuple[str, ...] = (
        ITEM_ID,
        NAME,
        KIND,
        PARENT_NODE,
    )
