# Qdrant local com autenticação

## Objetivo

Disponibilizar uma instância local persistente do Qdrant por Docker Compose, protegida por uma API key que não seja versionada no repositório.

## Arquitetura

O arquivo `docker-compose.yml` executará uma única instância de `qdrant/qdrant:v1.19.0`. As portas HTTP `6333` e gRPC `6334` serão publicadas apenas no loopback (`127.0.0.1`), evitando exposição acidental na rede local. Um volume nomeado preservará os dados entre recriações do contêiner.

A variável `QDRANT__SERVICE__API_KEY` receberá o segredo a partir de `${QDRANT_API_KEY}`, carregado pelo Docker Compose de um arquivo `.env`. O `.env` será ignorado pelo Git e conterá uma chave aleatória forte gerada localmente. Um `.env.example`, sem segredo real, documentará a configuração necessária.

## Operação e segurança

O serviço usará a política de reinício `unless-stopped`. O healthcheck fará uma requisição autenticada ao endpoint HTTP de saúde. A configuração é destinada apenas ao desenvolvimento local; não inclui TLS, alta disponibilidade nem gerenciamento externo de segredos.

O dashboard e a API estarão disponíveis em `http://localhost:6333`. Clientes deverão enviar a API key pelo cabeçalho `api-key`.

## Validação

1. Validar a interpolação e a sintaxe com `docker compose config` sem exibir a chave no relatório final.
2. Subir o serviço em segundo plano com `docker compose up -d`.
3. Confirmar que o contêiner está saudável.
4. Verificar que uma chamada sem chave é recusada.
5. Verificar que uma chamada com a chave retorna sucesso.

