# UML Diagram Streamlit App

This repository contains one Streamlit application shell and independently
reusable diagram packages. The unified app presents five pages. The deployment
page uses the completed deployment implementation; the other pages remain
placeholders.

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

## Run the unified application

```powershell
python -m streamlit run src/main/main.py
```

The left navigation contains:

- **Deployment Diagram** — eight editable source tables, individual explicit
  saves, validation, and diagram preview/download.
- **Component Diagram** — functionality under development.
- **Activity Diagram** — functionality under development.
- **Sequence Diagram** — functionality under development.
- **Quality Attribute Utility Tree** — functionality under development.

Deployment table drafts are held in the current Streamlit session. They survive
navigation between pages, but a save is required to write changes to CSV files.
Show Diagram uses the current drafts and does not save them. A preview is cleared
with a message when its source tables change; an unchanged preview remains when
you navigate away and return. Unsaved drafts are session data and do not survive
a server restart.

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
