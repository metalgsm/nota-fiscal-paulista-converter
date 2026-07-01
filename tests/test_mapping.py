from __future__ import annotations

from decimal import Decimal

import pytest

from nfse_csv_converter.mapping import convert_decimal, map_csv_row, normalize_key, should_skip_row


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1000.50", Decimal("1000.50")),
        ("1000,50", Decimal("1000.50")),
        ("1.000,50", Decimal("1000.50")),
        ("R$ 1.000,50", Decimal("1000.50")),
    ],
)
def test_convert_decimal_accepts_common_brazilian_formats(raw, expected):
    assert convert_decimal(raw) == expected


def test_normalize_key_removes_accents_and_symbols():
    assert normalize_key("Nome do Cliente") == "nome_do_cliente"
    assert normalize_key("Descrição Serviço") == "descricao_servico"


def test_map_csv_row_uses_flexible_aliases():
    service = map_csv_row(
        {
            "Nome Cliente": "Cliente Um",
            "CPF/CNPJ": "111.222.333-44",
            "Discriminação": "Servico prestado",
            "Valor Total": "250,00",
        }
    )

    assert service.tomador_nome == "Cliente Um"
    assert service.tomador_documento == "11122233344"
    assert service.descricao == "Servico prestado"
    assert service.valor_servico == Decimal("250.00")


def test_map_csv_row_reports_missing_value_column():
    with pytest.raises(ValueError, match="coluna de valor"):
        map_csv_row({"cliente": "Cliente sem valor"})


def test_map_csv_row_accepts_prefeitura_nfse_export_columns():
    service = map_csv_row(
        {
            "Razão Social do Tomador": "TECNOLOGIA DA INFORMACAO LTDA",
            "CPF/CNPJ do Tomador": "05.240.745/0001-40",
            "Discriminação dos Serviços": "Serviços de desenvolvimento",
            "Valor dos Serviços": "12.265,00",
        }
    )

    assert service.tomador_nome == "TECNOLOGIA DA INFORMACAO LTDA"
    assert service.tomador_documento == "05240745000140"
    assert service.descricao == "Serviços de desenvolvimento"
    assert service.valor_servico == Decimal("12265.00")


def test_should_skip_row_identifies_total_line_from_prefeitura_export():
    assert should_skip_row({"Tipo de Registro": "Total", "Valor dos Serviços": "12.265,00"})
    assert not should_skip_row({"Tipo de Registro": "2", "Valor dos Serviços": "12.265,00"})
