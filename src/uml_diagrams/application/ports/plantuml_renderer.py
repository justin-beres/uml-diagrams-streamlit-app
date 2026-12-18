from typing import Protocol


class PlantUmlRendererPort(Protocol):
    """Render PlantUML source text to PNG bytes."""

    def render(self, source: str) -> bytes: ...
