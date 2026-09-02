# Conversão de PDF para DPS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Converter PDFs de NFS-e em `config/` em XML DPS validado e mover ambos para `output/` com o mesmo nome-base.

**Architecture:** `pdf_reader.py` extrai texto nativo com `pypdf`; `pdf_mapping.py` interpreta-o em `ServiceInput`. A CLI descobre PDFs, infere `nDPS` pelo nome, valida XML e só então finaliza os arquivos em `output/`.

**Tech Stack:** Python 3.11+, pypdf, lxml, PyYAML, pytest.

**Spec:** `docs/superpowers/specs/2026-09-01-conversao-pdf-dps-design.md`

## Global Constraints

- Ler somente PDFs diretamente em `config/`; não aplicar OCR ou busca recursiva.
- Inferir `nDPS` apenas de `NFSE N<numero>` no nome do PDF.
- Não sobrescrever destinos existentes em `output/`.
- Mover o PDF somente após o XML validado existir; manter a origem em falhas.

---

## File structure

- `pyproject.toml`: dependência pypdf.
- `src/nfse_csv_converter/pdf_reader.py`: `extract_pdf_text(path) -> str`.
- `src/nfse_csv_converter/pdf_mapping.py`: `map_pdf_text(text) -> ServiceInput`.
- `src/nfse_csv_converter/cli.py`: `run_pdf_conversion(...) -> ConversionReport` e modo padrão.
- `tests/test_pdf_reader.py`, `tests/test_pdf_mapping.py`, `tests/test_cli.py`: cobertura do novo fluxo.
- `README.md`: instruções e limitações do fluxo PDF.

### Task 1: Extrair texto nativo do PDF

**Files:**
- Modify: `pyproject.toml`
- Create: `src/nfse_csv_converter/pdf_reader.py`
- Create: `tests/test_pdf_reader.py`

**Interfaces:** Produz `extract_pdf_text(path: str | Path) -> str`, consumida pelo mapeamento de PDF.

- [ ] **Step 1: Write the failing test**

```python
def test_extract_pdf_text_concatenates_pages(tmp_path):
    pdf_path = make_text_pdf(tmp_path, ["Página um", "Página dois"])
    assert extract_pdf_text(pdf_path) == "Página um\nPágina dois"

def test_extract_pdf_text_rejects_blank_pdf(tmp_path):
    with pytest.raises(ValueError, match="texto extraível"):
        extract_pdf_text(make_blank_pdf(tmp_path))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_pdf_reader.py -v`

Expected: FAIL because `pdf_reader` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
from pathlib import Path
from pypdf import PdfReader

def extract_pdf_text(path: str | Path) -> str:
    text = "\n".join((p.extract_text() or "").strip() for p in PdfReader(path).pages).strip()
    if not text:
        raise ValueError("PDF sem texto extraível; OCR não é suportado.")
    return text
```

Add `pypdf>=5.0` to `[project].dependencies`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_pdf_reader.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

Run: `git add pyproject.toml src/nfse_csv_converter/pdf_reader.py tests/test_pdf_reader.py && git commit -m "feat: extract text from NFSe PDFs"`

### Task 2: Mapear uma NFS-e de São Paulo

**Files:**
- Create: `src/nfse_csv_converter/pdf_mapping.py`
- Create: `tests/test_pdf_mapping.py`

**Interfaces:** Consome texto do leitor; produz `map_pdf_text(text: str) -> ServiceInput`, consumida pela CLI.

- [ ] **Step 1: Write the failing test**

```python
def test_map_pdf_text_extracts_required_fields():
    service = map_pdf_text(SAO_PAULO_NFSE_TEXT)
    assert service.tomador_nome == "ZELLO TECNOLOGIA DA INFORMACAO LTDA"
    assert service.tomador_documento == "05340845000140"
    assert service.descricao == "Serviços de desenvolvimento e licenciamento de software"
    assert service.valor_servico == Decimal("16255.00")

def test_map_pdf_text_rejects_missing_value():
    with pytest.raises(ValueError, match="valor total do serviço"):
        map_pdf_text("TOMADOR DE SERVIÇOS\nSem valor")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_pdf_mapping.py -v`

Expected: FAIL because `pdf_mapping` does not exist.

- [ ] **Step 3: Write minimal implementation**

Implement delimiters for `TOMADOR DE SERVIÇOS`, `INTERMEDIÁRIO DE SERVIÇOS`, `DISCRIMINAÇÃO DE SERVIÇOS`, `VALOR LÍQUIDO DA NOTA FISCAL` and `VALOR TOTAL DO SERVIÇO`. Reuse `only_digits` and `convert_decimal`; strip lines made only of hyphens and raise named `ValueError`s for missing fields.

```python
def map_pdf_text(text: str) -> ServiceInput:
    return ServiceInput(
        tomador_nome=_tomador_name(text),
        tomador_documento=_tomador_document(text),
        descricao=_description(text),
        valor_servico=_total_service_value(text),
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_pdf_mapping.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

Run: `git add src/nfse_csv_converter/pdf_mapping.py tests/test_pdf_mapping.py && git commit -m "feat: map NFSe PDF text"`

### Task 3: Converter lote e mover para output

**Files:**
- Modify: `src/nfse_csv_converter/cli.py`
- Modify: `tests/test_cli.py`

**Interfaces:** Consome `extract_pdf_text`, `map_pdf_text`, XML builders e validador; produz `run_pdf_conversion(input_dir, config_path, output_dir, ...) -> ConversionReport`.

- [ ] **Step 1: Write the failing test**

```python
def test_run_pdf_conversion_moves_pdf_and_writes_matching_xml(tmp_path, sample_config_yaml):
    source = tmp_path / "config" / "Cliente - NFSE N28 - 16255,00.pdf"
    write_nfse_pdf(source, SAO_PAULO_NFSE_TEXT)
    report = run_pdf_conversion(source.parent, sample_config_yaml, tmp_path / "output")
    assert report.generated_count == 1
    assert not source.exists()
    assert (tmp_path / "output" / source.name).exists()
    assert (tmp_path / "output" / source.with_suffix(".xml").name).exists()

def test_run_pdf_conversion_keeps_source_on_collision(tmp_path, sample_config_yaml):
    source = tmp_path / "config" / "Cliente - NFSE N28 - 16255,00.pdf"
    write_nfse_pdf(source, SAO_PAULO_NFSE_TEXT)
    output = tmp_path / "output"; output.mkdir()
    (output / source.name).write_bytes(b"existing")
    assert run_pdf_conversion(source.parent, sample_config_yaml, output).generated_count == 0
    assert source.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py -v`

Expected: FAIL because `run_pdf_conversion` does not exist.

- [ ] **Step 3: Write minimal implementation**

Sort `input_dir.glob("*.pdf")`, infer the number with `r"\bNFSE\s+N(\d+)\b"`, extract/map, build and validate XML. Refuse either pre-existing destination. Save XML to a unique temporary file inside `output_dir`, replace it with final `.xml`, and only then move the PDF via `Path.replace`; delete only a temporary XML on error. Make empty-argument `main` process `PROJECT_ROOT / "config"` into `PROJECT_ROOT / "output"` while retaining existing CSV arguments.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_cli.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

Run: `git add src/nfse_csv_converter/cli.py tests/test_cli.py && git commit -m "feat: convert config PDFs into DPS files"`

### Task 4: Documentar e verificar ponta a ponta

**Files:**
- Modify: `README.md`
- Modify: `tests/test_cli.py`

**Interfaces:** Consome a CLI padrão da Task 3; produz instruções e regressão para numeração `NFSE Nxx`.

- [ ] **Step 1: Write the failing test**

```python
def test_default_pdf_cli_uses_config_output_and_filename_number(tmp_path, monkeypatch):
    # Configure PROJECT_ROOT as tmp_path; put NFS-e N28 and prestador.yaml in config.
    assert main([]) == 0
    assert (tmp_path / "output" / "Cliente - NFSE N28.xml").exists()
    assert xml_n_dps(tmp_path / "output" / "Cliente - NFSE N28.xml") == "28"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py::test_default_pdf_cli_uses_config_output_and_filename_number -v`

Expected: FAIL until default directory routing is complete.

- [ ] **Step 3: Write minimal implementation**

Make the smallest CLI change necessary to inject paths in the test. Update README with `config/` input, `output/` paired output, no OCR and collision refusal.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_cli.py::test_default_pdf_cli_uses_config_output_and_filename_number -v && python -m pytest -q`

Expected: selected test and full suite PASS.

- [ ] **Step 5: Commit**

Run: `git add README.md tests/test_cli.py src/nfse_csv_converter/cli.py && git commit -m "docs: describe PDF conversion workflow"`

## Plan self-review

- Spec coverage: Tasks 1–2 provide text-only extraction and field mapping; Task 3 covers XSD validation, names, safe finalization and per-file errors; Task 4 covers default folders and documentation.
- Placeholder scan: no deferred implementation markers or generic test instructions remain.
- Type consistency: `extract_pdf_text(Path) -> str` feeds `map_pdf_text(str) -> ServiceInput`; `run_pdf_conversion(Path, Path, Path, ...) -> ConversionReport` coordinates the existing XML generator.
