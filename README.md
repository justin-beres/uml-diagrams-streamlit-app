# Software Architecture Diagram Studio

**Repository:** `uml-diagrams-streamlit-app`

Software Architecture Diagram Studio is a Python and Streamlit application for editing CSV relationship tables and generating architecture diagrams with PlantUML. Users can load a diagram dataset, edit its tables, explicitly save selected tables, generate a preview from current editor values, and download matching PlantUML and PNG files for use in other software repositories.

The application is a modular monolith with a unified Streamlit shell and feature-specific diagram packages. It is not a general-purpose UML modeling tool.

## Current capabilities

| Page | Status | Scope |
|---|---|---|
| UML Deployment Diagram | Operational | Eight editable relationship tables, selected-table saves, validation, preview, and downloads |
| UML Component Diagram | Operational | Five editable relationship tables, selected-table saves, validation, preview, and downloads |
| UML Activity Diagram | Operational, constrained subset | Five editable tables, integrity-aware saves, generation from unsaved drafts, preview, and downloads |
| UML Sequence Diagram | Placeholder | Page is present; sequence-diagram workflows are not implemented |
| Quality Attribute Utility Tree | Placeholder | Page is present; utility-tree workflows are not implemented |

The Activity page supports a constrained, acyclic control-flow model. It does not implement the complete UML Activity Diagram specification. Details and unsupported structures are described in the [architecture guide](docs/architecture.md#activity-feature) and [runbook](docs/runbook.md#data-and-normal-operation).

## Typical workflow

1. Open an operational diagram page and load its configured CSV data.
2. Edit the feature's relationship tables.
3. Save tables individually when their references are ready to persist. Saves do not save other tables automatically.
4. Select **Show Diagram** to generate from the current editor values. Generation does not save CSV data.
5. Review the PNG preview and download the corresponding `.png` and `.puml` files through the browser.

Each browser download represents the same successful generation result. Editing a table invalidates its existing preview and download controls until the user generates again. Downloads do not write permanent diagram result files to the server and do not synchronize files to GitHub.

## Architecture overview

The application uses feature-oriented layered architecture, ports and adapters, dependency inversion, centralized dependency composition, and shared technical infrastructure. The Component and Activity features use Clean Architecture principles; Deployment retains elements of its earlier organization. Feature semantic models and controller contracts remain independent.

![Software component architecture](docs/diagrams/software-components.svg)

The unified application composes Deployment, Component, and Activity with a shared PlantUML renderer. CSV adapters implement feature application contracts, while Streamlit presentation modules map editor data and call feature controllers. See the [architecture guide](docs/architecture.md) for the package boundaries, runtime flows, persistence behavior, and detailed diagrams.

## Technology stack

- Python `>=3.12`
- Streamlit `>=1.56,<2.0`
- pandas `>=2.2,<4.0`
- PlantUML 1.2026.10 JAR and a Java runtime for rendering
- pytest `>=8,<10` for development and regression tests
- CSV files for configured application datasets
- setuptools for Python packaging

The version ranges above come from `pyproject.toml`; the versions observed in the DOC-2 verification environment are recorded in `docs/repository-audit.md`.

## Quick start

From the repository root in Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m streamlit run src/main/main.py
```

The unified app opens with Deployment selected. Java must be available on `PATH`, and the PlantUML JAR must exist at the configured path to generate diagrams.

The repository also supports the standalone Deployment shell:

```powershell
python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py
```

There are no standalone Component or Activity Streamlit launchers. See the [runbook](docs/runbook.md) for setup, configuration, operation, and troubleshooting instructions.

## Configuration and data

The unified application reads `config/config.json`. Its default configuration is:

```json
{
  "deployment": {"data_directory": "data/deployment"},
  "component": {"data_directory": "data/component"},
  "activity": {"data_directory": "data/activity"},
  "plantuml": {
    "jar_file": "resources/plantuml/plantuml-mit-1.2026.10.jar"
  }
}
```

Relative paths resolve from the project root; absolute paths are also supported. The unified app requires all four sections. The standalone Deployment launcher excludes Component and Activity settings. Configuration loading validates structure and path values but does not load CSV rows or establish that the referenced files exist.

Each operational page uses its feature's CSV tables under its configured data directory. A selected-table save atomically replaces one CSV at a time after integrity validation. Related table saves are not a multi-file transaction. Tests use independent canonical datasets under `tests/fixtures/` and temporary copies.

## Testing

```powershell
python -m pytest -q
python -m pip check
```

The regression suite covers feature models and validation, CSV adapters, composition, controllers, Streamlit AppTests, architecture boundaries, and actual PlantUML rendering where the configured Java runtime and JAR are available. The [developer guide](docs/developer-guide.md) explains fixture isolation and the test organization.

## Documentation

- [Architecture](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Developer guide](docs/developer-guide.md)
- [Repository audit](docs/repository-audit.md)
- [Agent guidance](AGENTS.md)
- [Architecture diagrams and PlantUML sources](docs/architecture.md#diagram-inventory)

## Operating model and limitations

The documented operating model is local, trusted, single-user use. The application has no built-in authentication or authorization. Do not expose it to untrusted users without appropriate external access controls.

CSV snapshots are session-local. The application does not provide cross-session locking, optimistic concurrency, automatic external-file change detection, automated backups, or multi-file transactions. Concurrent writers may overwrite one another. Activity guards are descriptive text, and Activity support is intentionally narrower than full UML. Component interface wiring is also a simplified model. Sequence and Utility Tree pages remain placeholders.

No repository license has been established. The repository does not establish a production hosting topology, CI/CD pipeline, monitoring service, or production backup service. See the [audit record](docs/repository-audit.md) for the verified scope and unresolved owner decisions.
