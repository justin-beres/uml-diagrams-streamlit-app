# UML Diagram Streamlit App

This repository contains one Streamlit application shell and independently
reusable diagram packages. The unified app presents five pages. Deployment,
Component, and Activity diagrams are operational; Sequence and Quality
Attribute Utility Tree remain placeholders.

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
deployment, component, and activity `data_directory` values and the shared
PlantUML `jar_file` value. Paths that are relative to the project root resolve
against the repository root, regardless of the process working directory;
absolute paths remain absolute. Configuration validation checks the JSON structure,
required values, types, and path syntax. It does not load CSV rows or check that
the data directories or PlantUML JAR already exist.

The unified application's configuration shape is:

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

Each unified composition operation parses the configuration file once into
immutable typed `ApplicationSettings`, `PlantUmlSettings`, and feature-specific
settings, including `ActivityConfig`. The central composition root creates one
shared PlantUML renderer, passes each feature its typed settings and the same
renderer, and assembles the typed application container. Feature composition
constructs only its own adapters, use cases, and controllers. It does not reload
configuration or execute those use cases. Activity data lives under
`data/activity/` by default and uses the five activity CSV tables documented
below.

The standalone deployment launcher uses the same configuration loader and
deployment composition function but excludes component and activity settings
and does not construct either feature's dependencies. It accepts deployment
and PlantUML settings without requiring component or activity sections. The
unified application requires deployment, component, activity, and PlantUML
sections.

## Run the unified application

```powershell
python -m streamlit run src/main/main.py
```

The left navigation contains:

- **Deployment Diagram** — eight editable source tables, individual explicit
  saves, validation, PNG preview, and PNG/PlantUML downloads.
- **Component Diagram** — five editable source tables, explicit per-table
  saves, semantic validation, PNG preview, and PNG/PlantUML downloads.
- **Activity Diagram** — five editable tables, independent saves, validation,
  unsaved-draft generation, PNG preview, and PNG/PlantUML downloads.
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

All operational diagram pages retain the PlantUML source and PNG bytes in the current
session preview. **Download Diagram** saves a PNG and **Download PlantUML** saves
a `.puml` source file through the browser. Downloading does not regenerate a
diagram or write server-side result files. Editing source tables clears both
download controls until a new preview is generated. Deployment generation no
longer writes fixed `.puml` or `.png` files into `data/deployment/results/`;
existing historical result files are retained.

The default exports are `deployment-diagram.png` / `deployment-diagram.puml`,
`component-diagram.png` / `component-diagram.puml`, and
`activity-diagram.png` / `activity-diagram.puml`.

For manual browser verification, generate a preview on each operational diagram page and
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

Regression tests use deterministic datasets under `tests/fixtures/deployment/`,
`tests/fixtures/component/`, and `tests/fixtures/activity/`. These files are separate from the editable
application source CSVs under `data/`. Persistence and Streamlit integration
tests copy the fixture datasets into per-test temporary directories before
loading or writing data, so changes to application diagrams do not change
regression expectations or test inputs. New diagram capabilities should add
small, semantically valid datasets under their own `tests/fixtures/<feature>/`
directory and use temporary copies for any persistence tests.

## Activity semantic model

The activity domain, source generator, persistence, centralized composition,
and Streamlit presentation are implemented and integrated into the unified app.
The semantic model remains a constrained MVP rather than the complete UML
Activity Diagram specification.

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
The five-table CSV persistence model is documented below. Domain and generation
tests use deterministic in-memory aggregates;
persistence tests use independent fixture data rather than mutable application
source data.

### Activity Diagram authoring and generation

The activity domain, persistence adapters, load/save and generation use cases,
in-process controller, centralized configuration, production dependency
composition, and unified Activity Diagram page are implemented. The application
container exposes the composed `ActivityController`. The application sample is
stored in `data/activity/`;
automated regression tests use an independent canonical dataset under
`tests/fixtures/activity/`. Persistence tests copy that fixture into a temporary
directory and never write either checked-in dataset.

The page has a fixed one-row Activity metadata editor and dynamic editors for
Activity Partitions, Activity Nodes, Control Node Pairs, and Activity Edges.
Node kinds and control-structure kinds use the domain enum values; partition
display order and edge branch order are integer fields. Order values may have
gaps and are never automatically renumbered. IDs and foreign-key fields remain
editable text so a draft can refer to newly added, unsaved records.

Each **Save Changes** button saves only its table. For example, create a
partition and a node that references it, then save Partitions before Nodes.
When deleting a referenced record, remove and save dependent edges, nodes, or
control associations first. Candidate persisted-model validation rejects a
selected-table save that would leave broken references; rejected saves retain
the draft and prior persisted snapshot. A complete draft does not mean every
table has been saved.

**Show Diagram** uses the current values from all five editors, including
unsaved changes, and does not save CSV data. A successful preview retains the
matching PlantUML source and PNG bytes in the session. The browser download
controls save `activity-diagram.png` (`image/png`) and
`activity-diagram.puml` (`text/plain`) from that same generation result. No
permanent server-side result files are needed. Editing any table clears the
preview and both downloads until the user generates the diagram again.

Activity generation supports the constrained directed-graph subset described
above: one initial node, binary decisions, explicit decision/merge associations
for converging branches, structured fork/join regions, nested decisions within
supported regions, and flat partitions. Loops, cyclic graphs, multiway
decisions, nested forks, flow-final nodes, and unstructured crossing control
flow remain unsupported. An incomplete but persistence-valid activity can be
saved, while generation requires a complete, supported activity structure.
Drafts and persisted snapshots survive page navigation within the current
session. External file changes are not detected automatically; snapshots can
become stale, concurrent writers are not locked, and related table saves are
not a multi-file transaction.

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

The headless generation request contains the complete current `ActivityDiagram`
draft. `GenerateActivityDiagramUseCase` passes it to the existing activity
source generator and then to the shared `PlantUmlRendererPort`. The immutable
result contains the exact PlantUML source and PNG bytes from that operation.
Generation does not reload or save CSV data and does not write permanent result
files. Persistence-integrity, generation-readiness, PlantUML compatibility,
and renderer failures remain separately identifiable. Compatibility errors
retain structured validation issues; renderer failures are wrapped in
`ActivityRenderingError` with their original cause chained.

Unified application composition loads the central settings once, creates the
shared renderer once, and constructs deployment, component, and activity
dependencies without loading CSV data, generating source, or rendering images.
The activity controller is obtained from the composed container; invoking
`load()`, `save_table(...)`, or `generate(...)` performs the corresponding
application operation. For example:

```python
from pathlib import Path

from uml_diagrams.composition_root.compose_app import compose_app

container = compose_app(project_root=Path.cwd())
activity = container.activity.activity_controller
model = activity.load()  # Explicit application execution, after composition.
```

The activity path is resolved centrally relative to the project root unless an
absolute path is configured. Settings loading and composition do not require the
directory or CSV files to exist; an explicit load reports missing files through
the activity persistence error contract. Regression tests use independent
`tests/fixtures/activity/` data and temporary copies rather than mutable
application sample data.

This example shows the implemented headless assembly. Replace both absolute
paths with paths available on the machine running the script:

```python
from pathlib import Path

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    GenerateActivityDiagramRequest,
)
from uml_diagrams.diagrams.activity.application.services.plantuml_generator import (
    ActivityPlantUmlSourceGenerator,
)
from uml_diagrams.diagrams.activity.application.use_cases.generate_activity_diagram_use_case import (
    GenerateActivityDiagramUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.load_activity_use_case import (
    LoadActivityUseCase,
)
from uml_diagrams.diagrams.activity.application.use_cases.save_activity_table_use_case import (
    SaveActivityTableUseCase,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_reader import (
    ActivityCsvReader,
)
from uml_diagrams.diagrams.activity.infrastructure.persistence.csv_activity_writer import (
    ActivityCsvWriter,
)
from uml_diagrams.diagrams.activity.interface_adapters.activity_controller import (
    ActivityController,
)
from uml_diagrams.infrastructure.rendering.plantuml_png_renderer import (
    PlantUmlPngRenderer,
)

data_directory = Path(r"C:\path\to\data\activity")
plantuml_jar = Path(r"C:\path\to\plantuml.jar")
controller = ActivityController(
    LoadActivityUseCase(ActivityCsvReader(data_directory)),
    SaveActivityTableUseCase(ActivityCsvWriter(data_directory)),
    GenerateActivityDiagramUseCase(
        ActivityPlantUmlSourceGenerator(),
        PlantUmlPngRenderer(plantuml_jar_path=plantuml_jar),
    ),
)
persisted = controller.load()
draft = persisted  # Replace with an edited immutable ActivityDiagram as needed.
result = controller.generate(GenerateActivityDiagramRequest(draft))
print(result.plantuml_source)
print(f"Generated PNG bytes: {len(result.png_bytes)}")
```
