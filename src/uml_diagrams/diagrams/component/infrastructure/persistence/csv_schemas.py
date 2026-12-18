COMPONENTS_COLUMNS = ("id", "name", "package_name")
INTERFACES_COLUMNS = ("id", "name", "description")
COMPONENT_INTERFACES_COLUMNS = (
    "id",
    "component_id",
    "interface_id",
    "direction",
)
ASSEMBLY_CONNECTORS_COLUMNS = (
    "id",
    "required_assignment_id",
    "provided_assignment_id",
    "label",
)
COMPONENT_DEPENDENCIES_COLUMNS = (
    "id",
    "client_component_id",
    "supplier_component_id",
    "dependency_kind",
    "label",
)

COMPONENT_TABLE_COLUMNS = {
    "components": COMPONENTS_COLUMNS,
    "interfaces": INTERFACES_COLUMNS,
    "component_interfaces": COMPONENT_INTERFACES_COLUMNS,
    "assembly_connectors": ASSEMBLY_CONNECTORS_COLUMNS,
    "component_dependencies": COMPONENT_DEPENDENCIES_COLUMNS,
}
