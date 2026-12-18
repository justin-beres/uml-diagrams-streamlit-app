from uml_diagrams.diagrams.activity.domain.entities import (
    ActivityDiagram,
)
from uml_diagrams.diagrams.activity.domain.enums import ActivityNodeKind
from uml_diagrams.diagrams.activity.domain.structured_flow import (
    ActionStep,
    DecisionStep,
    FinalStep,
    ForkStep,
    StructuredStep,
    build_structured_activity,
)
from uml_diagrams.diagrams.activity.domain.validation import (
    validate_generation_readiness,
)
from uml_diagrams.diagrams.activity.domain.validation_errors import (
    ActivityValidationError,
)
from uml_diagrams.diagrams.activity.application.services.plantuml_compatibility import (
    validate_plantuml_compatibility,
)


class ActivityPlantUmlSourceGenerator:
    """Translate a validated constrained activity graph to modern PlantUML."""

    def generate(self, activity_diagram: ActivityDiagram) -> str:
        validate_generation_readiness(activity_diagram)
        validate_plantuml_compatibility(activity_diagram)
        initial = next(
            node for node in activity_diagram.nodes
            if node.kind == ActivityNodeKind.INITIAL
        )
        structured = build_structured_activity(activity_diagram, initial.id)
        partitions = sorted(
            activity_diagram.partitions,
            key=lambda part: (part.display_order, part.id),
        )
        partition_by_id = {part.id: part for part in partitions}
        partition_aliases = {
            part.id: f"activity_lane_{index:04d}"
            for index, part in enumerate(sorted(partitions, key=lambda part: part.id), start=1)
        }

        lines = [
            "@startuml",
            f"title {_escape_title(activity_diagram.activity.name)}",
        ]
        if partitions:
            lines.append("skinparam SwimlaneTitleFontSize 11")
        # Explicit lane switches establish display_order before traversal order
        # can accidentally determine PlantUML's left-to-right swimlane order.
        for partition in partitions:
            alias = partition_aliases[partition.id]
            lines.append(f"|{alias}| {partition.name}")
        if initial.partition_id is not None:
            lines.append(f"|{partition_aliases[initial.partition_id]}|")
        lines.append("start")

        self._render_steps(
            structured.steps,
            lines,
            indent="",
            partition_aliases=partition_aliases,
        )
        lines.append("@enduml")
        return "\n".join(lines)

    def _render_steps(
        self,
        steps: tuple[StructuredStep, ...],
        lines: list[str],
        *,
        indent: str,
        partition_aliases: dict[str, str],
    ) -> None:
        for step in steps:
            node = step.node
            if node.partition_id is not None:
                lines.append(f"{indent}|{partition_aliases[node.partition_id]}|")
            if isinstance(step, ActionStep):
                lines.append(f"{indent}:{_escape_action(node.label or '')};")
            elif isinstance(step, FinalStep):
                lines.append(f"{indent}stop")
            elif isinstance(step, DecisionStep):
                first, default = step.branches
                first_guard = _normalize_guard(first.edge.guard)
                lines.append(
                    f"{indent}if ({_escape_inline(node.label or '')}) then "
                    f"({_escape_inline(first_guard)})"
                )
                self._render_steps(
                    first.steps, lines, indent=indent + "    ",
                    partition_aliases=partition_aliases,
                )
                lines.append(f"{indent}else (else)")
                self._render_steps(
                    default.steps, lines, indent=indent + "    ",
                    partition_aliases=partition_aliases,
                )
                if step.merge is not None and step.merge.partition_id is not None:
                    lines.append(f"{indent}|{partition_aliases[step.merge.partition_id]}|")
                lines.append(f"{indent}endif")
            elif isinstance(step, ForkStep):
                lines.append(f"{indent}fork")
                for index, branch in enumerate(step.branches):
                    if index:
                        lines.append(f"{indent}fork again")
                    self._render_steps(
                        branch.steps, lines, indent=indent + "    ",
                        partition_aliases=partition_aliases,
                    )
                if step.join.partition_id is not None:
                    lines.append(f"{indent}|{partition_aliases[step.join.partition_id]}|")
                lines.append(f"{indent}end fork")


def _normalize_guard(guard: str | None) -> str:
    if guard is None:
        return ""
    value = guard.strip()
    return "else" if value.casefold() == "else" else value


def _escape_title(value: str) -> str:
    return value.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


def _escape_action(value: str) -> str:
    return value.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


def _escape_inline(value: str) -> str:
    return value.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


