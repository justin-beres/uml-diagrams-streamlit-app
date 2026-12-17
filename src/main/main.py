# src/main/main.py

"""
Streamlit entry point: python -m streamlit run src/main/main.py.
"""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.main.compose_streamlit_app import (
    build_streamlit_app
)


def main() -> None:
    build_streamlit_app(
        project_root=PROJECT_ROOT,
    ).run()


if __name__ == "__main__":
    main()
