"""Tabular file helpers for DEV-05 imports (CSV UTF-8-BOM + XLSX)."""
import csv
from pathlib import Path

from openpyxl import load_workbook

DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫",
    "01234567890123456789.",
)


def normalize_text(value):
    """Return a stripped string with Persian/Arabic digits normalized."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).translate(DIGIT_TRANSLATION).strip()


def normalize_number(value):
    """Return numeric text ready for Decimal/int parsing."""
    text = normalize_text(value)
    return text.replace(",", "").replace("٬", "").replace(" ", "")


def _clean_headers(raw_headers):
    headers = []
    for header in raw_headers or []:
        if header is None:
            headers.append("")
        else:
            if isinstance(header, float) and header.is_integer():
                header = int(header)
            headers.append(str(header).translate(DIGIT_TRANSLATION).strip().lstrip("\ufeff"))
    return headers


def read_table(path):
    """Return ``(headers, rows)`` for a CSV or XLSX file.

    CSV files are read as UTF-8 with optional BOM (``utf-8-sig``).
    XLSX files are read from the active sheet with openpyxl (read-only).
    Blank data rows are skipped.
    """
    suffix = Path(str(path)).suffix.lower()
    if suffix == ".csv":
        with open(path, "r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            try:
                headers = _clean_headers(next(reader))
            except StopIteration:
                return [], []
            rows = []
            for raw in reader:
                if not any(str(cell).strip() for cell in raw if cell is not None):
                    continue
                row = {}
                for index, header in enumerate(headers):
                    if not header:
                        continue
                    row[header] = raw[index] if index < len(raw) else None
                rows.append(row)
            return [h for h in headers if h], rows

    if suffix in (".xlsx", ".xlsm"):
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheet = workbook.active
            iterator = sheet.iter_rows(values_only=True)
            try:
                headers = _clean_headers(next(iterator))
            except StopIteration:
                return [], []
            rows = []
            for raw in iterator:
                if all(value is None or str(value).strip() == "" for value in raw):
                    continue
                row = {}
                for index, header in enumerate(headers):
                    if not header:
                        continue
                    row[header] = raw[index] if index < len(raw) else None
                rows.append(row)
            return [h for h in headers if h], rows
        finally:
            workbook.close()

    raise ValueError(f"unsupported file type: {suffix or '(none)'} (expected .csv or .xlsx)")
