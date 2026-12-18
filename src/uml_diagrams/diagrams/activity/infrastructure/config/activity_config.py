from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ActivityConfig:
    """Resolved activity data location supplied by centralized settings."""

    data_directory: Path
