# Operations runbook

## Purpose and operating model

This runbook covers local operation of Software Architecture Diagram Studio. The evidenced operating model is a trusted user accessing a local Streamlit process from a browser. The repository does not establish a production hosting topology or a production support commitment.

## Prerequisites

- Python 3.12 or later.
- Java available on `PATH` for diagram rendering.
- The configured PlantUML JAR at `resources/plantuml/plantuml-mit-1.2026.10.jar` (or at the path configured locally).
- The repository source and its configured CSV data directories.

The DOC-2 verification environment used Python 3.12.10, Streamlit 1.68.0, OpenJDK 21.0.8 and PlantUML 1.2026.10. These are observed versions, not all strict dependency pins. The package declares Python `>=3.12`, Streamlit `>=1.56,<2.0`, and pandas `>=2.2,<4.0` in `pyproject.toml`.

## Acquire and install

From the repository root, in Windows PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pip check
```

The commands describe the repository's packaging configuration. A clean-environment installation was not performed for this documentation audit. Java and the PlantUML JAR are external runtime prerequisites; they are not installed by the Python package.

## Configuration

The unified application reads `config/config.json`. The checked-in configuration is:

```json
{
  "deployment": { "data_directory": "data/deployment" },
  "component": { "data_directory": "data/component" },
  "activity": { "data_directory": "data/activity" },
  "plantuml": {
    "jar_file": "resources/plantuml/plantuml-mit-1.2026.10.jar"
  }
}
```

Relative paths are resolved from the configured project root; absolute paths are supported by the typed settings. The unified application requires all four sections. The standalone Deployment launcher has a compatibility path that does not require Component or Activity settings. Configuration validation checks settings shape and path values; it does not prove that every CSV or the PlantUML JAR is available. No application-specific environment variables are required by the inspected source. Do not put secrets in documentation or configuration committed to the repository.

## Start and stop

Start the unified application:

```powershell
python -m streamlit run src/main/main.py
```

Deployment is the default page. The standalone Deployment entry point remains available:

```powershell
python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py
```

Stop a foreground Streamlit process with `Ctrl+C` in its terminal. DOC-2 verified Java and PlantUML version commands, application composition tests, and the full pytest suite; it did not perform a clean install or manual browser acceptance.

## Data and normal operation

The configured directories contain feature-specific CSV tables: Deployment, Component, and Activity each use their own schemas. The Activity schemas are `activities.csv`, `activity_partitions.csv`, `activity_nodes.csv`, `control_node_pairs.csv`, and `activity_edges.csv`. Component and Deployment schemas are documented in their feature source and configuration; do not copy one feature's schema into another.

Default download filenames are `deployment-diagram.png` / `deployment-diagram.puml`, `component-diagram.png` / `component-diagram.puml`, and `activity-diagram.png` / `activity-diagram.puml`.

Downloads carry `image/png` for the PNG and `text/plain` UTF-8 source for PlantUML. Both controls use the same successful generation result; rendering or activating download controls does not by itself save CSV data. Generated files are handled by the browser and are not automatically committed or synchronized elsewhere.

Each Save Changes control writes only its associated table. For Activity, persist referenced records first. For example:

```text
Create a partition, then create a node that references it.
Save Partitions first, then Nodes.
```

Similarly, save nodes before edges or control-node pairs that reference those nodes. To delete a referenced node or partition, first remove and save dependent edges, pairs, or nodes. A persistence-valid Activity can still be incomplete for generation.

Select **Show Diagram** to generate from current editor values. Generation does not save CSV data. A successful generation returns PlantUML source and the corresponding PNG bytes. Editing any table invalidates the preview and removes its downloads until explicit regeneration. Browser downloads go to the browser-managed destination; they do not update a Git repository. The application does not create permanent server-side diagram result files during this flow.

## Verify operation

```powershell
java -version
java -jar resources/plantuml/plantuml-mit-1.2026.10.jar -version
python -m pip check
python -m pytest -q
```

On the DOC-2 environment, `java -version` reported OpenJDK 21.0.8 and the configured JAR reported PlantUML 1.2026.10 with its installation check passing. The project test suite checks composition, persistence, presentation, and actual PlantUML rendering. The exact local test result belongs to the audit record and may change as tests evolve.

## Troubleshooting

| Symptom | Investigation and operator action |
|---|---|
| Python cannot import `uml_diagrams` | Activate the intended virtual environment and install the project in editable mode. |
| `streamlit` command is unavailable | Check the active environment and installation; `python -m streamlit` uses that interpreter. |
| Java executable is unavailable | Install or select a compatible Java runtime and verify `java -version`. |
| PlantUML JAR cannot be found | Check `plantuml.jar_file`, its project-root-relative resolution, and file availability. |
| Rendering fails or times out | Check Java/JAR availability and the rendered source; retry after correcting the configuration or input. The application reports expected rendering failures through its application boundary. |
| CSV header or row is rejected | Compare the file to that feature's ordered schema and preserve required fields. Use a backup before manual repair. |
| Save reports an invalid reference | Check the referenced IDs and save the referenced table first. Candidate persisted-model validation prevents a selected write that would leave persisted references unresolved. |
| Generation is rejected | Review the Activity readiness/compatibility feedback or feature-specific validation. Persistence acceptance does not mean the graph is renderable. |
| Preview disappears | One or more current editor values changed after generation. Select **Show Diagram** again when ready. |
| Editor contains an older value after external CSV editing | Session drafts and persisted snapshots are session-local; external file changes are not detected automatically. Revisit/reinitialize the session deliberately after preserving drafts. |
| Download controls are unavailable | A current successful preview is required. Generate from the current values. |
| Concurrent saves conflict | There is no cross-session locking or optimistic concurrency control. Coordinate writers, stop editing, compare and reconcile the CSV files, and retain a backup before resuming. |

The table gives investigation guidance, not guarantees that every environment presents identical error wording.

## Data protection and recovery

Back up important configured CSV datasets before substantial editing and before manual recovery. A successful selected-table save atomically replaces one file, but related file updates are not a multi-file transaction. The application does not provide automated backup, rollback, external-change detection, locking, or conflict resolution. If an update is partial across multiple tables, stop further editing, preserve a copy of the current directory, then reconcile related references and restore or edit files using an appropriate local backup procedure.

## Hosted operation and security

`packages.txt` and `runtime.txt` are hosting-related packaging declarations, not evidence of a successful hosted deployment. In hosted environments, filesystem durability, session behavior, Java availability, resource limits, access control, backups, and concurrent writes need separate operational decisions. A server-side CSV save does not update a developer's local files.

Application-level authentication and authorization are not implemented. Do not expose the application to untrusted users without appropriate external controls. No hosted production deployment, monitoring, or backup service is established by this repository.
