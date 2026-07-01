from __future__ import annotations

import pytest

from nfse_csv_converter.config import load_config


def test_load_config_reads_required_yaml_fields(sample_config_yaml):
    config = load_config(sample_config_yaml)

    assert config.ambiente == "2"
    assert config.prestador.cnpj == "12345678000195"
    assert config.servico.codigo_tributacao_nacional == "010701"


def test_load_config_reports_missing_required_field(tmp_path):
    path = tmp_path / "prestador.yaml"
    path.write_text("ambiente: '2'\n", encoding="utf-8")

    with pytest.raises(ValueError, match="prestador.cnpj"):
        load_config(path)
