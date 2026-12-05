import builtins
import csv
from dataclasses import dataclass
from datetime import date, datetime
from io import StringIO
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from database.Concert import Concert

### Excel structure ###
HEADERS = [
    "Data",
    "Luogo",
    "Istituzione",
    "Titolo",
    "Prezzo",
    "Tipologia",
    "Sottotipologia",
    "Programma",
    "Commento",
]

COLUMN_WIDTHS = {
    "Data": 14,
    "Luogo": 24,
    "Istituzione": 24,
    "Titolo": 32,
    "Prezzo": 14,
    "Tipologia": 20,
    "Sottotipologia": 22,
    "Programma": 40,
    "Commento": 40,
}


### Import result structures ###
@dataclass
class ImportRowError:
    row_number: int
    row_data: str
    message: str


@dataclass
class ImportResult:
    concerts: list[Concert]
    errors: list[ImportRowError]
    skipped: list[ImportRowError]


class ExcelFileError(Exception):
    """Raised when an Excel file has an invalid structure."""


### Utility functions ###
def normalize_text(value: str | None) -> str:
    """Normalize text for comparison."""
    return " ".join((value or "").split()).casefold()


def get_duplicated_key(concert: Concert) -> tuple[str, str, str]:
    """Return the key used to identify duplicate concerts."""
    return (
        concert.date.strip(),
        normalize_text(concert.institution),
        normalize_text(concert.title),
    )


def format_row_data(values: tuple) -> str:
    """Convert an Excel row into a CSV-like string."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(values)
    return output.getvalue().strip()


def parse_date(value) -> str:
    """Convert an Excel date value into YYYY-MM-DD format."""
    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, str):
        value = value.strip()

        for date_format in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(value, date_format).date().isoformat()
            except ValueError:
                continue

    raise ValueError("Data non valida. Usa il formato DD/MM/YYYY.")


def parse_price(value) -> float:
    """Convert an Excel price value into a float."""
    if value is None or value == "":
        return 0.0

    if isinstance(value, bool):
        raise builtins.ValueError("Il prezzo deve essere un numero.")

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        value = value.strip().replace("€", "").replace(" ", "")

        if not value:
            return 0.0

        if "," in value:
            value = value.replace(".", "").replace(",", ".")

        try:
            return float(value)
        except ValueError as error:
            raise ValueError("Prezzo non valido.") from error

    raise ValueError("Prezzo non valido.")


def parse_optional_text(value) -> str | None:
    """Convert an optional Excel value into a string or None."""
    if value is None:
        return None

    value = str(value).strip()
    return value or None


### Export ###
def export_concerts_to_excel(
    concerts: list[Concert],
    file_path: str | Path,
) -> None:
    """Export concerts to a formatted Excel workbook."""

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Concerti"

    # Header row
    worksheet.append(HEADERS)

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="39485A",
    )

    for cell in worksheet[1]:
        cell.font = Font(
            bold=True,
            color="FFFFFF",
            size=11,
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    worksheet.row_dimensions[1].height = 26

    # Concerts row
    for concert in concerts:
        try:
            concert_date = datetime.strptime(
                concert.date,
                "%Y-%m-%d",
            ).date()
        except ValueError as error:
            raise ValueError(
                f"Data non valida per il concerto '{concert.title}': {concert.date}"
            ) from error

        worksheet.append(
            [
                concert_date,
                concert.city,
                concert.institution,
                concert.title,
                concert.price,
                concert.typology,
                concert.subtypology,
                concert.program,
                concert.comment,
            ]
        )

        row_number = worksheet.max_row

        worksheet.cell(row_number, 1).number_format = "DD/MM/YYYY"
        worksheet.cell(row_number, 5).number_format = '#,##0.00 "€"'

        for cell in worksheet[row_number]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # Column widths
    for index, header in enumerate(HEADERS, start=1):
        worksheet.column_dimensions[get_column_letter(index)].width = COLUMN_WIDTHS[
            header
        ]

    # Worsheet settings
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    workbook.save(file_path)
    workbook.close()


### Import ###
def import_concerts_from_excel(
    file_path: str | Path,
    existing_concerts: list[Concert] | None = None,
) -> ImportResult:
    """Read, validate and prepare concerts from an Excel workbook."""

    existing_concerts = existing_concerts or []

    workbook = load_workbook(
        file_path,
        read_only=True,
        data_only=True,
    )

    try:
        worksheet = workbook.active

        try:
            # Read and normalize headers
            header_values = next(
                worksheet.iter_rows(
                    min_row=1,
                    max_row=1,
                    values_only=True,
                )
            )
        except StopIteration:
            raise ExcelFileError("Il foglio Excel è vuoto.")

        headers = [
            str(value).strip().casefold() if value is not None else ""
            for value in header_values
        ]

        if len(headers) != len(set(headers)):
            raise ExcelFileError("Il file contiene colonne duplicate.")

        header_map = {header: index for index, header in enumerate(headers) if header}

        required_headers = {
            "data",
            "titolo",
        }

        missing_headers = required_headers - set(header_map)

        if missing_headers:
            missing = ", ".join(sorted(missing_headers))
            raise ExcelFileError(f"Colonne obbligatorie mancanti: {missing}.")

        # Prepare duplicate detection
        seen_keys = {get_duplicated_key(concert) for concert in existing_concerts}

        concerts = []
        errors = []
        skipped = []

        # Read data rows
        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=2, values_only=True), start=2
        ):
            row_data = format_row_data(row)

            # Ignore completely empty rows
            if all(value is None for value in row):
                continue

            def get_value(row, header: str):
                index = header_map.get(header.casefold())
                if index is None or index >= len(row):
                    return None
                return row[index]

            try:
                concert_date = parse_date(row, get_value("Data"))

                title = parse_optional_text(row, get_value("Titolo"))
                if not title:
                    raise ValueError("Il titolo è obbligatorio.")

                institution = parse_optional_text(row, get_value("Istituzione"))
                city = parse_optional_text(row, get_value("Luogo"))
                price = parse_price(row, get_value("Prezzo"))
                typology = parse_optional_text(row, get_value("Tipologia"))
                subtypology = parse_optional_text(row, get_value("Sottotipologia"))
                program = parse_optional_text(row, get_value("Programma"))
                comment = parse_optional_text(row, get_value("Commento"))

                concert = Concert(
                    date=concert_date,
                    title=title,
                    city=city,
                    institution=institution,
                    price=price,
                    typology=typology,
                    subtypology=subtypology,
                    program=program,
                    comment=comment,
                )

                # Check duplicates
                duplicate_key = get_duplicated_key(concert)

                if duplicate_key in seen_keys:
                    skipped.append(
                        ImportRowError(
                            row_number=row_number,
                            row_data=row_data,
                            message="Concerto già presente.",
                        )
                    )
                    continue

                seen_keys.add(duplicate_key)
                concerts.append(concert)

            except (ValueError, TypeError) as error:
                errors.append(
                    ImportRowError(
                        row_number=row_number,
                        row_data=row_data,
                        message=str(error),
                    )
                )

        return ImportResult(concerts=concerts, errors=errors, skipped=skipped)

    finally:
        workbook.close()
