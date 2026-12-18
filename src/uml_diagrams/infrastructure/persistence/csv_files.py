from __future__ import annotations

import csv
import os
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable, Mapping, Sequence


class CsvHeaderPolicy(Enum):
    """How a CSV header is checked against the feature's expected columns."""

    REQUIRED_COLUMNS = "required-columns"
    EXACT_ORDERED = "exact-ordered"


class CsvRowWidthPolicy(Enum):
    """Whether records with a different width than their header are accepted."""

    ALLOW = "allow"
    REJECT = "reject"


class CsvBlankRowPolicy(Enum):
    KEEP = "keep"
    SKIP = "skip"


@dataclass(frozen=True, slots=True)
class CsvRecord:
    line_number: int
    values: dict[str, str | None]


def read_csv_rows(
    path: Path,
    expected_headers: Sequence[str],
    *,
    header_policy: CsvHeaderPolicy,
    row_width_policy: CsvRowWidthPolicy,
    blank_row_policy: CsvBlankRowPolicy,
) -> list[CsvRecord]:
    """Read CSV records with explicit schema and row handling policies.

    UTF-8 BOMs are accepted. REQUIRED_COLUMNS permits reordering and additional
    columns, returning all columns as mappings; feature mappers can select their
    own expected fields. DictReader-compatible short/long rows are preserved
    when ALLOW is selected.
    """
    if not path.is_file():
        raise FileNotFoundError(f"CSV source file not found: {path}")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            actual_headers = tuple(reader.fieldnames or ())
            if not actual_headers:
                raise ValueError(f"{path}: CSV header is missing or empty.")

            if header_policy is CsvHeaderPolicy.EXACT_ORDERED:
                if actual_headers != tuple(expected_headers):
                    raise ValueError(
                        f"{path}: expected CSV header {tuple(expected_headers)!r}; "
                        f"got {actual_headers!r}."
                    )
            else:
                missing = set(expected_headers) - set(actual_headers)
                if missing:
                    raise ValueError(
                        f"Missing CSV columns in {path}: {sorted(missing)}"
                    )

            records: list[CsvRecord] = []
            for row in reader:
                line_number = reader.line_num
                has_extra_values = None in row
                has_missing_values = any(value is None for value in row.values())
                if row_width_policy is CsvRowWidthPolicy.REJECT and (
                    has_extra_values or has_missing_values
                ):
                    detail = (
                        "row has more fields than the header."
                        if has_extra_values
                        else "row has fewer fields than the header."
                    )
                    raise ValueError(f"{path}:{line_number}: {detail}")

                values = {
                    str(header): row.get(header)
                    for header in actual_headers
                    if header is not None
                }
                if blank_row_policy is CsvBlankRowPolicy.SKIP and not any(
                    (value or "").strip() for value in values.values()
                ):
                    continue
                records.append(CsvRecord(line_number, values))
            return records
    except PermissionError as exc:
        raise PermissionError(f"Cannot read CSV source file {path}.") from exc
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"Could not decode CSV source file {path} as UTF-8: {exc}"
        ) from exc
    except csv.Error as exc:
        raise ValueError(f"Could not parse CSV source file {path}: {exc}") from exc
    except OSError as exc:
        raise OSError(f"Could not read CSV source file {path}: {exc}") from exc


def write_csv_atomically(
    path: Path,
    headers: Sequence[str],
    rows: Iterable[Mapping[str, object | None]],
) -> None:
    """Write one CSV file to a same-directory temporary, then atomically replace.

    The temporary file is closed before os.replace, which is required for
    replacement on Windows. The destination is never truncated before the new
    complete file is ready.
    """
    temporary_path: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            prefix=f".{path.stem}-",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as target:
            temporary_path = Path(target.name)
            writer = csv.DictWriter(
                target,
                fieldnames=tuple(headers),
                lineterminator="\n",
                extrasaction="raise",
            )
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary_path, path)
    except PermissionError as exc:
        raise PermissionError(f"Cannot write CSV destination {path}.") from exc
    except OSError as exc:
        raise OSError(f"Could not write CSV destination {path}: {exc}") from exc
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                # Do not hide the write or replace failure with a cleanup error.
                pass
