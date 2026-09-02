# Authenticated Local Qdrant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run a persistent Qdrant v1.19.0 instance locally with API-key authentication and loopback-only ports.

**Architecture:** Docker Compose runs one Qdrant container and stores its database in a named volume. The admin API key comes from a Git-ignored `.env`; the Compose healthcheck sends an authenticated HTTP request from inside the container.

**Tech Stack:** Docker Engine, Docker Compose v2, Qdrant v1.19.0, PowerShell

**Spec:** `docs/superpowers/specs/2026-09-02-qdrant-local-design.md`

## Global Constraints

- Pin the image to `qdrant/qdrant:v1.19.0`.
- Bind HTTP `6333` and gRPC `6334` only to `127.0.0.1`.
- Persist `/qdrant/storage` in a named Docker volume.
- Never commit the generated API key.
- This setup is for local development and does not provide TLS or high availability.

---

### Task 1: Compose service and authenticated runtime

**Files:**
- Create: `docker-compose.yml`
- Create: `.env.example`
- Create locally: `.env`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: `QDRANT_API_KEY` from the project-root `.env` file.
- Produces: REST API and dashboard at `http://localhost:6333`, gRPC at `localhost:6334`, and persistent named volume `qdrant_storage`.

- [ ] **Step 1: Add the secret-file contract**

Append `.env` to `.gitignore` and create `.env.example` containing:

```dotenv
QDRANT_API_KEY=replace-with-a-strong-random-key
```

- [ ] **Step 2: Create the Docker Compose definition**

Create `docker-compose.yml` with:

```yaml
services:
  qdrant:
    image: qdrant/qdrant:v1.19.0
    restart: unless-stopped
    ports:
      - "127.0.0.1:6333:6333"
      - "127.0.0.1:6334:6334"
    environment:
      QDRANT__SERVICE__API_KEY: "${QDRANT_API_KEY:?Set QDRANT_API_KEY in .env}"
    volumes:
      - qdrant_storage:/qdrant/storage
    healthcheck:
      test:
        - CMD-SHELL
        - >-
          bash -ec 'exec 3<>/dev/tcp/127.0.0.1/6333;
          printf "GET /collections HTTP/1.1\r\nHost: localhost\r\napi-key: %s\r\nConnection: close\r\n\r\n" "$$QDRANT__SERVICE__API_KEY" >&3;
          IFS=" " read -r _ status _ <&3;
          test "$$status" = "200"'
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 10s

volumes:
  qdrant_storage:
```

- [ ] **Step 3: Generate the untracked local API key**

Run this PowerShell command and write its result as `QDRANT_API_KEY=<generated value>` in `.env` without printing the value:

```powershell
$bytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
$key = [Convert]::ToHexString($bytes).ToLowerInvariant()
```

- [ ] **Step 4: Verify the static configuration**

Run: `docker compose config --quiet`

Expected: exit code 0 and no rendered configuration containing the secret.

Run: `git check-ignore .env`

Expected: `.env` is reported as ignored.

- [ ] **Step 5: Start Qdrant and wait for health**

Run: `docker compose up -d`

Expected: the image is pulled if necessary and the `qdrant` service starts.

Poll `docker compose ps --format json` for up to 90 seconds.

Expected: the Qdrant container reports `healthy`.

- [ ] **Step 6: Verify authentication behavior**

Run an unauthenticated request to `http://127.0.0.1:6333/collections` with PowerShell `Invoke-WebRequest`.

Expected: HTTP 403.

Run the same request with `@{'api-key' = $key}`.

Expected: HTTP 200 and a JSON response containing `result.collections`.

- [ ] **Step 7: Verify persistence configuration and repository state**

Run: `docker inspect` for the Compose container and confirm `/qdrant/storage` is backed by the `qdrant_storage` named volume.

Run: `git status --short`

Expected: `.env` and the volume data do not appear; only intended versioned files and pre-existing unrelated files are listed.

- [ ] **Step 8: Commit the versioned configuration**

```powershell
git add -- docker-compose.yml .env.example .gitignore docs/superpowers/plans/2026-09-02-qdrant-local.md
git commit -m "chore: add authenticated local qdrant"
```

