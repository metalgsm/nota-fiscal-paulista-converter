from __future__ import annotations

from nfse_csv_converter.cli import main
from nfse_csv_converter.cli import run_conversion


def test_run_conversion_generates_valid_rows_and_reports_invalid_rows(
    tmp_path,
    sample_config_yaml,
):
    csv_path = tmp_path / "entrada.csv"
    csv_path.write_text(
        "cliente;descricao;valor\n"
        "Cliente Um;Servico ok;10,00\n"
        "Cliente Dois;Servico sem valor;\n",
        encoding="utf-8",
    )
    output_dir = tmp_path / "xml_gerados"

    report = run_conversion(
        csv_path=csv_path,
        config_path=sample_config_yaml,
        output_dir=output_dir,
        numero_inicial=20,
        validate_schema=False,
    )

    generated = list(output_dir.glob("*.xml"))
    assert report.total_rows == 2
    assert report.generated_count == 1
    assert len(report.errors) == 1
    assert "linha 2" in report.errors[0].lower()
    assert len(generated) == 1
    assert "DPS-20" in generated[0].name


def test_short_command_uses_current_directory_infers_number_and_writes_next_to_csv(
    tmp_path,
    monkeypatch,
):
    csv_name = "EXAMPLE - NFSE N24.csv"
    csv_path = tmp_path / csv_name
    csv_path.write_text("cliente;descricao;valor\nCliente Um;Servico ok;10,00\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    exit_code = main(
        [
            csv_name,
            "--no-schema-validation",
        ]
    )

    assert exit_code == 0
    assert (tmp_path / csv_name).with_suffix(".xml").exists()
    assert not (tmp_path / "DPS-24.xml").exists()
    assert not (tmp_path / "xml_gerados").exists()


def test_run_conversion_skips_prefeitura_total_row(tmp_path, sample_config_yaml):
    csv_path = tmp_path / "nfse.csv"
    csv_path.write_text(
        "Tipo de Registro;Razão Social do Tomador;CPF/CNPJ do Tomador;Discriminação dos Serviços;Valor dos Serviços\n"
        "2;TECNOLOGIA DA INFORMACAO LTDA;05.240.745/0001-40;Servicos;12.265,00\n"
        "Total;;;;12.265,00\n",
        encoding="utf-8",
    )

    report = run_conversion(
        csv_path=csv_path,
        config_path=sample_config_yaml,
        output_dir=tmp_path,
        numero_inicial=24,
        validate_schema=False,
    )

    assert report.total_rows == 2
    assert report.generated_count == 1
    assert report.errors == []
    assert (tmp_path / "DPS-24.xml").exists()
