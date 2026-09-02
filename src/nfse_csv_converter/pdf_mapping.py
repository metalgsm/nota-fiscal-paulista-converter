from __future__ import annotations

import re

from .mapping import convert_decimal, only_digits
from .models import ServiceInput


def map_pdf_text(text: str) -> ServiceInput:
    """Map extracted São Paulo NFS-e text into the common service input."""
    service_word = r"SERVI(?:Ç|�|C)?OS"
    tomador = _block(text, rf"TOMADOR DE {service_word}", rf"INTERMEDI.RIO DE {service_word}")
    descricao = _block(text, rf"DISCRIMINA..O DE {service_word}", r"VALOR L.QUIDO DA NOTA FISCAL")
    value_match = re.search(r"VALOR TOTAL DO SERVI.O\s*=\s*R\$\s*([\d.,]+)", text, re.IGNORECASE)
    if not value_match:
        raise ValueError("Não encontrei o valor total do serviço no PDF.")
    lines = [line.strip() for line in descricao.splitlines() if line.strip() and not re.fullmatch(r"-+", line.strip())]
    if not lines:
        raise ValueError("Não encontrei a discriminação dos serviços no PDF.")
    name_match = re.search(r"Nome/Raz.o Social:\s*\n\s*([^\n]+)", tomador, re.IGNORECASE)
    if not name_match:
        raise ValueError("Não encontrei o nome do tomador no PDF.")
    document_match = re.search(r"\b(?:\d{2}[.]?\d{3}[.]?\d{3}/?\d{4}-?\d{2}|\d{3}[.]?\d{3}[.]?\d{3}-?\d{2})\b", tomador)
    if not document_match:
        raise ValueError("Não encontrei CPF/CNPJ do tomador no PDF.")
    return ServiceInput(
        tomador_nome=name_match.group(1).strip(),
        tomador_documento=only_digits(document_match.group(0)),
        descricao=_repair_description("\n".join(lines)),
        valor_servico=convert_decimal(value_match.group(1)),
    )


def _block(text: str, start: str, end: str) -> str:
    match = re.search(f"{start}(.*?){end}", text, re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError("Não encontrei a seção esperada no PDF.")
    return match.group(1)


def _repair_description(text: str) -> str:
    return (
        text.replace("Servi�os", "Serviços")
        .replace("servi�o", "serviço")
        .replace("Servi�o", "Serviço")
        .replace("l�quido", "líquido")
    )
