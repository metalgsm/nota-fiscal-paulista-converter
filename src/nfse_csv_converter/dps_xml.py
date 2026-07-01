from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from lxml import etree

from .models import ConverterConfig, ServiceInput

NFSE_NS = "http://www.sped.fazenda.gov.br/nfse"
NSMAP = {None: NFSE_NS}


def build_dps_xml(
    service: ServiceInput,
    config: ConverterConfig,
    numero_dps: int,
    issued_at: datetime | None = None,
) -> etree._Element:
    issued = issued_at or datetime.now(timezone.utc)
    if issued.tzinfo is None:
        issued = issued.replace(tzinfo=timezone.utc)
    issued = issued.astimezone(timezone.utc)

    root = etree.Element(_qname("DPS"), nsmap=NSMAP, versao=config.versao)
    inf = etree.SubElement(root, _qname("infDPS"), Id=_build_dps_id(config, numero_dps))
    _add_text(inf, "tpAmb", config.ambiente)
    _add_text(inf, "dhEmi", _format_datetime_utc(issued))
    _add_text(inf, "verAplic", config.aplicativo)
    _add_text(inf, "serie", _format_serie(config.serie))
    _add_text(inf, "nDPS", str(numero_dps))
    _add_text(inf, "dCompet", issued.date().isoformat())
    _add_text(inf, "tpEmit", config.tipo_emitente)
    _add_text(inf, "cLocEmi", config.municipio_emissao)

    _append_prestador(inf, config)
    _append_tomador(inf, service)
    _append_servico(inf, service, config)
    _append_valores(inf, service, config)
    return root


def serialize_xml(root: etree._Element) -> bytes:
    return etree.tostring(root, encoding="utf-8", xml_declaration=True, pretty_print=True)


def save_dps_xml(
    root: etree._Element,
    output_dir: str | Path,
    numero_dps: int,
    output_name: str | None = None,
) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (output_name or f"DPS-{numero_dps}.xml")
    path.write_bytes(serialize_xml(root))
    return path


def _append_prestador(parent: etree._Element, config: ConverterConfig) -> None:
    prest = etree.SubElement(parent, _qname("prest"))
    _add_text(prest, "CNPJ", config.prestador.cnpj)
    if config.prestador.inscricao_municipal:
        _add_text(prest, "IM", config.prestador.inscricao_municipal)
    if config.prestador.razao_social:
        _add_text(prest, "xNome", config.prestador.razao_social)

    reg = etree.SubElement(prest, _qname("regTrib"))
    _add_text(reg, "opSimpNac", config.prestador.regime_tributario.opcao_simples)
    if config.prestador.regime_tributario.regime_apuracao_simples:
        _add_text(reg, "regApTribSN", config.prestador.regime_tributario.regime_apuracao_simples)
    _add_text(reg, "regEspTrib", config.prestador.regime_tributario.regime_especial)


def _append_tomador(parent: etree._Element, service: ServiceInput) -> None:
    if not service.tomador_documento:
        return

    toma = etree.SubElement(parent, _qname("toma"))
    if len(service.tomador_documento) == 14:
        _add_text(toma, "CNPJ", service.tomador_documento)
    elif len(service.tomador_documento) == 11:
        _add_text(toma, "CPF", service.tomador_documento)
    else:
        raise ValueError("Documento do tomador deve ter 11 ou 14 digitos.")
    _add_text(toma, "xNome", service.tomador_nome)


def _append_servico(parent: etree._Element, service: ServiceInput, config: ConverterConfig) -> None:
    serv = etree.SubElement(parent, _qname("serv"))
    loc = etree.SubElement(serv, _qname("locPrest"))
    _add_text(loc, "cLocPrestacao", config.servico.municipio_prestacao)

    cserv = etree.SubElement(serv, _qname("cServ"))
    _add_text(cserv, "cTribNac", config.servico.codigo_tributacao_nacional)
    _add_text(cserv, "xDescServ", service.descricao)


def _append_valores(parent: etree._Element, service: ServiceInput, config: ConverterConfig) -> None:
    valores = etree.SubElement(parent, _qname("valores"))
    serv_prest = etree.SubElement(valores, _qname("vServPrest"))
    _add_text(serv_prest, "vServ", _format_decimal(service.valor_servico))

    trib = etree.SubElement(valores, _qname("trib"))
    trib_mun = etree.SubElement(trib, _qname("tribMun"))
    _add_text(trib_mun, "tribISSQN", config.tributacao.issqn)
    _add_text(trib_mun, "tpRetISSQN", config.tributacao.retencao_issqn)
    if config.tributacao.aliquota:
        _add_text(trib_mun, "pAliq", config.tributacao.aliquota)

    total = etree.SubElement(trib, _qname("totTrib"))
    _add_text(total, "indTotTrib", config.tributacao.total_tributos)


def _build_dps_id(config: ConverterConfig, numero_dps: int) -> str:
    cnpj = re.sub(r"\D+", "", config.prestador.cnpj)
    serie = re.sub(r"\D+", "", config.serie).zfill(5)[-5:]
    numero = str(numero_dps).zfill(15)[-15:]
    digits = f"{config.municipio_emissao}{cnpj}{serie}{numero}{config.ambiente}"
    return f"DPS{digits[:42].ljust(42, '0')}"


def _add_text(parent: etree._Element, tag: str, value: object) -> etree._Element:
    child = etree.SubElement(parent, _qname(tag))
    child.text = str(value)
    return child


def _qname(tag: str) -> str:
    return f"{{{NFSE_NS}}}{tag}"


def _format_datetime_utc(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def _format_decimal(value: Decimal) -> str:
    return f"{value:.2f}"


def _format_serie(value: str) -> str:
    if value.startswith("^") and value.endswith("$"):
        return value
    return f"^{value.strip('^$')}$"
