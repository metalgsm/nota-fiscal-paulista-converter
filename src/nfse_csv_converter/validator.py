from __future__ import annotations

from pathlib import Path

from lxml import etree


def validate_xml_against_xsd(xml: bytes | str | Path, xsd_path: str | Path) -> None:
    schema_path = Path(xsd_path)
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema XSD nao encontrado: {schema_path}")

    parser = etree.XMLParser(remove_blank_text=True)
    schema_doc = etree.parse(str(schema_path), parser)
    schema = etree.XMLSchema(schema_doc)
    document = _parse_xml(xml, parser)

    if not schema.validate(document):
        errors = "; ".join(error.message for error in schema.error_log)
        raise ValueError(f"XML invalido contra XSD: {errors}")


def _parse_xml(xml: bytes | str | Path, parser: etree.XMLParser) -> etree._ElementTree:
    if isinstance(xml, bytes):
        return etree.ElementTree(etree.fromstring(xml, parser))

    path = Path(str(xml))
    if path.exists():
        return etree.parse(str(path), parser)

    return etree.ElementTree(etree.fromstring(str(xml).encode("utf-8"), parser))
