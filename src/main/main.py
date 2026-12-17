# src/main/main.py

"""Transitional Streamlit entry point for the standalone deployment app."""

from pathlib import Path

from uml_diagrams.diagrams.deployment.main import run_standalone_app


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    run_standalone_app(project_root=project_root)


if __name__ == "__main__":
    main()
