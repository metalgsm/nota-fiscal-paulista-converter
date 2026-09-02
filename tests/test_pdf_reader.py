from __future__ import annotations

from pathlib import Path

import pytest

from nfse_csv_converter.pdf_reader import extract_pdf_text


def test_extract_pdf_text_concatenates_pages(tmp_path: Path):
    pdf_path = _write_text_pdf(tmp_path / "nota.pdf", ["Pagina um", "Pagina dois"])

    assert extract_pdf_text(pdf_path) == "Pagina um\nPagina dois"


def test_extract_pdf_text_rejects_pdf_without_extractable_text(tmp_path: Path):
    pdf_path = _write_text_pdf(tmp_path / "vazio.pdf", [])

    with pytest.raises(ValueError, match="texto extraível"):
        extract_pdf_text(pdf_path)


def _write_text_pdf(path: Path, pages: list[str]) -> Path:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    page_refs: list[str] = []
    for index, text in enumerate(pages):
        content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii")
        content_id = 4 + (index * 2)
        page_id = content_id + 1
        objects.extend(
            [
                f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
                f"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 3 0 R >> >> /MediaBox [0 0 612 792] /Contents {content_id} 0 R >>".encode(),
            ]
        )
        page_refs.append(f"{page_id} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(page_refs)} >>".encode()
    body = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(body))
        body.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(body)
    body.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    body.extend(b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:]))
    body.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(body)
    return path
