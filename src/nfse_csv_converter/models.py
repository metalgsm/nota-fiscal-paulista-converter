from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class CsvReadResult:
    rows: list[dict[str, str]]
    encoding: str
    delimiter: str


@dataclass(frozen=True)
class ServiceInput:
    tomador_nome: str
    tomador_documento: str
    descricao: str
    valor_servico: Decimal


@dataclass(frozen=True)
class RegimeTributarioConfig:
    opcao_simples: str
    regime_especial: str
    regime_apuracao_simples: str | None = None


@dataclass(frozen=True)
class PrestadorConfig:
    cnpj: str
    inscricao_municipal: str | None
    razao_social: str | None
    regime_tributario: RegimeTributarioConfig


@dataclass(frozen=True)
class ServicoConfig:
    municipio_prestacao: str
    codigo_tributacao_nacional: str


@dataclass(frozen=True)
class TributacaoConfig:
    issqn: str
    retencao_issqn: str
    total_tributos: str
    aliquota: str | None = None


@dataclass(frozen=True)
class ConverterConfig:
    ambiente: str
    versao: str
    aplicativo: str
    serie: str
    tipo_emitente: str
    municipio_emissao: str
    prestador: PrestadorConfig
    servico: ServicoConfig
    tributacao: TributacaoConfig
    source_path: Path | None = None


@dataclass(frozen=True)
class RowError:
    row_number: int
    message: str

    def format(self) -> str:
        return f"Linha {self.row_number}: {self.message}"


@dataclass(frozen=True)
class ConversionReport:
    total_rows: int
    generated_files: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    encoding: str = ""
    delimiter: str = ""

    @property
    def generated_count(self) -> int:
        return len(self.generated_files)
