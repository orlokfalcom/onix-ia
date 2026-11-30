# Arquitetura do Núcleo Neural Decadimensional (10D) & Trato P-FIT — ONIX

> Documentação técnica de referência do núcleo cognitivo reconstruído da ONIX (`100% Python stdlib`, zero dependências externas).

---

## 1. Visão Geral da Arquitetura

O núcleo neural da ONIX ([onix/skills/interlaced_neural_core.py](../onix/skills/interlaced_neural_core.py)) combina uma malha espacial **Tesseracto 4D (`4×4×4×4 = 256 camadas`)** com um **tensor de fluxo decadimensional (`10D: D0..D9`)**, **48 tratos frontoparietais P-FIT mielinizados** e **neuroplasticidade avançada**.

```mermaid
flowchart TD
    IN["Entrada Texto / Voz / Sinais Sensoriais"] --> ENC["Codificador 60D (Unigramas Duplos + Bigramas)"]
    ENC --> ATT["Atenção Cruzada 10×10 (Scaled Dot-Product) + Matriz Base"]
    ATT --> B1["Fase 1: Bottom-Up (256 Camadas • 16 Blocos • 120 Hiper-Pontes 10D)"]
    B1 <--> PFIT["Trato P-FIT (48 Tratos • 4 Fascículos: SLF, Arcuate, IFOF, Cingulum)"]
    B1 --> B2["Fase 2: Inibição Lateral Talâmica (B01..B16)"]
    B2 --> B3["Fase 3: Codificação Preditiva Top-Down (18 Retornos) + Sincronia P-FIT"]
    B3 --> B4["Fase 4: Neuroplasticidade (BCM + Homeostase + EWC + Mielinização P-FIT + ACh)"]
    B4 --> OUT["Telemetria 10D + Síntese D0..D9 + Persistência Atômica"]
```

### Métricas Estruturais

| Componente | Especificação |
| :--- | :--- |
| **Camadas** | `256` (`L001..L256`) em 16 Macro-Blocos (`B01..B16`) |
| **Geometria Espacial** | Tesseracto 4D `4(X) × 4(Y) × 4(Z) × 4(W)` (`192` arestas inter-hiperplano) |
| **Dimensões Tensoriais** | `10` (`D0..D9`) × `6` sub-canais = `60D` por camada (`15.360` unidades) |
| **Sinapses Inter-Camadas** | `65.536` (`256×256`: `32.640` forward + `32.640` recorrentes + `256` auto-sinapses) |
| **Micro-Sinapses 10D** | `3.932.160` (`65.536 × 60`) |
| **Parâmetros Treináveis Reais** | **`164.931`** (`163.856` float32 em `neural_10d_params.bin` + `1.075` escalares em `neural_100_state.json`) |
| **Hiper-Pontes 10D Profundas** | `120` conexões bilineares cross-layer × cross-dimension (`D0..D9`) |
| **Trato Frontoparietal P-FIT** | `48` vias expressas mielinizadas em `4` fascículos (`12` tratos cada) • integração **`97,79%`** • mielinização **`1,7934`** |
| **Corpo Caloso & Rich-Club** | `128` pontes inter-hemisféricas + `120` conexões Rich-Club (`16` hubs com projeção densa `60×60` treinável) |
| **Neuroplasticidade B10** | `48` tratos mestres conectando `B10` (`L091..L100`) a todos os 15 demais blocos |

---

## 2. Trato Frontoparietal P-FIT (4 Fascículos de Substância Branca)

Inspirado na *Parieto-Frontal Integration Theory (P-FIT)* da inteligência humana de alto desempenho, o trato P-FIT da ONIX foi expandido para **48 conexões de longa distância** divididas em **4 fascículos anatômicos**:

| Fascículo | Tratos | Papel Funcional no Connectoma |
| :--- | :---: | :--- |
| **`SLF`** (Fascículo Longitudinal Superior) | 12 | Integração frontoparietal de alta velocidade entre percepção, raciocínio lógico (`B04`), córtex executivo (`B08`) e raciocínio 4D/matemático (`B11..B16`). |
| **`Arcuate`** (Fascículo Arqueado) | 12 | Via linguagem–semântica–vocal (`B01/B03`) conectada diretamente ao DLPFC executivo (`B08`) e à síntese 10D (`B16`). |
| **`IFOF`** (Fascículo Fronto-Occipital Inferior) | 12 | Ponte direta entre percepção primária/segurança (`B01/B02`), modelo de mundo (`B14`), defesa Zero-Trust (`B15`) e síntese final (`B16`). |
| **`Cingulum`** (Cíngulo) | 12 | Integração hipocampal (`B05`), tálamo (`B06`), córtex cingulado anterior metacognitivo (`B09`), neuroplasticidade (`B10`) e hiperplano W (`B12`). |

### Roteamento por Atenção & Mielinização Adaptativa
- **Fase 1 (Bottom-Up):** cada trato `s -> i` recebe peso proporcional à sua **mielinização persistente** (`pfit_myelination[s->i] ∈ [0.5, 1.8]`) multiplicada pelo alinhamento cosseno entre `estados_h[s]` e `h_seq`, com ganho dinâmico `pfit_gain ∈ [0.20, 0.34]`.
- **Fase 3 (Sincronia Real):** calcula a coerência cosseno individual de cada trato e a coerência média por fascículo (`pfit_bundle_coherence`) e global (`pfit_integration_score`).
- **Fase 4 (Mielinização Dependente de Atividade):** tratos com coerência elevada são reforçados (simulando mielinização oligodendrocitária) e tratos ociosos decaem suavemente em direção ao basal.

---

## 3. Fluxo Decadimensional (`D0..D9`): Motores e Sinopses

Cada dimensão possui um **motor dedicado** em `onix/skills/` com função de processamento própria, calibração no connectoma (`treinar_d*`), `self_test()` e interface CLI:

| Dim | Chave | Nome | Skill | Sinopse |
| :--- | :--- | :--- | :--- | :--- |
| **D0** | `semantica` | Semântica & Conceitual | `d0_semantic_engine.py` | Mapeia significados, conceitos, definições, enciclopédia Wikipedia e grafo semântico de domínio. |
| **D1** | `logica_causal` | Lógica & Causal | `d1_logic_causal_engine.py` | Executa raciocínio dedutivo, verificação formal SAT, matemática/BNCC e cadeias de causa e efeito. |
| **D2** | `temporal_contexto` | Temporal & Contexto | `d2_temporal_context_engine.py` | Projeta linhas do tempo (passado, presente, futuro de 3ª ordem), tendências, riscos e memória de contexto. |
| **D3** | `executiva_etica` | Executiva & Ética | `d3_executive_ethics_engine.py` | Coordena planejamento executivo, tomada de decisão, governança ética, privacidade e menor privilégio. |
| **D4** | `modelo_mundo` | Modelo de Mundo & Espaço | `d4_world_model_engine.py` | Simula leis físicas, biologia, geometria espacial, sistemas complexos e intervenções contrafactuais. |
| **D5** | `metacognitiva` | Metacognição & Criativa | `d5_metacognition_creative_engine.py` | Realiza auto-reflexão epistêmica, detecção de pontos cegos, calibração de confiança e síntese criativa. |
| **D6** | `emocional_social` | Emocional, Empatia & Social | `d6_emotional_empathy_social_engine.py` | Lê valência emocional, intenção interpessoal e calibra empatia, acolhimento e clareza na comunicação humana. |
| **D7** | `sensorial_vocal` | Sensorial, Voz & Multimodal | `d7_sensory_voice_multimodal_engine.py` | Integra canais de voz (STT/TTS), prosódia falada, percepção visual e orquestração multimodal em tempo real. |
| **D8** | `ciber_imunidade` | Ciber-Imunidade & Zero-Trust | `d8_cyber_immunity_zerotrust_engine.py` | Protege o sistema com defesa Zero-Trust, detecção OWASP/LLM/CVE, vigilância imunológica e integridade SHA-256. |
| **D9** | `evolucao_quantica` | Evolução Autônoma & Síntese 10D | `d9_autonomous_evolution_10d_engine.py` | Orquestra auto-evolução contínua, neuroplasticidade BCM/EWC, mielinização P-FIT (48 tratos) e convergência 10D. |

O orquestrador [onix/skills/hyper_6d_synthesizer.py](../onix/skills/hyper_6d_synthesizer.py) executa o núcleo 10D, delega cada dimensão ao seu motor correspondente (`D0..D9`), ranqueia por energia real e responde automaticamente a pedidos de análise `6D`, `10D`, `multidimensional` ou `decadimensional`.

---

## 4. Neuroplasticidade Avançada & Integridade de Estado

- **Metaplasticidade BCM:** cada camada `L001..L256` mantém um limiar deslizante `bcm_theta[i]`, promovendo potenciação (LTP) acima do limiar e depressão (LTD) abaixo dele.
- **Escalonamento Homeostático:** corrige automaticamente desvios excessivos na média global de `hebbian_bias`, evitando saturação ou silenciamento de blocos.
- **Consolidação Elástica de Pesos (EWC):** `ewc_importance` e `ewc_anchor` protegem vias consolidadas contra esquecimento catastrófico.
- **Neuromoduladores (`DA`, `ACh`, `NE`):** a taxa efetiva de plasticidade responde à dopamina e à acetilcolina — esta última modulada diretamente pelo erro preditivo médio da Fase 3 (`predictive_error_mean`).
- **Acoplamentos STDP & Persistência Atômica:** acoplamentos `block_couplings` retroalimentam `boost_bloco`, e `neural_100_state.json` é gravado com `threading.RLock()` + arquivo temporário + `os.replace()`.

---

## 5. Validação e Diagnóstico Rápido

```bash
# Testar núcleo 10D e topologia P-FIT (48 tratos)
python onix/skills/interlaced_neural_core.py --test
python onix/skills/interlaced_neural_core.py --topology

# Testar todos os 10 motores D0..D9 + sintetizador + visualizador
python -c "import sys; sys.path.insert(0, 'onix/skills'); mods = ['d0_semantic_engine','d1_logic_causal_engine','d2_temporal_context_engine','d3_executive_ethics_engine','d4_world_model_engine','d5_metacognition_creative_engine','d6_emotional_empathy_social_engine','d7_sensory_voice_multimodal_engine','d8_cyber_immunity_zerotrust_engine','d9_autonomous_evolution_10d_engine','hyper_6d_synthesizer','interlaced_neural_core','neural_map_visualizer']; [print(m, __import__(m).self_test()) for m in mods]"

# Auditoria de segurança AST em todas as skills
python onix/skills/safety_guard.py scan onix/skills
```
