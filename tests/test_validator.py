from __future__ import annotations

import pytest

from nfse_csv_converter.validator import validate_xml_against_xsd


def test_validate_xml_against_xsd_accepts_valid_xml(tmp_path):
    xsd = tmp_path / "schema.xsd"
    xsd.write_text(
        """
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="root">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="value" type="xs:string"/>
      </xs:sequence>
    </xs:complexType>
  </xs:element>
</xs:schema>
""".strip(),
        encoding="utf-8",
    )

    validate_xml_against_xsd(b"<root><value>ok</value></root>", xsd)


def test_validate_xml_against_xsd_rejects_invalid_xml(tmp_path):
    xsd = tmp_path / "schema.xsd"
    xsd.write_text(
        """
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="root">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="value" type="xs:string"/>
      </xs:sequence>
    </xs:complexType>
  </xs:element>
</xs:schema>
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="XML invalido"):
        validate_xml_against_xsd(b"<root><other>erro</other></root>", xsd)
