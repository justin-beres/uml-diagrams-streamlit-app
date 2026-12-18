# Repository guidance for coding agents

## Project

Software Architecture Diagram Studio is a Python/Streamlit modular monolith that edits CSV relationship tables and generates Deployment, Component, and constrained Activity diagrams. Sequence and Quality Attribute Utility Tree are placeholders.

Read the [architecture guide](docs/architecture.md), [developer guide](docs/developer-guide.md), and [runbook](docs/runbook.md) before changing an architectural boundary or operational workflow. The architecture guide describes the actual differences among the features.

## Constraints

- Inspect the current source and tests before proposing changes; do not infer behavior from names alone.
- Preserve feature-specific semantics, domain models, DTOs, and controller contracts. Do not introduce a universal diagram model or page framework without explicit approval.
- Keep application use cases independent of concrete infrastructure. Use application-owned ports for external technical capabilities.
- Keep Streamlit behavior, DataFrames, widgets, and session state in presentation modules.
- Reuse shared technical infrastructure where it fits without coupling feature semantics.
- Keep dependency construction in the composition root; composition must not run feature use cases.
- Avoid global mutable user state.
- Preserve selected-table save integrity: validate the full draft and resulting persisted candidate before writing the selected table when the feature contract requires it.
- Keep CSV schemas feature-owned. A save changes one selected CSV; do not add hidden cascading saves or deletions.
- Do not broaden the approved Activity subset or implement Sequence, Utility Tree, or remote persistence as part of unrelated work.

## Tests and data

- Run focused tests for the changed feature, then `python -m pytest -q` and `python -m pip check` when appropriate.
- Use independent canonical fixtures under `tests/fixtures/`; persistence tests should copy fixtures into temporary directories.
- Do not use mutable application datasets as fixed regression expectations or modify checked-in `data/` during tests.
- Preserve historical diagram result files and application resources.
- Do not weaken or remove tests to make a change pass.

## Security and repository operations

- Do not inspect or disclose ignored environment or credential files. Never place credentials in source, logs, or documentation.
- Do not add a license, claim redistribution rights, or assert a hosted deployment without an owner decision and evidence.
- Do not commit, stage, push, merge, tag, publish, deploy, switch branches, or discard developer changes unless the developer explicitly authorizes that exact operation.
- Report tests, manual verification, assumptions, and environmental limitations accurately.

## Documentation maintenance

Update relevant Markdown and PlantUML diagrams when documented behavior or architecture changes. PlantUML is the diagram source of truth; regenerate the corresponding SVG rather than editing the SVG directly. Keep relative links valid and preserve the documented distinction between implemented behavior and future work.
