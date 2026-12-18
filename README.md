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
source generator are under development and are not connected to centralized
application configuration, unified composition, navigation, or the Streamlit
page. Activity-specific CSV persistence adapters and use cases are implemented
but are not yet constructed by the application.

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
and graph content that cannot be consumed by the structured translation.
Phase 6C implements the approved five-table CSV persistence model documented
below. Domain and generation tests use deterministic in-memory aggregates;
persistence tests use independent fixture data rather than mutable application
source data.

### Activity persistence (under development)

Phase 6C adds the activity persistence layer, but the Activity Diagram page is
still a placeholder. The application sample is stored in `data/activity/`;
automated regression tests use an independent canonical dataset under
`tests/fixtures/activity/`. Persistence tests copy that fixture into a temporary
directory and never write either checked-in dataset.

The five strict ordered CSV schemas are:

```text
activities.csv:          id,name,description
activity_partitions.csv: id,name,display_order
activity_nodes.csv:      id,label,node_kind,partition_id
activity_edges.csv:      id,source_node_id,target_node_id,guard,branch_order
control_node_pairs.csv:  id,structure_kind,opening_node_id,closing_node_id
```

Each dataset contains exactly one nonblank activity ID and name. Description,
node labels where not required, partition references, and guards serialize as
blank cells when absent. Action and decision labels are required; other
control-node labels must be blank. `node_kind` values are `initial`, `action`,
`decision`, `merge`, `fork`, `join`, and `activity_final`. `structure_kind`
values are `decision_merge` and `fork_join`. Node partition references, edge
endpoints, and control-pair endpoints must resolve within the dataset. Integer
ordering fields accept signed decimal integer text with surrounding whitespace;
domain validation then requires positive, unique values within their scope.
Values are preserved without automatic renumbering. CSV headers must match the
schema exactly and in order. UTF-8 with or without BOM is supported, as are
quoted commas, quotes, newlines, and non-ASCII text.

Application-owned reader and writer ports expose typed activity models and a
logical `ActivityTableKind`; CSV filenames and schemas remain infrastructure
details. Loading enforces persistence-integrity validation but permits
incomplete authoring. Saving one table validates the complete draft, replaces
that table in the last persisted snapshot, validates the candidate snapshot,
and only then writes the selected CSV using the shared atomic file utility.
Each save writes only its selected table. For example, save a new partition
before saving nodes that reference it; save dependent edges or control pairs
before deleting or changing referenced nodes. A failed validation or write
does not advance the persisted snapshot. A complete draft does not mean that
every table has been persisted.

Atomic replacement protects one selected file; it is not a multi-file
transaction. Snapshots are per session and can become stale after external
changes. Concurrent writers can overwrite one another, and the implementation
does not provide locking, optimistic concurrency, external-change detection,
or crash-durability guarantees. Generation readiness and PlantUML compatibility
are separate from persistence integrity: incomplete but referentially valid
models can be loaded and saved, while generation applies stricter checks.
