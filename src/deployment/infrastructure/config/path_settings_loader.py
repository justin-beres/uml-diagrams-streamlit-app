# src/deployment/infrastructure/config/path_settings_loader.py


from pathlib import Path


class SettingsError(RuntimeError):
    pass


def resolve_config_path(project_root: Path) -> Path:
    config_path = (project_root / "config" / "config.json").resolve()

    if not config_path.exists() or not config_path.is_file():
        raise SettingsError(f"App config JSON not found: {config_path}")

    return config_path
