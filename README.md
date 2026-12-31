# ONIX v7.0 — Plataforma de Inteligência Artificial Autônoma, Local-First e Auditável

> **Soberania total de dados • Streaming Cognitivo em Tempo Real (SSE) • Orçamento Adaptativo Sistema 1 ↔ Sistema 2 • Prova Criptográfica de Raciocínio (Merkle Proof Ledger) • Operação local-first sem dependência obrigatória de nuvem • Arquitetura híbrida elástica com 12 provedores de IA • Segurança Zero-Trust (OWASP Agentic AI) • Pronta para Desktop, Web, Mobile e Produção Enterprise**

---

## Visão Geral

A **ONIX v7.0** é uma plataforma completa de Inteligência Artificial **local-first** projetada para resolver os quatro maiores gargalos da adoção real de IA em empresas e no dia a dia:

1. **Custo recorrente e imprevisível em nuvem:** elimina a dependência obrigatória de APIs pagas por token e o *vendor lock-in*, operando localmente em hardware convencional (CPU ou GPU) com zero dependências externas obrigatórias no núcleo.
2. **Privacidade, conformidade e soberania de dados:** mantém documentos internos, código-fonte e memória corporativa sob controle exclusivo do cliente — preparada para **LGPD**, **GDPR**, auditoria contínua e ambientes regulados.
3. **Transparência e auditabilidade verificável (*Glass-Box AI*):** a versão **7.0** introduz o **Live Cognitive Studio (`/v7`)** com streaming **SSE (Server-Sent Events)** em tempo real, roteamento adaptativo de esforço cognitivo (**Sistema 1 ↔ Sistema 2**) e **Prova Criptográfica de Raciocínio** baseada em **Árvore de Merkle + Cadeia de Hash SHA-256** imutável em SQLite WAL.
4. **Prontidão imediata para uso final e produção:** entrega interface conversacional moderna, voz bidirecional, estúdios especializados integrados, monitoramento SRE e implantação containerizada hardened desde o primeiro acesso.

---

## Por que ONIX? (Proposta de Valor)

| Desafio do Mercado | Como a ONIX v7.0 Resolve |
|---|---|
| **OpEx crescente em APIs de terceiros** | Execução local-first com latência ultrabaixa e custo previsível, reduzindo drasticamente o custo por usuário ativo. |
| **IA "caixa-preta" sem trilha auditável** | **Streaming Cognitivo SSE (`/api/v1/stream/ask`)** exibindo cada fase do raciocínio em tempo real, selado com **Recibo Criptográfico de Prova de Raciocínio** (`Merkle Root` + cadeia encadeada SHA-256 verificável em `/api/v1/v7/ledger/verify`). |
| **Desperdício de computação em tarefas simples ou rasas em tarefas complexas** | **Roteador Adaptativo Sistema 1 ↔ Sistema 2 (`AdaptiveComputeBudgetRouter`)** que aloca dinamicamente o esforço entre resposta reflexa ultrarrápida, análise híbrida e conselho deliberativo profundo. |
| **Risco de vazamento de propriedade intelectual** | Processamento local, modo incógnito real, redação automática de PII/LGPD, controle de acesso (RBAC) e governança integrada. |
| **Dependência de um único fornecedor (*Lock-in*)** | Arquitetura híbrida elástica: opera 100% offline/local e conecta-se opcionalmente a **12 provedores de IA de mercado** (OpenAI, Google Gemini, Anthropic Claude, xAI Grok, DeepSeek, Perplexity, Cohere, Qwen, Groq, Mistral, Together AI e OpenRouter) ou servidores locais (Ollama, LM Studio, vLLM). |
| **Segurança de agentes autônomos** | Defesa em profundidade alinhada ao **OWASP Top 10 for Agentic AI (`ASI01–ASI10`)**, **MITRE ATLAS** e **NIST AI RMF**, com auditoria estática, proteção anti-SSRF, quarentena de dados não confiáveis e integridade verificada por SHA-256. |
| **Complexidade de implantação** | Distribuição leve e multiplataforma (Windows, Linux, macOS, Docker hardened, arquivo único portátil e Android), com preflight automatizado e backup online atômico. |

---

## Capacidades e Módulos Prontos para Uso Final

- **Experiência Conversacional & Multimodal:** interface web responsiva (Claro/Escuro), renderização estruturada de texto e código, histórico persistente pesquisável, análise de arquivos e entrada/saída por voz bidirecional (incluindo aplicativo desktop nativo e modo assistente contínuo).
- **Ecossistema Integrado de Estúdios Especializados:**
  - **ONIX v7.0 Live Cognitive Studio (`/v7`):** estúdio glassmórfico em tempo real com streaming SSE de pensamento, medidor ao vivo de orçamento cognitivo **Sistema 1 ↔ Sistema 2**, telemetria de estágios e verificador interativo da cadeia **Merkle Proof-of-Reasoning**.
  - **ONIX Dev Engine:** engenharia de software autônoma ponta a ponta (arquitetura, código, testes, debug, Git e empacotamento).
  - **ONIX UTE (Universal Technology Engine):** cobertura multi-domínio e multi-linguagem com centro de capacidades auditável e gate de evolução tecnológica.
  - **ONIX Educa:** criação pedagógica adaptativa com exportação em múltiplos formatos (Markdown, HTML, DOCX, CSV, SCORM 1.2 e SVG).
  - **ONIX Creative Engine:** estúdio criativo multi-formato (SVG, apresentações, áudio WAV, legendas, 3D/CAD e protótipos).
  - **ONIX Sovereign Guard (`/product/guard`):** copiloto de conformidade documental com redação LGPD e bloqueio de injeção de prompt indireta.
- **Interoperabilidade Aberta & Escalabilidade Distribuída:** suporte nativo aos padrões abertos **MCP** (Model Context Protocol) e **A2A** (`/.well-known/agent.json`), além de operação individual, corporativa em contêineres ou colaborativa via rede Mesh P2P autenticada (incluindo aplicativo Android).
- **Governança, Observabilidade & Prontidão SRE:** autenticação multiusuário (RBAC), cotas diárias por conta, probes `/api/health`, `/api/live` e `/api/ready`, métricas Prometheus em `/metrics` e backup online atômico com verificação SHA-256.

---

## Mercados-Alvo e Casos de Uso

- **Empresas e Equipes Corporativas (B2B / On-Premise):** copiloto privado para engenharia de software, análise documental, atendimento, educação corporativa e produtividade sem expor dados estratégicos na nuvem pública.
- **Setores Regulados:** jurídico, financeiro, saúde, indústria e setor público que exigem soberania de dados, trilha de auditoria e previsibilidade operacional.
- **Edge AI & Operação Resiliente:** ambientes com conectividade restrita, operações em campo ou aproveitamento de parque de hardware existente sem GPUs dedicadas.
- **Licenciamento White-Label & SaaS Privado:** base pronta para planos com controle granular de cotas, isolamento multiusuário e customização por vertical de negócio.

---

## Diferenciais Competitivos (Visão Executiva)

- **Núcleo Proprietário (*Proprietary Core*):** motor cognitivo próprio de altíssima eficiência em CPU/hardware comum, com adaptação contínua, recuperação híbrida de alta precisão e arquitetura modular verificada por testes automatizados.
- **Zero Dependência Obrigatória de Terceiros:** independência tecnológica real — a plataforma permanece plenamente operacional offline, podendo acionar motores externos sob demanda com failover automático.
- **Produção Hardened Pronta para Escala:** container non-root `read_only`, proxy TLS (Nginx/Caddy), CI automatizado e suíte completa de verificação ponta a ponta.

> **Nota de Propriedade Intelectual:** Por razões estratégicas e de proteção de propriedade intelectual, detalhes internos de algoritmos proprietários e parametrizações confidenciais estão sujeitos a licenciamento específico (consulte [LICENSE](LICENSE) e [NOTICE.md](NOTICE.md)).

---

## Execução Rápida & Produção

| Ambiente | Como Executar |
|---|---|
| **Windows (Aplicativo)** | Execute `onix/ONIX.exe` |
| **Interface Web & Live Cognitive Studio v7.0** | `py -3 onix/onix_autonomous.py --web` (abre em `http://127.0.0.1:8765` e Studio v7 em `http://127.0.0.1:8765/v7`) |
| **Modo Voz / Assistente** | `py -3 onix/onix_autonomous.py --jarvis` |
| **Produção Windows (Preflight Strict)** | `.\deploy\start_production.ps1 -Strict` ou `py -3 onix/run_production.py --strict` |
| **Docker Compose Hardened (Produção)** | `docker compose -f docker-compose.prod.yml up -d --build` *(adicione `--profile tls` para HTTPS via Caddy)* |
| **Instalador Multiplataforma** | `install_onix.bat` (Windows) • `./install_onix.sh` (Linux/macOS) • `py -3 install_onix.py` |

*(Probes de disponibilidade, auditoria e observabilidade: `GET /api/health`, `GET /api/live`, `GET /api/ready`, `GET /metrics`, `POST /api/v1/stream/ask` e `GET /api/v1/v7/ledger/verify`.)*

---

## Documentação & Operação

- **Documentação Técnica Completa:** [docs/DOCUMENTACAO_COMPLETA.md](docs/DOCUMENTACAO_COMPLETA.md)
- **Runbook de Produção (SRE / DevSecOps):** [docs/RUNBOOK_PRODUCAO.md](docs/RUNBOOK_PRODUCAO.md)
- **Licença & Propriedade Intelectual:** [LICENSE](LICENSE) • [NOTICE.md](NOTICE.md)

---

## Relações com Investidores & Due Diligence

Materiais executivos adicionais podem ser solicitados diretamente pela equipe fundadora. Para agendar uma demonstração ao vivo, acessar o *data room* técnico ou receber documentação detalhada sob **NDA (Acordo de Confidencialidade)**, entre em contato com os responsáveis pelo projeto.

---

© ONIX. Todos os direitos reservados. Uso comercial, redistribuição ou engenharia reversa sujeitos a licenciamento específico.
