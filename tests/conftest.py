from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def sample_config_yaml(tmp_path: Path) -> Path:
    path = tmp_path / "prestador.yaml"
    path.write_text(
        """
ambiente: "2"
versao: "1.01"
aplicativo: "nfse-csv-converter"
serie: "1"
tipo_emitente: "1"
municipio_emissao: "3550308"
prestador:
  cnpj: "12345678000195"
  inscricao_municipal: "12345"
  razao_social: "EXAMPLE"
  regime_tributario:
    opcao_simples: "2"
    regime_especial: "0"
servico:
  municipio_prestacao: "3550308"
  codigo_tributacao_nacional: "010701"
tributacao:
  issqn: "1"
  retencao_issqn: "1"
  total_tributos: "0"
""".strip(),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    path = tmp_path / "entrada.csv"
    path.write_text(
        "cliente;cpf_cnpj;descricao;valor\n"
        "Cliente Um;11122233344;Servico de teste;R$ 1.000,50\n"
        "Cliente Dois;22345678000190;Outro servico;250,00\n",
        encoding="utf-8",
    )
    return path
