# UML Diagram Streamlit App

Phase 1 packages the reusable diagram code under `uml_diagrams` and keeps the
deployment Streamlit interface available as a transitional standalone app.

The deployment source tables are in `data/deployment/`. Runtime paths are
configured in `config/config.json`; relative paths are resolved from the
repository root. The PlantUML renderer uses Java and the JAR in
`resources/plantuml/`. `packages.txt` declares the headless Java runtime for
Streamlit Community Cloud; install a Java runtime locally for PNG rendering.

## Environment setup

Use Python 3.12 or newer, then install the app and its development tools from
the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Verify package and tests

```powershell
python -c "import uml_diagrams; from uml_diagrams.diagrams.deployment.application.deployment_data_validation import validate_deployment_data; print(uml_diagrams.__file__)"
python -m pytest
```

## Run the standalone deployment app

```powershell
python -m streamlit run src/main/main.py
```

The app supports editing and saving the eight deployment CSV tables and
previewing/downloading a PNG generated from the current editor values. Preview
generation does not save CSV changes. The component package remains an
experimental generator and is not integrated into the Streamlit app.
