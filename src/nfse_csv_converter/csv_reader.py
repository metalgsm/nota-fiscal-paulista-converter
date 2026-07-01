from __future__ import annotations

import csv
from pathlib import Path

from .models import CsvReadResult

ENCODINGS = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]


def read_csv(path: str | Path) -> CsvReadResult:
    csv_path = Path(path)
    last_error: Exception | None = None

    for encoding in ENCODINGS:
        try:
            with csv_path.open("r", encoding=encoding, newline="") as file:
                sample = file.read(4096)
                file.seek(0)
                if not sample.strip():
                    raise ValueError("CSV vazio ou sem dados.")

                dialect = _detect_dialect(sample)
                reader = csv.DictReader(file, dialect=dialect)
                rows = [
                    {key: value for key, value in row.items() if key is not None}
                    for row in reader
                    if any((value or "").strip() for value in row.values() if value is not None)
                ]

                if not reader.fieldnames or not rows:
                    raise ValueError("CSV vazio ou sem dados.")

                return CsvReadResult(rows=rows, encoding=encoding, delimiter=dialect.delimiter)
        except UnicodeDecodeError as error:
            last_error = error
            continue

    raise RuntimeError(f"Nao foi possivel ler o CSV. Ultimo erro: {last_error}")


def _detect_dialect(sample: str) -> csv.Dialect:
    try:
        return csv.Sniffer().sniff(sample, delimiters=";,")
    except csv.Error:
        dialect = csv.excel()
        dialect.delimiter = ";"
        return dialect
