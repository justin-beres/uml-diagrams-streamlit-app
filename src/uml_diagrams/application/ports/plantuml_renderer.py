from typing import Protocol


class PlantUmlRenderingError(RuntimeError):
    """An expected operational failure while rendering PlantUML source."""


class PlantUmlRendererPort(Protocol):
    """Render source to PNG bytes or raise PlantUmlRenderingError.

    Unexpected implementation errors should propagate unchanged.
    """

    def render(self, source: str) -> bytes: ...
