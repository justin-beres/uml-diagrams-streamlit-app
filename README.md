# UML Diagram Streamlit App

This repository contains one Streamlit application shell and independently
reusable diagram packages. The unified app currently presents five pages; only
the existing deployment implementation is complete, and it remains available
through a separate standalone launch command until its Phase 3 integration.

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

- **Deployment Diagram** ? placeholder; integration of the existing deployment
  editor is scheduled for Phase 3.
- **Component Diagram** ? functionality under development.
- **Activity Diagram** ? functionality under development.
- **Sequence Diagram** ? functionality under development.
- **Quality Attribute Utility Tree** ? functionality under development.

The unified page lifecycle and navigation are in place, but these pages do not
yet provide diagram editing or generation.

## Run the standalone deployment application

```powershell
python -m streamlit run src/uml_diagrams/diagrams/deployment/main.py
```

This launches the existing deployment application with its eight editable
source tables, per-table saves, validation, and preview/download flow. Diagram
preview uses current editor values and does not implicitly save CSV changes.
This standalone app remains the working deployment GUI; the unified
Deployment Diagram page is still a placeholder.

## Run tests

```powershell
python -m pytest
```
