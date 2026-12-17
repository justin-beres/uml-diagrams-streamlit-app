# src/infrastructure/puml_writer.py

from pathlib import Path

class PumlFileWriter:

    def write(
            self,
            out_path: Path,
            content: str,
    ) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")

