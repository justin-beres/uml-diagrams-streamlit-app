# Developer guide

## Development environment

The package declares Python `>=3.12`, Streamlit `>=1.56,<2.0`, pandas `>=2.2,<4.0`, setuptools build support, and pytest `>=8,<10` in the `dev` extra. Java and the configured PlantUML JAR are needed for actual diagram rendering. A standard Windows PowerShell setup is:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pip check
python -m pytest -q
```

This is the documented setup procedure; a clean-environment installation was not independently tested during DOC-2.

## Repository organization

The application source is in `src/uml_diagrams/`. The unified entry point is `src/main/main.py`. Feature code is under `diagrams/deployment/`, `diagrams/component/`, and `diagrams/activity/`. Shared application, infrastructure, composition, and unified GUI code is in top-level packages. Regression tests are in `tests/`; independent feature fixtures are under `tests/fixtures/`.

![Python package structure](diagrams/application-package-structure.svg)

[PlantUML source](diagrams/application-package-structure.puml)

## Architecture conventions

This is a modular monolith with feature-oriented layered architecture, ports and adapters, dependency inversion, centralized dependency composition, and shared technical infrastructure. Component and Activity use explicit domain packages and application boundaries aligned with Clean Architecture principles. Deployment retains its earlier DTO-centered organization and feature composition modules; do not describe or refactor all features as if they were structurally identical.

Activity is the best current reference for preferred feature separation:

- **Domain** (`activity/domain/`): immutable semantic entities, enums, structured flow analysis, and persistence/generation validation.
- **Application** (`activity/application/`): DTOs, application-owned reader/writer ports, use cases, PlantUML generation/compatibility services, and application exceptions.
- **Controller/interface adapter** (`activity/interface_adapters/`): stateless delegation to injected use cases.
- **Infrastructure** (`activity/infrastructure/`): typed feature configuration and CSV adapters that implement application-owned contracts.
- **Presentation** (`activity/gui/streamlit/`): table definitions, DataFrame mapping, widgets, session state, request construction, feedback, preview, and downloads.
- **Composition** (`composition_root/`): constructs concrete adapters and use cases and binds feature pages to the unified shell.

Application code should depend on domain behavior and application-owned ports, not concrete CSV or rendering adapters. Streamlit and pandas behavior belongs in presentation. The composition root may depend on concrete implementations to assemble the runtime; composition constructs dependencies but should not execute page operations. Use explicit identifiers and feature-specific semantic models. Do not introduce a universal diagram schema or common controller API just because features share technical services.

The shared renderer port is at `application/ports/plantuml_renderer.py`; the concrete Java/JAR adapter is under `infrastructure/rendering/`. Expected renderer operational failures use the application-owned `PlantUmlRenderingError`; Activity translates this into its feature-level `ActivityRenderingError` while preserving cause chaining. Unexpected programming errors should remain distinguishable. Shared CSV helpers provide low-level parsing and one-file atomic replacement; feature adapters own schemas and row-to-model conversions.

## Persistence and validation

Feature schemas remain independent. The shared CSV utilities do not define one universal feature model. For selected-table persistence, follow the relevant feature contract: validate the complete current draft, build a candidate persisted model with only the chosen table replaced, validate the candidate, write only the chosen CSV, and advance the persisted snapshot only after success. Other unsaved table drafts must remain available. For example, save new nodes before a dependent edge table. Remove and save dependent records before deleting referenced records.

Activity distinguishes persistence integrity, generation readiness, and PlantUML compatibility. Persistence validation permits some incomplete authoring states; generation readiness requires the supported renderable graph. Do not duplicate semantic validation in the GUI or treat generation readiness as a save requirement.

Each single-file replacement is atomic, but there is no multi-file transaction, cross-session lock, optimistic concurrency control, external file change detection, or full crash-durability guarantee. Keep these limits visible in user-facing documentation and tests.

## Presentation conventions

The unified Streamlit shell and navigation are under `gui/streamlit/`. Pages delegate feature operations through their controllers. Keep each feature's table definitions and orchestration in its feature presentation package. Reuse shared helpers such as `data_editor.py`, `table_session.py`, and `diagram_preview.py` without forcing a universal page framework.

Activity keeps distinct values for the persisted snapshot, durable draft DataFrames, Streamlit widget state, preview result, preview input snapshot, and stale indicator. Use namespaced session keys and avoid module-level mutable user state. Explicit generation consumes current editor values; ordinary reruns and navigation should not save or regenerate. A changed input invalidates prior preview downloads, and a matching unchanged preview can survive reruns and navigation in that session.

## Tests and fixture isolation

Tests are organized across model/validation, application use cases, persistence adapters, controllers, configuration/composition, architecture boundaries, Streamlit AppTests, and actual Java/PlantUML rendering. Run focused tests while iterating, then the full suite:

```powershell
python -m pytest -q
python -m pip check
```

Canonical fixtures under `tests/fixtures/deployment/`, `component/`, and `activity/` are independent regression inputs. Persistence tests should copy fixtures into per-test temporary directories and use temporary configuration that points at those copies. Do not use mutable `data/` samples as fixed regression expectations or write to them in tests. Preserve the historical Deployment PNG and PlantUML outputs.

The suite includes presentation-level save ordering coverage for new nodes referenced by an unsaved edge and new control-node pairs referencing unsaved nodes. It also protects expected `PlantUmlRenderingError` translation, cause chaining, unexpected renderer exception propagation, and successful actual rendering. Use doubles for focused contract tests and actual configured Java/JAR rendering where integration behavior matters; avoid duplicating expensive integration runs without a gap.

## Adding a diagram feature

Use this incremental procedure, adapting it to evidence and approval:

1. Perform a read-only semantic and architecture assessment.
2. Define the supported subset and explicitly identify unsupported semantics.
3. Establish feature-specific entities and enums.
4. Define persistence-integrity and generation validation rules.
5. Verify PlantUML conformance with actual rendering.
6. Define application ports, DTOs, and use cases.
7. Implement feature-specific persistence adapters and selected-table integrity.
8. Implement a stateless controller.
9. Add typed feature settings and composition through the central root.
10. Implement presentation-owned table definitions, mapping, session state, and page orchestration.
11. Bind the page to unified navigation without changing unrelated features.
12. Add independent canonical fixtures and isolated test datasets.
13. Run focused, integrated, and full regression checks plus architecture boundaries.
14. Perform developer browser acceptance, including real browser downloads where relevant.
15. Update the operational and architecture documentation and diagrams.
16. Obtain developer review before commit, push, or merge.

Future features should reuse technical infrastructure where it fits while retaining independent semantics. This guide does not design or implement the Sequence feature.

## Diagram maintenance

PlantUML `.puml` files under `docs/diagrams/` are the editable source of truth; SVG files are generated artifacts. When an implementation contract changes, update the relevant diagram source, render the SVG using the configured local JAR, then check the rendered output and documentation links. Do not edit SVGs independently.

Example verified command from the repository root:

```powershell
java -jar resources/plantuml/plantuml-mit-1.2026.10.jar -tsvg docs/diagrams/system-context.puml
```

To render all approved diagrams from PowerShell:

```powershell
Get-ChildItem docs/diagrams/*.puml | ForEach-Object {
    java -jar resources/plantuml/plantuml-mit-1.2026.10.jar -tsvg $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "PlantUML failed for $($_.Name)" }
}
```

## Maintainer workflow

The repository history shows incremental feature branches and regression gates. A recommended change workflow is: inspect current implementation; agree on scope; isolate work on an authorized feature branch; implement with focused tests; run full regression, boundary checks, and protected-file checks; perform manual acceptance; review the diff; then use the developer-approved commit, push, pull request, merge, and post-merge verification workflow. These are maintainer practices, not an implemented CI/CD pipeline. The repository does not establish an automated build or release workflow.

## Known limitations and deferred work

There is no built-in authentication/authorization, hosted production topology, automated backup or monitoring, multi-file transaction, cross-session locking, optimistic concurrency, or external-file change detection. Deployment and Component retain different internal architecture from Activity. Activity implements a constrained acyclic subset, not full UML. Sequence and Utility Tree remain placeholders. Licensing is unresolved. Keep these as explicit limitations unless separately designed and authorized.
