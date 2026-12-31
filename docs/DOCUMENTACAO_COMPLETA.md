# ONIX v7.0 — Documentação Técnica Completa do Projeto

> **Plataforma de Inteligência Artificial Autônoma, Local-First, Streaming Cognitivo SSE em Tempo Real, Roteador Adaptativo Sistema 1 ↔ Sistema 2, Prova Criptográfica de Raciocínio (Merkle Proof Ledger), Cérebro Humano 16D (512 Camadas), Neuroplasticidade Quanticamente Amplificada, Síntese Multi-IA de Mercado (12 Provedores), Motores Multi-Agente Verticais (UTE / Dev / Educa / Creative) e Blindagem OWASP Agentic AI (`ASI01–ASI10`)**
>
> **100% Python stdlib no núcleo** • **124 Skills Modulares Verificadas** • **532.211 Parâmetros Conectoma + MLP Real (`2.880` pesos) + Snapshot BitNet b1.58 (`16x`)** • **74 Rotas HTTP/API (incl. SSE + `/v7`)** • **43 Testes Automatizados (`OK`)** • **0 Alertas de Segurança AST**

---

## Sumário

1. [Visão Geral e Princípios Arquiteturais](#1-visão-geral-e-princípios-arquiteturais)
2. [Estrutura Completa do Repositório](#2-estrutura-completa-do-repositório)
3. [Arquitetura de Execução e Fluxo Cognitivo v7.0](#3-arquitetura-de-execução-e-fluxo-cognitivo-v70)
4. [Núcleo Neural 16D (`512` Camadas), Neuroplasticidade Quântica e Quantização b1.58](#4-núcleo-neural-16d-512-camadas-neuroplasticidade-quântica-e-quantização-b158)
5. [Os 4 Motores Multi-Agente Verticais (UTE, Dev, Educa e Creative)](#5-os-4-motores-multi-agente-verticais-ute-dev-educa-e-creative)
6. [Fronteira Tecnológica v7.0: Streaming SSE, Sistema 1↔2, Merkle Proof Ledger e 12 Provedores](#6-fronteira-tecnológica-v70-streaming-sse-sistema-12-merkle-proof-ledger-e-12-provedores)
7. [Catálogo Completo das 124 Skills Modulares](#7-catálogo-completo-das-124-skills-modulares)
8. [Memória Avançada, HippoRAG 2, REALM e Bancos de Dados (`onix/memory/`)](#8-memória-avançada-hipporag-2-realm-e-bancos-de-dados-onixmemory)
9. [Interação por Voz, Biometria Vocal e Interfaces](#9-interação-por-voz-biometria-vocal-e-interfaces)
10. [Segurança Zero-Trust, OWASP Agentic AI (`ASI01–ASI10`), MITRE ATLAS e RBAC](#10-segurança-zero-trust-owasp-agentic-ai-asi01asi10-mitre-atlas-e-rbac)
11. [Rede Mesh P2P e Aplicativo Android (`onix_android/`)](#11-rede-mesh-p2p-e-aplicativo-android-onix_android)
12. [Empacotamento, Produção Hardened, CI/CD e Comandos CLI](#12-empacotamento-produção-hardened-cicd-e-comandos-cli)

---

## 1. Visão Geral e Princípios Arquiteturais

A **ONIX v7.0** é uma plataforma completa de Inteligência Artificial **local-first**, soberana, auditável e modular, construída para operar sem dependência obrigatória de APIs em nuvem ou GPUs dedicadas, ao mesmo tempo em que suporta expansão elástica para **12 provedores de IA de mercado** e servidores locais (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp`).

- **Zero Dependências Obrigatórias (`pip`):** todo o núcleo, os 4 motores verticais e as **124 skills** em `onix/skills/` rodam em Python 3.10+ puro (biblioteca padrão).
- **Novidade Flagship ONIX v7.0 (`onix_v7_cognitive_stream_engine.py` + `/v7`):**
  - **Live Cognitive Stream (SSE):** protocolo nativo W3C `text/event-stream` (`POST /api/v1/stream/ask`) transmitindo em tempo real cada fase do raciocínio (`budget_allocated`, `owasp_asi_guard`, `hybrid_memory_retrieval`, `quantum_connectome_16d`, `reasoning_synthesis`, `constitutional_audit`, `token_chunk`, `proof_sealed`).
  - **Adaptive System 1 ↔ System 2 Compute Budget Router:** estima dinamicamente a complexidade da tarefa e aloca orçamento cognitivo entre `TIER_1_REFLEX` (resposta ultrarrápida), `TIER_2_HYBRID` (verificação intermediária) e `TIER_3_DEEP_SYSTEM2` (deliberação formal + debate multi-agente).
  - **Cryptographic Proof-of-Reasoning Ledger:** sela cada inferência em uma **Árvore de Merkle (`merkle_root`)** com encadeamento imutável **SHA-256 (`prev_hash → receipt_sha256`)** em SQLite WAL (`onix/memory/v7_decision_ledger.db`), com detecção instantânea de adulteração via `GET /api/v1/v7/ledger/verify`.
  - **ONIX v7.0 Live Cognitive Studio (`/v7`):** painel interativo glassmórfico zero-CDN para acompanhar o pensamento em streaming, o modo de esforço cognitivo e auditar recibos criptográficos ao vivo.
- **Cérebro Humano Completo (`16D: D0..D15`):** **512 camadas** em geometria **Hiper-Tesseracto 4D (`4×4×4×8`)**, **262.144 sinapses**, **25.165.824 micro-sinapses 16D**, **160 hiper-pontes profundas**, **48 tratos P-FIT mielinizados** (4 fascículos) e **532.211 parâmetros treináveis** (`530.112` float32 em `neural_16d_params.bin` + snapshot ternário **BitNet b1.58 `16x` menor** em `neural_16d_params.b158.bin` + MLP real de `2.880` pesos em SQLite `onix_neural_state.db`).
- **Neuroplasticidade Quanticamente Amplificada:** superposição em $\mathbb{C}^{16}$ com rotação unitária exata **`SU(2)`** nos 8 pares de Bell (deriva `0.0`), 4 clusters GHZ, amplificação de Grover, tunelamento quântico determinístico com proteção **EWC** e malha fechada sobre **12 estruturas vitais (`100%`)**.
- **Pesquisa & Fronteira 2026 Nativa em Stdlib:** **Nested Learning / Continuum Memory System (CMS)**, **GRPO Critic-Free**, **Test-Time Compute Scaling**, **Hybrid BM25 + Vetor 64D + RRF + Reranker**, **Sparse Context Compression (Attention Sinks)**, **Multi-Agent Debate Council**, **Constitutional Self-Critique**, **HippoRAG 2 (Personalized PageRank)**, **REALM Reconsolidation (Benna-Fusi)**, **Busca Binária 1-bit (`bit_count()`)** e **MRAgent Active Reconstruction**.
- **Defesa em Profundidade (Zero-Trust + Agentic Security):** cobertura integral do **OWASP Agentic AI Top 10 (`ASI01–ASI10`)**, **MITRE ATLAS**, **NIST AI RMF**, **CaMeL Dual-LLM Sandbox**, FIM SHA-256 com restauração automática de cofre, WAF/DLP, anti-SSRF, anti-Tor/VPN, RBAC PBKDF2/HMAC e produto comercial **ONIX Sovereign Guard** (`/product/guard`).
- **Qualidade Contínua Verificável:** `auto_heal_evolve_engine.py` verifica sintaxe AST, imports quebrados entre módulos, código inalcançável e integridade JSON; `safety_guard.py`, `threat_intel_defense.py` e `autonomous_cyber_defense.py` mantêm **0 achados**, com **43/43 testes automatizados aprovados**.

---

## 2. Estrutura Completa do Repositório

```text
onix-ia/
├── README.md                              # Visão executiva e guia rápido
├── LICENSE / NOTICE.md                    # Licenciamento e avisos de propriedade intelectual
├── .env.production.example                # Modelo de segredos e variáveis de produção
├── docker-compose.prod.yml                # Stack hardened (read_only, non-root, Caddy TLS, /onix/memory + /onix/logs)
├── onix.pyz                               # Executável portátil universal (zipapp Python puro)
├── onix_autonomous.py                     # Wrapper raiz do orquestrador principal
├── onix_bootstrap.py / .sh                # Scripts de bootstrap de ambiente
├── install_onix.py / .bat / .sh           # Instaladores universais (Windows, Linux, macOS, Termux)
├── build_exe.py / build_suite_exe.py      # Construtores dos executáveis nativos Windows
├── build_portable.py / build_installers.py# Empacotamento portátil e instaladores
├── .github/workflows/
│   ├── ci.yml                             # CI: py_compile completo, safety_guard, threat_intel, auto_heal e 43 testes
│   └── pages.yml                          # Publicação de documentação/demo web
├── deploy/
│   ├── nginx-onix.conf                    # Reverse proxy TLS 1.2/1.3 + proteção /metrics
│   ├── onix-production.service            # Unit systemd hardened Linux
│   └── start_production.ps1               # Inicializador oficial de produção Windows
├── docs/
│   ├── DOCUMENTACAO_COMPLETA.md           # Esta documentação técnica completa (v7.0)
│   ├── ARQUITETURA_10D_PFIT.md            # Referência do Conectoma 512L/16D + P-FIT + Quântica
│   ├── RUNBOOK_PRODUCAO.md                # Runbook SRE/DevSecOps (go-live, probes, backup/restore)
│   ├── PROPRIEDADE_INTELECTUAL_E_ARQUITETURA.md
│   ├── ONIX_UTE_ARCHITECTURE.md           # Arquitetura do ONIX UTE (25 domínios / 34 linguagens)
│   ├── ONIX_DEV_ENGINE_ARCHITECTURE.md    # Arquitetura do ONIX DEV ENGINE (12 agentes)
│   ├── ONIX_EDUCA_ARCHITECTURE.md         # Arquitetura do ONIX EDUCA (15 agentes)
│   ├── ONIX_CREATIVE_ENGINE_ARCHITECTURE.md # Arquitetura do ONIX CREATIVE (19 agentes)
│   ├── neural_map.html / index.html / investor.html
│   └── skills_manifest.json               # Manifesto assinado cross-platform das skills
├── onix/
│   ├── onix_autonomous.py                 # Orquestrador central (CLI, Web, Voz, Jarvis, Loop Autônomo)
│   ├── run_production.py                  # Entrypoint de produção com preflight, backup e graceful shutdown
│   ├── config.yaml                        # Configuração protegida (backends, roteamento, sandbox, protocolos)
│   ├── system_prompt.md                   # Identidade, Protocolo de 4 Etapas e Constituição
│   ├── Dockerfile                         # Container de produção hardened (non-root, py_compile total)
│   ├── skills/                            # 124 skills modulares Python (Seção 7)
│   ├── ute/                               # ONIX Universal Technology Engine (5 módulos)
│   ├── dev_engine/                        # ONIX Dev Engine (5 módulos, 12 agentes)
│   ├── educa/                             # ONIX Educa (5 módulos, 15 agentes)
│   ├── creative/                          # ONIX Creative Engine (3 módulos, 19 agentes)
│   ├── memory/                            # Bancos SQLite WAL/FTS5, pesos binários, checkpoints, blueprints e cofre FIM
│   └── logs/                              # Logs estruturados JSONL e telemetria
├── tests/
│   ├── test_onix_integration.py           # 17 testes de integração core, segurança, ML, quântica e web
│   ├── test_ute_acceptance.py             # 7 testes de aceitação do ONIX UTE
│   ├── test_dev_engine_acceptance.py      # 12 testes de aceitação do ONIX DEV ENGINE
│   ├── test_educa_acceptance.py           # 3 testes de aceitação do ONIX EDUCA
│   └── test_creative_acceptance.py        # 4 testes de aceitação do ONIX CREATIVE
└── onix_android/                          # App Android Kotlin/Gradle (Célula Mesh P2P + WebView voz)
```

---

## 3. Arquitetura de Execução e Fluxo Cognitivo v7.0

```mermaid
flowchart LR
    U["Usuário (Web UI / Desktop / Voz-Jarvis / CLI / Android)"] --> AUTH["RBAC + Cotas + Headers CSP/HSTS"]
    AUTH --> SHIELD["Escudo Zero-Trust + OWASP Agentic ASI01..ASI10 + CaMeL"]
    SHIELD --> L0["Camada 0: Reflexo Neural, SAT/BNCC & Cache LRU (< 5ms)"]
    L0 --> L1["Camada 1: Sensores Paralelos (BM25+RRF+Reranker, HippoRAG 2 PPR, 1-bit Hamming, MRAgent)"]
    L1 --> CORE["Conectoma 512L / 16D (D0..D15) + P-FIT (48 Tratos) + Entrelaçamento SU(2)"]
    CORE --> ROUTER["Orquestrador Híbrido + 4 Motores Verticais (UTE / Dev / Educa / Creative)"]
    ROUTER --> BACKEND["Cascata: ONIX Local -> Ollama/vLLM -> 12 IAs de Mercado (Conselho Debate)"]
    BACKEND --> GUARD["Constitutional Self-Critique + Reliability Guard + DLP/LGPD"]
    GUARD --> VOICE["Saída Verificada PT-BR + Voz TTS (D7)"]
    CORE <--> PLASTIC["Neuroplasticidade Quântica (BCM + STDP + EWC + CMS Nested Learning + GRPO)"]
    CORE <--> MESH["Rede Mesh P2P (HMAC-SHA256 + A2A + MCP)"]
```

### Protocolos Abertos & Portabilidade Integrados
- **MCP (`mcp_client_bridge.py`):** cliente JSON-RPC 2.0 real para integração padronizada com ferramentas externas.
- **A2A (`a2a_agent_protocol.py`):** Agent Card `v7.0.0` servido em `/.well-known/agent.json` com `streaming: true`, `merkleProofOfReasoning: true` e `adaptiveSystem12Compute: true`.
- **Observabilidade & v7.0 Streaming (`web_ui.py` + `onix_v7_cognitive_stream_engine.py` + `onix_logger.py`):** 74 rotas HTTP/API (incluindo `GET /v7`, `POST /api/v1/stream/ask`, `GET /api/v1/v7/ledger/verify`, `GET /api/v1/v7/ledger/recent`), `X-Request-ID`, `/api/live`, `/api/ready`, `/api/observability` e métricas Prometheus em `/metrics`.

---

## 4. Núcleo Neural 16D (`512` Camadas), Neuroplasticidade Quântica e Quantização b1.58

> Para equações e diagramas detalhados, veja [ARQUITETURA_10D_PFIT.md](ARQUITETURA_10D_PFIT.md).

- **Geometria Hiper-Tesseracto 4D (`4×4×4×8`):** **512 camadas (`L001..L512`)** em **16 Macro-Blocos (`B01..B16`, 32 camadas cada)**, **262.144 sinapses inter-camadas** e **25.165.824 micro-sinapses 16D** (`96D` por camada).
- **Trato Frontoparietal P-FIT:** **48 vias expressas** em 4 fascículos (`SLF`, `Arcuate`, `IFOF`, `Cingulum`) com mielinização adaptativa até `3.0` e integração medida de `96,7%–97,4%`.
- **Entrelaçamento Quântico Unitário (`quantum_entanglement_engine.py`):**
  - 8 Pares de Bell com rotação unitária exata **`SU(2)`** (conservação de norma com deriva `0.0`);
  - 4 Clusters GHZ (4-qubits) + amplificação de Grover;
  - `amplificar_plasticidade_quantica_16d()` gera ganho metaplástico $\Gamma_Q \in [1.0, 2.6]$, moduladores por bloco (`B01..B16`) e `31` acoplamentos STDP coerentes injetados diretamente em `W_stdp_16x16`;
  - `tunelamento_quantico_pesos()` resgata sinapses saturadas ou silenciosas de mínimos locais preservando âncoras **EWC**.
- **Hub de Neuroplasticidade (`neuroplasticity_hub.py`):** opera em malha fechada sobre **12 estruturas vitais (`100%`)**, incluindo o Entrelaçamento Quântico 16D (#11) e Fronteira CMS/GRPO (#12), com comando dedicado `--quantum`.
- **Aprendizagem Neural Real em SQLite (`persistent_checkpoint_store.py` + `auto_training_orchestrator_v6.py`):**
  - MLP real `64 → 32 → 16 → 16` (`2.880` pesos float), Backprop analítico, Adam, Fisher-EWC, Hard-Example Mining, Cosine Annealing com Fine-Tune LR adaptativo e **Promotion Gate** com rollback automático.
  - Desempenho verificado em splits holdout isolados (`checkpoint #17`): **Validação `93,75%`** (`val_loss = 0.16761`), **Teste Independente `93,75%`**, **Overfitting Gap `6,25%`**, **Esquecimento `0,0%`**, com suporte a refinamento **GRPO Critic-Free**.
- **Quantização Ternária BitNet b1.58 (`neural_param_bank.py`):**
  - `exportar_banco_ternario_b158()` comprime todos os **530.112 parâmetros** (`{-1, 0, +1}`, 2 bits/peso) de `2.120.448 bytes` para **`132.544 bytes`** (**`16.0x` de compressão** com `39,37%` de esparsidade natural).

### As 16 Dimensões Cognitivas (`D0..D15`)

| Dim | Chave | Nome | Skill Dedicada | Papel Cognitivo |
| :--- | :--- | :--- | :--- | :--- |
| **D0** | `semantica` | Semântica & Conceitual | `d0_semantic_engine.py` | Conceitos, definições, consulta FTS5 à Wikipedia local e memória semântica |
| **D1** | `logica_causal` | Lógica & Causal | `d1_logic_causal_engine.py` | SAT formal, Matemática/BNCC e cadeias causa-efeito |
| **D2** | `temporal_contexto` | Temporal & Contexto | `d2_temporal_context_engine.py` | Projeções temporais de 1ª–3ª ordem, cronologia e tendências |
| **D3** | `executiva_etica` | Executiva & Ética | `d3_executive_ethics_engine.py` | Planejamento executivo, governança ética, LGPD e menor privilégio |
| **D4** | `modelo_mundo` | Modelo de Mundo & Espaço | `d4_world_model_engine.py` | Física, biologia, geometria espacial e contrafactuais |
| **D5** | `metacognitiva` | Metacognição & Criativa | `d5_metacognition_creative_engine.py` | Auto-reflexão epistêmica, pontos cegos e analogia criativa |
| **D6** | `emocional_social` | Emocional, Empatia & Social | `d6_emotional_empathy_social_engine.py` | Valência emocional, teoria da mente e tom humano natural |
| **D7** | `sensorial_vocal` | Sensorial, Voz & Multimodal | `d7_sensory_voice_multimodal_engine.py` | STT/TTS, prosódia falada e integração multimodal |
| **D8** | `ciber_imunidade` | Ciber-Imunidade & Zero-Trust | `d8_cyber_immunity_zerotrust_engine.py` | Defesa Zero-Trust, OWASP/CVE, vigilância imunológica e integridade |
| **D9** | `evolucao_quantica` | Evolução Autônoma & Síntese 16D | `d9_autonomous_evolution_10d_engine.py` | Auto-evolução contínua, neuroplasticidade BCM/EWC e P-FIT |
| **D10** | `memoria_episodica` | Memória Episódica & Hipocampo | `d10_episodic_memory_hippocampus_engine.py` | Recuperação autobiográfica e consolidação hipocampo-neocórtex |
| **D11** | `motora_procedural` | Motora, Coordenação & Procedural | `d11_motor_coordination_cerebellum_engine.py` | Sequenciamento de ferramentas, rotinas e controle fino cerebelar |
| **D12** | `atencao_saliencia` | Atenção Seletiva & Saliência | `d12_attention_salience_thalamus_engine.py` | Filtro talâmico de ruído, detecção de urgência e vigília |
| **D13** | `motivacao_recompensa` | Motivação, Recompensa & Curiosidade | `d13_motivation_reward_dopamine_engine.py` | Dopamina, curiosidade intrínseca, metas e reforço RL |
| **D14** | `interocepcao_homeostase` | Interocepção & Homeostase | `d14_interoception_homeostasis_insula_engine.py` | Monitoramento de CPU/RAM/latência, Modo Eco e estabilidade sináptica |
| **D15** | `imaginacao_dmn` | Imaginação, Sonho & Simulação DMN | `d15_imagination_dmn_dream_engine.py` | Rede de Modo Padrão (DMN), ensaio mental e cenários contrafactuais |

---

## 5. Os 4 Motores Multi-Agente Verticais (UTE, Dev, Educa e Creative)

| Motor | Pacote | Escala & Arquitetura | Documentação Dedicada |
| :--- | :--- | :--- | :--- |
| **ONIX UTE** | `onix/ute/` | **25 domínios tecnológicos**, **10 coordenadores**, **34 linguagens**, orquestração em 4 níveis com revisão independente, Capability Center honesto (Nível 0..5) e Technology Evolution Engine (6 etapas com gate de segurança) | [ONIX_UTE_ARCHITECTURE.md](ONIX_UTE_ARCHITECTURE.md) |
| **ONIX DEV ENGINE** | `onix/dev_engine/` | **12 agentes de engenharia** em ciclo autônomo de 7 etapas, memória técnica isolada em SQLite WAL, executor real de Git/testes/release ZIP e política de autonomia | [ONIX_DEV_ENGINE_ARCHITECTURE.md](ONIX_DEV_ENGINE_ARCHITECTURE.md) |
| **ONIX EDUCA** | `onix/educa/` | **15 agentes pedagógicos**, **7 níveis educacionais**, **12 áreas**, adaptação DUA e exportadores verificados (MD, HTML, DOCX OOXML, CSV, SCORM 1.2, SVG) | [ONIX_EDUCA_ARCHITECTURE.md](ONIX_EDUCA_ARCHITECTURE.md) |
| **ONIX CREATIVE** | `onix/creative/` | **19 agentes criativos**, orquestrador de 15 etapas e produtores reais verificáveis por SHA-256 (SVG, Slides, WAV PCM, SRT, OBJ/STL, SCAD/BOM, INO/SPICE, Jogo 2D, CSV) | [ONIX_CREATIVE_ENGINE_ARCHITECTURE.md](ONIX_CREATIVE_ENGINE_ARCHITECTURE.md) |

---

## 6. Fronteira Tecnológica v7.0: Streaming SSE, Sistema 1↔2, Merkle Proof Ledger e 12 Provedores

### Provedores Suportados Nativamente (`llm_config.py` + `online_ai_bridge.py` + `hybrid_model_orchestrator.py`)
1. **OpenAI** (`OPENAI_API_KEY`) • 2. **Google Gemini** (`GEMINI_API_KEY`) • 3. **Anthropic Claude** (`ANTHROPIC_API_KEY`) • 4. **xAI Grok** (`XAI_API_KEY`) • 5. **DeepSeek** (`DEEPSEEK_API_KEY`) • 6. **Perplexity Sonar** (`PERPLEXITY_API_KEY`) • 7. **Cohere Command** (`COHERE_API_KEY`) • 8. **Alibaba Qwen DashScope** (`DASHSCOPE_API_KEY`) • 9. **Groq** (`GROQ_API_KEY`) • 10. **Mistral AI** (`MISTRAL_API_KEY`) • 11. **Together AI / Llama 4** (`TOGETHER_API_KEY`) • 12. **OpenRouter** (`OPENROUTER_API_KEY`) — além de **Ollama Local**, **LM Studio/vLLM (`custom_openai`)** e **ONIX Offline**.

### Motores Nativos de Fronteira 100% Stdlib (`onix_v7_cognitive_stream_engine.py` + `frontier_compat_engine.py` + `market_ai_synthesis_engine.py`)
- **`AdaptiveComputeBudgetRouter` + SSE Streaming + `CryptographicProofLedger` (ONIX v7.0):** roteamento de esforço cognitivo **Sistema 1 ↔ Sistema 2**, streaming W3C `text/event-stream` de raciocínio + tokens e recibos imutáveis com **Merkle Root + Hash Chain SHA-256** em SQLite WAL.
- **`ContinuumMemorySystem` (Nested Learning / Titans-MIRAS):** 3 bandas de frequência (`fast_working`, `medium_episodic`, `slow_semantic_spine`) com portão de surpresa.
- **`executar_refinamento_grpo()` (GRPO Critic-Free):** otimização de política sem rede crítica com vantagens relativas de grupo e Promotion Gate.
- **`escalar_computacao_tempo_teste()` (Test-Time Compute Scaling):** pontuação verificada multi-candidata em tempo de inferência.
- **`HybridBM25RRFReranker` (Cohere / Perplexity):** BM25Okapi + vetores densos 64D + Reciprocal Rank Fusion (`k=60`) + reranker de bigramas/título.
- **`SparseContextCompressor` (Llama 4 / DeepSeek NSA / Gemini 4):** compressão de contexto com *Attention Sinks* e janela recente preservando ordem cronológica.
- **`MultiAgentDebateVerifier` (Grok Heavy / OpenAI o-series):** conselho de 4 papéis com delegação automática às APIs online configuradas e verificação formal prioritária.
- **`ConstitutionalSelfCritique` (Anthropic Constitutional AI):** auditoria em 6 princípios com redação automática LGPD/PII.
- **`MRAgentActiveReconstructor` (MRAgent Cue–Tag–Content):** loop ativo multi-hop com poda e guarda `ASI08`.

---

## 7. Catálogo Completo das 124 Skills Modulares

Todas as **124 skills** residem em `onix/skills/`, possuem `self_test() -> bool`, passam por `safety_guard` (**0 alertas**) e são indexadas em `onix/memory/skills_catalog.json` via `skill_registry.py`.

### 7.1 Núcleo Neural, Conectoma 16D, Quântica & Neuroplasticidade (12 skills)
`interlaced_neural_core`, `neural_param_bank`, `persistent_checkpoint_store`, `quantum_entanglement_engine`, `neuroplasticity_hub`, `synaptic_plasticity_engine`, `neural_pipeline`, `neural_map_visualizer`, `hyper_6d_synthesizer`, `tesseract_4d_simulator`, `tesseract_scenario_simulator` *(alias → `tesseract_4d_simulator`)*, `cognitive_metrics_spec`.

### 7.2 Os 16 Motores Cognitivos (`D0..D15`) (16 skills)
`d0_semantic_engine`, `d1_logic_causal_engine`, `d2_temporal_context_engine`, `d3_executive_ethics_engine`, `d4_world_model_engine`, `d5_metacognition_creative_engine`, `d6_emotional_empathy_social_engine`, `d7_sensory_voice_multimodal_engine`, `d8_cyber_immunity_zerotrust_engine`, `d9_autonomous_evolution_10d_engine`, `d10_episodic_memory_hippocampus_engine`, `d11_motor_coordination_cerebellum_engine`, `d12_attention_salience_thalamus_engine`, `d13_motivation_reward_dopamine_engine`, `d14_interoception_homeostasis_insula_engine`, `d15_imagination_dmn_dream_engine`.

### 7.3 Auto-Treinamento, Aprendizagem Contínua & Auto-Cura (15 skills)
`auto_training_orchestrator_v6`, `decadimensional_trainer`, `deep_training_orchestrator`, `autonomous_learning_engine`, `fast_learning_accelerator`, `curiosity_gap_explorer`, `metacognitive_self_evaluator`, `continuous_evolver`, `auto_heal_evolve_engine`, `disk_trainer`, `lora_finetune_pipeline`, `prompt_optimizer`, `ai_mastery_engine`, `cognitive_growth_pillars`, `auto_treino_2026_revisar` *(alias → `auto_training_orchestrator_v6`)*.

### 7.4 Fronteira Multi-IA, Streaming v7.0, Provedores LLM & Roteamento MoE (15 skills)
`onix_v7_cognitive_stream_engine`, `market_ai_synthesis_engine`, `frontier_compat_engine`, `hybrid_model_orchestrator`, `llm_config`, `online_ai_bridge`, `ai_cross_evolution`, `ai_radar`, `model_forge`, `model_router`, `moe_neural_router`, `moe_block_router` *(alias → `moe_neural_router`)*, `moe_cortex_router` *(alias → `moe_neural_router`)*, `cognitive_router`, `semantic_intent_router`.

### 7.5 Memória, Grafos, Enciclopédias & Pesquisa Autônoma (11 skills)
`atomic_temporal_memory`, `semantic_memory`, `knowledge_graph`, `knowledge_refinement_engine`, `online_autonomous_research_engine`, `web_deep_researcher`, `deep_researcher`, `wikipedia_learner`, `multi_encyclopedia_trainer`, `global_news_knowledge_absorber`, `auto_data_connector`.

### 7.6 Raciocínio Formal, Matemática, Ciência de Dados & Confiabilidade (7 skills)
`reasoning_engine`, `formal_logic_engine`, `bncc_math_analyzer`, `world_model_cognition`, `ai_reliability_guard`, `data_science_engine`, `data_profiler`.

### 7.7 Segurança Cibernética, OWASP Agentic, Compliance & Governança (10 skills)
`cyber_shield`, `autonomous_cyber_defense`, `threat_intel_defense`, `camel_security_sandbox`, `safety_guard`, `auth_rbac`, `commercial_compliance_copilot`, `hackerai_security_copilot`, `devsecops_auditor`, `ip_license_auditor`.

### 7.8 Protocolos (A2A / MCP), Orquestração & Engenharia de Software (14 skills)
`a2a_agent_protocol`, `mcp_client_bridge`, `multi_agent_orchestrator`, `poe_multi_bot_orchestrator`, `autonomous_engine`, `universal_project_generator`, `creator_studio`, `project_enhancer`, `dev_engineering_skills`, `code_quality_audit`, `doc_synthesizer`, `spec_pdf_generator`, `skill_registry`, `skill_sync_mesh`.

### 7.9 Interação Humana, Voz, Interfaces, Mesh P2P, SRE & Investidores (24 skills)
`web_ui`, `desktop_window`, `desktop_system_bridge`, `windows_ai_bridge`, `onix_hub`, `chat_history`, `token_manager`, `jarvis_core`, `standalone_voice`, `voice_biometrics`, `offline_brain`, `human_interaction_skills`, `human_precision_calibrator`, `mesh_cluster`, `cloud_cell_bridge`, `production_readiness_engine`, `onix_logger`, `log_analyzer`, `healthcheck`, `hardware_profile`, `platform_compat`, `sync_vault`, `investor_dataroom_builder`, `investor_proof_benchmark`.

---

## 8. Memória Avançada, HippoRAG 2, REALM e Bancos de Dados (`onix/memory/`)

| Camada | Arquivos / Bancos | Tecnologias & Garantias |
| :--- | :--- | :--- |
| **Pesos Neurais & Checkpoints** | `neural_16d_params.bin` (`530.112` float32), `neural_16d_params.b158.bin` (BitNet b1.58 `16x`), `onix_neural_state.db` (MLP `2.880` pesos + histórico de runs), `neural_100_state.json`, `quantum_entanglement_16d_state.json` | Escrita atômica (`tmp` + `os.replace`), SHA-256 verificável, ancoragem EWC e rollback automático |
| **Memória Atômica Temporal** | `atomic_temporal_memory.db` | Mem0 (`ADD`/`UPDATE`/`DEDUP`), **HippoRAG 2 Personalized PageRank**, **REALM Reconsolidation**, arestas **Benna-Fusi** (`fast_weight`/`slow_weight`), isolamento multi-tenant e guarda **OWASP `ASI06`** |
| **Memória Semântica & Híbrida** | `semantic_memory.db`, `knowledge_graph.db`, `continuum_memory_cms.json` | Índice vetorial binário **1-bit (`bin_vec64`, Hamming via `int.bit_count()`)** + TF-IDF + RRF + Nested Learning CMS |
| **Pesquisa & Enciclopédias** | `autonomous_knowledge_hub.db`, `knowledge_blueprints/`, `wikipedia_knowledge.db`, `multi_encyclopedia_knowledge.db`, `global_knowledge_news.db` | SQLite WAL + FTS5 (`< 15 ms` offline), Cache-First (0 buscas redundantes) e blueprints arquiteturais |
| **Segurança, RBAC & Auditoria** | `v7_decision_ledger.db`, `users_rbac.db`, `tokens_usage.db`, `integrity_baseline.json`, `vault/`, `autonomous_cyber_defense_report.json` | **Merkle Proof-of-Reasoning Ledger (SHA-256 Chain)**, FIM SHA-256, PBKDF2-HMAC, cotas por usuário e relatórios auditáveis |
| **Fronteira & Destilação** | `frontier_compat_catalog.json`, `market_ai_synthesis_report.json`, `training_dataset.jsonl`, `onix_10d_training_dataset.jsonl`, `backups/` | Catálogo de compatibilização 2026, síntese Multi-IA e backups atômicos online |

---

## 9. Interação por Voz, Biometria Vocal e Interfaces

- **Interface Web (`web_ui.py` + `onix_v7_cognitive_stream_engine.py`):** servidor HTTP local em `http://127.0.0.1:8765` com chat responsivo, **74 rotas API**, **Live Cognitive Studio v7.0 (`/v7`)** com streaming SSE e auditoria Merkle ao vivo, Web Speech STT/TTS, tema Claro/Escuro, painel administrativo, estúdios `/creative`, `/educa`, `/ute`, produto `/product/guard` e Mapa Neural 4D/16D.
- **Voz Autônoma & J.A.R.V.I.S. (`jarvis_core.py`, `standalone_voice.py`, `voice_biometrics.py`):** prioridade para motores modernos locais (`Kokoro 82M`, `Piper TTS`, `Chatterbox Turbo`, `Moonshine Voice`, `Whisper.cpp`) com fallback nativo stdlib e autenticação biométrica de voz.
- **Desktop Nativo (`desktop_window.py`):** janela dedicada com controles integrados ao servidor local.

---

## 10. Segurança Zero-Trust, OWASP Agentic AI (`ASI01–ASI10`), MITRE ATLAS e RBAC

1. **OWASP Agentic AI Top 10 (`ASI01–ASI10`) + MITRE ATLAS + NIST AI RMF** (`autonomous_cyber_defense.py`):
   - `ASI01` Goal Hijack (CaMeL Dual-LLM + quarentena de dados)
   - `ASI02` / `ASI05` Tool Misuse & Unexpected Code Execution (`validar_argumentos_ferramenta_asi02` + `safety_guard` AST)
   - `ASI03` Identity & Privilege Abuse (`auth_rbac` + menor privilégio)
   - `ASI04` Supply Chain (`cyber_shield` FIM SHA-256 + `auditar_codigo_profundo` + `auto_heal_evolve_engine`)
   - `ASI06` Memory Poisoning (`validar_memoria_anti_envenenamento_asi06` integrado a `atomic_temporal_memory` e `semantic_memory`)
   - `ASI07` Inter-Agent Communication (HMAC-SHA256 P2P + A2A Agent Card)
   - `ASI08` Runaway Loops (`verificar_circuit_breaker_agentico_asi08`)
   - `ASI09` Human-in-the-Loop (`exigir_aprovacao_acao_sensivel`)
   - `ASI10` Monitoring (`onix_logger` + Prometheus `/metrics`).
2. **Defesa de Rede & Protocolo:** anti-SSRF (`validar_url_externa_segura` / `validar_url_ssrf`), anti-Tor/VPN, IP Jail, RateLimiter, proteção HTTP Request Smuggling/CSRF e JSON Depth Bomb.
3. **ONIX Sovereign Guard (`/product/guard`):** auditoria de documentos corporativos com redação automática de PII (LGPD) e bloqueio de prompt injection indireto.

---

## 11. Rede Mesh P2P e Aplicativo Android (`onix_android/`)

- **Rede Mesh P2P (`mesh_cluster.py` + `skill_sync_mesh.py`):** descoberta UDP `8766` + Gossip autenticado com **HMAC-SHA256** em JSON canônico e Modo Eco de baixa prioridade de CPU.
- **Aplicativo Android (`onix_android/`):** projeto Kotlin/Gradle (`MeshCellService.kt` com `try/finally` seguro em conexões HTTP + `MainActivity.kt` com permissão runtime `RECORD_AUDIO` e liberação limpa do `WebView` em `onDestroy()`). Guia em [onix_android/README_APK.md](../onix_android/README_APK.md).

---

## 12. Empacotamento, Produção Hardened, CI/CD e Comandos CLI

> Para procedimentos completos de deploy, TLS, systemd, backup online e resposta a incidentes, consulte o [RUNBOOK_PRODUCAO.md](RUNBOOK_PRODUCAO.md).

```bash
# --- Execução & Produção ---
py -3 onix/onix_autonomous.py --web                        # Interface Web (http://127.0.0.1:8765)
py -3 onix/run_production.py --strict --check-only         # Preflight + Smoke Test de produção
py -3 onix/onix_autonomous.py --jarvis                     # Assistente por voz contínuo

# --- ONIX v7.0 Live Cognitive Stream & Merkle Proof Ledger ---
py -3 onix/skills/onix_v7_cognitive_stream_engine.py --test
py -3 onix/skills/onix_v7_cognitive_stream_engine.py --ask "verifique tautologia ((A -> B) & A) -> B"
py -3 onix/skills/onix_v7_cognitive_stream_engine.py --verify-ledger

# --- Núcleo 16D, Quântica & Quantização BitNet b1.58 ---
py -3 onix/skills/interlaced_neural_core.py --topology
py -3 onix/skills/neuroplasticity_hub.py --quantum         # Amplificação quântica da neuroplasticidade
py -3 onix/skills/quantum_entanglement_engine.py --test
py -3 onix/skills/neural_param_bank.py --stats

# --- Auto-Treinamento, GRPO & Fronteira Multi-IA ---
py -3 onix/skills/auto_training_orchestrator_v6.py --run --epochs 24
py -3 onix/skills/frontier_compat_engine.py --scan         # Varredura online + catálogo compatível
py -3 onix/skills/frontier_compat_engine.py --grpo         # Refinamento GRPO Critic-Free
py -3 onix/skills/market_ai_synthesis_engine.py --synthesize
py -3 onix/skills/decadimensional_trainer.py --peak

# --- Auditoria, Auto-Cura, Segurança & Suíte Completa (43 Testes) ---
py -3 onix/skills/auto_heal_evolve_engine.py --heal        # AST + imports quebrados + código morto + JSON
py -3 onix/skills/safety_guard.py scan onix/skills         # Auditoria estática AST (0 alertas)
py -3 onix/skills/autonomous_cyber_defense.py --drill      # Red-team defensivo + OWASP ASI01..ASI10
py -3 onix/skills/skill_registry.py index                  # Reindexar catálogo + aliases canônicos
py -3 -m unittest discover -s tests -p "test_*.py" -v      # Suíte completa (43 testes)
```
