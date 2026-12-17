# src/main/main.py

"""Streamlit entry point for the unified diagram application."""

from pathlib import Path

from uml_diagrams.composition_root.compose_app import compose_app


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    container = compose_app(project_root=project_root)
    container.streamlit_app.run()


if __name__ == "__main__":
    main()
