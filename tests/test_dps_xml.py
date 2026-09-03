from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re

from lxml import etree

from nfse_csv_converter.config import load_config
from nfse_csv_converter.dps_xml import build_dps_xml, serialize_xml
from nfse_csv_converter.mapping import map_csv_row
from nfse_csv_converter.validator import validate_xml_against_xsd


def test_build_dps_xml_uses_official_namespace_and_required_values(sample_config_yaml):
    config = load_config(sample_config_yaml)
    service = map_csv_row(
        {
            "cliente": "Cliente Um",
            "cpf_cnpj": "11122233344",
            "descricao": "Servico de teste",
            "valor": "100,00",
        }
    )

    root = build_dps_xml(
        service,
        config,
        numero_dps=20,
        issued_at=datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc),
    )

    ns = {"nfse": "http://www.sped.fazenda.gov.br/nfse"}
    assert root.tag == "{http://www.sped.fazenda.gov.br/nfse}DPS"
    assert root.get("versao") == "1.01"
    assert re.fullmatch(r"DPS[0-9]{42}", root.find("nfse:infDPS", ns).get("Id"))
    assert root.findtext(".//nfse:nDPS", namespaces=ns) == "20"
    assert root.findtext(".//nfse:serie", namespaces=ns) == "1"
    assert root.findtext(".//nfse:xDescServ", namespaces=ns) == "Servico de teste"
    assert root.findtext(".//nfse:vServ", namespaces=ns) == "100.00"


def test_generated_dps_xml_validates_against_official_xsd(sample_config_yaml):
    schema_path = Path("schemas/1.01/DPS_v1.01.xsd")
    config = load_config(sample_config_yaml)
    service = map_csv_row({"cliente": "Cliente", "descricao": "Servico", "valor": "10,00"})
    root = build_dps_xml(
        service,
        config,
        numero_dps=1,
        issued_at=datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc),
    )

    validate_xml_against_xsd(serialize_xml(root), schema_path)


def test_serialize_xml_returns_parseable_utf8_xml(sample_config_yaml):
    config = load_config(sample_config_yaml)
    service = map_csv_row({"cliente": "Cliente", "descricao": "Servico", "valor": "10,00"})

    xml_bytes = serialize_xml(build_dps_xml(service, config, numero_dps=1))

    parsed = etree.fromstring(xml_bytes)
    assert parsed.tag.endswith("DPS")
