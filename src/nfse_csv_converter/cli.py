from __future__ import annotations

import argparse
import re
from pathlib import Path

from .config import load_config
from .csv_reader import read_csv
from .dps_xml import build_dps_xml, save_dps_xml, serialize_xml
from .mapping import map_csv_row, should_skip_row
from .models import ConversionReport
from .pdf_mapping import map_pdf_text
from .pdf_reader import extract_pdf_text
from .validator import validate_xml_against_xsd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA = PROJECT_ROOT / "schemas" / "1.01" / "DPS_v1.01.xsd"
DEFAULT_CONFIG_CANDIDATES = [
    Path("config/prestador.yaml"),
    PROJECT_ROOT / "config" / "prestador.yaml",
    PROJECT_ROOT / "config" / "prestador.example.yaml",
]


def run_conversion(
    csv_path: str | Path,
    config_path: str | Path,
    output_dir: str | Path | None = None,
    output_name: str | None = None,
    numero_inicial: int = 1,
    validate_schema: bool = True,
    schema_path: str | Path = DEFAULT_SCHEMA,
) -> ConversionReport:
    csv_file = Path(csv_path)
    config = load_config(config_path)
    result = read_csv(csv_file)
    target_dir = Path(output_dir) if output_dir is not None else csv_file.parent / "xml_gerados"

    generated: list[Path] = []
    errors: list[str] = []
    current_number = numero_inicial

    for index, row in enumerate(result.rows, start=1):
        try:
            if should_skip_row(row):
                continue
            service = map_csv_row(row)
            root = build_dps_xml(service, config, current_number)
            xml_bytes = serialize_xml(root)
            if validate_schema:
                validate_xml_against_xsd(xml_bytes, schema_path)
            generated.append(save_dps_xml(root, target_dir, current_number, output_name))
            current_number += 1
        except Exception as exc:
            errors.append(f"Linha {index}: {exc}")

    return ConversionReport(
        total_rows=len(result.rows),
        generated_files=generated,
        errors=errors,
        encoding=result.encoding,
        delimiter=result.delimiter,
    )


def run_pdf_conversion(
    input_dir: str | Path,
    config_path: str | Path,
    output_dir: str | Path,
    validate_schema: bool = True,
    schema_path: str | Path = DEFAULT_SCHEMA,
) -> ConversionReport:
    config = load_config(config_path)
    source_dir, target_dir = Path(input_dir), Path(output_dir)
    generated: list[Path] = []
    errors: list[str] = []
    files = sorted(source_dir.glob("*.pdf"))
    for pdf_path in files:
        xml_path = target_dir / pdf_path.with_suffix(".xml").name
        destination_pdf = target_dir / pdf_path.name
        temp_xml: Path | None = None
        try:
            if xml_path.exists() or destination_pdf.exists():
                raise ValueError("Já existe PDF ou XML com esse nome em output.")
            numero = _infer_numero_inicial(pdf_path)
            service = map_pdf_text(extract_pdf_text(pdf_path))
            xml_bytes = serialize_xml(build_dps_xml(service, config, numero))
            if validate_schema:
                validate_xml_against_xsd(xml_bytes, schema_path)
            target_dir.mkdir(parents=True, exist_ok=True)
            temp_xml = target_dir / f".{xml_path.name}.tmp"
            temp_xml.write_bytes(xml_bytes)
            temp_xml.replace(xml_path)
            pdf_path.replace(destination_pdf)
            generated.append(xml_path)
        except Exception as exc:
            if temp_xml and temp_xml.exists():
                temp_xml.unlink()
            errors.append(f"{pdf_path.name}: {exc}")
    return ConversionReport(total_rows=len(files), generated_files=generated, errors=errors)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.csv is None and args.csv_name is None and not args.select_file:
        try:
            report = run_pdf_conversion(PROJECT_ROOT / "config", args.config or _find_default_config(), PROJECT_ROOT / "output", schema_path=args.schema)
        except Exception as exc:
            print(f"Erro: {exc}")
            return 1
        for path in report.generated_files:
            print(f"Gerado: {path.name}")
        for error in report.errors:
            print(f"Erro: {error}")
        return 0 if report.generated_count and not report.errors else 1

    csv_path = Path(args.csv or args.csv_name) if (args.csv or args.csv_name) else _select_csv()
    if csv_path is None:
        print("Nenhum arquivo CSV selecionado.")
        return 1

    short_mode = args.csv_name is not None and args.csv is None
    try:
        config_path = args.config or _find_default_config()
        numero_inicial = args.numero_inicial or _infer_numero_inicial(csv_path)
    except ValueError as exc:
        print(f"Erro: {exc}")
        return 1

    report = run_conversion(
        csv_path=csv_path,
        config_path=config_path,
        output_dir=args.output or (csv_path.parent if short_mode else None),
        output_name=csv_path.with_suffix(".xml").name if short_mode else None,
        numero_inicial=numero_inicial,
        validate_schema=not args.no_schema_validation,
        schema_path=args.schema,
    )

    print(f"CSV selecionado: {csv_path}")
    print(f"Encoding detectado: {report.encoding}")
    print(f"Delimitador detectado: {report.delimiter}")
    print(f"Total de linhas encontradas: {report.total_rows}")
    for path in report.generated_files:
        print(f"Gerado: {path.name}")
    for error in report.errors:
        print(f"Erro na {error}")
    print()
    print(f"Finalizado. Total de XML gerados: {report.generated_count}")
    print(f"Erros: {len(report.errors)}")
    return 0 if report.generated_count else 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Converte CSV em XML DPS da NFS-e Nacional.")
    parser.add_argument("csv_name", nargs="?", type=Path, help="Nome ou caminho do CSV para o modo curto.")
    parser.add_argument("--csv", type=Path, help="Caminho do CSV de entrada.")
    parser.add_argument("--config", type=Path, help="Arquivo YAML com dados fiscais fixos.")
    parser.add_argument("--output", type=Path, help="Pasta de saida. Padrao: xml_gerados ao lado do CSV.")
    parser.add_argument("--numero-inicial", type=int, help="Numero inicial da DPS.")
    parser.add_argument("--select-file", action="store_true", help="Abre seletor grafico para escolher o CSV.")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA, help="XSD DPS para validacao.")
    parser.add_argument("--no-schema-validation", action="store_true", help="Desativa validacao XSD.")
    return parser


def _find_default_config() -> Path:
    for candidate in DEFAULT_CONFIG_CANDIDATES:
        if candidate.exists():
            return candidate
    raise ValueError(
        "Config nao informada. Use --config ou crie config/prestador.yaml "
        "a partir de config/prestador.example.yaml."
    )


def _infer_numero_inicial(csv_path: Path) -> int:
    match = re.search(r"\bNFSE\s+N(\d+)\b", csv_path.name, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Nao consegui inferir o numero da DPS pelo nome do CSV. Use --numero-inicial.")
    return int(match.group(1))


def _select_csv() -> Path | None:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    selected = filedialog.askopenfilename(
        title="Selecione o arquivo CSV",
        filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
    )
    root.destroy()
    return Path(selected) if selected else None


if __name__ == "__main__":
    raise SystemExit(main())
