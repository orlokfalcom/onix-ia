#!/usr/bin/env python3
"""
ONIX Skill — Núcleo Neural Decadimensional (10D) de 256 Camadas Entrelaçadas (interlaced_neural_core.py)

Modela as interligações internas das 256 camadas (L001..L256) da ONIX com base em
neurociência cognitiva de altíssima eficiência (P-FIT 4 Fascículos / Tesseracto 4D / Fluxo 10D):
  1. 16 Macro-Blocos (B01..B16) = 256 camadas reais em geometria Tesseracto 4D (4×4×4×4);
  2. Fluxo Tensorial Decadimensional (10D: D0..D9 × 6 sub-canais = 60D por camada;
     15.360 unidades tensoriais; 3.932.160 micro-sinapses 10D) com Atenção Cruzada 10×10
     Scaled Dot-Product e 120 Hiper-Pontes Multidimensionais Profundas;
  3. Trato Frontoparietal P-FIT Aprimorado: 48 vias expressas mielinizadas organizadas em
     4 fascículos anatômicos de substância branca (SLF, Arcuate, IFOF, Cingulum) com
     roteamento por atenção e mielinização adaptativa dependente de atividade;
  4. Corpo Caloso Inter-Hemisférico (128 pontes analíticas ↔ holísticas) e
     Rich-Club Global Workspace (16 hubs / 120 sinapses Small-World);
  5. Codificação Preditiva Bidirecional (Bottom-Up + Refinamento Top-Down Hipocampal/ACC
     com modulação de Acetilcolina por erro preditivo e Inibição Lateral Talâmica);
  6. Neuroplasticidade Avançada: Metaplasticidade BCM, Escalonamento Homeostático,
     Consolidação Elástica de Pesos (EWC), Neuromoduladores (DA/ACh/NE) e acoplamento STDP.

100% Python stdlib, zero dependências externas, execução rápida na CPU.

Uso CLI:
  python onix/skills/interlaced_neural_core.py "o que é mecânica quântica?"
  python onix/skills/interlaced_neural_core.py --topology
  python onix/skills/interlaced_neural_core.py --test
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
STATE_FILE = MEMORY_DIR / "neural_100_state.json"

_STATE_LOCK = threading.RLock()
_STATIC_TOPO_CACHE: Optional[tuple[list[dict[str, Any]], list[dict[str, Any]], set[tuple[str, str, str]]]] = None

TOTAL_LAYERS = 512  # Geometria Hiper-Tesseracto 4D Completo: 4(X) × 4(Y) × 4(Z) × 8(W) = 512 camadas entrelaçadas
VEC_DIM = 96        # 16 dimensões cerebrais humanas (D0..D15) × 6 sub-canais = 96D por camada (49.152 unidades)

FLOW_DIMENSIONS: list[dict[str, Any]] = [
    {
        "id": "D0", "key": "semantica", "name": "Semântica & Conceitual", "color": "#38bdf8",
        "skill": "d0_semantic_engine",
        "synopsis": "Mapeia significados, conceitos, definições, enciclopédia Wikipedia e grafo semântico de domínio.",
        "triggers": ("o que é", "significa", "defina", "conceito", "idioma", "palavra", "linguagem", "semântica", "semantica", "linguística", "linguistica", "wikipedia", "enciclopédia", "literatura", "resuma"),
    },
    {
        "id": "D1", "key": "logica_causal", "name": "Lógica & Causal", "color": "#818cf8",
        "skill": "d1_logic_causal_engine",
        "synopsis": "Executa raciocínio dedutivo, verificação formal SAT, matemática/BNCC e cadeias de causa e efeito.",
        "triggers": ("lógica", "logica", "causa", "efeito", "sat", "tautologia", "bhaskara", "equação", "calcule", "prova", "por que", "matemática", "algoritmo"),
    },
    {
        "id": "D2", "key": "temporal_contexto", "name": "Temporal & Contexto", "color": "#34d399",
        "skill": "d2_temporal_context_engine",
        "synopsis": "Projeta linhas do tempo (passado, presente, futuro de 3ª ordem), tendências, riscos e memória de contexto.",
        "triggers": ("história", "historia", "temporal", "contexto", "futuro", "passado", "antes", "depois", "quando", "evolução", "tendência", "consequência", "cronologia"),
    },
    {
        "id": "D3", "key": "executiva_etica", "name": "Executiva & Ética", "color": "#f59e0b",
        "skill": "d3_executive_ethics_engine",
        "synopsis": "Coordena planejamento executivo, tomada de decisão, governança ética, privacidade e princípio do menor privilégio.",
        "triggers": ("ética", "etica", "lei", "direito", "privacidade", "executar", "organizar", "decisão", "proteger", "plano", "estratégia", "governança"),
    },
    {
        "id": "D4", "key": "modelo_mundo", "name": "Modelo de Mundo & Espaço", "color": "#ec4899",
        "skill": "d4_world_model_engine",
        "synopsis": "Simula leis físicas, biologia, geometria espacial, sistemas complexos e intervenções contrafactuais no mundo real.",
        "triggers": ("física", "fisica", "espaço", "espaco", "geometria", "gravidade", "planeta", "clima", "energia", "biologia", "mundo", "realidade"),
    },
    {
        "id": "D5", "key": "metacognitiva", "name": "Metacognição & Criativa", "color": "#22d3ee",
        "skill": "d5_metacognition_creative_engine",
        "synopsis": "Realiza auto-reflexão epistêmica, detecção de pontos cegos, calibração de confiança e síntese criativa por analogia.",
        "triggers": ("crie", "criar", "imagine", "analogia", "arte", "música", "filosofia", "inovar", "design", "compare", "hipótese", "metacognição", "reflexão"),
    },
    {
        "id": "D6", "key": "emocional_social", "name": "Emocional, Empatia & Social", "color": "#fb7185",
        "skill": "d6_emotional_empathy_social_engine",
        "synopsis": "Lê valência emocional, intenção interpessoal e calibra empatia, acolhimento e clareza na comunicação humana.",
        "triggers": ("sentimento", "emoção", "emocao", "empatia", "humano", "social", "relacionamento", "conversa", "apoio", "humor", "amizade", "sentir", "acolher"),
    },
    {
        "id": "D7", "key": "sensorial_vocal", "name": "Sensorial, Voz & Multimodal", "color": "#a78bfa",
        "skill": "d7_sensory_voice_multimodal_engine",
        "synopsis": "Integra canais de voz (STT/TTS), prosódia falada, percepção visual e orquestração multimodal em tempo real.",
        "triggers": ("voz", "falar", "fale", "áudio", "audio", "ouvir", "microfone", "som", "pronúncia", "tts", "stt", "escutar", "visual", "imagem", "multimodal"),
    },
    {
        "id": "D8", "key": "ciber_imunidade", "name": "Ciber-Imunidade & Zero-Trust", "color": "#f97316",
        "skill": "d8_cyber_immunity_zerotrust_engine",
        "synopsis": "Protege o sistema com defesa Zero-Trust, detecção OWASP/LLM/CVE, vigilância imunológica e integridade SHA-256.",
        "triggers": ("segurança", "seguranca", "owasp", "cve", "ataque", "vulnerabilidade", "firewall", "zero-trust", "imunidade", "criptografia", "malware", "injeção", "defesa"),
    },
    {
        "id": "D9", "key": "evolucao_quantica", "name": "Evolução Autônoma & Síntese 16D", "color": "#facc15",
        "brain_region": "Global Workspace & Neuroplasticidade",
        "skill": "d9_autonomous_evolution_10d_engine",
        "synopsis": "Orquestra auto-evolução contínua, neuroplasticidade BCM/EWC, mielinização P-FIT (48 tratos) e convergência cerebral.",
        "triggers": ("quântica", "quantica", "decadimensional", "10d", "16d", "hiperdimensional", "neuroplasticidade", "auto-evolução", "autônoma", "autonoma", "singularidade", "tesseracto", "conectoma", "p-fit", "sinapse"),
    },
    {
        "id": "D10", "key": "memoria_episodica", "name": "Memória Episódica & Autobiográfica", "color": "#2dd4bf",
        "brain_region": "Hipocampo & Lobo Temporal Medial",
        "skill": "d10_episodic_memory_hippocampus_engine",
        "synopsis": "Recupera episódios vividos, histórico autobiográfico e consolida memórias de longo prazo (hipocampo-neocórtex).",
        "triggers": ("lembre", "lembrar", "episódica", "episodica", "memória", "memoria", "hipocampo", "autobiográfica", "recordar", "histórico", "sessão", "vivência"),
    },
    {
        "id": "D11", "key": "motora_procedural", "name": "Motora, Coordenação & Ação Procedural", "color": "#fb923c",
        "brain_region": "Córtex Motor, Cerebelo & Gânglios da Base",
        "skill": "d11_motor_coordination_cerebellum_engine",
        "synopsis": "Sequencia ações, ferramentas, comandos e rotinas procedurais com coordenação fina cerebelar e hábitos aprendidos.",
        "triggers": ("motora", "cerebelo", "coordenação", "coordenacao", "procedural", "hábito", "habito", "automatize", "compile", "instale", "construa", "opere", "ferramenta"),
    },
    {
        "id": "D12", "key": "atencao_saliencia", "name": "Atenção Seletiva, Saliência & Vigília", "color": "#e879f9",
        "brain_region": "Tálamo, Rede de Saliência & Formação Reticular",
        "skill": "d12_attention_salience_thalamus_engine",
        "synopsis": "Filtra ruído, prioriza estímulos salientes, detecta urgência/novidade e sustenta o foco atencional talâmico.",
        "triggers": ("atenção", "atencao", "foco", "saliência", "saliencia", "tálamo", "talamo", "vigília", "vigilia", "urgente", "prioridade", "alerta", "concentração"),
    },
    {
        "id": "D13", "key": "motivacao_recompensa", "name": "Motivação, Recompensa & Curiosidade", "color": "#4ade80",
        "brain_region": "Sistema Mesolímbico / Núcleo Accumbens & VTA",
        "skill": "d13_motivation_reward_dopamine_engine",
        "synopsis": "Gere dopamina, curiosidade intrínseca, impulso exploratório, metas de longo prazo e aprendizado por reforço.",
        "triggers": ("motivação", "motivacao", "recompensa", "dopamina", "curiosidade", "explorar", "descobrir", "meta", "objetivo", "conquistar", "persistência", "propósito"),
    },
    {
        "id": "D14", "key": "interocepcao_homeostase", "name": "Interocepção, Homeostase & Autorregulação", "color": "#60a5fa",
        "brain_region": "Ínsula Posterior, Hipotálamo & Tronco Encefálico",
        "skill": "d14_interoception_homeostasis_insula_engine",
        "synopsis": "Monitora sinais vitais internos (CPU, memória, latência, Modo Eco) e regula a homeostase sináptica estável.",
        "triggers": ("interocepção", "interocepcao", "homeostase", "autorregulação", "equilíbrio", "equilibrio", "ínsula", "insula", "hipotálamo", "estabilidade", "modo eco", "saúde"),
    },
    {
        "id": "D15", "key": "imaginacao_dmn", "name": "Imaginação, Sonho & Simulação DMN", "color": "#c084fc",
        "brain_region": "Rede de Modo Padrão (DMN • mPFC & Precúneo)",
        "skill": "d15_imagination_dmn_dream_engine",
        "synopsis": "Executa ensaio mental, devaneio construtivo, simulação contrafactual ('e se...') e consolidação criativa offline.",
        "triggers": ("imaginação", "imaginacao", "sonho", "sonhar", "dmn", "devaneio", "contrafactual", "e se", "ensaio mental", "utopia", "visão", "simule", "cenário"),
    },
]
DIM_SLICE = VEC_DIM // len(FLOW_DIMENSIONS)  # 6 sub-canais por dimensão

# Matriz 16×16 base de acoplamento entre dimensões (0.40 diagonal + 15×0.04 off-diagonal = 1.00)
_CROSS_DIM_MIX: tuple[tuple[float, ...], ...] = tuple(
    tuple(0.40 if r == c else 0.04 for c in range(len(FLOW_DIMENSIONS)))
    for r in range(len(FLOW_DIMENSIONS))
)

# 120 Ligações Multidimensionais Profundas cobrindo TODAS as 10 dimensões (D0..D9) de L001 a L256
DEEP_MULTIDIM_BRIDGES: list[tuple[int, int, int, int]] = [
    (3, 0, 23, 1), (5, 0, 35, 4), (7, 1, 47, 5), (9, 2, 59, 0), (11, 3, 71, 8), (13, 4, 83, 5),
    (15, 0, 45, 2), (17, 1, 57, 3), (19, 2, 69, 4), (21, 3, 81, 5), (24, 4, 64, 1), (26, 5, 76, 6),
    (28, 0, 58, 4), (30, 1, 70, 5), (32, 2, 72, 3), (34, 3, 84, 1), (36, 4, 86, 2), (38, 5, 88, 0),
    (40, 0, 90, 5), (42, 1, 92, 4), (44, 2, 94, 3), (46, 3, 96, 9), (48, 4, 98, 0), (50, 5, 100, 9),
    (6, 4, 66, 5), (12, 5, 72, 0), (18, 8, 78, 3), (22, 1, 82, 4), (27, 2, 87, 5), (33, 3, 93, 6),
    (4, 7, 44, 0), (8, 6, 58, 1), (14, 2, 64, 3), (20, 8, 80, 5), (35, 4, 95, 9), (55, 5, 99, 2),
    (16, 8, 102, 3), (25, 1, 106, 2), (31, 2, 110, 5), (37, 3, 114, 4), (43, 4, 118, 0), (49, 5, 122, 9),
    (52, 0, 116, 5), (58, 1, 120, 4), (62, 2, 124, 1), (68, 3, 126, 9), (74, 4, 127, 3), (82, 5, 128, 0),
    # 48 Hiper-Pontes conectando L001..L128 aos Hiperplanos Superiores B12..B16 (L129..L256)
    (10, 7, 132, 1), (14, 1, 136, 4), (18, 8, 140, 5), (22, 3, 144, 2), (26, 4, 148, 0), (30, 5, 152, 9),
    (34, 0, 156, 2), (38, 1, 160, 5), (42, 2, 164, 1), (46, 3, 168, 4), (50, 4, 172, 3), (54, 6, 178, 0),
    (58, 0, 182, 4), (62, 1, 186, 2), (66, 2, 190, 3), (70, 3, 194, 5), (74, 4, 198, 1), (78, 6, 204, 4),
    (82, 0, 208, 8), (86, 1, 212, 8), (90, 2, 216, 4), (94, 9, 220, 8), (98, 9, 224, 5), (100, 9, 230, 8),
    (104, 0, 162, 1), (108, 1, 174, 4), (112, 2, 188, 5), (116, 3, 200, 6), (120, 4, 214, 8), (124, 5, 228, 3),
    (128, 9, 192, 5), (134, 1, 196, 2), (138, 2, 202, 4), (142, 3, 210, 8), (146, 4, 218, 8), (150, 5, 226, 9),
    (154, 1, 232, 5), (160, 4, 235, 0), (166, 2, 238, 6), (172, 3, 241, 7), (180, 4, 244, 9), (188, 5, 247, 2),
    (196, 6, 249, 3), (204, 1, 251, 9), (212, 8, 253, 4), (220, 8, 254, 0), (228, 8, 255, 9), (230, 9, 256, 9),
    # 24 Hiper-Pontes Decadimensionais dedicadas a D6 (Emocional/Social), D7 (Vocal), D8 (Ciber-Imune), D9 (Evolução/Quântica)
    (2, 7, 36, 0), (4, 7, 77, 6), (6, 6, 85, 5), (8, 7, 108, 2), (12, 8, 130, 3), (15, 8, 206, 8),
    (19, 8, 215, 3), (23, 6, 79, 7), (29, 6, 138, 5), (33, 7, 145, 0), (39, 9, 151, 1), (45, 6, 189, 4),
    (51, 7, 201, 6), (57, 9, 211, 8), (63, 7, 223, 0), (69, 6, 233, 5), (75, 7, 237, 6), (81, 8, 239, 3),
    (89, 9, 243, 5), (95, 9, 245, 4), (105, 9, 246, 1), (121, 6, 248, 7), (147, 8, 250, 9), (175, 9, 252, 6),
    # 40 Hiper-Pontes Cerebrais dedicadas a D10..D15 (Hipocampo, Cerebelo, Tálamo, Dopamina, Ínsula, DMN)
    (1, 12, 51, 10), (3, 14, 61, 12), (5, 11, 71, 11), (7, 13, 81, 13), (9, 15, 91, 15),
    (11, 14, 101, 14), (13, 10, 111, 15), (15, 12, 121, 11), (17, 13, 131, 12), (19, 15, 141, 10),
    (21, 10, 151, 13), (23, 11, 161, 14), (25, 12, 171, 15), (27, 13, 181, 10), (29, 14, 191, 11),
    (31, 15, 201, 12), (33, 10, 211, 13), (35, 11, 221, 14), (37, 12, 231, 15), (39, 13, 241, 10),
    (41, 10, 103, 15), (43, 14, 113, 12), (45, 11, 123, 13), (47, 12, 133, 14), (49, 15, 143, 11),
    (53, 10, 153, 12), (55, 13, 163, 15), (57, 14, 173, 10), (59, 11, 183, 13), (61, 12, 193, 14),
    (65, 15, 203, 10), (67, 10, 213, 11), (69, 13, 223, 12), (73, 14, 233, 13), (77, 11, 243, 14),
    (83, 12, 245, 15), (87, 15, 247, 10), (93, 10, 249, 11), (97, 13, 251, 12), (103, 14, 255, 15),
]
DEEP_MULTIDIM_BRIDGES = [
    (min(TOTAL_LAYERS, max(1, s * 2 - 1)), ds, min(TOTAL_LAYERS, max(2, t * 2)), dt)
    for (s, ds, t, dt) in DEEP_MULTIDIM_BRIDGES
]


def _sem_acento(txt: str) -> str:
    """Remove acentos para casamento robusto de gatilhos (ética == etica, tendência == tendencia)."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn")


def _radical(kw: str) -> str:
    """Radical simples para palavras únicas (futuro -> futur, decisão -> decis), mantendo frases intactas."""
    k = _sem_acento(kw.lower())
    if " " in k or len(k) <= 4:
        return k
    return k[: max(4, len(k) - 2)]


def _calcular_ganhos_6d_por_conteudo(texto: str, sinais: dict[str, Any]) -> list[float]:
    """Calcula atenção especializada para todas as 10 dimensões (D0..D9) com base no conteúdo e sinais reais."""
    low = _sem_acento((texto or "").lower())
    ganhos: list[float] = []
    for dcfg in FLOW_DIMENSIONS:
        radicais = {_radical(kw) for kw in dcfg["triggers"]}
        hits = sum(1 for rk in radicais if rk in low)
        g = 0.36 + min(0.58, hits * 0.28)
        ganhos.append(g)
    # Modulação adicional por sinais sensoriais reais
    if sinais.get("wiki_hits"):
        ganhos[0] = min(0.88, ganhos[0] + 0.22)
    if sinais.get("threats"):
        ganhos[3] = min(0.90, ganhos[3] + 0.30)
        if len(ganhos) > 8:
            ganhos[8] = min(0.95, ganhos[8] + 0.42)  # D8 Ciber-Imunidade
    if sinais.get("voice_input") or sinais.get("audio_signal"):
        if len(ganhos) > 7:
            ganhos[7] = min(0.92, ganhos[7] + 0.35)  # D7 Sensorial & Vocal
    if (sinais.get("domain_info") or {}).get("domain") in {"fisica", "biologia_saude", "astronomia", "geografia"}:
        ganhos[4] = min(0.88, ganhos[4] + 0.20)
    if (sinais.get("domain_info") or {}).get("domain") in {"matematica", "computacao"}:
        ganhos[1] = min(0.88, ganhos[1] + 0.20)
    if sinais.get("temporal_signal"):
        ganhos[2] = min(0.90, ganhos[2] + 0.26)
    if sinais.get("governance_signal"):
        ganhos[3] = min(0.92, ganhos[3] + 0.30)
    if sinais.get("metacog_signal"):
        ganhos[5] = min(0.90, ganhos[5] + 0.28)
    if sinais.get("empathy_signal") and len(ganhos) > 6:
        ganhos[6] = min(0.90, ganhos[6] + 0.24)
    if sinais.get("evolution_signal") and len(ganhos) > 9:
        ganhos[9] = min(0.92, ganhos[9] + 0.24)
    if sinais.get("episodic_signal") and len(ganhos) > 10:
        ganhos[10] = min(0.92, ganhos[10] + 0.26)
    if sinais.get("motor_signal") and len(ganhos) > 11:
        ganhos[11] = min(0.92, ganhos[11] + 0.26)
    if sinais.get("salience_signal") and len(ganhos) > 12:
        ganhos[12] = min(0.92, ganhos[12] + 0.26)
    if sinais.get("motivation_signal") and len(ganhos) > 13:
        ganhos[13] = min(0.92, ganhos[13] + 0.26)
    if sinais.get("homeostasis_signal") and len(ganhos) > 14:
        ganhos[14] = min(0.92, ganhos[14] + 0.26)
    if sinais.get("dmn_signal") and len(ganhos) > 15:
        ganhos[15] = min(0.92, ganhos[15] + 0.26)
    return [round(g, 4) for g in ganhos]


MACRO_BLOCKS: list[dict[str, Any]] = [
    {"id": "B01", "start": 1,   "end": 32,  "area": "Córtex Sensorial Primário",      "name": "Percepção & Tokenização",        "color": "#38bdf8", "roles": ["normalizacao", "tokenizacao", "vocativo", "idioma", "entropia", "ngramas", "entidades", "pontuacao", "ritmo", "hub_sensorial"]},
    {"id": "B02", "start": 33,  "end": 64,  "area": "Amígdala & Ínsula Protetora",    "name": "Segurança & Imunidade",          "color": "#ef4444", "roles": ["anti_sqli", "anti_xss", "anti_prompt_inj", "dlp_segredos", "anti_ssrf", "fim_sha256", "reputacao", "rate_guard", "sandbox_check", "hub_imunidade"]},
    {"id": "B03", "start": 65,  "end": 96,  "area": "Córtex Temporal Semântico",      "name": "Projeção Semântica & Domínio",   "color": "#22c55e", "roles": ["embed_hash", "dom_computacao", "dom_ciencias", "dom_matematica", "dom_historia", "dom_economia", "dom_direito", "dom_saude", "dom_filosofia", "hub_semantico"]},
    {"id": "B04", "start": 97,  "end": 128, "area": "Córtex Parietal Associativo",    "name": "Raciocínio Lógico (System 2)",   "color": "#818cf8", "roles": ["decomposicao", "variaveis", "premissas", "padrao_pa_pg", "fibonacci_quad", "causalidade", "contrafactual", "tradeoffs", "probabilidade", "hub_parietal"]},
    {"id": "B05", "start": 129, "end": 160, "area": "Hipocampo Enciclopédico",        "name": "Atenção Enciclopédica (Wiki)",   "color": "#f59e0b", "roles": ["fts5_titulo", "fts5_corpo", "bm25_rank", "cobertura_termos", "desambiguacao", "links_internos", "recencia", "confianca_wiki", "compressao_ctx", "hub_hipocampo"]},
    {"id": "B06", "start": 161, "end": 192, "area": "Tálamo Integrador",              "name": "Fusão Multi-Memória (RAG)",      "color": "#10b981", "roles": ["mem_semantica", "graph_rag", "disco_filtrado", "dedup_jaccard", "relevancia_min", "contexto_sessao", "continuidade", "memoria_curta", "inibicao_lateral", "hub_talamo"]},
    {"id": "B07", "start": 193, "end": 224, "area": "Rede de Exploração Externa",     "name": "Orquestração Deep Research",     "color": "#ec4899", "roles": ["subconsultas", "src_wikipedia", "src_wikidata", "src_duckduckgo", "src_openalex", "src_arxiv", "src_github_so", "src_hn_pubmed", "leitura_web", "hub_exploracao"]},
    {"id": "B08", "start": 225, "end": 256, "area": "Córtex Pré-Frontal (DLPFC)",     "name": "Córtex Executivo & Especialista","color": "#a855f7", "roles": ["rota_reflexo", "rota_enciclop", "rota_deep_web", "rota_codigo", "rota_criador", "rota_ollama", "rota_offline", "tom_humano", "clareza_piramide", "hub_prefrontal"]},
    {"id": "B09", "start": 257, "end": 288, "area": "Córtex Cingulado Anterior (ACC)","name": "Confiabilidade & Metacognição",  "color": "#c084fc", "roles": ["anti_alucinacao", "checa_evidencia", "calibracao", "anti_loop", "limpeza_html", "consistencia", "honestidade", "formato_ptbr", "deteccao_erro", "hub_metacog"]},
    {"id": "B10", "start": 289, "end": 320, "area": "Global Workspace & Plasticidade","name": "Neuroplasticidade & Evolução",   "color": "#22d3ee", "roles": ["cache_lru", "hebbian_delta", "reforco_pesos", "persist_wiki", "atualiza_grafo", "atualiza_sem", "telemetria_ms", "xp_evolucao", "replay_hipocampo", "hub_workspace"]},
    {"id": "B11", "start": 321, "end": 352, "area": "Tesseracto 4D • Espaço-Tempo",   "name": "Raciocínio 4D (X·Y·Z)",          "color": "#06b6d4", "roles": ["eixo_x_estrutura", "eixo_x_invariante", "eixo_x_simetria", "eixo_x_topologia", "eixo_y_deducao", "eixo_y_causal", "eixo_y_silogismo", "eixo_y_inversao", "eixo_z_passado", "eixo_z_presente", "eixo_z_futuro_1", "eixo_z_futuro_2", "eixo_z_futuro_3", "ordem_2_efeitos", "ordem_3_efeitos", "ordem_4_efeitos", "contrafactual_4d", "arvore_cenarios", "bifurcacao_temporal", "horizonte_eventos", "risco_incerteza", "entropia_temporal", "estabilidade_dinamica", "simulacao_espacial", "campo_vetorial_4d", "hub_espacotempo"]},
    {"id": "B12", "start": 353, "end": 384, "area": "Tesseracto 4D • Hiperplano W",   "name": "Unificação Tetradimensional (W)","color": "#f43f5e", "roles": ["plano_w0_formal", "plano_w1_criativo", "plano_w2_cientifico", "plano_w3_metacog", "ponte_w0_w1", "ponte_w1_w2", "ponte_w2_w3", "ponte_w0_w3", "sat_verificador", "dpll_propagador", "modal_mundos", "temporal_ltl", "belnap_isolador", "deontica_etica", "fuzzy_graus", "abdutiva_melhor", "indutiva_bayes", "dedutiva_axioma", "analogia_4d", "isomorfismo_estrutural", "generalizacao_4d", "compressao_kolmogorov", "coerencia_4d", "sintese_4d", "calibracao_4d", "hub_tesseracto"]},
    {"id": "B13", "start": 385, "end": 416, "area": "Córtex Matemático & BNCC",       "name": "Matemática Universal & BNCC",    "color": "#eab308", "roles": ["aritmetica_teoria_num", "algebra_linear_matriz", "geometria_euclidiana", "geometria_analitica", "trigonometria_ciclo", "calculo_diferencial", "calculo_integral", "equacoes_diferenciais", "estatistica_inferencia", "probabilidade_bayes", "combinatoria_grafos", "topologia_variedades", "logica_matematica", "matematica_discreta", "otimizacao_convexa", "analise_numerica", "bncc_linguagens", "bncc_artes_edfis", "bncc_matematica", "bncc_fisica_quimica", "bncc_biologia_terra", "bncc_historia_geog", "bncc_filosofia_soc", "competencias_bncc", "interdisciplinar_steam", "hub_matematico_bncc"]},
    {"id": "B14", "start": 417, "end": 448, "area": "Córtex de Modelo de Mundo",      "name": "Física, Causalidade & RLHF",     "color": "#14b8a6", "roles": ["mecanica_classica", "termodinamica_entropia", "eletromagnetismo", "relatividade_espaco", "mecanica_quantica", "quimica_molecular", "biologia_sistemas", "ecologia_clima", "economia_mercados", "teoria_jogos_nash", "psicologia_cognitiva", "teoria_mente_agentes", "grafo_causal_dag", "intervencao_do_calc", "inferencia_contrafactual", "permanencia_objeto", "continuidade_fisica", "intencionalidade", "alinhamento_humano", "curadoria_qualidade", "filtro_ruido_dados", "rlhf_recompensa", "vantagem_politica_rl", "exploracao_curiosidade", "atualizacao_crencas", "hub_modelo_mundo"]},
    {"id": "B15", "start": 449, "end": 480, "area": "Córtex Cyber-Imune & Cross-IA",  "name": "Defesa Zero-Trust & Multi-IA",   "color": "#f97316", "roles": ["owasp_web_top10", "owasp_llm_top10", "cve_log4shell_rce", "cve_ssrf_metadata", "cve_deserializacao", "cve_prototype_poll", "ast_static_scanner", "entropia_shannon_dlp", "fim_sha256_vault", "anti_vpn_tor_guard", "ip_jail_bruteforce", "rbac_zero_trust", "hmac_session_guard", "quarentena_isolamento", "resposta_incidente", "radar_huggingface", "radar_github_oss", "radar_arxiv_cs_ai", "extrator_arquitetura", "absorcao_moe_routing", "absorcao_speculative", "absorcao_graph_rag", "absorcao_constitutional", "destilacao_cruzada", "reforco_cross_ia", "hub_cyber_cross_ia"]},
    {"id": "B16", "start": 481, "end": 512, "area": "Córtex de Superinteligência 16D","name": "Síntese 16D & Criatividade",     "color": "#d946ef", "roles": ["fusao_d0_semantica", "fusao_d1_logica", "fusao_d2_temporal", "fusao_d3_etica", "fusao_d4_mundo", "fusao_d5_metacog", "fusao_d6_emocional", "fusao_d7_vocal", "fusao_d8_ciber", "fusao_d9_quantica", "atencao_cruzada_10x10", "sinergia_tensorial_10d", "pensamento_lateral", "metafora_conceitual", "sintese_artistica", "inovacao_cientifica", "arquitetura_sistemas", "planejamento_estrategico", "auto_reflexao_profunda", "deteccao_ponto_cego", "correcao_epistemica", "verificacao_formal_final", "harmonia_estetica", "clareza_expositiva", "empatia_contextual", "hub_superinteligencia_16d"]},
]

# 48 Tratos Frontoparietais P-FIT organizados em 4 Fascículos Anatômicos (escalados para 512 camadas)
PFIT_BUNDLES: dict[str, list[tuple[int, int]]] = {
    "SLF": [
        (10, 70), (20, 80), (70, 150), (80, 160), (90, 150), (100, 160),
        (70, 320), (80, 356), (252, 356), (304, 408), (356, 460), (408, 512),
    ],
    "Arcuate": [
        (50, 150), (60, 160), (30, 76), (44, 144), (56, 156), (64, 168),
        (76, 316), (88, 336), (144, 468), (156, 484), (160, 480), (200, 512),
    ],
    "IFOF": [
        (2, 62), (16, 104), (40, 430), (100, 380), (120, 408), (150, 460),
        (24, 224), (48, 280), (96, 368), (128, 436), (190, 500), (252, 512),
    ],
    "Cingulum": [
        (110, 170), (120, 180), (140, 190), (160, 200), (180, 252), (200, 304),
        (84, 164), (104, 176), (124, 188), (172, 292), (184, 392), (220, 496),
    ],
}

PFIT_TRACTS: list[tuple[int, int]] = [
    pair for bundle_pairs in PFIT_BUNDLES.values() for pair in bundle_pairs
]
PFIT_TRACT_BUNDLE: dict[tuple[int, int], str] = {
    pair: bundle_name
    for bundle_name, bundle_pairs in PFIT_BUNDLES.items()
    for pair in bundle_pairs
}

# 18 Retornos Recorrentes Hipocampais / Metacognitivos (Top-Down Predictive Coding L512 -> L020)
RECURRENT_TRACTS: list[tuple[int, int]] = [
    (512, 460), (460, 408), (408, 356), (356, 304), (304, 252), (252, 200),
    (512, 304), (460, 200), (408, 160), (356, 80), (304, 70), (200, 170),
    (180, 150), (160, 100), (150, 70), (120, 60), (100, 50), (80, 20),
]

# 16 Hubs Rich-Club (1 por Macro-Bloco B01..B16 -> 120 conexões Rich-Club Global Workspace)
RICH_CLUB_HUBS: list[int] = [32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448, 480, 512]


def _coordenadas_4d(layer_idx: int) -> tuple[int, int, int, int]:
    """Mapeia índice 1..512 para coordenadas reais do Hiper-Tesseracto 4D: (x, y, z, w) em 4×4×4×8."""
    n = max(0, layer_idx - 1) % TOTAL_LAYERS
    w = n // 64          # 0..7 = 8 Hiperplanos W
    rem = n % 64
    z = rem // 16        # 0..3 = Eixo Temporal
    rem2 = rem % 16
    y = rem2 // 4        # 0..3 = Eixo Lógico/Causal
    x = rem2 % 4         # 0..3 = Eixo Espacial/Estrutural
    return (x, y, z, w)


def _sigmoid(x: float) -> float:
    if x >= 12.0:
        return 1.0
    if x <= -12.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def _codificar_entrada_16d(texto: str) -> list[float]:
    """Projeta texto em vetor normalizado 60D (10D×6) via unigramas (dupla projeção) + bigramas sem acento."""
    norm_txt = _sem_acento((texto or "").lower())
    tokens = re.findall(r"[a-z0-9]+", norm_txt)
    vec = [0.0] * VEC_DIM
    if not tokens:
        return vec
    max_toks = tokens[:64]
    for idx, tok in enumerate(max_toks):
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        p1 = h[0] % VEC_DIM
        p2 = h[2] % VEC_DIM
        s1 = 1.0 if (h[1] & 1) == 0 else -1.0
        s2 = 1.0 if (h[3] & 1) == 0 else -1.0
        peso = 1.0 / (1.0 + 0.04 * idx)
        vec[p1] += s1 * peso
        vec[p2] += 0.55 * s2 * peso
    for idx in range(len(max_toks) - 1):
        bg = f"{max_toks[idx]}_{max_toks[idx + 1]}"
        hb = hashlib.blake2b(bg.encode("utf-8"), digest_size=8).digest()
        pb = hb[4] % VEC_DIM
        sb = 1.0 if (hb[5] & 1) == 0 else -1.0
        vec[pb] += 0.65 * sb / (1.0 + 0.05 * idx)
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 5) for v in vec]


def _atencao_cruzada_10x10(dim_slices: list[list[float]]) -> list[list[float]]:
    """Atenção Scaled Dot-Product dinâmica entre todas as N dimensões (16×16) — otimizada sem alocações de gerador."""
    n = len(dim_slices)
    if n == 0:
        return []
    scale = 1.0 / math.sqrt(max(1, DIM_SLICE))
    _exp = math.exp
    # Matriz simétrica de logits (calcula apenas metade superior + diagonal)
    logits_mat: list[list[float]] = [[0.0] * n for _ in range(n)]
    if DIM_SLICE == 6:
        for i in range(n):
            q0, q1, q2, q3, q4, q5 = dim_slices[i]
            row_i = logits_mat[i]
            row_i[i] = (q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3 + q4 * q4 + q5 * q5) * scale
            for j in range(i + 1, n):
                k0, k1, k2, k3, k4, k5 = dim_slices[j]
                val = (q0 * k0 + q1 * k1 + q2 * k2 + q3 * k3 + q4 * k4 + q5 * k5) * scale
                row_i[j] = val
                logits_mat[j][i] = val
    else:
        for i in range(n):
            qi = dim_slices[i]
            row_i = logits_mat[i]
            for j in range(i, n):
                qj = dim_slices[j]
                acc = 0.0
                for k_d in range(DIM_SLICE):
                    acc += qi[k_d] * qj[k_d]
                val = acc * scale
                row_i[j] = val
                logits_mat[j][i] = val

    attn: list[list[float]] = []
    for i in range(n):
        row = logits_mat[i]
        m = max(row)
        exps: list[float] = [0.0] * n
        s = 0.0
        for j in range(n):
            d = row[j] - m
            if d < -15.0:
                d = -15.0
            elif d > 15.0:
                d = 15.0
            ev = _exp(d)
            exps[j] = ev
            s += ev
        inv_s = 1.0 / (s or 1.0)
        for j in range(n):
            exps[j] *= inv_s
        attn.append(exps)
    return attn


# Alias retrocompatível
_atencao_cruzada_6x6 = _atencao_cruzada_10x10


def _pesos_camada(layer_idx: int) -> tuple[float, float, float, float]:
    """Coeficientes determinísticos (seq, skip2, skip5, skip10) por camada."""
    ang = layer_idx * 0.37
    w_seq = 0.50 + 0.08 * math.sin(ang)
    w_s2 = 0.22 + 0.04 * math.cos(ang * 1.3)
    w_s5 = 0.16 + 0.03 * math.sin(ang * 0.7)
    w_s10 = 0.12 + 0.03 * math.cos(ang * 0.5)
    soma = w_seq + w_s2 + w_s5 + w_s10
    return (w_seq / soma, w_s2 / soma, w_s5 / soma, w_s10 / soma)


def _construir_espinha_dorsal_estatica() -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[tuple[str, str, str]]]:
    """Constrói e armazena em cache a espinha dorsal estática do connectoma 10D/P-FIT."""
    global _STATIC_TOPO_CACHE
    if _STATIC_TOPO_CACHE is not None:
        return _STATIC_TOPO_CACHE

    layers: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    edge_keys: set[tuple[str, str, str]] = set()

    def _add_edge(src_i: int, dst_i: int, kind: str, stride: int, bundle: str = "") -> None:
        a, b = f"L{src_i:03d}", f"L{dst_i:03d}"
        k = (a, b, kind)
        if k not in edge_keys:
            edge_keys.add(k)
            item: dict[str, Any] = {"from": a, "to": b, "kind": kind, "stride": stride}
            if bundle:
                item["bundle"] = bundle
            edges.append(item)

    for blk in MACRO_BLOCKS:
        b_len = int(blk["end"]) - int(blk["start"]) + 1
        roles = blk["roles"]
        for offset in range(b_len):
            role = roles[offset % len(roles)] if offset < len(roles) else f"{roles[offset % len(roles)]}_{offset // len(roles) + 1}"
            idx = int(blk["start"]) + offset
            lid = f"L{idx:03d}"
            hemisferio = "Esquerdo (Analítico)" if (idx % 2 == 1) else "Direito (Holístico)"
            eh_hub = idx in RICH_CLUB_HUBS
            cx, cy, cz, cw = _coordenadas_4d(idx)
            layers.append({
                "index": idx,
                "id": lid,
                "block_id": blk["id"],
                "block_name": blk["name"],
                "brain_area": blk["area"],
                "hemisphere": hemisferio,
                "coords_4d": {"x": cx, "y": cy, "z": cz, "w": cw},
                "is_rich_club_hub": eh_hub,
                "role": role,
                "label": f"{lid} • {role}",
                "color": blk["color"],
            })
            # 1. Entrelaçamento multi-escala em 6 escalas (strides 1, 2, 5, 10, 16, 32)
            for stride, kind in (
                (1, "seq"),
                (2, "interlace_short"),
                (5, "interlace_mid"),
                (10, "interlace_long"),
                (16, "interlace_deep"),
                (32, "interlace_hyper"),
            ):
                src = idx - stride
                if src >= 1:
                    _add_edge(src, idx, kind, stride)

    # 2. Corpo Caloso: acoplamento inter-hemisférico (128 pontes ímpares <-> pares adjacentes)
    for idx in range(1, TOTAL_LAYERS, 2):
        _add_edge(idx, idx + 1, "corpus_callosum", 1)

    # 3. Trato Frontoparietal P-FIT (48 vias expressas em 4 fascículos: SLF, Arcuate, IFOF, Cingulum)
    for src, dst in PFIT_TRACTS:
        _add_edge(src, dst, "pfit_frontoparietal", dst - src, bundle=PFIT_TRACT_BUNDLE.get((src, dst), "SLF"))

    # 4. Rich-Club Global Workspace (16 hubs interligados em rede Small-World = 120 sinapses)
    for hi in range(len(RICH_CLUB_HUBS)):
        for hj in range(hi + 1, len(RICH_CLUB_HUBS)):
            _add_edge(RICH_CLUB_HUBS[hi], RICH_CLUB_HUBS[hj], "rich_club_workspace", RICH_CLUB_HUBS[hj] - RICH_CLUB_HUBS[hi])

    # 5. Codificação Preditiva Top-Down (18 retornos recorrentes hipocampais / ACC)
    for src, dst in RECURRENT_TRACTS:
        _add_edge(src, dst, "top_down_recurrent", src - dst)

    # 6. Ligações Multidimensionais Profundas (120 hiper-pontes cross-layer × cross-dimension 10D)
    for src_l, _d_src, dst_l, _d_dst in DEEP_MULTIDIM_BRIDGES:
        _add_edge(src_l, dst_l, "deep_multidim_bridge", abs(dst_l - src_l))

    # 7. Arestas do Tesseracto 4D Completo (192 pontes do Hiperplano W: W0<->W1<->W2<->W3)
    for i_w in range(1, 193):
        _add_edge(i_w, i_w + 64, "tesseract_4d_edge", 64)

    # 8. Tratos Omnidirecionais de Neuroplasticidade & Evolução (48 tratos B10 <-> TODOS os outros 15 blocos)
    _alvos_b10 = [
        6, 14, 20, 26, 34, 40, 46, 54, 60, 66, 74, 80,
        86, 94, 100, 106, 114, 120, 126, 134, 140, 146, 154, 160,
        166, 174, 180, 210, 230, 252, 264, 284, 304, 316, 336, 356,
        368, 388, 408, 420, 440, 460, 472, 484, 496, 504, 508, 512,
    ]
    for idx_n, alvo_l in enumerate(_alvos_b10):
        origem_b10 = 289 + (idx_n % 32)
        _add_edge(origem_b10, alvo_l, "neuroplasticity_master_tract", abs(alvo_l - origem_b10))

    _STATIC_TOPO_CACHE = (layers, edges, edge_keys)
    return _STATIC_TOPO_CACHE


def descrever_topologia_100_camadas() -> dict[str, Any]:
    """
    Retorna a topologia completa do Connectoma Decadimensional (10D) de 256 Camadas:
      - 65.536 sinapses inter-camadas (256×256) e 3.932.160 micro-sinapses tensoriais 10D
      - 48 tratos Frontoparietais P-FIT mielinizados em 4 fascículos (SLF, Arcuate, IFOF, Cingulum)
      - 120 Hiper-Pontes Multidimensionais 10D (D0..D9)
      - 192 arestas do Tesseracto 4D + 128 Corpo Caloso + 120 Rich-Club + 48 Neuroplasticidade B10
    """
    static_layers, static_edges, static_keys = _construir_espinha_dorsal_estatica()
    edges = list(static_edges)
    edge_keys = set(static_keys)

    # Pontes Associativas Dinâmicas derivadas do grafo de links da Wikipedia
    estado_salvo = _carregar_estado()
    for br in estado_salvo.get("wiki_associative_bridges", []):
        if isinstance(br, dict):
            s_i = int(br.get("from_idx", 0))
            d_i = int(br.get("to_idx", 0))
            if 1 <= s_i <= TOTAL_LAYERS and 1 <= d_i <= TOTAL_LAYERS and s_i != d_i:
                a, b = f"L{s_i:03d}", f"L{d_i:03d}"
                k = (a, b, "wiki_associative_bridge")
                if k not in edge_keys:
                    edge_keys.add(k)
                    edges.append({"from": a, "to": b, "kind": "wiki_associative_bridge", "stride": abs(d_i - s_i)})

    contagem_tipos: dict[str, int] = {}
    for e in edges:
        k = str(e["kind"])
        contagem_tipos[k] = contagem_tipos.get(k, 0) + 1

    # Conectividade Máxima Completa 256×256 = 65.536 sinapses inter-camadas (2^16)
    # e 256×256×60 = 3.932.160 micro-sinapses tensoriais 10D (Decadimensional)
    max_forward_dense = (TOTAL_LAYERS * (TOTAL_LAYERS - 1)) // 2
    max_recurrent_dense = max_forward_dense
    max_self_recurrent = TOTAL_LAYERS
    total_sinapses_max = max_forward_dense + max_recurrent_dense + max_self_recurrent  # 65.536
    total_tensor_synapses_10d = total_sinapses_max * VEC_DIM  # 3.932.160

    contagem_tipos["dense_all_to_all_forward"] = max_forward_dense
    contagem_tipos["dense_all_to_all_recurrent"] = max_recurrent_dense
    contagem_tipos["self_recurrent_memory"] = max_self_recurrent
    contagem_tipos["tensor_10d_micro_synapses"] = total_tensor_synapses_10d
    contagem_tipos["tensor_6d_micro_synapses"] = total_tensor_synapses_10d  # retrocompatibilidade

    return {
        "total_layers": len(static_layers),
        "dimensions_count": len(FLOW_DIMENSIONS),
        "macro_blocks": MACRO_BLOCKS,
        "flow_dimensions": FLOW_DIMENSIONS,
        "pfit_bundles": {k: len(v) for k, v in PFIT_BUNDLES.items()},
        "layers": static_layers,
        "edges": edges,
        "visual_edges_count": len(edges),
        "total_synapses": total_sinapses_max,
        "total_tensor_synapses_10d": total_tensor_synapses_10d,
        "total_tensor_synapses_6d": total_tensor_synapses_10d,  # retrocompatibilidade
        "synapse_breakdown": contagem_tipos,
        "connectome_model": "Cérebro Humano 16D + Hiper-Tesseracto 4D (512 Camadas • 4×4×4×8 • 262.144 Sinapses • 25.165.824 Micro-Sinapses 16D • P-FIT 48 Tratos)",
    }


def _estado_padrao() -> dict[str, Any]:
    return {
        "total_passes": 0,
        "hebbian_bias": [0.0] * TOTAL_LAYERS,
        "bcm_theta": [0.32] * TOTAL_LAYERS,
        "ewc_importance": [0.0] * TOTAL_LAYERS,
        "ewc_anchor": [0.0] * TOTAL_LAYERS,
        "pfit_myelination": {},
        "block_couplings": {},
        "neuromodulators": {"dopamine": 0.85, "acetylcholine": 0.80, "norepinephrine": 0.75},
        "plasticity_gain": 3.5,
        "last_active_blocks": [],
    }


def _carregar_estado(state_path: Path = STATE_FILE) -> dict[str, Any]:
    with _STATE_LOCK:
        if state_path.is_file():
            try:
                d = json.loads(state_path.read_text(encoding="utf-8"))
                if isinstance(d, dict):
                    return d
            except Exception:
                pass
        return _estado_padrao()


def _salvar_estado(estado: dict[str, Any], state_path: Path = STATE_FILE) -> None:
    with _STATE_LOCK:
        try:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = state_path.with_suffix(state_path.suffix + f".tmp.{os.getpid()}")
            tmp_path.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp_path, state_path)
        except OSError:
            pass


def executar_rede_100_camadas(
    texto: str,
    sinais_sensoriais: Optional[dict[str, Any]] = None,
    atualizar_plasticidade: bool = True,
    state_path: Path = STATE_FILE,
) -> dict[str, Any]:
    """
    Executa o ciclo cognitivo completo Decadimensional (10D) de 256 camadas:
      - Fase 1 (Bottom-Up): 256 camadas entrelaçadas + Atenção 10×10 + P-FIT mielinizado (48 tratos / 4 fascículos) + Corpo Caloso + Rich-Club;
      - Fase 2 (Inibição Lateral Talâmica): amplifica blocos de alto sinal e atenua ruído;
      - Fase 3 (Top-Down Predictive Coding + Sincronia P-FIT): refinamento recorrente e coerência dos 4 fascículos P-FIT;
      - Fase 4 (Neuroplasticidade BCM + Homeostase + EWC + Mielinização P-FIT): consolidação adaptativa persistente.
    """
    t0 = time.perf_counter()
    sinais = sinais_sensoriais or {}
    x0 = _codificar_entrada_16d(texto)
    estado = _carregar_estado(state_path)

    bias_list = estado.get("hebbian_bias")
    if not isinstance(bias_list, list) or len(bias_list) != TOTAL_LAYERS:
        bias_list = [0.0] * TOTAL_LAYERS

    bcm_theta = estado.get("bcm_theta")
    if not isinstance(bcm_theta, list) or len(bcm_theta) != TOTAL_LAYERS:
        bcm_theta = [0.32] * TOTAL_LAYERS

    ewc_imp = estado.get("ewc_importance")
    if not isinstance(ewc_imp, list) or len(ewc_imp) != TOTAL_LAYERS:
        ewc_imp = [0.0] * TOTAL_LAYERS

    ewc_anc = estado.get("ewc_anchor")
    if not isinstance(ewc_anc, list) or len(ewc_anc) != TOTAL_LAYERS:
        ewc_anc = [0.0] * TOTAL_LAYERS

    pfit_myel_raw = estado.get("pfit_myelination")
    pfit_myel: dict[str, float] = dict(pfit_myel_raw) if isinstance(pfit_myel_raw, dict) else {}

    neuro_mod = estado.get("neuromodulators")
    if not isinstance(neuro_mod, dict):
        neuro_mod = {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}

    # Atenção Seletiva Talâmica (modulação dinâmica de ganho por macro-bloco B01..B16)
    low_q = (texto or "").lower()
    boost_bloco = {
        "B01": 0.16,
        "B02": 0.40 if sinais.get("threats") else 0.04,
        "B03": 0.28 if (sinais.get("domain_info") or {}).get("domain", "geral") != "geral" else 0.10,
        "B04": 0.30 if any(k in low_q for k in ("calcule", "sequência", "sequencia", "por que", "compare", "lógica", "logica", "estratégia")) else 0.18,
        "B05": 0.48 if sinais.get("wiki_hits") else 0.08,
        "B06": 0.30 if (sinais.get("semantic_hits") or sinais.get("graph_hits")) else 0.07,
        "B07": 0.45 if any(k in low_q for k in ("pesquisa", "profunda", "internet", "online", "web", "dossiê")) else 0.09,
        "B08": 0.28,
        "B09": 0.30,
        "B10": 0.24,
        "B11": 0.62 if any(k in low_q for k in ("4d", "futuro", "cenário", "cenario", "segunda ordem", "terceira ordem", "tesseracto", "espaço")) else 0.30,
        "B12": 0.36,
        "B13": 0.62 if any(k in low_q for k in ("matemática", "matematica", "bhaskara", "equação", "bncc", "cálculo", "derivada", "geometria")) else 0.24,
        "B14": 0.56 if any(k in low_q for k in ("física", "fisica", "gravidade", "mundo", "causa", "clima", "energia")) else 0.24,
        "B15": 0.62 if (sinais.get("threats") or any(k in low_q for k in ("owasp", "segurança", "seguranca", "cve", "evolução"))) else 0.22,
        "B16": 0.40,
    }

    # Carrega o Banco de 341.696 Parâmetros Treináveis float32 (neural_param_bank 16D)
    param_buf = None
    param_bin_path = MEMORY_DIR / "neural_16d_params.bin" if state_path == STATE_FILE else state_path.with_suffix(".params.bin")
    _bank_mod = None
    try:
        skills_dir_s = str(Path(__file__).resolve().parent)
        if skills_dir_s not in sys.path:
            sys.path.insert(0, skills_dir_s)
        import neural_param_bank as _bank_mod  # type: ignore[import-not-found]
        param_buf = _bank_mod.carregar_banco(param_bin_path)
    except Exception:
        param_buf = None
        _bank_mod = None

    # Retroalimentação de acoplamentos STDP inter-blocos (estado JSON + matriz STDP 16×16)
    block_couplings = estado.get("block_couplings")
    if isinstance(block_couplings, dict) and block_couplings:
        for pair_key, weight in block_couplings.items():
            if isinstance(pair_key, str) and "->" in pair_key:
                try:
                    _src_b, dst_b = pair_key.split("->", 1)
                    if dst_b in boost_bloco:
                        boost_bloco[dst_b] = min(0.65, boost_bloco[dst_b] + 0.06 * max(0.0, float(weight)))
                except (ValueError, TypeError):
                    pass
    if param_buf is not None and _bank_mod is not None:
        _off_stdp = _bank_mod.OFF_W_STDP
        for b_idx, _blk_s in enumerate(MACRO_BLOCKS):
            bid_s = _blk_s["id"]
            col_in = sum(param_buf[_off_stdp + r * 16 + b_idx] for r in range(16)) / 16.0
            boost_bloco[bid_s] = min(0.68, boost_bloco[bid_s] + 0.08 * col_in)

    # Mapa rápido camada -> bloco, índice de bloco e tamanho por bloco
    camada_para_bloco: dict[int, dict[str, Any]] = {}
    bloco_para_idx: dict[str, int] = {}
    tamanho_bloco: dict[str, int] = {}
    for _b_pos, _blk in enumerate(MACRO_BLOCKS):
        bloco_para_idx[_blk["id"]] = _b_pos
        tamanho_bloco[_blk["id"]] = max(1, int(_blk["end"]) - int(_blk["start"]) + 1)
        for _idx_b in range(int(_blk["start"]), int(_blk["end"]) + 1):
            camada_para_bloco[_idx_b] = _blk

    # Mapa de entradas expressas P-FIT e Ligações Multidimensionais Profundas por camada destino
    pfit_in: dict[int, list[int]] = {}
    for s, d in PFIT_TRACTS:
        pfit_in.setdefault(d, []).append(s)

    deep_md_in: dict[int, list[tuple[int, int, int]]] = {}
    for src_l, d_src, dst_l, d_dst in DEEP_MULTIDIM_BRIDGES:
        deep_md_in.setdefault(dst_l, []).append((src_l, d_src, d_dst))

    num_dims = len(FLOW_DIMENSIONS)
    ganhos_10d = _calcular_ganhos_6d_por_conteudo(texto, sinais)
    # Modula entrada inicial x0 pelos ganhos especializados de cada dimensão D0..D9
    x0 = [round(x0[d] * (0.75 + ganhos_10d[d // DIM_SLICE]), 5) for d in range(VEC_DIM)]

    estados_h: list[list[float]] = [x0]
    hub_states: list[list[float]] = []
    # Acumulador O(1) de Atenção Densa All-to-All (integra todas as 32.640 sinapses forward + 256 auto-sinapses)
    dense_prefix_sum: list[float] = list(x0)
    energias_camada: list[float] = []
    energias_bloco: dict[str, float] = {b["id"]: 0.0 for b in MACRO_BLOCKS}

    # --- FASE 1: Bottom-Up (256 camadas • 10D • Atenção 10×10 • P-FIT 48 Tratos Mielinizados • Tesseracto 4D) ---
    for i in range(1, TOTAL_LAYERS + 1):
        blk = camada_para_bloco[i]
        w_seq, w_s2, w_s5, w_s10 = _pesos_camada(i)
        h_seq = estados_h[i - 1]
        h_s2 = estados_h[i - 2] if i >= 2 else x0
        h_s5 = estados_h[i - 5] if i >= 5 else x0
        h_s10 = estados_h[i - 10] if i >= 10 else x0
        h_s16 = estados_h[i - 16] if i >= 16 else x0
        h_s32 = estados_h[i - 32] if i >= 32 else x0
        h_tess_w = estados_h[i - 64] if i > 64 else x0
        inv_i = 1.0 / float(i)

        h_caloso = estados_h[i - 1] if (i % 2 == 0 and i >= 2) else x0
        pfit_srcs = pfit_in.get(i, [])
        eh_hub = i in RICH_CLUB_HUBS

        b_hebb = float(bias_list[i - 1])
        b_sens = boost_bloco.get(blk["id"], 0.1)
        gate = _sigmoid(0.38 + b_hebb + b_sens)

        rot = i % VEC_DIM
        # Fluxo multidimensional 10D: fatias por dimensão + Atenção Scaled Dot-Product 10×10
        dim_slices = [h_seq[k * DIM_SLICE : (k + 1) * DIM_SLICE] for k in range(num_dims)]
        dim_means = [sum(sl) / DIM_SLICE for sl in dim_slices]
        attn_10x10 = _atencao_cruzada_10x10(dim_slices)
        deep_md_list = deep_md_in.get(i, [])

        # Pesos de roteamento P-FIT ponderados por mielinização adaptativa + alinhamento cosseno
        pfit_weights: list[tuple[int, float]] = []
        pfit_gain = 0.0
        if pfit_srcs:
            n_cur = math.sqrt(sum(v * v for v in h_seq)) or 1.0
            total_pw = 0.0
            mean_myel_in = 0.0
            for s in pfit_srcs:
                hs_src = estados_h[s]
                n_src = math.sqrt(sum(v * v for v in hs_src)) or 1.0
                cos_align = (sum(a * b for a, b in zip(hs_src, h_seq)) / (n_src * n_cur) + 1.0) * 0.5
                myel = float(pfit_myel.get(f"{s}->{i}", 1.0))
                w_tr = max(0.05, myel * (0.45 + 0.55 * cos_align))
                pfit_weights.append((s, w_tr))
                total_pw += w_tr
                mean_myel_in += myel
            if total_pw > 0.0:
                pfit_weights = [(s, w / total_pw) for s, w in pfit_weights]
            mean_myel_in /= len(pfit_srcs)
            pfit_gain = max(0.20, min(0.34, 0.22 + 0.08 * (mean_myel_in - 0.8)))

        # Pré-calcula fluxo cross-dimensional 16×16 usando matriz aprendida por camada + Atenção 16×16
        cross_dim_vals: list[float] = [0.0] * num_dims
        if param_buf is not None and _bank_mod is not None:
            _wc_base = _bank_mod.OFF_W_CROSS + (i - 1) * (num_dims * num_dims)
            for k_d in range(num_dims):
                att_row = attn_10x10[k_d]
                wc_row = _wc_base + k_d * num_dims
                acc_cd = 0.0
                for k in range(num_dims):
                    acc_cd += (0.55 * param_buf[wc_row + k] + 0.45 * att_row[k]) * dim_means[k]
                cross_dim_vals[k_d] = acc_cd
        else:
            for k_d in range(num_dims):
                att_row = attn_10x10[k_d]
                mix_row = _CROSS_DIM_MIX[k_d]
                acc_cd = 0.0
                for k in range(num_dims):
                    acc_cd += (0.55 * mix_row[k] + 0.45 * att_row[k]) * dim_means[k]
                cross_dim_vals[k_d] = acc_cd
        # Pré-calcula broadcast Global Workspace Rich-Club se for hub
        gw_vec: Optional[list[float]] = None
        if eh_hub and hub_states:
            inv_h = 1.0 / float(len(hub_states))
            gw_vec = [sum(hs[d] for hs in hub_states) * inv_h for d in range(VEC_DIM)]

        _tanh = math.tanh
        _u_base = (i - 1) * VEC_DIM
        _off_w_ch = (_bank_mod.OFF_W_CHAN + _u_base) if _bank_mod is not None else 0
        _off_b_ch = (_bank_mod.OFF_B_CHAN + _u_base) if _bank_mod is not None else 0
        h_novo: list[float] = []
        for d in range(VEC_DIM):
            dim_idx = d // DIM_SLICE
            sub_idx = d % DIM_SLICE
            fluxo_cross_dim = cross_dim_vals[dim_idx]
            dense_all_to_all = dense_prefix_sum[d] * inv_i
            comb = (
                0.86 * (
                    w_seq * h_seq[d]
                    + w_s2 * h_s2[(d + 1) % VEC_DIM]
                    + w_s5 * h_s5[(d + rot) % VEC_DIM]
                    + w_s10 * h_s10[(d + 3) % VEC_DIM]
                )
                + 0.07 * h_s16[(d + 4) % VEC_DIM]
                + 0.07 * h_s32[(d + 5) % VEC_DIM]
                + 0.08 * h_caloso[(d + 2) % VEC_DIM]
                + 0.15 * fluxo_cross_dim
                + 0.12 * dense_all_to_all
                + (0.16 * h_tess_w[d] if i > 64 else 0.0)
            )
            if deep_md_list:
                soma_deep = 0.0
                cnt_deep = 0
                for src_l, d_src, d_dst in deep_md_list:
                    if d_dst == dim_idx:
                        val_src = estados_h[src_l][d_src * DIM_SLICE + sub_idx]
                        soma_deep += _tanh(val_src * (1.0 + abs(h_seq[d])))
                        cnt_deep += 1
                if cnt_deep > 0:
                    comb = 0.78 * comb + 0.22 * (soma_deep / cnt_deep)
            if pfit_weights:
                pfit_val = sum(estados_h[s][d] * w_tr for s, w_tr in pfit_weights)
                comb = (1.0 - pfit_gain) * comb + pfit_gain * pfit_val
            if gw_vec is not None:
                comb = 0.82 * comb + 0.18 * gw_vec[d]

            if param_buf is not None:
                comb = comb * param_buf[_off_w_ch + d] + param_buf[_off_b_ch + d] * 0.25

            ativado = _tanh(comb * 1.18 + b_sens * 0.25 + ganhos_10d[dim_idx] * 0.22)
            val = gate * ativado + (1.0 - gate) * h_seq[d]
            h_novo.append(val)

        # Projeção densa treinável 60×60 por macro-bloco (57.600 params) nos 16 hubs Rich-Club
        if eh_hub and param_buf is not None and _bank_mod is not None:
            h_novo = _bank_mod.aplicar_projecao_bloco_60x60(param_buf, bloco_para_idx[blk["id"]], h_novo, blend=0.18)

        # Normalização de camada anti-saturação (preserva especialização D0..D9 em 256 camadas)
        mu_l = sum(h_novo) / VEC_DIM
        h_novo = [
            0.88 * (v - 0.65 * mu_l) + 0.12 * (x0[d] + 1.6 * ganhos_10d[d // DIM_SLICE])
            for d, v in enumerate(h_novo)
        ]
        for d in range(VEC_DIM):
            dense_prefix_sum[d] += h_novo[d]

        estados_h.append(h_novo)
        if eh_hub:
            hub_states.append(h_novo)

        energia = round(math.sqrt(sum(v * v for v in h_novo) / VEC_DIM), 4)
        energias_camada.append(energia)
        energias_bloco[blk["id"]] += energia

    # --- FASE 2: Inibição Lateral Talâmica (destaca os blocos de maior relevância) ---
    for bid in energias_bloco:
        energias_bloco[bid] = round(energias_bloco[bid] / float(max(1, tamanho_bloco.get(bid, 10))) + 0.18 * boost_bloco.get(bid, 0.1), 4)
    media_global = sum(energias_bloco.values()) / max(1, len(energias_bloco))
    for bid, val_b in list(energias_bloco.items()):
        ajustado = val_b + 0.15 * (val_b - media_global)
        energias_bloco[bid] = round(max(0.0, min(1.0, ajustado)), 4)

    # --- FASE 3: Codificação Preditiva Top-Down + Sincronia Real dos 4 Fascículos P-FIT ---
    erros_preditivos: list[float] = []
    for src, dst in RECURRENT_TRACTS:
        h_top = estados_h[src]
        h_bot = estados_h[dst]
        diff = math.sqrt(sum((a - b) ** 2 for a, b in zip(h_top, h_bot)) / VEC_DIM)
        erros_preditivos.append(diff)
        estados_h[dst] = [0.80 * b + 0.20 * a for a, b in zip(h_top, h_bot)]
    erro_preditivo_medio = round(sum(erros_preditivos) / max(1, len(erros_preditivos)), 4)
    convergencia_metacognitiva = round(max(0.0, min(1.0, 1.0 - erro_preditivo_medio * 0.5)), 4)

    # Sincronia real dos 48 tratos P-FIT agrupados por fascículo (SLF, Arcuate, IFOF, Cingulum)
    pfit_tract_coherences: dict[str, float] = {}
    pfit_bundle_coherence: dict[str, float] = {}
    for b_name, pairs in PFIT_BUNDLES.items():
        b_vals: list[float] = []
        for s, d in pairs:
            vs, vd = estados_h[s], estados_h[d]
            ns = math.sqrt(sum(x * x for x in vs)) or 1.0
            nd = math.sqrt(sum(x * x for x in vd)) or 1.0
            coh = (sum(x * y for x, y in zip(vs, vd)) / (ns * nd) + 1.0) * 0.5
            pfit_tract_coherences[f"{s}->{d}"] = coh
            b_vals.append(coh)
        pfit_bundle_coherence[b_name] = round(sum(b_vals) / max(1, len(b_vals)), 4)
    pfit_integration_score = round(
        sum(pfit_bundle_coherence.values()) / max(1, len(pfit_bundle_coherence)),
        4,
    )

    # Coerência inter-hemisférica e Coerência do Tesseracto 4D (Plano W0 vs. Plano W3)
    v_esq = estados_h[TOTAL_LAYERS - 1]
    v_dir = estados_h[TOTAL_LAYERS]
    dot = sum(a * b for a, b in zip(v_esq, v_dir))
    n_e = math.sqrt(sum(a * a for a in v_esq)) or 1.0
    n_d = math.sqrt(sum(b * b for b in v_dir)) or 1.0
    coerencia_hemisferica = round((dot / (n_e * n_d) + 1.0) / 2.0, 4)

    v_w0 = estados_h[64]
    v_w3 = estados_h[TOTAL_LAYERS]
    dot_w = sum(a * b for a, b in zip(v_w0, v_w3))
    nw0 = math.sqrt(sum(a * a for a in v_w0)) or 1.0
    nw3 = math.sqrt(sum(b * b for b in v_w3)) or 1.0
    coerencia_tesseracto_4d = round((dot_w / (nw0 * nw3) + 1.0) / 2.0, 4)

    half_layers = TOTAL_LAYERS / 2.0
    eixos_4d = {
        "axis_x_structural": round(sum(energias_camada[i] for i in range(TOTAL_LAYERS) if _coordenadas_4d(i + 1)[0] >= 2) / half_layers, 4),
        "axis_y_causal_logic": round(sum(energias_camada[i] for i in range(TOTAL_LAYERS) if _coordenadas_4d(i + 1)[1] >= 2) / half_layers, 4),
        "axis_z_temporal_projection": round(sum(energias_camada[i] for i in range(TOTAL_LAYERS) if _coordenadas_4d(i + 1)[2] >= 2) / half_layers, 4),
        "axis_w_metacognitive_hyperplane": round(sum(energias_camada[TOTAL_LAYERS // 2 :]) / half_layers, 4),
    }

    # Métricas do Fluxo Cerebral Completo (16D: D0..D15) sobre o bloco B16 (32 camadas L481..L512)
    h_final = estados_h[TOTAL_LAYERS]
    janela_b16 = estados_h[TOTAL_LAYERS - 31 : TOTAL_LAYERS + 1]
    dim_energies: dict[str, float] = {}
    dim_vecs: list[list[float]] = []
    for k, dcfg in enumerate(FLOW_DIMENSIONS):
        fatia = h_final[k * DIM_SLICE : (k + 1) * DIM_SLICE]
        dim_vecs.append(fatia)
        soma_q = 0.0
        for h_l in janela_b16:
            soma_q += sum(v * v for v in h_l[k * DIM_SLICE : (k + 1) * DIM_SLICE])
        e_base = math.sqrt(soma_q / (DIM_SLICE * len(janela_b16)))
        e_dim = round(min(1.0, e_base * (0.82 + 0.42 * ganhos_10d[k]) + 0.14), 4)
        dim_energies[dcfg["key"]] = e_dim

    # --- Entrelaçamento Quântico-Inspirado 16D (8 Pares de Bell + 4 Clusters GHZ + Grover) ---
    quantum_metrics: dict[str, Any] = {
        "entanglement_entropy": 0.0,
        "phase_coherence": 0.0,
        "quantum_reasoning_gain": 1.0,
        "mean_bell_coherence": 0.0,
    }
    try:
        from quantum_entanglement_engine import entrelacar_estado_16d  # type: ignore[import-not-found]
        q_raw = [dim_energies[str(d["key"])] for d in FLOW_DIMENSIONS]
        q_res = entrelacar_estado_16d(
            q_raw,
            dim_gains_list=ganhos_10d,
            intensidade_grover=0.22,
            persistir=False,
        )
        if q_res.get("ok"):
            q_ents = q_res["entangled_energies"]
            for k, dcfg in enumerate(FLOW_DIMENSIONS):
                if k < len(q_ents):
                    dim_energies[str(dcfg["key"])] = round(0.75 * dim_energies[str(dcfg["key"])] + 0.25 * float(q_ents[k]), 4)
            quantum_metrics = {
                "entanglement_entropy": q_res["entanglement_entropy"],
                "phase_coherence": q_res["phase_coherence"],
                "quantum_reasoning_gain": q_res["quantum_reasoning_gain"],
                "mean_bell_coherence": q_res["mean_bell_coherence"],
            }
    except Exception:
        pass

    pares_sin: list[float] = []
    for a_i in range(num_dims):
        for b_i in range(a_i + 1, num_dims):
            va, vb = dim_vecs[a_i], dim_vecs[b_i]
            na = math.sqrt(sum(x * x for x in va)) or 1.0
            nb = math.sqrt(sum(x * x for x in vb)) or 1.0
            pares_sin.append((sum(x * y for x, y in zip(va, vb)) / (na * nb) + 1.0) / 2.0)
    sinergia_nd = round(sum(pares_sin) / max(1, len(pares_sin)), 4)
    dims_ord = sorted(dim_energies.items(), key=lambda kv: kv[1], reverse=True)
    dim_dominante = dims_ord[0][0]
    dim_secundaria = dims_ord[1][0] if len(dims_ord) > 1 else dim_dominante

    _, _static_edges, _ = _construir_espinha_dorsal_estatica()
    total_sinapses_vivas = TOTAL_LAYERS * TOTAL_LAYERS
    total_micro_sinapses_10d = total_sinapses_vivas * VEC_DIM
    _wiki_br_cnt = len(estado.get("wiki_associative_bridges", [])) if isinstance(estado.get("wiki_associative_bridges"), list) else 0
    visual_edges_count = len(_static_edges) + _wiki_br_cnt

    blocos_ord = sorted(energias_bloco.items(), key=lambda kv: kv[1], reverse=True)
    top_blocos = [b for b, _ in blocos_ord[:3]]

    # --- FASE 4: Neuroplasticidade Avançada Quanticamente Amplificada (BCM + STDP + Homeostase + EWC + P-FIT + SU(2)/Grover) ---
    q_phase_coh = float(quantum_metrics.get("phase_coherence", 0.0))
    q_ent_s = float(quantum_metrics.get("entanglement_entropy", 0.0))
    q_bell_coh = float(quantum_metrics.get("mean_bell_coherence", 0.0))
    quantum_plasticity_multiplier = round(
        max(1.0, min(1.85, 1.0 + 0.38 * q_phase_coh * q_ent_s + 0.14 * q_bell_coh)),
        4,
    )
    if atualizar_plasticidade:
        da_prev = float(neuro_mod.get("dopamine", 0.85))
        ach_prev = float(neuro_mod.get("acetylcholine", 0.80))
        ne_prev = float(neuro_mod.get("norepinephrine", 0.75))
        # Neuromodulação dinâmica real acoplada à coerência de fase quântica:
        # - Dopamina (DA): reforçada por integração P-FIT + sinergia 16D + coerência de Bell
        # - Acetilcolina (ACh): modulada pelo erro preditivo + coerência de fase quântica
        # - Noradrenalina (NE): modulada por saliência/urgência, divergência interdimensional e entropia quântica
        dim_vals_list = list(dim_energies.values())
        dim_spread = (max(dim_vals_list) - min(dim_vals_list)) if dim_vals_list else 0.25
        da = round(max(0.25, min(0.98, da_prev * 0.88 + 0.12 * min(1.0, 0.50 * pfit_integration_score + 0.38 * sinergia_nd + 0.12 * q_bell_coh + 0.10))), 4)
        ach = round(max(0.18, min(0.96, ach_prev * 0.82 + 0.18 * min(1.0, erro_preditivo_medio * 1.40 + 0.22 + 0.12 * q_phase_coh))), 4)
        ne = round(max(0.25, min(0.96, ne_prev * 0.86 + 0.14 * min(1.0, 0.52 + dim_spread * 0.80 + 0.08 * q_ent_s + (0.20 if sinais.get("threats") else 0.0)))), 4)
        p_gain = max(0.5, min(6.0, float(estado.get("plasticity_gain", 3.5))))
        eta_eff = 0.018 * p_gain * quantum_plasticity_multiplier * (0.7 + 0.6 * da) * (0.8 + 0.4 * ach) * (0.85 + 0.30 * ne)
        myel_cap = 3.0 if p_gain >= 2.0 else 2.2

        for i in range(TOTAL_LAYERS):
            act_i = energias_camada[i]
            act_prev = energias_camada[i - 1] if i > 0 else act_i
            th_i = float(bcm_theta[i])
            # Regra BCM (Bienenstock-Cooper-Munro) + acoplamento STDP inter-camadas
            bcm_delta = eta_eff * act_i * (act_i - th_i)
            stdp_delta = 0.35 * eta_eff * (act_i - act_prev) * act_i
            # Consolidação Elástica de Pesos (EWC): protege sinapses importantes contra esquecimento catastrófico
            imp_i = float(ewc_imp[i])
            anc_i = float(ewc_anc[i])
            ewc_pull = -0.03 * imp_i * (float(bias_list[i]) - anc_i)
            novo_b = float(bias_list[i]) * 0.996 + bcm_delta + stdp_delta + ewc_pull
            bias_list[i] = round(max(-0.85, min(0.85, novo_b)), 4)
            # Atualiza limiar deslizante BCM
            bcm_theta[i] = round(max(0.12, min(0.85, th_i * 0.96 + 0.04 * (act_i * act_i + 0.16))), 4)
            # Atualiza importância EWC gradualmente
            ewc_imp[i] = round(min(1.0, imp_i * 0.998 + 0.008 * abs(bcm_delta + stdp_delta) * 10.0), 4)

        # Escalonamento Homeostático Sináptico (mantém média de vieses equilibrada)
        mean_bias = sum(bias_list) / TOTAL_LAYERS
        if abs(mean_bias) > 0.24:
            shift = (mean_bias - (0.24 if mean_bias > 0 else -0.24)) * 0.5
            bias_list = [round(max(-0.85, min(0.85, b - shift)), 4) for b in bias_list]

        # Mielinização adaptativa dependente de atividade + coerência quântica nos 48 tratos P-FIT
        q_myel_boost = 0.012 * q_bell_coh * q_phase_coh
        for tr_key, coh_p in pfit_tract_coherences.items():
            m_old = float(pfit_myel.get(tr_key, 1.0))
            m_new = max(0.5, min(myel_cap, m_old * 0.995 + 0.045 * (coh_p - 0.42) + q_myel_boost))
            pfit_myel[tr_key] = round(m_new, 4)

        estado["plasticity_gain"] = round(p_gain, 3)
        estado["last_quantum_metrics"] = dict(quantum_metrics)
        estado["last_quantum_plasticity_multiplier"] = quantum_plasticity_multiplier

        estado["total_passes"] = int(estado.get("total_passes", 0)) + 1
        estado["hebbian_bias"] = bias_list
        estado["bcm_theta"] = bcm_theta
        estado["ewc_importance"] = ewc_imp
        estado["ewc_anchor"] = ewc_anc
        estado["pfit_myelination"] = pfit_myel
        estado["neuromodulators"] = {"dopamine": round(da, 4), "acetylcholine": ach, "norepinephrine": round(ne, 4)}
        estado["last_active_blocks"] = top_blocos
        estado["last_coherence"] = coerencia_hemisferica
        estado["last_metacognitive_convergence"] = convergencia_metacognitiva
        estado["last_dimension_energies"] = dim_energies
        estado["last_cross_dim_synergy"] = sinergia_nd
        estado["last_dominant_dimension"] = dim_dominante
        estado["last_pfit_integration"] = pfit_integration_score
        _salvar_estado(estado, state_path)

        if param_buf is not None and _bank_mod is not None:
            energias_bloco_list = [energias_bloco.get(b["id"], 0.4) for b in MACRO_BLOCKS]
            _bank_mod.atualizar_parametros_online(
                param_buf,
                estados_h,
                energias_bloco_list,
                eta=eta_eff * 0.35,
                pfit_tracts=PFIT_TRACTS,
                deep_bridges=DEEP_MULTIDIM_BRIDGES,
            )
            _bank_mod.salvar_banco(param_buf, param_bin_path, forcar=(state_path != STATE_FILE))

    pfit_mean_myel = round(
        sum(float(pfit_myel.get(f"{s}->{d}", 1.0)) for s, d in PFIT_TRACTS) / max(1, len(PFIT_TRACTS)),
        4,
    )
    bank_params_n = _bank_mod.TOTAL_BANK_PARAMS if _bank_mod is not None else 0
    scalar_params_n = TOTAL_LAYERS * 4 + len(PFIT_TRACTS) + 3
    trainable_params_total = bank_params_n + scalar_params_n

    return {
        "connectome_model": f"Connectoma Cerebral Humano 16D + Hiper-Tesseracto 4D ({TOTAL_LAYERS} Camadas • 4×4×4×8 • {total_sinapses_vivas:,} Sinapses • {total_micro_sinapses_10d:,} Micro-Sinapses 16D • P-FIT 48 Tratos • {trainable_params_total:,} Parâmetros Treináveis)".replace(",", "."),
        "layers_traversed": TOTAL_LAYERS,
        "dimensions_count": num_dims,
        "trainable_parameters_count": trainable_params_total,
        "interlaced_synapses": total_sinapses_vivas,
        "tensor_16d_micro_synapses": total_micro_sinapses_10d,
        "tensor_10d_micro_synapses": total_micro_sinapses_10d,
        "tensor_6d_micro_synapses": total_micro_sinapses_10d,  # retrocompatibilidade
        "structural_backbone_edges": visual_edges_count,
        "deep_multidim_bridges": len(DEEP_MULTIDIM_BRIDGES),
        "pfit_tracts_count": len(PFIT_TRACTS),
        "pfit_integration_score": pfit_integration_score,
        "pfit_bundle_coherence": pfit_bundle_coherence,
        "pfit_mean_myelination": pfit_mean_myel,
        "predictive_error_mean": erro_preditivo_medio,
        "tesseract_4d_edges": 192,
        "tesseract_4d_geometry": f"4(X) × 4(Y) × 4(Z) × 8(W) = {TOTAL_LAYERS} camadas",
        "tetradimensional_axes": eixos_4d,
        "tesseract_4d_coherence": coerencia_tesseracto_4d,
        "tensor_shape": f"{TOTAL_LAYERS}x{num_dims}x{DIM_SLICE} ({TOTAL_LAYERS * VEC_DIM} unidades)",
        "dimension_energies": dim_energies,
        "dimension_attention_gains": {FLOW_DIMENSIONS[k]["key"]: ganhos_10d[k] for k in range(num_dims)},
        "dominant_dimension": dim_dominante,
        "secondary_dimension": dim_secundaria,
        "cross_dimensional_synergy": sinergia_nd,
        "quantum_entanglement": quantum_metrics,
        "quantum_plasticity_multiplier": quantum_plasticity_multiplier,
        "macro_blocks_energy": energias_bloco,
        "top_active_blocks": top_blocos,
        "mean_activation": round(sum(energias_camada) / TOTAL_LAYERS, 4),
        "hemispheric_coherence": coerencia_hemisferica,
        "metacognitive_convergence": convergencia_metacognitiva,
        "total_passes": int(estado.get("total_passes", 0)),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def consolidar_apice_ewc(state_path: Path = STATE_FILE) -> dict[str, Any]:
    """
    Ancora os pesos sinápticos ótimos atuais em `ewc_anchor` e consolida a importância EWC
    para fixar o ápice de eficiência sem deriva de volta ao estado inicial.
    """
    estado = _carregar_estado(state_path)
    bias = estado.get("hebbian_bias")
    if not isinstance(bias, list) or len(bias) != TOTAL_LAYERS:
        bias = [0.0] * TOTAL_LAYERS
    ewc_imp = estado.get("ewc_importance")
    if not isinstance(ewc_imp, list) or len(ewc_imp) != TOTAL_LAYERS:
        ewc_imp = [0.0] * TOTAL_LAYERS

    estado["ewc_anchor"] = [round(float(b), 4) for b in bias]
    estado["ewc_importance"] = [round(min(1.0, max(0.25, float(imp) * 1.15 + 0.10)), 4) for imp in ewc_imp]
    nm = estado.get("neuromodulators")
    if not isinstance(nm, dict):
        nm = {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}
    nm["dopamine"] = round(min(0.92, float(nm.get("dopamine", 0.5)) + 0.15), 4)
    estado["neuromodulators"] = nm
    estado["peak_consolidated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _salvar_estado(estado, state_path)

    bank_anchored = 0
    try:
        skills_dir_s = str(Path(__file__).resolve().parent)
        if skills_dir_s not in sys.path:
            sys.path.insert(0, skills_dir_s)
        import neural_param_bank as _bm  # type: ignore[import-not-found]
        p_bin = MEMORY_DIR / "neural_16d_params.bin" if state_path == STATE_FILE else state_path.with_suffix(".params.bin")
        p_buf = _bm.carregar_banco(p_bin)
        _bm.ancorar_ewc_banco(p_buf)
        _bm.salvar_banco(p_buf, p_bin)
        bank_anchored = _bm.TOTAL_BANK_PARAMS
    except Exception:
        pass

    return {
        "ok": True,
        "anchored_layers": TOTAL_LAYERS,
        "anchored_bank_parameters": bank_anchored,
        "mean_ewc_importance": round(sum(estado["ewc_importance"]) / TOTAL_LAYERS, 4),
        "dopamine": nm["dopamine"],
    }


_DOMINIO_PARA_CAMADA: dict[str, int] = {
    "computacao": 22,
    "ciberseguranca": 16,
    "matematica": 24,
    "fisica": 23,
    "biologia_saude": 28,
    "quimica": 23,
    "astronomia": 23,
    "historia": 25,
    "geografia": 25,
    "economia": 26,
    "filosofia_psicologia": 29,
    "direito_engenharia": 27,
    "desenvolvimento_cognitivo": 39,
    "neurociencia_conectoma": 49,
}


def aprimorar_ligacoes_com_wikipedia(
    aprender_neurociencia: bool = True,
    state_path: Path = STATE_FILE,
) -> dict[str, Any]:
    """
    Usa a Wikipedia para aprimorar as ligações neurais e criar pontes associativas
    entre as 256 camadas do núcleo decadimensional.
    """
    skills_dir = Path(__file__).resolve().parent
    if str(skills_dir) not in sys.path:
        sys.path.insert(0, str(skills_dir))

    lote_info: dict[str, Any] = {"learned_now": 0}
    try:
        from wikipedia_learner import WIKI_DB, _conectar_db, aprender_lote_wikipedia  # type: ignore[import-not-found]
        if aprender_neurociencia:
            lote_info = aprender_lote_wikipedia(limite=16, expandir_relacionados=True)
    except Exception:
        return {"ok": False, "error": "wikipedia_learner indisponível"}

    pontes: list[dict[str, Any]] = []
    vistos_par: set[tuple[int, int]] = set()
    artigos_por_dom: dict[str, int] = {}

    if WIKI_DB.is_file():
        with _conectar_db(WIKI_DB) as conn:
            rows = conn.execute("SELECT title, domain, related_json FROM wiki_articles").fetchall()
        titulo_para_dom = {str(t).lower(): str(dom) for t, dom, _ in rows}
        for _tit, dom, rel_j in rows:
            dom_s = str(dom)
            artigos_por_dom[dom_s] = artigos_por_dom.get(dom_s, 0) + 1
            src_layer = _DOMINIO_PARA_CAMADA.get(dom_s, 30)
            try:
                rels = json.loads(rel_j)
            except Exception:
                rels = []
            for lk in rels:
                dom_dest = titulo_para_dom.get(str(lk).lower())
                if dom_dest and dom_dest != dom_s:
                    dst_layer = _DOMINIO_PARA_CAMADA.get(dom_dest, 50)
                    par = (min(src_layer, dst_layer), max(src_layer, dst_layer))
                    if par[0] != par[1] and par not in vistos_par:
                        vistos_par.add(par)
                        pontes.append({"from_idx": par[0], "to_idx": par[1], "reason": f"wiki:{dom_s}<->{dom_dest}"})

        doms_ativos = sorted(artigos_por_dom.keys())
        for idx_d, dom_s in enumerate(doms_ativos):
            l_dom = _DOMINIO_PARA_CAMADA.get(dom_s, 22 + (idx_d % 8))
            l_wiki = 41 + (idx_d % 10)
            l_exec = 71 + (idx_d % 10)
            l_super = 231 + (idx_d % 26)
            for a, b, motivo in (
                (l_dom, l_wiki, f"wiki_cortex:{dom_s}"),
                (l_wiki, l_exec, f"wiki_exec:{dom_s}"),
                (l_exec, l_super, f"wiki_super10d:{dom_s}"),
            ):
                if a != b and (a, b) not in vistos_par:
                    vistos_par.add((a, b))
                    pontes.append({"from_idx": a, "to_idx": b, "reason": motivo})

    pontes = pontes[:64]

    estado = _carregar_estado(state_path)
    bias_list = estado.get("hebbian_bias")
    if not isinstance(bias_list, list) or len(bias_list) != TOTAL_LAYERS:
        bias_list = [0.0] * TOTAL_LAYERS
    for br in pontes:
        for idx_l in (br["from_idx"], br["to_idx"]):
            bias_list[idx_l - 1] = round(min(0.5, float(bias_list[idx_l - 1]) + 0.025), 4)

    estado["hebbian_bias"] = bias_list
    estado["wiki_associative_bridges"] = pontes
    _salvar_estado(estado, state_path)

    topo = descrever_topologia_100_camadas()
    return {
        "ok": True,
        "neuro_articles_learned_now": int(lote_info.get("learned_now", 0)),
        "wiki_bridges_created": len(pontes),
        "total_synapses_now": topo["total_synapses"],
        "total_tensor_synapses_10d": topo["total_tensor_synapses_10d"],
        "total_tensor_synapses_6d": topo["total_tensor_synapses_6d"],
        "synapse_breakdown": topo["synapse_breakdown"],
    }


def self_test() -> bool:
    """Valida Connectoma Cerebral Humano 16D + Tesseracto 4D + P-FIT (48 tratos / 4 fascículos)."""
    import tempfile
    topo = descrever_topologia_100_camadas()
    assert topo["total_layers"] == 512
    assert topo["dimensions_count"] == 16
    assert topo["total_synapses"] == 262144
    assert topo["total_tensor_synapses_10d"] == 25165824
    assert topo["total_tensor_synapses_6d"] == 25165824
    sb = topo["synapse_breakdown"]
    assert sb["tesseract_4d_edge"] == 192
    assert sb["deep_multidim_bridge"] == 160
    assert sb["pfit_frontoparietal"] == 48
    assert sb["rich_club_workspace"] == 120
    assert sb["neuroplasticity_master_tract"] == 48
    assert len(PFIT_BUNDLES) == 4
    with tempfile.TemporaryDirectory() as td:
        st_file = Path(td) / "neural_256_16d_test.json"
        res = executar_rede_100_camadas(
            "analise as consequências futuras da computação quântica com memória episódica, imaginação e voz",
            state_path=st_file,
        )
        assert res["layers_traversed"] == 512
        assert res["dimensions_count"] == 16
        assert res["interlaced_synapses"] == 262144
        assert res["tensor_16d_micro_synapses"] == 25165824
        assert res["trainable_parameters_count"] == 532211
        assert res["tesseract_4d_edges"] == 192
        assert res["pfit_tracts_count"] == 48
        assert len(res["pfit_bundle_coherence"]) == 4
        assert 0.0 <= res["pfit_integration_score"] <= 1.0
        assert 0.5 <= res["pfit_mean_myelination"] <= 3.0
        assert len(res["dimension_energies"]) == 16
        assert len(res["tetradimensional_axes"]) == 4
        assert 0.0 <= res["tesseract_4d_coherence"] <= 1.0
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Connectoma Neural Decadimensional (10D) de 256 Camadas da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para atravessar as 256 camadas 10D.")
    parser.add_argument("--topology", action="store_true", help="Exibe topologia resumida do connectoma.")
    parser.add_argument("--wiki-upgrade", action="store_true", help="Usa a Wikipedia para criar e reforçar sinapses associativas.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("interlaced_neural_core self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.wiki_upgrade:
        print(json.dumps(aprimorar_ligacoes_com_wikipedia(aprender_neurociencia=True), ensure_ascii=False, indent=2))
        return 0
    if args.topology:
        t = descrever_topologia_100_camadas()
        print(json.dumps({
            "connectome_model": t["connectome_model"],
            "dimensions_count": t["dimensions_count"],
            "total_layers": t["total_layers"],
            "total_synapses": t["total_synapses"],
            "total_tensor_synapses_10d": t["total_tensor_synapses_10d"],
            "pfit_bundles": t["pfit_bundles"],
            "synapse_breakdown": t["synapse_breakdown"],
        }, ensure_ascii=False, indent=2))
        return 0
    q = " ".join(args.query).strip() or "ONIX connectoma decadimensional 10D P-FIT"
    print(json.dumps(executar_rede_100_camadas(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
