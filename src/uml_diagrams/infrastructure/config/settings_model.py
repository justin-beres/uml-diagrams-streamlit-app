# src/infrastructure/config/settings_model.py

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    project_root: Path
    config_path: Path
