# ONIX UNIVERSAL TECHNOLOGY ENGINE (UTE) — Diagnóstico, Matriz & Arquitetura

## 1. Diagnóstico Técnico do ONIX-IA Atual (Fase 1)

Inventário consolidado do repositório `onix-ia` (ONIX v6.0):
- **Skills operacionais seladas (FIM SHA-256):** `120` módulos Python stdlib em `onix/skills/` com `0` alertas no `safety_guard` e `autonomous_cyber_defense`.
- **Engenharia Full Stack (`onix/dev_engine/`):** `12` agentes especializados, ciclo de 7 etapas, Memória Técnica SQLite isolada por projeto, Git real, QA executável, Debugger automático, Release ZIP e `12/12` testes de aceitação aprovados.
- **Motores de IA & Conhecimento:** MLP Real (`Backprop + Adam + EWC`), Auto-Treinamento v6 com Promotion Gate/Rollback, Pesquisa Online Multi-Fontes Cache-First + Blueprints (`online_autonomous_research_engine.py`), Orquestrador Híbrido de 20 modelos locais/online com destilação (`hybrid_model_orchestrator.py`), Raciocínio 10 etapas (`reasoning_engine.py`).
- **Infraestrutura & Segurança:** Servidor HTTP produção (`run_production.py`), probes `/api/live`, `/api/ready`, `/metrics` Prometheus, RBAC PBKDF2, WAF, backup online SQLite SHA-256, executáveis `ONIX.exe`, `ONIX_Production.exe` e `onix.pyz`.
- **Ferramentas Reais no Host:** `Python 3.15.3`, `Git`, `Node.js`, `npm`, `csc.exe`. **Ausentes localmente:** `Docker`, `Go`, `Rust/Cargo`, `.NET SDK`, `PHP`, `Flutter`, `GCC/CMake`, `javac`.

---

## 2. Arquitetura Universal em 4 Níveis (Extensível por Registro Dinâmico)

```mermaid
flowchart TD
    L1["NÍVEL 1 — ONIX CORE (Interpretação, Roteamento Multi-Domínio, Consolidação)"]
    L1 --> L2["NÍVEL 2 — 10 COORDENADORES (Software, IA, Dados, Segurança, Infra, Hardware, Redes, Automação, QA, Pesquisa)"]
    L2 --> L3["NÍVEL 3 — 25 ESPECIALISTAS DE DOMÍNIO (Extensível via register_domain sem alterar o núcleo)"]
    L3 --> L4["NÍVEL 4 — FERRAMENTAS REAIS (FS Seguro, Terminal, Git, SQLite, HTTP, QA Runner, Security AST)"]
    L1 --> CC["ONIX TECHNOLOGY CAPABILITY CENTER (Maturidade Honesta Nível 0..5)"]
    L1 --> EVO["ONIX TECHNOLOGY EVOLUTION ENGINE (6 Etapas com Gate de Segurança)"]
```

---

## 3. Política Rigorosa de Níveis de Maturidade (Nível 0..5)

O `capability_center.py` **nunca infla níveis**:
- **Nível 0:** Não implementado.
- **Nível 1:** Conhecimento conceitual / catálogo registrado.
- **Nível 2:** Gera arquiteturas/estruturas/código validado estaticamente (ex.: quando o compilador/SDK externo como Flutter/Rust/Docker não está instalado no host).
- **Nível 3:** Capacidade real de execução local no host.
- **Nível 4:** Capacidade real de testar e corrigir automaticamente no host.
- **Nível 5:** Operacional, integrado ao núcleo do ONIX e validado por testes automatizados reais.

---

## 4. Plano de Implantação (11 Fases) e Integrações

- **Pacote `onix/ute/`:** `registry.py` (25 domínios + 34 linguagens + registro dinâmico), `capability_center.py`, `agent_orchestrator.py` (4 níveis + revisão independente), `tech_evolution_engine.py` (6 etapas sem auto-execução insegura), `universal_engine.py`.
- **APIs v1 & UI:** `GET /api/v1/ute/capability-center`, `POST /api/v1/ute/orchestrate`, `POST /api/v1/ute/evolution/evaluate` e painel HTML `/ute/capability-center`.
- **Aceitação:** `tests/test_ute_acceptance.py` comprovando todas as capacidades da Seção 12.
