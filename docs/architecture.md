# Software architecture

## Purpose and scope

Software Architecture Diagram Studio is a Python/Streamlit modular monolith that reads and edits feature-specific CSV relationship tables and generates PlantUML source and PNG previews. This guide describes the implementation in the repository, not a proposed production system.

The application has three operational diagram features: Deployment, Component, and a constrained Activity model. Sequence and Quality Attribute Utility Tree are navigation placeholders. There is no common diagram semantic model, no independently deployed feature service, and no application-level authentication or authorization.

## Architectural overview

The application uses feature-oriented layered architecture, ports and adapters, dependency inversion, centralized dependency composition, and shared technical infrastructure. Component and Activity use explicit domain packages and application boundaries consistent with Clean Architecture principles. Deployment retains elements of its earlier organization, including a DTO-centered model and feature-specific composition modules. These differences are intentional facts about the current code structure; this document does not imply that the three feature packages are interchangeable.

![Software component architecture](diagrams/software-components.svg)

[PlantUML source](diagrams/software-components.puml)

### System context

In the documented local operating model, a user interacts through a browser with one Streamlit process. That process reads and saves configured CSV files. For diagram generation it asks a local Java runtime to execute the configured PlantUML JAR. The generated PNG and PlantUML source are returned to the browser as download payloads.

![System context](diagrams/system-context.svg)

[PlantUML source](diagrams/system-context.puml)

## Feature boundaries

Each diagram feature has its own data representation, validation, CSV mapping, controllers, and presentation workflow. Shared technical services do not impose shared diagram semantics.

| Feature | Model and application organization | Persistence and presentation |
|---|---|---|
| Deployment | `DeploymentData` and related records are declared in `deployment/application/deployment_diagram_dtos.py`; validation and use cases are in the application package. The package does not have a separate `domain` directory. | Deployment-specific CSV readers/writers and schema modules; `deployment/gui/streamlit/` contains table/page rendering. Controllers are in `deployment/interface_adapters/`. Older feature composition modules remain under `deployment/composition_root/`. |
| Component | Entities and enums are in `component/domain/entities.py`; validation, DTOs, ports, and use cases are under `component/application/`. | CSV adapters are in `component/infrastructure/persistence/`; controllers are in `component/interface_adapters/`; presentation is in `component/gui/streamlit/`. |
| Activity | Immutable entities and enums are in `activity/domain/`; persistence and generation validation plus structured flow analysis are domain responsibilities. Application DTOs, reader/writer ports, use cases, and error contracts are in `activity/application/`. | CSV adapters are in `activity/infrastructure/persistence/`; `ActivityController` delegates in-process application operations; table mapping and Streamlit rendering are in `activity/gui/streamlit/`. |

The Activity feature is the clearest current example of the preferred feature separation. This is a reference for new work, not a claim that Deployment has already been reorganized to match it.

Component also has an intentionally simplified semantic model: package names act as visual grouping, and component connectors represent simplified interface assignments rather than full UML port/part signatures or composite structure. The repository does not present the Component feature as a complete UML modeling tool.

Component's five CSV tables are `components.csv` (`id, name, package_name`), `interfaces.csv` (`id, name, description`), `component_interfaces.csv` (`id, component_id, interface_id, direction`), `assembly_connectors.csv` (`id, required_assignment_id, provided_assignment_id, label`), and `component_dependencies.csv` (`id, client_component_id, supplier_component_id, dependency_kind, label`). An assembly connector selects one required assignment and one compatible provided assignment. Separate assignment endpoints let a provider remain identifiable when multiple components provide the same interface.

## Package structure and dependency direction

The main packages under `src/uml_diagrams/` are:

- `diagrams/deployment/`, `diagrams/component/`, and `diagrams/activity/`: feature-specific models, application operations, adapters, persistence, and pages.
- `application/ports/`: shared application boundary for PlantUML rendering.
- `infrastructure/config/`, `infrastructure/persistence/`, and `infrastructure/rendering/`: centralized settings, low-level CSV utilities, and Java/PlantUML PNG rendering.
- `composition_root/`: central settings-to-dependency assembly and `ApplicationContainer`.
- `gui/streamlit/`: unified shell, routing, pages, and shared presentation helpers.

At a high level, application use cases call domain behavior and application-owned ports. Concrete CSV and rendering adapters implement those boundaries. Feature presentation calls controllers or use-case-facing controllers. The composition root imports concrete settings, adapters, controllers, and the Streamlit shell to assemble the running application. It does not execute the feature operations during composition.

![Python package structure](diagrams/application-package-structure.svg)

[PlantUML source](diagrams/application-package-structure.puml)

The diagram shows principal packages and representative dependencies; it is not an exhaustive import graph.

## Configuration and dependency composition

`infrastructure/config/application_settings.py` loads `config/config.json` into typed application, PlantUML, and feature settings. Paths are resolved relative to the configured project root unless they are absolute. Configuration validation checks structure and path values, not whether all data files or the JAR already exist.

The unified composition function in `composition_root/compose_app.py` loads settings, constructs one `PlantUmlPngRenderer`, calls the Deployment, Component, and Activity composition functions with the shared renderer, and binds page renderers to the `StreamlitApp`. `ApplicationContainer` holds the resulting dependencies. The Activity controller is exposed as `container.activity.activity_controller`.

The standalone Deployment launcher calls the same central settings loader while excluding Component and Activity settings, then assembles Deployment dependencies. Unified configuration requires Deployment, Component, Activity, and PlantUML sections; standalone Deployment does not require the two other feature sections.

Composition constructs adapters and use cases. A page-level operation later loads CSV data, saves a table, or renders a diagram.

![Application startup sequence](diagrams/application-startup-sequence.svg)

[PlantUML source](diagrams/application-startup-sequence.puml)

## Application-owned ports and shared renderer

`application/ports/plantuml_renderer.py` declares `PlantUmlRendererPort.render(source: str) -> bytes` and the application-owned `PlantUmlRenderingError` expected-failure contract. The concrete `PlantUmlPngRenderer` in `infrastructure/rendering/plantuml_png_renderer.py` uses a temporary directory, writes source text, invokes `java -jar <configured-jar> -tpng`, validates the resulting PNG, and returns its bytes.

Expected operational rendering failures use `PlantUmlRenderingError`. Unexpected programming errors are not translated by Activity’s generation use case. Activity translates the declared expected error to `ActivityRenderingError` while preserving its cause. Deployment and Component use the shared renderer through their own application contracts and presentation handling; the features do not share one generation DTO or error hierarchy.

The renderer uses temporary per-call resources and does not write permanent diagram output files. The generated source is the source sent to the renderer; the PNG is returned from that same operation.

## CSV persistence and selected-table integrity

The three features own separate schemas and map their records to separate models. `infrastructure/persistence/csv_files.py` supplies low-level shared CSV operations, including schema-policy-driven reading and atomic replacement of an individual file. Feature adapters remain responsible for converting rows into feature types and translating feature-specific errors.

For a selected-table save, the general integrity pattern is:

1. Collect all current editor tables and map them into the feature draft.
2. Validate the complete draft.
3. Replace only the selected collection in a copy of the current persisted snapshot.
4. Validate that candidate persisted model.
5. Write only the selected CSV.
6. Advance the persisted snapshot only after the write succeeds.

For example, a draft may contain a new Activity node and a new edge that references it. Saving the edge first would create a persisted dataset with unresolved endpoint IDs, even though the full draft is internally consistent. The edge save is therefore rejected until the node has been saved. Deleting referenced records requires the inverse ordering: remove and save dependent relationships before saving the deletion of the referenced node or partition.

The Activity use case is `SaveActivityTableUseCase`; it receives `SaveActivityTableRequest(selected_table, draft_model, persisted_model)`, validates draft and candidate, and then calls the selected-table writer. Deployment and Component use feature-specific request and result types but apply the selected-table integrity idea.

Each CSV replacement is atomic at the individual-file level. A group of related saves is not transactional. There is no cross-session lock, optimistic concurrency control, automatic external-file change detection, or full crash-durability guarantee. Session snapshots can become stale; concurrent writers can overwrite one another.

The Activity adapter owns these ordered CSV schemas:

| File | Ordered columns |
|---|---|
| `activities.csv` | `id, name, description` |
| `activity_partitions.csv` | `id, name, display_order` |
| `activity_nodes.csv` | `id, label, node_kind, partition_id` |
| `control_node_pairs.csv` | `id, structure_kind, opening_node_id, closing_node_id` |
| `activity_edges.csv` | `id, source_node_id, target_node_id, guard, branch_order` |

The metadata table contains one activity row. Collection tables may be empty while authoring. These schemas are feature-owned; presentation definitions describe editor columns but do not serialize CSV files.

Activity CSV adapters require exact ordered headers and UTF-8 (with or without a BOM); quoted commas, quotes, multiline text, and non-ASCII values are handled through Python's CSV reader/writer. Missing optional values are stored as blank cells. Required IDs and activity name must be present. Action and decision labels are required, while control-node labels are absent. Node, edge, and control-pair references resolve by explicit IDs, never row position. Order fields are positive integers with uniqueness constraints in their relevant scope; gaps remain valid and are not renumbered. The reserved `else` guard is recognized after trimming and without case sensitivity; other guards remain descriptive text. Branch order is a rendering order, not execution priority. Empty declared partitions are retained, and distinct partition IDs remain separate lanes even when names match. A generated model must be entirely unpartitioned or have compatible assignments for every node; mixed assignment is rejected rather than inventing a lane.

![Selected-table save sequence](diagrams/activity-selected-table-save-sequence.svg)

[PlantUML source](diagrams/activity-selected-table-save-sequence.puml)

![Selected-table save workflow](diagrams/selected-table-save-workflow.svg)

[PlantUML source](diagrams/selected-table-save-workflow.puml)

## Activity feature

### Domain model

`ActivityDiagram` aggregates one `Activity`, zero or more `ActivityPartition` records, `ActivityNode` records, `ControlFlow` records, and `ControlNodePair` records. A control flow and a control pair store endpoint IDs rather than references to node objects. Nodes use `ActivityNodeKind`; explicit control associations use `ControlStructureKind`.

![Activity domain class model](diagrams/activity-domain-class.svg)

[PlantUML source](diagrams/activity-domain-class.puml)

### Validation profiles

Activity validation separates three concerns:

1. **Persistence integrity** checks the model’s records and references while permitting incomplete authoring states.
2. **Generation readiness** adds the requirements for a complete supported activity graph, including one initial node, reachable activity finals, acyclic control flow, supported branch cardinalities, and complete structured-flow consumption.
3. **PlantUML compatibility** rejects representations the supported generator cannot express safely, including mixed partition assignment and unsupported text/markup patterns.

Structured validation issues carry rule ID, profile, severity, entity information, message, guidance, and related IDs where applicable. Saving requires persistence integrity, not generation readiness.

### Supported subset

Node kinds are `initial`, `action`, `decision`, `merge`, `fork`, `join`, and `activity_final`. Decisions have two outgoing branches; the descriptive guard precedes the reserved `else` branch according to explicit branch order. Guards are descriptive labels and are not evaluated. Converging alternatives use an explicit decision/merge pair. Independently terminating alternatives do not require a fictitious merge. Forks require an associated join, and each branch must reach that join. Nested decisions inside supported fork branches are allowed; nested forks are not.

The graph must be acyclic, supported, reachable from its initial node, and consumable as nested structured regions. Partitions are flat responsibility lanes. A generated activity is either fully unpartitioned or has compatible partition assignments for all nodes. Branch and partition order values are positive explicit integers; gaps are allowed and values are not automatically renumbered.

Loops, cyclic graphs, multiway decisions, nested forks, flow-final nodes, arbitrary crossing/unstructured flow, and the complete UML Activity specification are not supported.

### Load, save, and generation

The Activity controller is stateless and delegates `load()`, `save_table(...)`, and `generate(...)`. The page loads on first visit, then retains a persisted model separately from editor drafts. Editors use presentation-owned table definitions and `activity_table_mapper.py` to map to and from the immutable model.

Each Save Changes control submits one table while the application validates the full draft and selected-table candidate. Show Diagram maps current editor values and does not write CSV. `GenerateActivityDiagramUseCase` delegates source generation to `ActivityPlantUmlSourceGenerator`; the generator performs persistence-integrity and generation-readiness checks, checks PlantUML compatibility, and constructs deterministic PlantUML source. The use case passes that source to the renderer and returns it with the corresponding PNG bytes.

![Activity generation sequence](diagrams/activity-generation-sequence.svg)

[PlantUML source](diagrams/activity-generation-sequence.puml)

## Streamlit session state and preview lifecycle

Activity uses these durable session-state keys:

| Key | Role |
|---|---|
| `activity:persisted` | Last model successfully loaded or saved in this session |
| `activity:drafts` | Deep-copied current table DataFrames |
| `activity:<table-id>:editor` | Streamlit editor widget state, namespaced per table |
| `activity:<table-id>:save` | Selected table save button key |
| `activity:show-diagram` | Explicit generation button key |
| `activity:preview` | PNG bytes, PlantUML source, and independent editor-input snapshot |
| `activity:preview-stale` | Indicates that prior input changes cleared a preview |
| `activity:download-png` | PNG download widget key, present while a valid preview is rendered |
| `activity:download-plantuml` | PlantUML download widget key, present while a valid preview is rendered |

Widget state and durable drafts are distinct. The persisted model is not mutated by unsaved editor changes. Drafts and preview survive page navigation within the Streamlit session, not a server restart or a different session.

After generation, the page compares current editor tables with a deep copy of generation inputs. A change clears preview data and download controls and displays stale-preview guidance. Unchanged reruns, navigation, and selected-table saves preserve a matching preview. Failed generation can preserve an existing preview only when it still matches current inputs; reverting an edit after invalidation does not restore old output. A new successful explicit generation is required.

![Diagram preview lifecycle](diagrams/diagram-preview-lifecycle.svg)

[PlantUML source](diagrams/diagram-preview-lifecycle.puml)

## Local runtime deployment

The evidenced local arrangement is one browser client, one Python/Streamlit application process, configured CSV files on the local filesystem, and a Java process that executes the configured PlantUML JAR. Rendering uses temporary files. Browser downloads go to the browser-managed download location.

![Local runtime deployment](diagrams/local-runtime-deployment.svg)

[PlantUML source](diagrams/local-runtime-deployment.puml)

`packages.txt` and `runtime.txt` contain hosting-related packaging declarations, but no successful hosted deployment or production topology is established by this repository. Hosted operation would need separate decisions about filesystem persistence, concurrency, access control, backups, and platform limits.

## Error handling and security constraints

Configuration errors are reported by the centralized settings loader. CSV adapters and application use cases preserve feature-specific read, mapping, write, validation, compatibility, and renderer errors where defined. Activity’s structured issues are presented with corrective guidance. Rendering invokes a local process; application code does not call remote rendering services.

The application has no built-in authentication or authorization. The documented target is local, trusted, single-user use. If hosted or exposed to untrusted users, external access controls are required. No repository license has been established; this guide does not assign reuse or redistribution rights.

## Architectural decisions and tradeoffs

The following are observed architectural decisions and tradeoffs in the implementation; not all have separate historical decision records:

- A modular monolith keeps page workflows in one Streamlit process while separating feature semantics.
- Feature-owned models avoid forcing Deployment, Component, and Activity into one generalized diagram schema.
- Shared renderer, CSV, configuration, and presentation helpers reduce duplicate technical code without merging feature behavior.
- Explicit selected-table saves reduce accidental multi-table writes, but require dependency-aware ordering.
- Atomic replacement protects one file at a time; it does not provide multi-file transactions or concurrency control.
- In-memory source/PNG results avoid permanent generation output files; downloads are user-managed browser transfers.
- Activity’s constrained graph representation makes supported control structures explicit, at the cost of excluding parts of UML Activity semantics.

## Diagram inventory

Each row links to a rendered SVG and its maintainable PlantUML source.

| Viewpoint | SVG | Source |
|---|---|---|
| System context | [system-context.svg](diagrams/system-context.svg) | [system-context.puml](diagrams/system-context.puml) |
| Software components | [software-components.svg](diagrams/software-components.svg) | [software-components.puml](diagrams/software-components.puml) |
| Local runtime deployment | [local-runtime-deployment.svg](diagrams/local-runtime-deployment.svg) | [local-runtime-deployment.puml](diagrams/local-runtime-deployment.puml) |
| Activity generation sequence | [activity-generation-sequence.svg](diagrams/activity-generation-sequence.svg) | [activity-generation-sequence.puml](diagrams/activity-generation-sequence.puml) |
| Activity selected-table save sequence | [activity-selected-table-save-sequence.svg](diagrams/activity-selected-table-save-sequence.svg) | [activity-selected-table-save-sequence.puml](diagrams/activity-selected-table-save-sequence.puml) |
| Activity domain class model | [activity-domain-class.svg](diagrams/activity-domain-class.svg) | [activity-domain-class.puml](diagrams/activity-domain-class.puml) |
| Selected-table save workflow | [selected-table-save-workflow.svg](diagrams/selected-table-save-workflow.svg) | [selected-table-save-workflow.puml](diagrams/selected-table-save-workflow.puml) |
| Application package structure | [application-package-structure.svg](diagrams/application-package-structure.svg) | [application-package-structure.puml](diagrams/application-package-structure.puml) |
| Application startup sequence | [application-startup-sequence.svg](diagrams/application-startup-sequence.svg) | [application-startup-sequence.puml](diagrams/application-startup-sequence.puml) |
| Diagram preview lifecycle | [diagram-preview-lifecycle.svg](diagrams/diagram-preview-lifecycle.svg) | [diagram-preview-lifecycle.puml](diagrams/diagram-preview-lifecycle.puml) |

## Source references

- Unified entry point: `src/main/main.py`
- Central composition and page bindings: `src/uml_diagrams/composition_root/compose_app.py`
- Application container: `src/uml_diagrams/composition_root/app_container.py`
- Central settings: `src/uml_diagrams/infrastructure/config/application_settings.py`
- Shared renderer port: `src/uml_diagrams/application/ports/plantuml_renderer.py`
- Shared renderer adapter: `src/uml_diagrams/infrastructure/rendering/plantuml_png_renderer.py`
- Shared CSV utilities: `src/uml_diagrams/infrastructure/persistence/csv_files.py`
- Activity model and validation: `src/uml_diagrams/diagrams/activity/domain/`
- Activity application operations: `src/uml_diagrams/diagrams/activity/application/use_cases/`
- Activity controller: `src/uml_diagrams/diagrams/activity/interface_adapters/activity_controller.py`
- Activity presentation: `src/uml_diagrams/diagrams/activity/gui/streamlit/`
- Regression and architecture-boundary tests: `tests/`
