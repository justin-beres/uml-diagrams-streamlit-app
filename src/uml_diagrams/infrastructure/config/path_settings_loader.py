from pathlib import Path


class SettingsError(RuntimeError):
    pass


def resolve_config_path(
    project_root: Path,
    config_path: Path | None = None,
) -> Path:
    candidate = config_path or Path("config") / "config.json"
    if not candidate.is_absolute():
        candidate = project_root / candidate
    resolved = candidate.resolve()

    if not resolved.exists() or not resolved.is_file():
        raise SettingsError(f"App config JSON not found: {resolved}")

    return resolved
