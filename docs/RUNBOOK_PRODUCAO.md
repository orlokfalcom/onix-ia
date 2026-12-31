# Runbook de Produção — ONIX v7.0

Guia operacional oficial (SRE / DevSecOps) para implantar, monitorar, fazer backup e recuperar a **ONIX v7.0** em produção.

---

## 1. Checklist de Go-Live (Obrigatório Antes de Abrir Tráfego)
1. Copie `.env.production.example` para `.env` e gere segredos únicos de alta entropia:
   ```powershell
   py -3 -c "import secrets; print('ONIX_ADMIN_PASSWORD=' + secrets.token_urlsafe(18)); print('ONIX_SESSION_SECRET=' + secrets.token_urlsafe(48))"
   ```
2. Execute a validação completa pré-deploy (Preflight + Smoke Test HTTP):
   ```powershell
   py -3 onix\run_production.py --strict --check-only
   ```
3. Confirme integridade do cofre FIM, zero imports quebrados, postura OWASP Agentic AI (`ASI01–ASI10`) e todos os 43 testes:
   ```powershell
   py -3 onix\skills\sync_vault.py
   py -3 onix\skills\auto_heal_evolve_engine.py --heal
   py -3 onix\skills\safety_guard.py scan onix\skills
   py -3 onix\skills\autonomous_cyber_defense.py --test
   py -3 -m unittest discover -s tests -p "test_*.py" -v
   ```

---

## 2. Opções de Deploy em Produção

### A) Docker Compose Hardened (Recomendado — Linux / Windows com Docker)
```bash
# Modo On-Premise atrás de proxy corporativo (escuta apenas 127.0.0.1:8765)
docker compose -f docker-compose.prod.yml up -d --build

# Modo com HTTPS automático via Caddy
docker compose -f docker-compose.prod.yml --profile tls up -d --build
```
Controles ativos no container: `non-root` (`onix`), `read_only: true` (com volumes graváveis dedicados `onix_memory_data:/onix/memory` e `onix_logs_data:/onix/logs`), `cap_drop: [ALL]`, `no-new-privileges:true`, limites CPU/RAM e `HEALTHCHECK` em `/api/ready`.

### B) Linux Nativo (`systemd` + Nginx TLS)
1. Instale o repositório em `/opt/onix-ia` com usuário dedicado `onix` e `.env` com permissão `chmod 600`.
2. Copie `deploy/onix-production.service` para `/etc/systemd/system/` e habilite:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now onix-production
   ```
3. Configure `deploy/nginx-onix.conf` em `/etc/nginx/sites-enabled/` para terminação TLS 1.2/1.3 e proteção da rota `/metrics`.

### C) Windows Server / Workstation Corporativa
```powershell
.\deploy\start_production.ps1 -BindHost 127.0.0.1 -Port 8765 -Strict
```

---

## 3. Probes, Observabilidade & Métricas Prometheus
- **Liveness Probe:** `GET /api/live` (`200 {"alive": true}`)
- **Readiness Probe:** `GET /api/ready` (`200 {"ready": true}` / `503` se storage indisponível)
- **Health & Status v1:** `GET /api/health` e `GET /api/v1/system/status` (todos com `X-Request-ID`, versão `7.0.0`)
- **Auditoria Criptográfica v7.0 (Merkle Proof Ledger):** `GET /api/v1/v7/ledger/verify` (`chain_valid: true`) e `GET /api/v1/v7/ledger/recent`
- **Streaming Cognitivo SSE v7.0:** `POST /api/v1/stream/ask` (`text/event-stream`) e Studio ao vivo em `GET /v7`
- **Prometheus Metrics:** `GET /metrics` (restringir à rede interna!) expondo:
  - `onix_up`, `onix_uptime_seconds`
  - `onix_http_requests_total`, `onix_http_responses_total{class="2xx|4xx|5xx"}`
  - `onix_waf_blocks_total`
  - `onix_sqlite_checkpoints_total`, `onix_sqlite_memories_total`

---

## 4. Backup Online Atômico & Restauração Verificada (SHA-256)
O backup usa `sqlite3.Connection.backup()` (a quente, sem parada do servidor) + manifesto SHA-256 e rotação automática dos últimos 7 arquivos:
```powershell
# Gerar backup agora (salva em onix/memory/backups/onix_backup_YYYYMMDD_HHMMSS.zip)
py -3 onix\skills\production_readiness_engine.py --backup

# Restaurar com verificação SHA-256 e proteção anti-Zip-Slip
py -3 onix\skills\production_readiness_engine.py --restore onix\memory\backups\onix_backup_AAAAMMDD_HHMMSS.zip --target onix\memory\restored_check
```

---

## 5. Encerramento Seguro & Resposta a Incidentes
- **Graceful Shutdown:** envie `SIGINT` ou `SIGTERM` (`systemctl stop` / `docker stop`). O servidor encerra conexões em andamento e realiza `flush_all_banks()` dos pesos neurais antes de sair.
- **Rotação de Segredos:** atualize `ONIX_SESSION_SECRET` / `ONIX_ADMIN_PASSWORD` no `.env` e reinicie o serviço; sessões antigas são invalidadas imediatamente.
- **Verificação de Integridade Pós-Incidente:** execute `py -3 onix\skills\cyber_shield.py defend --json` e `py -3 onix\skills\production_readiness_engine.py --preflight`.
