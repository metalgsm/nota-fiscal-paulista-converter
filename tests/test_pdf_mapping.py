from __future__ import annotations

from decimal import Decimal

import pytest

from nfse_csv_converter.pdf_mapping import map_pdf_text


PDF_TEXT = """TOMADOR DE SERVI�OS
Nome/Raz�o Social:
ZELLO TECNOLOGIA DA INFORMACAO LTDA
CPF/CNPJ: 05.340.845/0001-40
INTERMEDI�RIO DE SERVI�OS
DISCRIMINA��O DE SERVI�OS
Servi�os de desenvolvimento e licenciamento de software
---------------
Conforme Lei 12.741/2012
Valor l�quido da Nota Fiscal = R$ 16.255,00
VALOR TOTAL DO SERVI�O = R$ 16.255,00
"""


def test_map_pdf_text_extracts_required_fields():
    service = map_pdf_text(PDF_TEXT)

    assert service.tomador_nome == "ZELLO TECNOLOGIA DA INFORMACAO LTDA"
    assert service.tomador_documento == "05340845000140"
    assert service.descricao == "Serviços de desenvolvimento e licenciamento de software\nConforme Lei 12.741/2012"
    assert service.valor_servico == Decimal("16255.00")


def test_map_pdf_text_rejects_missing_total_service_value():
    with pytest.raises(ValueError, match="valor total do serviço"):
        map_pdf_text(
            "TOMADOR DE SERVI�OS\nNome/Raz�o Social:\nCliente\nCPF/CNPJ: 05.340.845/0001-40\n"
            "INTERMEDI�RIO DE SERVI�OS\nDISCRIMINA��O DE SERVI�OS\nServiço\n"
            "Valor l�quido da Nota Fiscal = R$ 1,00"
        )


def test_map_pdf_text_uses_name_before_tomador_document_when_labels_are_separate():
    service = map_pdf_text(
        "TOMADOR DE SERVI�OS\nNome/Raz�o Social:\nCPF/CNPJ: Inscri��o Municipal:\nEndere�o:\n"
        "ZELLO TECNOLOGIA DA INFORMACAO LTDA\n05.340.845/0001-40 ----\n"
        "INTERMEDI�RIO DE SERVI�OS\nDISCRIMINA��O DE SERVI�OS\nServiço\n"
        "Valor l�quido da Nota Fiscal = R$ 1,00\nVALOR TOTAL DO SERVI�O = R$ 1,00"
    )

    assert service.tomador_nome == "ZELLO TECNOLOGIA DA INFORMACAO LTDA"
