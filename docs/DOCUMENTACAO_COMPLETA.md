# ONIX v5.0 — Documentação Técnica Completa do Projeto

> **Plataforma de Inteligência Artificial Autônoma, Local-First, Cérebro Humano 16D, Entrelaçamento Quântico, Multi-Bot (Poe), HackerAI Defensivo, Voz Bidirecional e Rede Mesh P2P**
> **100% Python stdlib no núcleo** • **92+ Skills Modulares Verificadas** • **532.211 Parâmetros Treináveis Reais** • **0 Alertas de Segurança AST**

---

## Sumário

1. [Visão Geral e Princípios Arquiteturais](#1-visão-geral-e-princípios-arquiteturais)
2. [Estrutura Completa do Repositório](#2-estrutura-completa-do-repositório)
3. [Arquitetura de Execução e Fluxo Cognitivo](#3-arquitetura-de-execução-e-fluxo-cognitivo)
4. [Núcleo Neural Decadimensional (10D), Tesseracto 4D e Trato P-FIT](#4-núcleo-neural-decadimensional-10d-tesseracto-4d-e-trato-p-fit)
5. [Catálogo Completo das 79 Skills Modulares](#5-catálogo-completo-das-79-skills-modulares)
6. [Memória, Persistência e Bancos de Dados (`onix/memory/`)](#6-memória-persistência-e-bancos-de-dados-onixmemory)
7. [Interação por Voz, Biometria Vocal e Interfaces](#7-interação-por-voz-biometria-vocal-e-interfaces)
8. [Segurança Zero-Trust, RBAC e Escudo Cibernético](#8-segurança-zero-trust-rbac-e-escudo-cibernético)
9. [Rede Mesh P2P e Aplicativo Android (`onix_android/`)](#9-rede-mesh-p2p-e-aplicativo-android-onix_android)
10. [Empacotamento, Instaladores e Deploy Multi-SO](#10-empacotamento-instaladores-e-deploy-multi-so)
11. [Referência Completa de Comandos CLI e Testes](#11-referência-completa-de-comandos-cli-e-testes)

---

## 1. Visão Geral e Princípios Arquiteturais

A **ONIX** é um ecossistema completo de IA autônoma projetado para operar **local-first** (sem dependência obrigatória de APIs em nuvem ou GPUs dedicadas), combinando:

- **Independência de APIs:** cascata determinística `OpenJarvis → Ollama Local → API Opcional → Cérebro Cognitivo Offline`, permitindo operação 100% offline.
- **Zero Dependências Obrigatórias (`pip`):** todo o núcleo e as **92+ skills** em `onix/skills/` executam com Python 3.10+ puro (stdlib).
- **Cérebro Humano Completo (`16D: D0..D15`):** **512 camadas** em geometria **Hiper-Tesseracto 4D (`4×4×4×8`)**, **262.144 sinapses**, **25.165.824 micro-sinapses 16D**, **160 hiper-pontes profundas**, **Entrelaçamento Quântico 16D**, **Neuroplasticidade `5,0x`** e **48 tratos P-FIT mielinizados em 4 fascículos**.
- **Auto-Evolução Verificada:** toda skill expõe `self_test() -> bool`, é indexada em `memory/skills_catalog.json` e auditada por `safety_guard.py` (análise estática AST).
- **Defesa em Profundidade (Zero-Trust):** FIM SHA-256 com restauração automática de cofre (`cyber_shield.py`), scanner OWASP/LLM/CVE (`threat_intel_defense.py` + `devsecops_auditor.py`), RBAC com PBKDF2 (`auth_rbac.py`), cotas de tokens (`token_manager.py`) e anti-SSRF.
- **Portabilidade Universal:** roda em Windows (`ONIX.exe`), Linux, macOS, BSD, Alpine, Docker (`onix/Dockerfile`), arquivo único portátil (`onix.pyz`) e Android (`onix_android/`).

---

## 2. Estrutura Completa do Repositório

```text
onix-ia/
├── README.md                          # Guia rápido e visão geral do ecossistema
├── onix.pyz                           # Executável portátil universal (zipapp Python puro)
├── onix_autonomous.py                 # Wrapper/espelho raiz do orquestrador principal
├── onix_bootstrap.py / .sh            # Scripts de inicialização e bootstrap de ambiente
├── install_onix.py / .bat / .sh       # Instaladores universais (Windows, Linux, macOS, Termux)
├── build_exe.py                       # Construtor do executável nativo ONIX.exe (Windows)
├── build_portable.py                  # Construtor do pacote portátil universal onix.pyz
├── build_installers.py                # Gerador de pacotes de instalação em dist/installers/
├── build_suite_exe.py                 # Construtor da suíte executável
├── pyrefly.toml                       # Configuração de checagem estática de tipos
├── docs/
│   ├── DOCUMENTACAO_COMPLETA.md       # Esta documentação técnica completa
│   ├── ARQUITETURA_10D_PFIT.md        # Referência detalhada do Núcleo 10D + P-FIT (48 tratos)
│   └── neural_map.html                # Mapa Neural 4D/10D interativo em HTML5 Canvas
├── onix/
│   ├── onix_autonomous.py             # Orquestrador central (CLI, Web, Voz, Jarvis, Loop Autônomo)
│   ├── config.yaml                    # Configuração protegida (backends, roteamento, sandbox)
│   ├── system_prompt.md               # Identidade, Protocolo de 4 Etapas e Constituição de 4 Camadas
│   ├── Dockerfile                     # Containerização pronta para Docker/Podman
│   ├── ONIX.exe / ONIX_standalone.exe # Executáveis nativos Windows
│   ├── run_onix.bat / run_onix.sh     # Launchers multiplataforma
│   ├── skills/                        # 79 skills modulares Python (detalhadas na Seção 5)
│   ├── memory/                        # Bancos SQLite WAL/FTS5, datasets, grafos e cofre SHA-256
│   ├── models/                        # Modelos Ollama locais e modelos forjados
│   └── logs/                          # Logs operacionais e telemetria
├── onix_android/                      # Projeto Android Kotlin/Gradle (Célula Mesh P2P móvel)
├── apresentacao_investidores/         # Relatório executivo para investidores (MD/HTML/DOCX/PDF)
├── dist/                              # Artefatos e instaladores gerados
└── trabalhos onix/                    # Projetos analisados, aprimorados e criados pela ONIX
```

---

## 3. Arquitetura de Execução e Fluxo Cognitivo

```mermaid
flowchart LR
    U["Usuário (Web UI / Desktop / Voz-Jarvis / CLI / Android)"] --> AUTH["RBAC + Cotas de Tokens"]
    AUTH --> SHIELD["Escudo Cibernético + Anti-Injeção (D8)"]
    SHIELD --> L0["Camada 0: Reflexo Neural & Cache LRU (< 1ms)"]
    L0 --> L1["Camada 1: Sensores Paralelos (RAG + GraphRAG + Wiki + Multi-Enciclopédias)"]
    L1 --> CORE["Núcleo Neural Decadimensional 10D (256 Camadas • P-FIT 48 Tratos)"]
    CORE --> ROUTER["Roteador Cognitivo / MoE 16×256 / Motores D0..D9"]
    ROUTER --> BACKEND["Cascata: OpenJarvis → Ollama Local → Cérebro Offline"]
    BACKEND --> GUARD["Reliability Guard (Anti-Alucinação, Anti-Loop, DLP)"]
    GUARD --> VOICE["Saída Limpa PT-BR + Voz TTS (D7)"]
    CORE <--> PLASTIC["Neuroplasticidade (BCM + EWC + Homeostase + Mielinização P-FIT)"]
    CORE <--> MESH["Rede Mesh P2P (HMAC-SHA256 + Gossip)"]
```

### Configuração Central (`onix/config.yaml`)
- **Backend padrão:** `ollama` em `http://127.0.0.1:11434` (`qwen2.5-coder:1.5b`, janela `32768`, temperatura `0.2`), com fallback automático para `offline_brain.py`.
- **Especialistas locais configurados:** `coding` (`qwen2.5-coder:1.5b`), `coding_large` (`qwen2.5-coder:7b`), `reasoning` (`deepseek-r1:8b`), `vision` (`llama3.2-vision`), `fast` (`qwen2.5:0.5b`), `embeddings` (`nomic-embed-text`).
- **Estratégia cognitiva:** `plan_act_reflect` com 4 personas internas (`architect`, `engineer`, `reviewer`, `researcher`).
- **Sandbox protegido:** `config.yaml`, `system_prompt.md` e `onix_autonomous.py` são bloqueados contra exclusão.

---

## 4. Núcleo Neural Decadimensional (10D), Tesseracto 4D e Trato P-FIT

> Para diagramas internos e equações completas, veja também [ARQUITETURA_10D_PFIT.md](ARQUITETURA_10D_PFIT.md).

- **256 camadas (`L001..L256`)** organizadas em **16 Macro-Blocos (`B01..B16`)** na geometria **Tesseracto 4D (`4×4×4×4`)**.
- **Tensor 10D (`D0..D9 × 6 sub-canais = 60D`):** `15.360` unidades tensoriais e **`3.932.160` micro-sinapses 10D** (`65.536 × 60`).
- **Atenção Cruzada `10×10` Scaled Dot-Product** combinada à matriz base `_CROSS_DIM_MIX` + **120 Hiper-Pontes Multidimensionais Profundas**.
- **Trato Frontoparietal P-FIT (48 tratos / 4 fascículos):** `SLF` (12), `Arcuate` (12), `IFOF` (12) e `Cingulum` (12), com roteamento por alinhamento cosseno e **mielinização adaptativa dependente de atividade** (`[0.5, 1.8]`).
- **Neuroplasticidade Avançada:** Metaplasticidade **BCM** (`bcm_theta`), **Escalonamento Homeostático**, **Consolidação Elástica de Pesos (EWC)**, acoplamento **STDP** inter-blocos, modulação de **Acetilcolina (`ACh`)** pelo erro preditivo Top-Down e persistência atômica thread-safe (`RLock` + `os.replace`).

### As 10 Dimensões Cognitivas (`D0..D9`)

| Dim | Nome | Skill | Sinopse |
| :--- | :--- | :--- | :--- |
| **D0** | Semântica & Conceitual | `d0_semantic_engine.py` | Mapeia significados, conceitos, definições, enciclopédia Wikipedia e grafo semântico de domínio. |
| **D1** | Lógica & Causal | `d1_logic_causal_engine.py` | Executa raciocínio dedutivo, verificação formal SAT, matemática/BNCC e cadeias de causa e efeito. |
| **D2** | Temporal & Contexto | `d2_temporal_context_engine.py` | Projeta linhas do tempo (passado, presente, futuro de 3ª ordem), tendências, riscos e memória de contexto. |
| **D3** | Executiva & Ética | `d3_executive_ethics_engine.py` | Coordena planejamento executivo, tomada de decisão, governança ética, privacidade e menor privilégio. |
| **D4** | Modelo de Mundo & Espaço | `d4_world_model_engine.py` | Simula leis físicas, biologia, geometria espacial, sistemas complexos e intervenções contrafactuais. |
| **D5** | Metacognição & Criativa | `d5_metacognition_creative_engine.py` | Realiza auto-reflexão epistêmica, detecção de pontos cegos, calibração de confiança e síntese criativa. |
| **D6** | Emocional, Empatia & Social | `d6_emotional_empathy_social_engine.py` | Lê valência emocional, intenção interpessoal e calibra empatia, acolhimento e clareza na comunicação humana. |
| **D7** | Sensorial, Voz & Multimodal | `d7_sensory_voice_multimodal_engine.py` | Integra canais de voz (STT/TTS), prosódia falada, percepção visual e orquestração multimodal em tempo real. |
| **D8** | Ciber-Imunidade & Zero-Trust | `d8_cyber_immunity_zerotrust_engine.py` | Protege o sistema com defesa Zero-Trust, detecção OWASP/LLM/CVE, vigilância imunológica e integridade SHA-256. |
| **D9** | Evolução Autônoma & Síntese 10D | `d9_autonomous_evolution_10d_engine.py` | Orquestra auto-evolução contínua, neuroplasticidade BCM/EWC, mielinização P-FIT (48 tratos) e convergência 10D. |

---

## 5. Catálogo Completo das 81 Skills Modulares

Todas as skills residem em `onix/skills/` e são verificáveis via `python onix/skills/skill_registry.py verify`.

### 5.1 Núcleo Neural, Banco 164k Parâmetros, Dimensões 10D, Tesseracto 4D & MoE (22 skills)
| Arquivo | Função |
| :--- | :--- |
| `interlaced_neural_core.py` | Núcleo Neural Decadimensional (10D) de 256 camadas, Tesseracto 4D, P-FIT (48 tratos / 4 fascículos), 164.931 parâmetros treináveis e ancoragem EWC. |
| `neural_param_bank.py` | Banco binário `float32` (`neural_10d_params.bin`, ~640 KB) com **163.856 parâmetros treináveis** (`W_chan`, `B_chan`, `BCM/EWC`, `W_block 60×60`, `W_cross 10×10`, `W_pfit`, `W_deep`, `W_stdp 16×16`). |
| `decadimensional_trainer.py` | Treinador Decadimensional Adaptativo (`--train`, `--peak`, `--epochs`) com currículo 10D (`D0..D9`), balanceamento automático e ancoragem EWC de ápice. |
| `hyper_6d_synthesizer.py` | Orquestrador de Síntese Decadimensional (10D / 6D) que delega a `D0..D9` e ranqueia dimensões por energia real. |
| `neuroplasticity_hub.py` | Hub Mestre de Neuroplasticidade & Evolução Omnidirecional (malha fechada entre `B10` e todas as estruturas). |
| `neural_pipeline.py` | Pipeline Neural Paralelo de Alta Velocidade (Camada 0 reflexo + Camada 1 sensores paralelos + Camada 2 córtex). |
| `neural_map_visualizer.py` | Gerador do Mapa Neural Dinâmico 4D/10D Rotativo em HTML5 Canvas (`docs/neural_map.html`). |
| `d0_semantic_engine.py` | Motor dedicado **D0** — Semântica & Conceitual. |
| `d1_logic_causal_engine.py` | Motor dedicado **D1** — Lógica & Causal. |
| `d2_temporal_context_engine.py` | Motor dedicado **D2** — Temporal & Contexto. |
| `d3_executive_ethics_engine.py` | Motor dedicado **D3** — Executiva & Ética. |
| `d4_world_model_engine.py` | Motor dedicado **D4** — Modelo de Mundo & Espaço. |
| `d5_metacognition_creative_engine.py` | Motor dedicado **D5** — Metacognição & Criativa. |
| `d6_emotional_empathy_social_engine.py` | Motor dedicado **D6** — Emocional, Empatia & Social. |
| `d7_sensory_voice_multimodal_engine.py` | Motor dedicado **D7** — Sensorial, Voz & Multimodal. |
| `d8_cyber_immunity_zerotrust_engine.py` | Motor dedicado **D8** — Ciber-Imunidade & Zero-Trust. |
| `d9_autonomous_evolution_10d_engine.py` | Motor dedicado **D9** — Evolução Autônoma & Síntese 10D. |
| `tesseract_4d_simulator.py` | Simulador de Cenários 4D (Tesseracto Espaço-Tempo `W0..W3`). |
| `tesseract_scenario_simulator.py` | Simulador de Árvore de Cenários e Bifurcações 4D. |
| `moe_block_router.py` | Roteador Mixture-of-Experts dos 16 Macro-Blocos. |
| `moe_cortex_router.py` | Roteador Mixture-of-Experts (MoE) do Córtex. |
| `moe_neural_router.py` | Roteador Neural Mixture-of-Experts `16×256`. |

### 5.2 Raciocínio, Lógica Formal, Matemática & Cognição (9 skills)
| Arquivo | Função |
| :--- | :--- |
| `offline_brain.py` | Cérebro Cognitivo Offline Sem API (respostas determinísticas e síntese local). |
| `reasoning_engine.py` | Motor de Raciocínio Estruturado (System 2 / decomposição e trade-offs). |
| `formal_logic_engine.py` | Motor Neuro-Simbólico de Lógica Formal em 7 ramos (SAT, DPLL, modal, temporal, deôntica, fuzzy, Belnap). |
| `bncc_math_analyzer.py` | Analisador Universal de Matemática e disciplinas da BNCC. |
| `world_model_cognition.py` | Modelo de Mundo, Causalidade, Aprendizado por Reforço (`rl_rewards.db`), Agência & Alinhamento. |
| `cognitive_router.py` | Roteador Cognitivo Multi-Domínio (classificação de intenção e domínio). |
| `cognitive_growth_pillars.py` | 8 Pilares de Desenvolvimento Cognitivo & Inteligência. |
| `multi_agent_orchestrator.py` | Orquestrador Multi-Agente & Consenso entre personas especialistas. |
| `ai_reliability_guard.py` | Supressor de erros clássicos de IAs (anti-alucinação, anti-loop, limpeza HTML, DLP). |

### 5.3 Aprendizado, Treinamento, Enciclopédias & Memória (14 skills)
| Arquivo | Função |
| :--- | :--- |
| `multi_encyclopedia_trainer.py` | Treinador Multi-Enciclopédico & Bases Abertas (OpenAlex, Wikidata, Wikilivros, Wikiversidade, SEP, Wikcionário, Internet Archive, Scholarpedia, Citizendium, Britannica, Baidu Baike). |
| `wikipedia_learner.py` | Aprendizado Enciclopédico Autônomo via Wikipedia (SQLite WAL + FTS5 + expansão por links). |
| `global_news_knowledge_absorber.py` | Absorvedor Global de Notícias (BBC, DW, NPR, Agência Brasil, Al Jazeera, HN) e Ciência (arXiv, OpenAlex, Crossref). |
| `deep_training_orchestrator.py` | Orquestrador Multi-Motor de Treinamento Profundo (coordena os 10 motores de treino). |
| `disk_trainer.py` | Auto-Treinamento e Ingestão Incremental de Conhecimento do Disco (SHA-256). |
| `continuous_evolver.py` | Motor de Evolução Contínua em Segundo Plano (Modo Eco). |
| `ai_cross_evolution.py` | Interligação Online com Outras IAs para Auto-Evolução (HuggingFace, GitHub, arXiv). |
| `ai_mastery_engine.py` | Motor de Domínio de IA, Feedback Humano (RLHF local) & Curadoria de Dados. |
| `ai_radar.py` | Radar Global de IAs & GitHub Ecosystem Fetcher. |
| `online_ai_bridge.py` | Ponte Autônoma Multi-IA Online & Destilação de Conhecimento. |
| `semantic_memory.py` | Memória Semântica e Episódica Híbrida (SQLite + Embeddings/TF-IDF). |
| `knowledge_graph.py` | Grafo de Conhecimento Local / GraphRAG (`knowledge_graph.db`). |
| `chat_history.py` | Histórico Persistente de Conversas por Usuário (`chat_history.db`). |
| `auto_treino_2026_revisar.py` | Skill gerada autonomamente durante ciclo de auto-treino standalone. |

### 5.4 Pesquisa Profunda, Ciência de Dados & Criação (7 skills)
| Arquivo | Função |
| :--- | :--- |
| `deep_researcher.py` | Pesquisa Profunda Local / Deep Research sobre arquivos e memória. |
| `web_deep_researcher.py` | Pesquisa Online Multi-Fontes & Deep Research com relatórios em `memory/research_reports/`. |
| `data_science_engine.py` | Motor Completo de Ciência de Dados (CRISP-DM, ETL, EDA, Regressão, k-NN, K-Means, Séries Temporais, HTML/SVG). |
| `data_profiler.py` | Perfilador Estatístico rápido de arquivos CSV/JSON. |
| `creator_studio.py` | Estúdio Criador Universal: gera imagens (`.png`/`.svg`), documentos (`.pdf`/`.docx`) e softwares completos. |
| `doc_synthesizer.py` | Sintetizador de Documentos Markdown/TXT. |
| `project_enhancer.py` | Aprimorador Autônomo de Projetos de Software (análise, refatoração e documentação). |

### 5.5 Voz, Interação Humana, Web UI & Desktop (7 skills)
| Arquivo | Função |
| :--- | :--- |
| `jarvis_core.py` | Núcleo Assistente Pessoal Estilo J.A.R.V.I.S. (wake-word, TTS/STT, notas vocais, comandos). |
| `standalone_voice.py` | Motor de Voz 100% Autônomo (síntese e reconhecimento vocal offline/local). |
| `voice_biometrics.py` | Reconhecimento & Cadastro Biométrico de Voz (`voice_profiles.db`). |
| `web_ui.py` | Interface Web Estilo ChatGPT (chat + voz + mapa neural + painel administrativo e usuários). |
| `desktop_window.py` | Janela Própria Nativa Desktop com controles de voz e integração ao servidor local. |
| `desktop_system_bridge.py` | Integração Profunda com o Sistema Desktop (atalhos, estado e ponte local). |
| `human_interaction_skills.py` | Arquiteto & Motor de Skills de Interação Humana (tom, empatia e comunicação natural). |

### 5.6 Segurança Zero-Trust, AppSec, RBAC & Governança (7 skills)
| Arquivo | Função |
| :--- | :--- |
| `cyber_shield.py` | Escudo Cibernético (FIM SHA-256 com cofre de restauração, anti-SSRF, anti-VPN/Tor, IP Jail). |
| `threat_intel_defense.py` | Inteligência Defensiva de Ameaças, CVEs, OWASP Web/LLM e detecção de ataques avançados. |
| `safety_guard.py` | Auditor Estático de Segurança AST / Guardrails para todas as skills. |
| `devsecops_auditor.py` | Auditor DevSecOps, Qualidade e AppSec OWASP para projetos externos e internos. |
| `auth_rbac.py` | Autenticação, Papéis (`admin`/`user`), hash PBKDF2 e sessões HMAC (`users_rbac.db`). |
| `token_manager.py` | Sistema de Tokens, Janela de Contexto e Cotas Diárias por Usuário (`tokens_usage.db`). |
| `code_quality_audit.py` | Auditor de Qualidade de Código Python (complexidade, tipagem, boas práticas). |

### 5.7 Engenharia, Modelos Próprios, Rede Mesh P2P & Infraestrutura (15 skills)
| Arquivo | Função |
| :--- | :--- |
| `autonomous_engine.py` | Motor Autônomo Independente (execução de ciclos e tarefas sem supervisão). |
| `onix_hub.py` | Central de Controle & Eficiência operacional da ONIX. |
| `model_forge.py` | Fábrica de Modelos Próprios (`onix-core`, `onix-coder`, `onix-scientist`, `onix-shield`). |
| `model_router.py` | Roteador Multi-Modelo Local (seleciona melhor modelo Ollama por tarefa). |
| `mesh_cluster.py` | Modo Eco (`BELOW_NORMAL_PRIORITY` / `nice +10`) & Rede Mesh P2P de Células (HMAC-SHA256 + Gossip UDP). |
| `skill_sync_mesh.py` | Sincronização Unificada de Habilidades Cross-Platform entre nós da Rede Mesh. |
| `cloud_cell_bridge.py` | Ponte de Células em Emuladores de Terminal & Sandboxes Web. |
| `dev_engineering_skills.py` | Pacote de Skills de Desenvolvimento de Software & Análise de Sistemas. |
| `prompt_optimizer.py` | Auto-Otimizador de Skills e Prompts. |
| `skill_registry.py` | Registro, Descoberta (`index`) e Suíte de Regressão (`verify`) de todas as skills. |
| `hardware_profile.py` | Perfilador Adaptativo de Hardware GPU/CPU (ajusta threads, `num_gpu` e `num_ctx`). |
| `platform_compat.py` | Camada de Portabilidade Universal (Windows, Linux, macOS, BSD, Android/Termux). |
| `windows_ai_bridge.py` | Ponte de Recursos Nativos de IA & Sistema do Windows. |
| `healthcheck.py` | Verificação de Saúde do Ambiente (Python, Ollama, disco, permissões, integridade). |
| `log_analyzer.py` | Analisador de Logs, Telemetria e Anomalias SRE. |

*(Além de `__init__.py`, marcador de pacote Python.)*

---

## 6. Memória, Persistência e Bancos de Dados (`onix/memory/`)

| Categoria | Arquivos Principais | Finalidade |
| :--- | :--- | :--- |
| **Estado Neural 10D & Parâmetros** | `neural_10d_params.bin` (640 KB), `neural_100_state.json`, `neuroplasticity_hub_state.json`, `decadimensional_training_report.json` | **164.931 parâmetros treináveis** (`163.856` float32 + `1.075` escalares), limiares BCM, âncoras EWC, mielinização P-FIT (48 tratos), STDP e relatórios 10D. |
| **Enciclopédias & Pesquisa** | `wikipedia_knowledge.db`, `multi_encyclopedia_knowledge.db`, `global_knowledge_news.db`, `research_reports/` | Bases SQLite WAL + FTS5 para consulta offline em `< 15 ms` + dossiês Markdown de Deep Research. |
| **Memória Semântica & Grafo** | `semantic_memory.db`, `knowledge_graph.db`, `knowledge_base.db`, `chat_history.db` | RAG vetorial/TF-IDF, GraphRAG (entidades e relações) e histórico persistente por usuário. |
| **Datasets de Destilação** | `training_dataset.jsonl`, `onix_wiki_dataset.jsonl`, `onix_encyclopedia_dataset.jsonl`, `evolution_feed.jsonl` | Datasets estruturados prontos para fine-tuning local (LoRA/QLoRA/Ollama Modelfile). |
| **Segurança, RBAC & Cotas** | `users_rbac.db`, `tokens_usage.db`, `integrity_baseline.json`, `vault/`, `tor_exit_nodes.txt` | Contas e sessões PBKDF2/HMAC, consumo de tokens, linha de base FIM SHA-256 e cofre de restauração. |
| **Voz & Biometria** | `voice_profiles.db`, `voice_commands.db`, `jarvis_notes.db` | Perfis biométricos de voz, comandos customizados e notas ditadas. |
| **Governança & Aprendizado** | `skills_catalog.json`, `journal.md`, `queue.md`, `rl_rewards.db`, `deep_training_report.json` | Catálogo das 79 skills, diário de evolução, fila de tarefas autônomas e recompensas RL. |
| **Bases de Conhecimento Curadas** | `knowledge_*.md` (8 arquivos temáticos) | Guias de engenharia de software, AppSec OWASP, ciência de dados, raciocínio, interação humana e ecossistema de IA. |

---

## 7. Interação por Voz, Biometria Vocal e Interfaces

- **Modo Voz CLI (`--voice`):** ciclo conversacional por fala direto no terminal (captura de microfone + resposta falada).
- **Modo J.A.R.V.I.S. (`--jarvis`):** escuta contínua com wake-word, notas vocais (`jarvis_notes.db`) e comandos de sistema via `jarvis_core.py` e `standalone_voice.py`.
- **Biometria Vocal (`voice_biometrics.py`):** cadastro e reconhecimento de perfis de voz em `voice_profiles.db`.
- **Interface Web (`web_ui.py`):** servidor HTTP local em `http://127.0.0.1:8765` com chat estilo ChatGPT, reconhecimento de voz (Web Speech STT), leitura em voz alta (TTS), painel admin, mapa neural 4D/10D e gestão de usuários/tokens.
- **Janela Nativa Desktop (`desktop_window.py`):** janela dedicada para uso desktop com controles de voz integrados.

---

## 8. Segurança Zero-Trust, RBAC e Escudo Cibernético

1. **FIM SHA-256 & Cofre (`cyber_shield.py`):** monitora arquivos vitais contra adulteração e restaura automaticamente a partir de `onix/memory/vault/`.
2. **Anti-SSRF & Anti-Tor/VPN:** todas as requisições externas passam por `validar_url_externa_segura` bloqueando IPs privados/loopback/metadata (`169.254.169.254`) e nós de saída Tor (`tor_exit_nodes.txt`).
3. **Auditoria Estática AST (`safety_guard.py`):** valida todas as 79 skills contra `eval`/`exec` inseguros, shell injection, exfiltração ou operações destrutivas (**0 alertas**).
4. **RBAC & Cotas (`auth_rbac.py` + `token_manager.py`):** separação estrita `admin` vs `user`, senhas com PBKDF2-HMAC-SHA256 e limites diários de tokens.
5. **Dimensão D8 (`d8_cyber_immunity_zerotrust_engine.py`):** monitora cada entrada em tempo real contra prompt injection, SQLi, XSS e SSRF, elevando a vigilância imunológica no núcleo 10D.

---

## 9. Rede Mesh P2P e Aplicativo Android (`onix_android/`)

- **Rede Mesh P2P (`mesh_cluster.py` + `skill_sync_mesh.py`):** descoberta automática via UDP + protocolo Gossip autenticado com **HMAC-SHA256**, permitindo que PCs, notebooks e smartphones compartilhem carga de inferência e sincronizem skills em Modo Eco.
- **Aplicativo Android (`onix_android/`):** projeto Kotlin/Gradle pronto para compilar `ONIX-Cell-User.apk`, contendo serviço em segundo plano (`MeshCellService.kt`), tela principal (`MainActivity.kt`) e guia de build em [onix_android/README_APK.md](../onix_android/README_APK.md).

---

## 10. Empacotamento, Instaladores e Deploy Multi-SO

| Artefato / Script | Função |
| :--- | :--- |
| `build_exe.py` / `build_suite_exe.py` | Gera executável nativo Windows (`onix/ONIX.exe`). |
| `build_portable.py` | Empacota a ONIX em arquivo único universal (`onix.pyz`, Python puro). |
| `build_installers.py` | Cria pacotes de instalação em `dist/installers/` (ver `dist/installers/README_INSTALADORES.md`). |
| `install_onix.py` / `.bat` / `.sh` | Instalador universal para Windows, Linux, macOS, BSD e Android/Termux. |
| `onix/Dockerfile` | Imagem containerizada pronta para Docker/Podman na porta `8765`. |

---

## 11. Referência Completa de Comandos CLI e Testes

```bash
# --- Execução Principal ---
python onix/onix_autonomous.py --web                  # Interface Web (http://127.0.0.1:8765)
python onix/onix_autonomous.py --chat                 # Chat interativo no terminal
python onix/onix_autonomous.py --voice                # Interação por voz (turno vocal)
python onix/onix_autonomous.py --jarvis               # Assistente contínuo por voz (J.A.R.V.I.S.)
python onix/onix_autonomous.py                        # Loop autônomo contínuo (memory/queue.md)

# --- Núcleo Decadimensional 10D & P-FIT ---
python onix/skills/interlaced_neural_core.py --topology
python onix/skills/interlaced_neural_core.py --test
python onix/skills/hyper_6d_synthesizer.py "análise 10d sobre segurança e IA local"
python onix/skills/neural_map_visualizer.py --export docs/neural_map.html

# --- Treinamento & Neuroplasticidade ---
python onix/onix_autonomous.py --train                # Auto-treino incremental no disco
python onix/skills/multi_encyclopedia_trainer.py --train
python onix/skills/multi_encyclopedia_trainer.py --search "filosofia"
python onix/skills/wikipedia_learner.py --learn-batch 40
python onix/skills/neuroplasticity_hub.py --pulse
python onix/skills/deep_training_orchestrator.py --train

# --- Auditoria, Catálogo e Integridade ---
python onix/skills/skill_registry.py index
python onix/skills/skill_registry.py verify
python onix/skills/safety_guard.py scan onix/skills
python onix/skills/cyber_shield.py defend
python onix/skills/devsecops_auditor.py audit ./onix
```
