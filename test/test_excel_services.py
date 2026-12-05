from datetime import date
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from database.Concert import Concert
from database.excel_service import (
    ExcelFileError,
    export_concerts_to_excel,
    import_concerts_from_excel,
)


@pytest.fixture
def sample_concert():
    return [
        Concert(
            date="2026-11-22",
            title="Elektra",
            city="Zurich",
            institution="Opernhaus Zurich",
            price=35.0,
            typology="Opera",
            subtypology="Sottotipologia",
            program="Elektra",
            comment="Opening night",
        ),
        Concert(
            date="2026-11-27",
            title="Concerto",
            city="Milano",
            institution="Sinfonica di Milano",
            price=15.0,
            typology="Concerto",
            subtypology="Sinfonico",
            program="Beethoven",
            comment=None,
        ),
    ]


def create_excel_file(
    file_path: Path,
    headers: list[str],
    rows: list[tuple],
):
    """Create an Excel file for import tests."""
    workbook = Workbook()
    worksheet = workbook.active

    worksheet.append(headers)

    for row in rows:
        worksheet.append(row)

    workbook.save(file_path)
    workbook.close()


### Export tests ###
def test_export_creates_excel_file(tmp_path, sample_concert):
    file_path = tmp_path / "concerti.xlsx"

    export_concerts_to_excel(sample_concert, file_path)

    assert file_path.exists()


def test_export_writes_correct_data(tmp_path, sample_concert):
    file_path = tmp_path / "concerti.xlsx"

    export_concerts_to_excel(sample_concert, file_path)

    workbook = load_workbook(file_path, data_only=True)
    worksheet = workbook.active

    assert worksheet.title == "Concerti"
    assert worksheet.max_row == 3

    assert worksheet["A1"].value == "Data"
    assert worksheet["B1"].value == "Luogo"
    assert worksheet["C1"].value == "Istituzione"
    assert worksheet["D1"].value == "Titolo"
    assert worksheet["E1"].value == "Prezzo"

    assert worksheet["B2"].value == "Zurich"
    assert worksheet["C2"].value == "Opernhaus Zurich"
    assert worksheet["D2"].value == "Elektra"
    assert worksheet["E2"].value == 35.0

    assert worksheet["B3"].value == "Milano"
    assert worksheet["D3"].value == "Concerto"
    assert worksheet["E3"].value == 15.0

    workbook.close()


def test_export_uses_correct_excel_types(tmp_path, sample_concert):
    file_path = tmp_path / "concerti.xlsx"

    export_concerts_to_excel(sample_concert, file_path)

    workbook = load_workbook(file_path, data_only=True)
    worksheet = workbook.active

    assert isinstance(worksheet["A2"].value, date)
    assert isinstance(worksheet["E2"].value, (int, float))

    assert worksheet["A2"].number_format == "DD/MM/YYYY"
    assert worksheet["E2"].number_format == '#,##0.00 "€"'

    workbook.close()


def test_export_freezes_headers(tmp_path, sample_concert):
    file_path = tmp_path / "concerti.xlsx"

    export_concerts_to_excel(sample_concert, file_path)

    workbook = load_workbook(file_path)
    worksheet = workbook.active

    assert worksheet.freeze_panes == "A2"
    assert worksheet.auto_filter.ref is not None

    workbook.close()


### Import tests ###
def test_import_reads_exported_file(tmp_path, sample_concert):
    file_path = tmp_path / "concerti.xlsx"

    export_concerts_to_excel(sample_concert, file_path)

    result = import_concerts_from_excel(file_path)

    assert len(result.concerts) == 2
    assert result.errors == []
    assert result.skipped == []

    assert result.concerts[0] == sample_concert[0]
    assert result.concerts[1] == sample_concert[1]


def test_import_skips_existing_duplicates(tmp_path):
    file_path = tmp_path / "concerti.xlsx"

    create_excel_file(
        file_path,
        ["Data", "Titolo", "Istituzione"],
        [
            (date(2026, 11, 22), "ELEKTRA", "    opernhaus zurich  "),
        ],
    )

    existing = [
        Concert(
            date="2026-11-22",
            title="Elektra",
            institution="Opernhaus Zurich",
        )
    ]

    result = import_concerts_from_excel(file_path, existing)

    assert result.concerts == []
    assert result.errors == []
    assert len(result.skipped) == 1
    assert result.skipped[0].row_number == 2


def test_import_skips_duplicates_within_file(tmp_path):
    file_path = tmp_path / "concerti.xlsx"

    create_excel_file(
        file_path,
        ["Data", "Titolo", "Istituzione"],
        [
            (date(2026, 11, 22), "Elektra", "Opernhaus Zurich"),
            (date(2026, 11, 22), "ELEKTRA", "    opernhaus zurich  "),
        ],
    )

    result = import_concerts_from_excel(file_path)

    assert len(result.concerts) == 1
    assert len(result.skipped) == 1
    assert result.skipped[0].row_number == 3


def test_import_reports_invalid_rows(tmp_path):
    file_path = tmp_path / "concerti.xlsx"

    create_excel_file(
        file_path,
        ["Data", "Titolo", "Prezzo"],
        [
            ("data", "Concerto", 20.0),
            (date(2026, 11, 22), None, 35.0),
            (date(2026, 11, 22), "Concerto", "prezzo"),
        ],
    )

    result = import_concerts_from_excel(file_path)

    assert result.concerts == []
    assert result.skipped == []
    assert len(result.errors) == 3

    assert result.errors[0].row_number == 2
    assert result.errors[1].row_number == 3
    assert result.errors[2].row_number == 4

    assert "Data" in result.errors[0].message
    assert "titolo" in result.errors[1].message
    assert "Prezzo non valido" in result.errors[2].message


def test_import_requires_date_and_title(tmp_path):
    file_path = tmp_path / "concerti.xlsx"

    create_excel_file(
        file_path,
        ["Data", "Prezzo", "Istituzione"],
        [],
    )

    with pytest.raises(ExcelFileError):
        import_concerts_from_excel(file_path)


def test_import_accepts_missing_optional_columns(tmp_path):
    file_path = tmp_path / "concerti.xlsx"

    create_excel_file(
        file_path,
        ["Data", "Titolo"],
        [
            (date(2026, 11, 22), "Concerto"),
        ],
    )

    result = import_concerts_from_excel(file_path)

    assert len(result.concerts) == 1
    assert result.errors == []

    concert = result.concerts[0]

    assert concert.date == "2026-11-22"
    assert concert.title == "Concerto"
    assert concert.institution is None
    assert concert.price == 0.0
    assert concert.typology is None
    assert concert.subtypology is None
    assert concert.program is None
    assert concert.comment is None
