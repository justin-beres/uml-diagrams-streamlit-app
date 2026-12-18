# UML Diagram Streamlit App

This repository contains one Streamlit application shell and independently
reusable diagram packages. The unified app presents five pages. Deployment and
component diagrams are operational; the remaining three pages are placeholders.

## Environment setup

Use Python 3.12 or newer from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

The deployment renderer uses Java and the PlantUML JAR in
`resources/plantuml/`. `packages.txt` declares the headless Java runtime for
Streamlit Community Cloud.

## Configuration and composition

Application configuration is read from `config/config.json`. It contains the
deployment and component `data_directory` values and the shared PlantUML
`jar_file` value. Paths that are relative to the project root resolve against
the repository root, regardless of the process working directory; absolute
paths remain absolute. Configuration validation checks the JSON structure,
required values, types, and path syntax. It does not load CSV rows or check that
the data directories or PlantUML JAR already exist.

Each unified composition operation parses the configuration file once into
immutable typed `ApplicationSettings`, `PlantUmlSettings`, and the existing
feature-specific settings. The central composition root creates one shared
PlantUML renderer, passes the deployment and component settings and renderer to
their respective feature composition functions, and assembles the typed
application container. Feature composition constructs only its own adapters,
use cases, and controllers. It does not reload configuration or execute those
use cases. Future diagram capabilities should add typed feature settings to
the application settings loader and receive those settings and shared technical
dependencies through the central composition root.

The standalone deployment launcher uses the same configuration loader and
deployment composition function but does not construct component dependencies.
It accepts deployment and PlantUML settings without requiring a component
section. The unified application requires all three sections.

## Run the unified application

```powershell
python -m streamlit run src/main/main.py
```

The left navigation contains:

- **Deployment Diagram** — eight editable source tables, individual explicit
  saves, validation, PNG preview, and PNG/PlantUML downloads.
- **Component Diagram** — five editable source tables, explicit per-table
  saves, semantic validation, PNG preview, and PNG/PlantUML downloads.
- **Activity Diagram** — functionality under development.
- **Sequence Diagram** — functionality under development.
- **Quality Attribute Utility Tree** — functionality under development.

Deployment table drafts are held in the current Streamlit session. They survive
navigation between pages, but a save is required to write changes to CSV files.
The page also keeps a separate persisted-data snapshot for selected-table
integrity checks. Saving validates both the complete draft and the model that
would result from replacing only the selected persisted table. Save referenced
nodes, components, or artifacts first; when deleting referenced records, save
the dependent relationships first. Show Diagram uses the current drafts and
does not save them. A preview is cleared with a message when its source tables
change; an unchanged preview remains when you navigate away and return. Unsaved
drafts and persisted snapshots are session data and do not survive a server
restart.

Component table drafts and generated previews follow the same session lifetime.
Component saves write only the selected table and validate that replacing that
table in the persisted model preserves referential integrity. Save referenced
components or interfaces before saving rows that refer to them. Each CSV file
replacement is atomic, but a set of related table saves is not a multi-file
transaction. Concurrent sessions are not locked; a stale session can overwrite
a table changed by another session.

Deployment integrity checks are relative to the persisted snapshot loaded for
that Streamlit session. Changes made to CSV files outside the session can make
that snapshot stale, and concurrent sessions can overwrite each other's table
updates (last writer wins). Independent table saves do not form a multi-file
transaction. Both deployment and component CSV adapters now use shared
low-level CSV file utilities and atomically replace the selected CSV file.
Atomic replacement does not provide cross-session locking, optimistic
concurrency, external-change detection, multi-file transactions, or guaranteed
crash durability across filesystems.

Both diagram pages retain the PlantUML source and PNG bytes in the current
session preview. **Download Diagram** saves a PNG and **Download PlantUML** saves
a `.puml` source file through the browser. Downloading does not regenerate a
diagram or write server-side result files. Editing source tables clears both
download controls until a new preview is generated. Deployment generation no
longer writes fixed `.puml` or `.png` files into `data/deployment/results/`;
existing historical result files are retained.

The default exports are `deployment-diagram.png` / `deployment-diagram.puml`
and `component-diagram.png` / `component-diagram.puml`.

For manual browser verification, generate a preview on each diagram page and
download both files. Confirm the browser saves the expected `.png` and `.puml`
filenames, open the PNG, and confirm the PlantUML file contains the source for
that preview. Edit a source table and confirm both downloads disappear until
the diagram is generated again.

## Component diagram core

The component application core can load, validate, save, generate PlantUML, and
render PNG output independently of Streamlit. Its source tables are
`components.csv`, `interfaces.csv`, `component_interfaces.csv`,
`assembly_connectors.csv`, and `component_dependencies.csv` under
`data/component/`. CSV saves are explicit and operate on one selected table.

The current component model treats `package_name` as diagram/package grouping,
not component containment. Assembly connectors represent simplified explicit
interface-level wiring: they select one required assignment and one compatible
provided assignment. This does not model full UML composite structure, ports,
delegation connectors, component parts, or interface signatures. PlantUML draws
separate assignment endpoints so a selected provider remains clear even when
several components provide the same interface.

The migrated example has five components, three interface definitions, seven
distinct component-interface assignments, four explicit connections, and an
empty component dependency table. The original repeated WebServer/IHttpApi
provided row was confirmed as an exact duplicate and removed during migration.
The previous component CLI, direct CSV readers, one-off PlantUML generator and
writer, minimal PNG renderer, and copied financial parsing utility were
replaced by the component application, CSV adapters, and configured renderer.

## Run the standalone deployment application

```powershell
python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py
```

This launches the same deployment page renderer in a standalone Streamlit
shell. Both launchers use the same eight editable tables, per-table saves,
validation, and preview/download flow.

## Run tests

```powershell
python -m pytest
```

Regression tests use deterministic datasets under `tests/fixtures/deployment/`
and `tests/fixtures/component/`. These files are separate from the editable
application source CSVs under `data/`. Persistence and Streamlit integration
tests copy the fixture datasets into per-test temporary directories before
loading or writing data, so changes to application diagrams do not change
regression expectations or test inputs. New diagram capabilities should add
small, semantically valid datasets under their own `tests/fixtures/<feature>/`
directory and use temporary copies for any persistence tests.

## Activity diagram domain and rendering prototype

The activity diagram page remains a placeholder. The activity domain and
source generator are under development and are not connected to application
configuration, persistence, navigation, or the Streamlit page.

The implemented MVP model is a constrained directed control-flow graph for a
single activity. It supports one initial node, actions, binary decisions,
optional explicit decision/merge associations, explicit paired fork/join
regions, activity finals, and flat activity partitions. It does not execute
workflow behavior. Guards are explanatory text and are never evaluated.

Two validation profiles distinguish incremental authoring from generation.
Persistence-integrity validation checks IDs, required fields, ordering, and
references while permitting incomplete drafts. Generation-readiness validation
additionally requires a complete, reachable, acyclic graph that can be
translated into structured modern PlantUML. A branch-ending PlantUML `endif`
is syntax only: it is not persisted as a UML MergeNode. Decisions with two
independently terminating alternatives therefore have no control-pair record;
converging alternatives require an explicit decision/merge association. Forks
require an explicit associated join, and every concurrent branch must reach
that join. Nested fork regions and activity finals inside concurrent regions
are not supported.

Branch order and partition display order are positive, unique integers scoped
to their source node or activity; gaps are valid and values are not
automatically renumbered. Branch order controls deterministic presentation and
does not represent execution priority. The reserved guard `else` is recognized after
trimming and without case sensitivity. Other guards are human-readable labels.
Node display labels are supported for actions and decisions only. Distinct
partition IDs receive stable renderer aliases, so repeated display names remain
separate lanes. Empty partitions are explicitly declared and visible. For
generation, either every node is assigned to a partition or no node is; mixed
assignment is rejected because the renderer would otherwise invent an
unmodeled lane. PlantUML lane labels can become crowded when many long names are
used. Backslashes and PlantUML/Creole markup patterns in generated text are
rejected with a contextual validation issue rather than rendered ambiguously.

The source generator uses modern PlantUML activity syntax and the existing
shared PNG renderer in actual rendering tests. It rejects unsupported cycles,
implicit branching/merging, cross-region edges, incomplete control regions,
and graph content that cannot be consumed by the structured translation. The
provisional Phase 6C tables are `activities.csv`,
`activity_partitions.csv`, `activity_nodes.csv`, `activity_edges.csv`, and
`control_node_pairs.csv`; their exact ordered schemas remain pending developer
review. Activity tests use deterministic in-memory aggregates and do not read
mutable application source data.
