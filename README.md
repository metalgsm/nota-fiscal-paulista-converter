# Conversor de PDF/CSV para XML DPS NFS-e Nacional

Projeto Python para ler notas fiscais em PDF (ou CSV legado) e gerar XML de DPS no padrao nacional da NFS-e.

A v1 gera XML de DPS local e valida contra XSD. Ela nao assina digitalmente, nao envia por API e nao baixa a NFS-e autorizada.

## Requisitos

- Python 3.11 ou superior
- Dependencias do projeto:
  - `lxml`
  - `PyYAML`
  - `pytest` para desenvolvimento

## Instalar

```bash
python -m pip install -e .[dev]
```

## Configurar

Copie `config/prestador.example.yaml` para `config/prestador.yaml` e ajuste os dados do prestador, municipio, servico e tributacao.

O CSV pode usar `;` ou `,` e encodings `utf-8-sig`, `utf-8`, `cp1252` ou `latin-1`.

Aliases flexiveis aceitos:

- Tomador: `tomador`, `cliente`, `nome_cliente`, `razao_social`, `nome`, `nome_do_cliente`
- Documento: `documento`, `cpf_cnpj`, `cnpj`, `cpf`
- Descricao: `descricao`, `descricao_servico`, `servico`, `discriminacao`
- Valor: `valor`, `valor_total`, `valor_nota`, `valor_nfse`, `total`, `preco`, `amount`

## Usar com PDF (fluxo padrão)

Coloque as notas `*.pdf` diretamente em `config/`, mantenha `config/prestador.yaml` configurado e execute:

```bash
python -m nfse_csv_converter.cli
```

O número da DPS é lido do nome, no padrão `NFSE N28`. Após validação contra o XSD, o PDF e o XML com o mesmo nome-base são movidos para `output/`.

PDFs digitalizados sem texto extraível não são suportados e arquivos já existentes em `output/` nunca são sobrescritos.

## Usar com CSV (legado)

Modo curto, estando dentro da pasta onde esta o CSV:

```bash
python -m nfse_csv_converter.cli "EXAMPLE.csv"
```

Nesse modo, o numero inicial e inferido de `NFSE N24` e o XML e salvo na mesma pasta do CSV, mantendo o mesmo nome-base:

```text
EXAMPLE.xml
```

```bash
nfse-csv --csv entrada.csv --config config/prestador.yaml --numero-inicial 20 --output xml_gerados
```

Com seletor grafico de arquivo:

```bash
nfse-csv --select-file --config config/prestador.yaml --numero-inicial 20
```

Se `--output` nao for informado no modo completo com `--csv`, os XMLs sao salvos em `xml_gerados` ao lado do CSV.

## Schemas oficiais

Os XSD atuais de producao ficam em `schemas/1.01/`, baixados do pacote `NFSe-ESQUEMAS_XSD-v1.01-20260209` publicado no Portal NFS-e gov.br.

Quando houver nova versao oficial, atualize essa pasta e rode:

```bash
python -m pytest
```

## Testes

```bash
python -m pytest
```

Os testes cobrem leitura CSV, normalizacao, valores monetarios, carga YAML, XML DPS, validacao XSD e conversao em lote com erro por linha.
