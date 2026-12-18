from __future__ import annotations

import csv
from pathlib import Path

import pytest

import uml_diagrams.infrastructure.persistence.csv_files as csv_files
from uml_diagrams.infrastructure.persistence.csv_files import (
    CsvBlankRowPolicy,
    CsvHeaderPolicy,
    CsvRowWidthPolicy,
    read_csv_rows,
    write_csv_atomically,
)


HEADERS = ("id", "label", "optional")


def _read(
    path: Path,
    *,
    header: CsvHeaderPolicy = CsvHeaderPolicy.EXACT_ORDERED,
    width: CsvRowWidthPolicy = CsvRowWidthPolicy.REJECT,
    blank: CsvBlankRowPolicy = CsvBlankRowPolicy.SKIP,
):
    return read_csv_rows(
        path,
        HEADERS,
        header_policy=header,
        row_width_policy=width,
        blank_row_policy=blank,
    )


def test_reader_supports_utf8_bom_and_quoted_commas_quotes_and_newlines(
    tmp_path: Path,
) -> None:
    path = tmp_path / "quoted.csv"
    path.write_bytes(
        (
            '\ufeffid,label,optional\n'
            '1,"comma, quote ""inside"" and\nnewline",é\n'
        ).encode("utf-8")
    )

    records = _read(path)

    assert len(records) == 1
    assert records[0].values == {
        "id": "1",
        "label": 'comma, quote "inside" and\nnewline',
        "optional": "é",
    }


def test_required_header_policy_accepts_reordering_and_additional_columns(
    tmp_path: Path,
) -> None:
    path = tmp_path / "extended.csv"
    path.write_text("optional,extra,id,label\nvalue,ignored,1,Name\n", encoding="utf-8")

    records = _read(
        path,
        header=CsvHeaderPolicy.REQUIRED_COLUMNS,
        width=CsvRowWidthPolicy.ALLOW,
    )

    assert records[0].values == {
        "optional": "value",
        "extra": "ignored",
        "id": "1",
        "label": "Name",
    }


@pytest.mark.parametrize(
    ("header", "contents"),
    [
        (CsvHeaderPolicy.EXACT_ORDERED, "label,id,optional\nName,1,\n"),
        (CsvHeaderPolicy.EXACT_ORDERED, "id,label,optional,extra\n1,Name,,x\n"),
        (CsvHeaderPolicy.REQUIRED_COLUMNS, "id,label\n1,Name\n"),
    ],
)
def test_reader_rejects_headers_according_to_selected_policy(
    tmp_path: Path, header: CsvHeaderPolicy, contents: str
) -> None:
    path = tmp_path / "headers.csv"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match="header|columns"):
        _read(path, header=header, width=CsvRowWidthPolicy.ALLOW)


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("id,label,optional\n1,Name\n", "fewer fields"),
        ("id,label,optional\n1,Name,,extra\n", "more fields"),
    ],
)
def test_reader_can_reject_short_and_long_rows(
    tmp_path: Path, contents: str, message: str
) -> None:
    path = tmp_path / "ragged.csv"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        _read(path)


def test_allow_width_policy_preserves_dictreader_short_and_long_row_behavior(
    tmp_path: Path,
) -> None:
    path = tmp_path / "ragged.csv"
    path.write_text(
        "id,label,optional\n1,Short\n2,Long,value,ignored\n", encoding="utf-8"
    )

    records = _read(path, width=CsvRowWidthPolicy.ALLOW)

    assert records[0].values["optional"] is None
    assert records[1].values == {"id": "2", "label": "Long", "optional": "value"}


def test_blank_rows_can_be_skipped_or_preserved_and_header_only_is_empty(
    tmp_path: Path,
) -> None:
    path = tmp_path / "blank.csv"
    path.write_text("id,label,optional\n,,,\n1,Name,\n", encoding="utf-8")

    skipped = _read(path, width=CsvRowWidthPolicy.ALLOW)
    preserved = _read(
        path,
        width=CsvRowWidthPolicy.ALLOW,
        blank=CsvBlankRowPolicy.KEEP,
    )
    header_only = tmp_path / "empty.csv"
    header_only.write_text("id,label,optional\n", encoding="utf-8")

    assert len(skipped) == 1
    assert len(preserved) == 2
    assert preserved[0].values == {"id": "", "label": "", "optional": ""}
    assert _read(header_only) == []


def test_reader_reports_missing_file_and_permission_failure(
    tmp_path: Path, monkeypatch
) -> None:
    with pytest.raises(FileNotFoundError, match="missing.csv"):
        _read(tmp_path / "missing.csv")

    path = tmp_path / "blocked.csv"
    path.write_text("id,label,optional\n", encoding="utf-8")
    original_open = Path.open

    def deny_open(self, *args, **kwargs):
        if self == path:
            raise PermissionError("denied")
        return original_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny_open)
    with pytest.raises(PermissionError, match="Cannot read CSV"):
        _read(path)


def test_reader_reports_invalid_utf8_with_source_path(tmp_path: Path) -> None:
    path = tmp_path / "invalid-utf8.csv"
    path.write_bytes(b"id,label,optional\n1,\xff,\n")

    with pytest.raises(ValueError, match="invalid-utf8.csv.*UTF-8"):
        _read(path)


def test_atomic_writer_preserves_schema_values_and_empty_tables(tmp_path: Path) -> None:
    path = tmp_path / "data.csv"
    rows = [
        {"id": "one", "label": 'a,"b"\nnext', "optional": "café"},
        {"id": "two", "label": "plain", "optional": None},
    ]

    write_csv_atomically(path, HEADERS, rows)

    with path.open(encoding="utf-8", newline="") as source:
        assert list(csv.reader(source)) == [
            list(HEADERS),
            ["one", 'a,"b"\nnext', "café"],
            ["two", "plain", ""],
        ]

    write_csv_atomically(path, HEADERS, [])
    assert path.read_text(encoding="utf-8") == "id,label,optional\n"
    assert list(tmp_path.glob(".data-*.tmp")) == []


def test_atomic_writer_replaces_existing_file_and_uses_unique_temp_names(
    tmp_path: Path, monkeypatch
) -> None:
    path = tmp_path / "atomic.csv"
    path.write_text("old contents\n", encoding="utf-8")
    names: list[str] = []
    original_named_temporary_file = csv_files.tempfile.NamedTemporaryFile

    def record_temp_name(*args, **kwargs):
        handle = original_named_temporary_file(*args, **kwargs)
        names.append(handle.name)
        return handle

    monkeypatch.setattr(csv_files.tempfile, "NamedTemporaryFile", record_temp_name)
    for identifier in ("one", "two"):
        write_csv_atomically(path, ("id",), [{"id": identifier}])

    assert len(names) == 2
    assert len(set(names)) == 2
    assert path.read_text(encoding="utf-8") == "id\ntwo\n"
    assert list(tmp_path.glob(".atomic-*.tmp")) == []


def test_atomic_writer_closes_temp_file_before_replace(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "closed.csv"
    original_replace = csv_files.os.replace
    handles = []
    original_named_temporary_file = csv_files.tempfile.NamedTemporaryFile

    def track_temp(*args, **kwargs):
        handle = original_named_temporary_file(*args, **kwargs)
        handles.append(handle)
        return handle

    def check_closed(source, destination):
        assert handles[-1].closed
        original_replace(source, destination)

    monkeypatch.setattr(csv_files.tempfile, "NamedTemporaryFile", track_temp)
    monkeypatch.setattr(csv_files.os, "replace", check_closed)

    write_csv_atomically(path, ("id",), [{"id": "closed-before-replace"}])

    assert path.read_text(encoding="utf-8") == "id\nclosed-before-replace\n"


def test_temporary_write_failure_preserves_destination_and_cleans_temp(
    tmp_path: Path, monkeypatch
) -> None:
    path = tmp_path / "existing.csv"
    path.write_text("original\n", encoding="utf-8")
    original_writer = csv_files.csv.DictWriter

    class FailingWriter:
        def __init__(self, *args, **kwargs):
            self._writer = original_writer(*args, **kwargs)

        def writeheader(self):
            self._writer.writeheader()

        def writerows(self, rows):
            self._writer.writerow({"id": "partial"})
            raise OSError("write failed")

    monkeypatch.setattr(csv_files.csv, "DictWriter", FailingWriter)
    with pytest.raises(OSError, match="write failed"):
        write_csv_atomically(path, ("id",), [{"id": "new"}])

    assert path.read_text(encoding="utf-8") == "original\n"
    assert list(tmp_path.glob(".existing-*.tmp")) == []


def test_temporary_file_creation_failure_preserves_destination(
    tmp_path: Path, monkeypatch
) -> None:
    path = tmp_path / "existing.csv"
    path.write_text("original\n", encoding="utf-8")

    def fail_create(*args, **kwargs):
        raise PermissionError("cannot create temporary file")

    monkeypatch.setattr(csv_files.tempfile, "NamedTemporaryFile", fail_create)
    with pytest.raises(PermissionError, match="Cannot write CSV destination"):
        write_csv_atomically(path, ("id",), [{"id": "new"}])

    assert path.read_text(encoding="utf-8") == "original\n"
    assert list(tmp_path.glob(".existing-*.tmp")) == []


def test_replace_failure_preserves_destination_and_cleans_temp(
    tmp_path: Path, monkeypatch
) -> None:
    path = tmp_path / "existing.csv"
    path.write_text("original\n", encoding="utf-8")

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr(csv_files.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        write_csv_atomically(path, ("id",), [{"id": "new"}])

    assert path.read_text(encoding="utf-8") == "original\n"
    assert list(tmp_path.glob(".existing-*.tmp")) == []
