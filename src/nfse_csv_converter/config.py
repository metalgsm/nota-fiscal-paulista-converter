from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .mapping import only_digits
from .models import (
    ConverterConfig,
    PrestadorConfig,
    RegimeTributarioConfig,
    ServicoConfig,
    TributacaoConfig,
)


def load_config(path: str | Path) -> ConverterConfig:
    config_path = Path(path)
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError("Config YAML precisa conter um objeto no nivel raiz.")

    prestador = raw.get("prestador")
    if not isinstance(prestador, dict):
        raise ValueError("Campo obrigatorio ausente: prestador.cnpj")
    regime = _required_dict(prestador, "regime_tributario", prefix="prestador")
    servico = _required_dict(raw, "servico")
    tributacao = _required_dict(raw, "tributacao")

    return ConverterConfig(
        ambiente=_required_str(raw, "ambiente"),
        versao=_required_str(raw, "versao"),
        aplicativo=_required_str(raw, "aplicativo"),
        serie=_required_str(raw, "serie"),
        tipo_emitente=_required_str(raw, "tipo_emitente"),
        municipio_emissao=_required_str(raw, "municipio_emissao"),
        prestador=PrestadorConfig(
            cnpj=only_digits(_required_str(prestador, "cnpj", prefix="prestador")),
            inscricao_municipal=_optional_str(prestador, "inscricao_municipal"),
            razao_social=_optional_str(prestador, "razao_social"),
            regime_tributario=RegimeTributarioConfig(
                opcao_simples=_required_str(regime, "opcao_simples", prefix="prestador.regime_tributario"),
                regime_especial=_required_str(regime, "regime_especial", prefix="prestador.regime_tributario"),
                regime_apuracao_simples=_optional_str(regime, "regime_apuracao_simples"),
            ),
        ),
        servico=ServicoConfig(
            municipio_prestacao=_required_str(servico, "municipio_prestacao", prefix="servico"),
            codigo_tributacao_nacional=_required_str(
                servico, "codigo_tributacao_nacional", prefix="servico"
            ),
        ),
        tributacao=TributacaoConfig(
            issqn=_required_str(tributacao, "issqn", prefix="tributacao"),
            retencao_issqn=_required_str(tributacao, "retencao_issqn", prefix="tributacao"),
            total_tributos=_required_str(tributacao, "total_tributos", prefix="tributacao"),
            aliquota=_optional_str(tributacao, "aliquota"),
        ),
        source_path=config_path,
    )


def _required_dict(data: dict[str, Any], key: str, prefix: str = "") -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"Campo obrigatorio ausente: {_join(prefix, key)}")
    return value


def _required_str(data: dict[str, Any], key: str, prefix: str = "") -> str:
    value = data.get(key)
    if value is None or str(value).strip() == "":
        raise ValueError(f"Campo obrigatorio ausente: {_join(prefix, key)}")
    return str(value).strip()


def _optional_str(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None or str(value).strip() == "":
        return None
    return str(value).strip()


def _join(prefix: str, key: str) -> str:
    return f"{prefix}.{key}" if prefix else key
