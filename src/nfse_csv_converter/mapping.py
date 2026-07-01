from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from .models import ServiceInput

VALUE_COLUMNS = [
    "valor",
    "valor_total",
    "valor_nota",
    "valor_nfse",
    "valor_dos_servicos",
    "total",
    "preco",
    "amount",
]
NAME_COLUMNS = [
    "tomador",
    "cliente",
    "nome_cliente",
    "razao_social",
    "nome",
    "nome_do_cliente",
    "razao_social_do_tomador",
]
DOCUMENT_COLUMNS = ["documento", "cpf_cnpj", "cnpj", "cpf", "cpf_cnpj_do_tomador"]
DESCRIPTION_COLUMNS = [
    "descricao",
    "descricao_servico",
    "servico",
    "discriminacao",
    "discriminacao_dos_servicos",
]


def normalize_key(key: str | None) -> str:
    if key is None:
        return ""
    text = unicodedata.normalize("NFKD", key.strip().lower())
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def normalize_row(row: dict[str, object]) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for key, value in row.items():
        normalized[normalize_key(key)] = value.strip() if isinstance(value, str) else str(value or "")
    return normalized


def only_digits(value: str | None) -> str:
    return re.sub(r"\D+", "", value or "")


def convert_decimal(value: object) -> Decimal:
    if value is None:
        raise ValueError("Valor vazio.")

    text = str(value).strip().replace("R$", "").replace(" ", "")
    if not text:
        raise ValueError("Valor vazio.")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")

    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Valor invalido: {value}") from exc


def map_csv_row(row: dict[str, object]) -> ServiceInput:
    normalized = normalize_row(row)
    return ServiceInput(
        tomador_nome=_first_value(normalized, NAME_COLUMNS, "NAO INFORMADO"),
        tomador_documento=only_digits(_first_value(normalized, DOCUMENT_COLUMNS, "")),
        descricao=_first_value(normalized, DESCRIPTION_COLUMNS, "Prestacao de servico"),
        valor_servico=_extract_value(normalized),
    )


def should_skip_row(row: dict[str, object]) -> bool:
    normalized = normalize_row(row)
    return normalized.get("tipo_de_registro", "").strip().lower() == "total"


def _first_value(row: dict[str, str], aliases: list[str], default: str) -> str:
    for alias in aliases:
        key = normalize_key(alias)
        value = row.get(key, "")
        if value:
            return value
    return default


def _extract_value(row: dict[str, str]) -> Decimal:
    for column in VALUE_COLUMNS:
        value = row.get(column, "")
        if value:
            return convert_decimal(value)
    raise ValueError(
        "Nao encontrei a coluna de valor. Use uma coluna chamada valor, "
        "valor_total, valor_nota, valor_nfse ou total."
    )
