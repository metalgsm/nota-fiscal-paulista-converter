# Conversão de PDF para DPS — Design

## Objetivo

Converter notas fiscais em PDF colocadas em `config/` em XML DPS nacional, movendo o PDF processado e seu XML correspondente para `output/`.

## Escopo

- A entrada é um ou mais arquivos `*.pdf` diretamente em `config/`.
- A extração usa texto nativo do PDF; PDFs sem texto extraível falham sem OCR.
- O `nDPS` é inferido do padrão `NFSE N<numero>` no nome do arquivo, sem usar o número do RPS encontrado no conteúdo.
- Cada XML é validado contra o XSD já configurado no projeto.
- Após conversão e validação, PDF e XML são colocados em `output/`, preservando o mesmo nome-base.

## Fora de escopo

- OCR de PDFs digitalizados.
- Assinatura digital, envio por API ou emissão da NFS-e autorizada.
- Leitura recursiva de subpastas de `config/`.
- Sobrescrita de documentos existentes em `output/`.

## Arquitetura

Um módulo `pdf_reader` terá uma única responsabilidade: extrair texto UTF-8 de um PDF com `pypdf`. Um módulo `pdf_mapping` converterá o texto da NFS-e de São Paulo em `ServiceInput`, reaproveitando o gerador XML existente. A CLI coordenará a descoberta de PDFs, a extração, a validação e a movimentação atômica por documento.

O fluxo é: `config/<nota>.pdf` → texto do PDF → `ServiceInput` → DPS XML → validação XSD → `output/<nota>.pdf` e `output/<nota>.xml`.

## Extração

O leitor concatena o texto de todas as páginas. O mapeador procura os blocos rotulados `TOMADOR DE SERVIÇOS`, `DISCRIMINAÇÃO DE SERVIÇOS` e `VALOR TOTAL DO SERVIÇO`.

- O tomador usa o primeiro CNPJ ou CPF válido após o bloco de tomador e antes do bloco de intermediário.
- O nome do tomador é a linha imediatamente posterior a `Nome/Razão Social:` dentro desse bloco.
- A descrição é o conteúdo entre `DISCRIMINAÇÃO DE SERVIÇOS` e `VALOR LÍQUIDO DA NOTA FISCAL`, preservando quebras de linha relevantes.
- O valor é o número após `VALOR TOTAL DO SERVIÇO = R$` e é convertido com o normalizador monetário existente.

Ausência ou ambiguidade de qualquer campo obrigatório gera erro para o PDF, que permanece em `config/`.

## Nomes e diretórios

A CLI passa a ter um modo de processamento em lote para PDFs. Sem argumento de entrada, ela usa `config/` como diretório de entrada e `output/` como diretório de saída, ambos relativos à raiz do projeto. O YAML do prestador continua sendo `config/prestador.yaml`.

Para cada `arquivo - NFSE N28 - valor.pdf`, o resultado é `output/arquivo - NFSE N28 - valor.pdf` e `output/arquivo - NFSE N28 - valor.xml`. O número `28` é enviado ao construtor da DPS. Não se usa o número de nota ou RPS exibido no PDF.

## Segurança e tratamento de falhas

Antes de gerar ou mover, a CLI verifica se os destinos PDF ou XML já existem; nesse caso, recusa o arquivo sem sobrescrever nada. O XML é criado em arquivo temporário dentro de `output/` e validado antes de receber seu nome final. O PDF é movido somente depois que o XML final existe. Em uma falha, a CLI remove apenas seu arquivo temporário e mantém o PDF de origem.

O relatório lista arquivos processados e erros individualmente; a execução retorna sucesso somente quando ao menos uma nota foi convertida e não houve erros.

## Testes

- Leitura de PDF textual e erro para PDF sem texto.
- Extração de tomador, CNPJ, descrição e valor a partir de um PDF representativo.
- Inferência de `nDPS` pelo nome `NFSE Nxx`.
- Processamento bem-sucedido move PDF e cria XML de mesmo nome em `output/`.
- Destino existente e falhas de mapeamento não movem o PDF nem criam XML final.

## Dependências

Adicionar `pypdf` como dependência de execução. As dependências existentes (`lxml` e `PyYAML`) e o esquema XSD permanecem inalterados.
