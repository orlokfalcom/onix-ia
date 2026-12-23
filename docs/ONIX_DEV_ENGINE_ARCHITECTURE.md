# ONIX DEV ENGINE — Diagnóstico, Arquitetura e Plano Full Stack

## 1. Diagnóstico Técnico da Arquitetura Atual do ONIX-IA

O repositório `onix-ia` (ONIX v6.0) já possui uma base sólida em Python 3 stdlib com:
- **Núcleo & Servidor HTTP Endurecido:** `onix/run_production.py`, `onix/onix_autonomous.py`, `onix/skills/web_ui.py` (probes `/api/live`, `/api/ready`, `/metrics`, RBAC, WAF, RateLimiter, TLS 1.2+).
- **Segurança Existente (reaproveitada):** `safety_guard.py`, `cyber_shield.py` (FIM SHA-256 + WAF), `autonomous_cyber_defense.py` (auditoria AST profunda, anti-SSRF, anti-CSRF), `auth_rbac.py` (PBKDF2-HMAC-SHA256 + RBAC).
- **Motores Cognitivos & IA Existentes (reaproveitados):** `persistent_checkpoint_store.py` (MLP Real + Adam + EWC), `auto_training_orchestrator_v6.py`, `reasoning_engine.py`, `online_autonomous_research_engine.py`, `hybrid_model_orchestrator.py`.
- **Scaffolding Básico Existente:** `universal_project_generator.py` (gera templates estáticos de linguagens/sites, mas não orquestra agentes especializados, não inicializa Git, não executa testes reais, não depura falhas nem empacota releases com CI/CD).

### Ferramentas Reais Detectadas no Ambiente Local
| Ferramenta | Status Real no Host | Política do ONIX DEV ENGINE |
|---|---|---|
| `py -3` (Python 3.15.3) | **Instalado** | Execução real de código, testes `unittest`, APIs e builds |
| `git` | **Instalado** | Versionamento real (`init`, `branch`, `add`, `commit`, `status`, `diff`) |
| `node` / `npm` | **Instalado** | Validação JS/TS e builds frontend quando aplicável |
| `docker`, `go`, `rustc`, `dotnet`, `php`, `flutter`, `javac` | **Não instalados** | Geração de artefatos válidos + validação estática; nunca simular execução |

---

## 2. Matriz de Capacidades (Existentes vs. Implementadas no ONIX DEV ENGINE)

| Domínio | Status Anterior | Entrega do ONIX DEV ENGINE |
|---|---|---|
| Orquestração de 12 Agentes Especializados | Ausente | `onix/dev_engine/agents.py` + `orchestrator.py` |
| Ciclo Autônomo de 7 Etapas | Parcial | Pipeline completo com artefatos verificáveis por etapa |
| Full Stack App Executável (Front+Back+DB+Auth+API) | Parcial (estático) | Aplicação Full Stack real executável e testada via HTTP ao vivo |
| Mobile / Multiplataforma + Offline Sync | Parcial | Módulo `mobile/` (PWA offline + Flutter `pubspec.yaml`/`main.dart`) |
| QA Real + Debugger Automático (Auto-Fix) | Ausente | Executa `unittest` real, detecta falhas, corrige e revalida |
| Segurança OWASP + Revisão AST | Existente | Integrado ao `OnixSecurityAgent` + `OnixReviewerAgent` |
| DevOps, CI/CD, Rollback & Release ZIP | Parcial | `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `ROLLBACK.md`, `.zip` |
| Git Real em Projetos Gerados | Ausente | `git init`, branch de dev, commits versionados, `git log` |
| Memória Técnica Isolada por Projeto | Ausente | `onix/memory/dev_engine_memory.db` (SQLite WAL) |

---

## 3. Arquitetura Proposta do ONIX DEV ENGINE

```mermaid
flowchart TD
    REQ["Solicitação do Usuário / API"] --> ORCH["ONIX DEV ORCHESTRATOR (7 Etapas)"]
    ORCH --> MEM["Memória Técnica SQLite (Isolada por Projeto)"]
    ORCH --> POL["Guard de Autonomia (Liberado vs. Autorização)"]

    ORCH --> A1["1. ONIX ARCHITECT"]
    A1 --> A4["4. ONIX DATABASE"]
    A1 --> A3["3. ONIX BACKEND"]
    A1 --> A2["2. ONIX FRONTEND"]
    A1 --> A5["5. ONIX MOBILE"]
    A2 & A3 & A4 & A5 --> A6["6. ONIX DEVOPS"]
    A6 --> A7["7. ONIX SECURITY"]
    A7 --> A8["8. ONIX QA (Testes Reais)"]
    A8 -->|Falha Real| A9["9. ONIX DEBUGGER (Correção + Reteste)"]
    A9 --> A8
    A8 -->|Aprovado| A10["10. ONIX DOCUMENTATION"]
    A10 --> A11["11. ONIX REVIEWER"]
    A11 --> A12["12. ONIX INTEGRATOR (Git + ZIP Release)"]
```

---

## 4. Estrutura de Diretórios

```text
onix/dev_engine/
├── __init__.py
├── contracts.py           # Contratos tipados entre agentes e política de autonomia
├── technical_memory.py    # Memória técnica persistente SQLite isolada por projeto
├── toolchain_runner.py    # Detecção real de ferramentas, FS seguro, Git, testes e ZIP
├── agents.py              # Os 12 agentes especializados
└── orchestrator.py        # Orquestrador central do ciclo autônomo de 7 etapas
```

---

## 5. Contratos entre Agentes

- `ProjectSpec`: requisitos funcionais/não-funcionais, stack, módulos, banco, APIs, riscos e ADRs.
- `AgentContext`: `project_id`, `workspace_dir`, `spec`, `shared_artifacts`, `decisions`, `history`, `toolchain_inventory`.
- `AgentReport`: `agent_name`, `stage`, `ok`, `files_created`, `files_modified`, `checks_run`, `issues_found`, `summary`, `latency_ms`.
- `AutonomyDecision`: classifica ações em `AUTONOMY_ALLOWED` vs `REQUIRES_AUTHORIZATION` (bloqueando ações destrutivas, publicação em produção ou custos sem aprovação explícita).

---

## 6. Modelagem de Banco de Dados (Memória Técnica SQLite)

Tabelas em `onix/memory/dev_engine_memory.db`:
- `dev_projects(project_id PK, name, slug, stack, architecture, workspace_dir, git_branch, latest_version, status, created_at, updated_at)`
- `dev_architectures(id PK, project_id FK, pattern, justification, adr_md, approved, created_at)`
- `dev_error_solutions(id PK, project_id FK, error_signature, root_cause, fix_applied, verified, created_at)`
- `dev_patterns(id PK, category, name, language, snippet, reuse_count, created_at)`
- `dev_versions(id PK, project_id FK, version_tag, commit_hash, tests_passed, tests_total, release_zip, created_at)`

---

## 7. APIs REST v1

- `GET /api/v1/dev-engine/status` — Status do motor, os 12 agentes e inventário real de ferramentas do host.
- `POST /api/v1/dev-engine/build` — Executa o ciclo completo de 7 etapas para gerar, testar, revisar, versionar em Git e empacotar um projeto Full Stack real.
- `GET /api/v1/dev-engine/projects` — Lista todos os projetos registrados na Memória Técnica.

---

## 8. Plano de Implementação (10 Fases) e 12 Critérios de Aceitação

Todas as 10 fases (Núcleo, Front/Back, DB/APIs, Toolchain/Git, QA/Debugger, Security, DevOps, Mobile/Desktop, Memória Técnica e Aceitação) são implementadas no pacote `onix/dev_engine/` e verificadas individualmente em `tests/test_dev_engine_acceptance.py` cobrindo os **12 critérios obrigatórios** da Seção 13.
