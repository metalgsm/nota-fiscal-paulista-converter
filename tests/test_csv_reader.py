from __future__ import annotations

from nfse_csv_converter.csv_reader import read_csv


def test_read_csv_detects_cp1252_and_semicolon(tmp_path):
    csv_path = tmp_path / "entrada.csv"
    csv_path.write_bytes("cliente;descri\xe7\xe3o;valor\nAna;Servi\xe7o;10,00\n".encode("cp1252"))

    result = read_csv(csv_path)

    assert result.encoding == "cp1252"
    assert result.delimiter == ";"
    assert result.rows == [{"cliente": "Ana", "descrição": "Serviço", "valor": "10,00"}]


def test_read_csv_rejects_empty_file(tmp_path):
    csv_path = tmp_path / "vazio.csv"
    csv_path.write_text("", encoding="utf-8")

    try:
        read_csv(csv_path)
    except ValueError as exc:
        assert "CSV vazio" in str(exc)
    else:
        raise AssertionError("empty CSV should fail")
