# ONIX v5.0 — Cérebro Humano Completo 16D, Entrelaçamento Quântico & Rede Mesh P2P

> **Zero dependência de APIs externas • Cérebro 16D (`512` Camadas • `532.211` Parâmetros Treináveis • `25,16M` Micro-Sinapses • `262.144` Sinapses) • Neuroplasticidade `5,0x` • Trato P-FIT (`48` Tratos / Mielinização `2,84`) • Entrelaçamento Quântico 16D • Poe Multi-Bot • HackerAI Defensivo • Auto-Correção & Fontes Contínuas • `90+` Skills Verificadas**

---

## Início Rápido

| Ambiente | Comando / Ação |
|---|---|
| **Windows (Duplo Clique)** | Execute `onix\ONIX.exe` (abre automaticamente `http://127.0.0.1:8765`) |
| **Web UI (Chat + Voz + Painel)** | `python onix/onix_autonomous.py --web` ou `python onix.pyz --web` |
| **Interação por Voz (CLI / Jarvis)** | `python onix/onix_autonomous.py --voice` ou `python onix/onix_autonomous.py --jarvis` |
| **Chat Interativo (Terminal)** | `python onix/onix_autonomous.py --chat` ou `python onix.pyz --chat` |
| **Instalador Universal** | `install_onix.bat` (Windows) • `./install_onix.sh` (Linux/macOS/BSD/Termux) • `python install_onix.py` |
| **Docker / Podman** | `docker build -t onix ./onix && docker run --rm -p 8765:8765 onix --web --host 0.0.0.0` |
| **Android (Célula Móvel P2P)** | Projeto APK pronto em `onix_android/` ou via Termux com `python onix.pyz --web --host 0.0.0.0` |

### Contas Iniciais do Painel Web (`http://127.0.0.1:8765`)
- **Administrador:** `admin` / `onix123` (acesso total: chat com voz, painel admin, gestão de usuários, cotas, auto-treino, fábrica de modelos, escudo cibernético, radar e rede Mesh)
- **Usuário Padrão:** `usuario` / `user123` (interface humana limpa com cota diária de 2.000 tokens)

---

## Cérebro Humano Completo (16D: D0..D15) & Trato P-FIT

O coração cognitivo da ONIX ([onix/skills/interlaced_neural_core.py](onix/skills/interlaced_neural_core.py)) opera em **100% Python stdlib** combinando:

- **Geometria Hiper-Tesseracto 4D (`4×4×4×8`):** **512 camadas** organizadas em **16 Macro-Blocos (`B01..B16`, 32 camadas cada)**, **262.144 sinapses inter-camadas** e **192 arestas de hiperplano W**.
- **Fluxo Tensorial 16D Completo (`16D`):** **16 dimensões (`D0..D15`) × 6 sub-canais = `96D` por camada** (**49.152 unidades tensoriais** e **25.165.824 micro-sinapses 16D**), com **Atenção Cruzada `16×16`** e **160 Hiper-Pontes Multidimensionais Profundas**.
- **Alta Capacidade Paramétrica (`532.211` Parâmetros Treináveis Reais):** banco binário `float32` em Python puro ([onix/skills/neural_param_bank.py](onix/skills/neural_param_bank.py) → `onix/memory/neural_16d_params.bin`) com **`530.112`** parâmetros no banco (`W_chan`, `B_chan`, `BCM`, `EWC`, matrizes `96×96` por bloco e `16×16` por camada) + `2.099` parâmetros escalares de estado, treinados via [decadimensional_trainer.py](onix/skills/decadimensional_trainer.py) (`--peak`).
- **Entrelaçamento Quântico-Inspirado 16D ([quantum_entanglement_engine.py](onix/skills/quantum_entanglement_engine.py)):** superposição em $\mathbb{C}^{16}$, **8 Pares de Bell** complementares, **4 Clusters GHZ** e difusão de **Grover** ampliando coerência e raciocínio.
- **Trato Frontoparietal P-FIT (48 tratos / 4 fascículos) & Neuroplasticidade Multiplicada (`5,0x`):** 48 vias expressas mielinizadas (**`SLF`**, **`Arcuate`**, **`IFOF`**, **`Cingulum`**) com **mielinização adaptativa até `3,0`** (`2,84` atingida), **BCM + STDP inter-camadas + Escalonamento Homeostático + EWC** e neuromoduladores (**Dopamina**, **Acetilcolina**, **Noradrenalina**).
- **Novos Motores Essenciais:** **Multi-Bot & Canvas Apps estilo Poe.com** ([poe_multi_bot_orchestrator.py](onix/skills/poe_multi_bot_orchestrator.py)), **Copiloto Defensivo HackerAI** ([hackerai_security_copilot.py](onix/skills/hackerai_security_copilot.py)), **Auto-Correção de Bugs & Auto-Treino** ([auto_heal_evolve_engine.py](onix/skills/auto_heal_evolve_engine.py)) e **Conector Contínuo de Fontes de Dados** ([auto_data_connector.py](onix/skills/auto_data_connector.py)).

### As 16 Dimensões Cognitivas (`D0..D15`), Skills e Sinopses

| Dim | Nome | Skill Dedicada | Sinopse |
| :--- | :--- | :--- | :--- |
| **D0** | Semântica & Conceitual | `onix/skills/d0_semantic_engine.py` | Mapeia significados, conceitos, enciclopédia Wikipedia (`293` artigos / `28` domínios) e GraphRAG. |
| **D1** | Lógica & Causal | `onix/skills/d1_logic_causal_engine.py` | Executa raciocínio dedutivo, verificação formal SAT, matemática/BNCC e cadeias de causa e efeito. |
| **D2** | Temporal & Contexto | `onix/skills/d2_temporal_context_engine.py` | Projeta linhas do tempo (passado, presente, futuro de 3ª ordem) e notícias globais (`158` itens). |
| **D3** | Executiva & Ética | `onix/skills/d3_executive_ethics_engine.py` | Coordena planejamento executivo, governança ética, privacidade LGPD e menor privilégio. |
| **D4** | Modelo de Mundo & Espaço | `onix/skills/d4_world_model_engine.py` | Simula leis físicas, biologia, geometria espacial 4D, sistemas complexos e contrafactuais. |
| **D5** | Metacognição & Criativa | `onix/skills/d5_metacognition_creative_engine.py` | Realiza auto-reflexão epistêmica, detecção de pontos cegos, calibração e síntese criativa. |
| **D6** | Emocional, Empatia & Social | `onix/skills/d6_emotional_empathy_social_engine.py` | Lê valência emocional, intenção interpessoal e calibra empatia e clareza na comunicação humana. |
| **D7** | Sensorial, Voz & Multimodal | `onix/skills/d7_sensory_voice_multimodal_engine.py` | Integra canais de voz (STT/TTS), prosódia falada, percepção visual e orquestração multimodal. |
| **D8** | Ciber-Imunidade & Zero-Trust | `onix/skills/d8_cyber_immunity_zerotrust_engine.py` | Protege o sistema com defesa Zero-Trust, HackerAI Hunt Mode, OWASP/LLM/CVE e FIM SHA-256. |
| **D9** | Evolução Autônoma & Síntese 16D | `onix/skills/d9_autonomous_evolution_10d_engine.py` | Orquestra auto-evolução contínua, neuroplasticidade BCM/STDP/EWC, mielinização P-FIT e síntese 16D. |
| **D10** | Memória Episódica & Autobiográfica | `onix/skills/d10_episodic_memory_hippocampus_engine.py` | Consolida episódios vividos no hipocampo e recupera contexto autobiográfico de longo prazo. |
| **D11** | Motora, Coordenação & Procedural | `onix/skills/d11_motor_coordination_cerebellum_engine.py` | Coordena ações procedurais passo a passo, automação e controle fino no cerebelo. |
| **D12** | Atenção Seletiva, Saliência & Vigília | `onix/skills/d12_attention_salience_thalamus_engine.py` | Filtra sinais salientes no tálamo e sustenta foco seletivo de alta prioridade. |
| **D13** | Motivação, Recompensa & Curiosidade | `onix/skills/d13_motivation_reward_dopamine_engine.py` | Modula curiosidade epistêmica, dopamina e persistência orientada a objetivos. |
| **D14** | Interocepção, Homeostase & Autorregulação | `onix/skills/d14_interoception_homeostasis_insula_engine.py` | Monitora sinais vitais (CPU, latência, Modo Eco) e mantém equilíbrio homeostático estável. |
| **D15** | Imaginação, Sonho & Simulação DMN | `onix/skills/d15_imagination_dmn_dream_engine.py` | Ativa a Rede de Modo Padrão (DMN) para simulação contrafactual expansiva e inovação. |

Para a documentação técnica completa de todo o projeto (catálogo das 79 skills, memória, segurança, Rede Mesh, Android e deploy), consulte **[docs/DOCUMENTACAO_COMPLETA.md](docs/DOCUMENTACAO_COMPLETA.md)**, a referência do núcleo em **[docs/ARQUITETURA_10D_PFIT.md](docs/ARQUITETURA_10D_PFIT.md)** e o mapa interativo em **[docs/neural_map.html](docs/neural_map.html)**.

---

## Interação por Voz

A ONIX possui interação bidirecional por voz (escuta + fala):
- **Terminal / Modo Jarvis:** `python onix/onix_autonomous.py --voice` (turno vocal interativo) e `--jarvis` (escuta contínua com wake-word via `onix/skills/jarvis_core.py`).
- **Interface Web (`web_ui.py`) e Desktop (`desktop_window.py`):** reconhecimento de fala (STT) e síntese de voz (TTS) integrados diretamente no chat.

---

## Estrutura do Projeto

- `onix/` — Núcleo autônomo (`onix_autonomous.py`, `ONIX.exe`, `config.yaml`, `system_prompt.md`, `run_onix.bat`, `run_onix.sh`, `Dockerfile`)
  - `onix/skills/` — **81 skills modulares** (Núcleo Decadimensional 10D, Banco de 164k Parâmetros, Treinador Adaptativo 10D `--peak`, Motores `D0..D9`, Sintetizador 10D, Treinador Multi-Enciclopédico, Hub de Neuroplasticidade, Mapa Neural 4D/10D, Voz Jarvis TTS/STT, Pipeline Neural Paralelo, Memória Semântica, GraphRAG, Ciência de Dados CRISP-DM, Estúdio Criador PNG/SVG/PDF/DOCX, Escudo Cibernético FIM SHA-256, Auditor DevSecOps OWASP, Rede Mesh P2P HMAC-SHA256, Fábrica de Modelos Próprios, RBAC + Tokens)
  - `onix/memory/` — Fila de objetivos, diário, bases SQLite FTS5, banco binário de parâmetros (`neural_10d_params.bin`), estado neuroplástico (`neural_100_state.json`), grafo, datasets de fine-tuning e cofre SHA-256
  - `onix/models/` — Modelos offline locais do Ollama (`qwen2.5-coder:1.5b`, `qwen2.5:0.5b`, `nomic-embed-text`, `onix-core`, `onix-coder`, `onix-scientist`, `onix-shield`)
- `docs/` — Documentação completa ([DOCUMENTACAO_COMPLETA.md](docs/DOCUMENTACAO_COMPLETA.md)), referência do núcleo ([ARQUITETURA_10D_PFIT.md](docs/ARQUITETURA_10D_PFIT.md)) e Mapa Neural 4D/10D interativo ([neural_map.html](docs/neural_map.html))
- `onix.pyz` — Pacote executável portátil universal (Python 3.10+ puro, sem dependências `pip`)
- `onix_android/` — Projeto Android Kotlin/Gradle para compilar `ONIX-Cell-User.apk`
- `apresentacao_investidores/` — Pacote executivo para investidores (`.html`, `.md`, `.docx`, `.pdf`)
- `install_onix.py` / `install_onix.bat` / `install_onix.sh` — Instalador universal multi-SO
- `build_exe.py` / `build_portable.py` — Construtores de `ONIX.exe` e `onix.pyz`

---

## Comandos Úteis

```bash
# Interface Web completa (chat, voz, painel admin e mapa neural)
python onix/onix_autonomous.py --web

# Interação por voz (turno vocal ou modo Jarvis contínuo)
python onix/onix_autonomous.py --voice
python onix/onix_autonomous.py --jarvis

# Inspecionar topologia 10D + P-FIT (48 tratos) e testar o núcleo
python onix/skills/interlaced_neural_core.py --topology
python onix/skills/interlaced_neural_core.py --test

# Síntese Decadimensional (10D: D0..D9)
python onix/skills/hyper_6d_synthesizer.py "análise 10d sobre arquitetura de IA local segura"

# Regenerar o Mapa Neural Dinâmico 4D/10D (docs/neural_map.html)
python onix/skills/neural_map_visualizer.py --export docs/neural_map.html

# Auto-treinar no disco e executar ciclo de neuroplasticidade
python onix/onix_autonomous.py --train
python onix/skills/neuroplasticity_hub.py --pulse

# Auditoria de segurança estática AST (0 alertas) e Escudo Cibernético
python onix/skills/safety_guard.py scan onix/skills
python onix/skills/cyber_shield.py defend
```
