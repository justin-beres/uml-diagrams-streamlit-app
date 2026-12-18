"""Component table columns used to construct and edit presentation tables."""

COMPONENT_TABLE_COLUMNS = {
    "components": ("id", "name", "package_name"),
    "interfaces": ("id", "name", "description"),
    "component_interfaces": (
        "id",
        "component_id",
        "interface_id",
        "direction",
    ),
    "assembly_connectors": (
        "id",
        "required_assignment_id",
        "provided_assignment_id",
        "label",
    ),
    "component_dependencies": (
        "id",
        "client_component_id",
        "supplier_component_id",
        "dependency_kind",
        "label",
    ),
}
