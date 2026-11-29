#!/usr/bin/env python3
"""
ONIX Skill — Roteador Mixture-of-Experts (MoE) dos 16 Macro-Blocos (moe_cortex_router.py)

Mapeia as energias reais das 256 camadas (B01..B16) e do Fluxo 6D (D0..D5)
para selecionar os módulos especialistas mais adequados da ONIX e orquestrar
respostas multi-especialista com latência baixa (< 15 ms para roteamento).

100% Python stdlib, zero dependências externas.

Uso CLI:
  python onix/skills/moe_cortex_router.py "auditoria owasp + prova logica"
  python onix/skills/moe_cortex_router.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Optional

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

# Mapeamento dos 16 Macro-Blocos (B01..B16) para skills especialistas reais da ONIX
BLOCK_EXPERT_MAP: dict[str, dict[str, Any]] = {
    "B01": {"expert": "Percepção Sensorial & Linguagem",       "skill": "cognitive_router",       "dim": "D0"},
    "B02": {"expert": "Defesa Zero-Trust & Segurança",        "skill": "threat_intel_defense",   "dim": "D3"},
    "B03": {"expert": "Projeção Semântica & Domínios",        "skill": "semantic_memory",        "dim": "D0"},
    "B04": {"expert": "Raciocínio Lógico Formal (System 2)",  "skill": "formal_logic_engine",    "dim": "D1"},
    "B05": {"expert": "Enciclopédia Local (Wikipedia FTS5)",  "skill": "wikipedia_learner",      "dim": "D0"},
    "B06": {"expert": "Fusão Multi-Memória & GraphRAG",       "skill": "graph_rag",              "dim": "D2"},
    "B07": {"expert": "Exploração Web Deep Research",         "skill": "web_deep_researcher",    "dim": "D0"},
    "B08": {"expert": "Córtex Executivo & Orquestração",      "skill": "neural_pipeline",        "dim": "D3"},
    "B09": {"expert": "Metacognição & Anti-Alucinação",       "skill": "self_reflect",           "dim": "D5"},
    "B10": {"expert": "Neuroplasticidade & Evolução Total",   "skill": "neuroplasticity_hub",    "dim": "D5"},
    "B11": {"expert": "Simulador Espaço-Temporal 4D",         "skill": "tesseract_4d_simulator", "dim": "D2"},
    "B12": {"expert": "Unificação Lógica & Hiperplano W",     "skill": "hyper_6d_synthesizer",   "dim": "D5"},
    "B13": {"expert": "Matemática Universal & BNCC",          "skill": "bncc_math_analyzer",     "dim": "D1"},
    "B14": {"expert": "Modelo de Mundo, Física & RLHF",       "skill": "world_model_cognition",  "dim": "D4"},
    "B15": {"expert": "Cyber Intel & Evolução Cross-IA",      "skill": "ai_cross_evolution",     "dim": "D3"},
    "B16": {"expert": "Síntese 6D & Superinteligência",       "skill": "hyper_6d_synthesizer",   "dim": "D5"},
}


def rotear_especialistas_moe(
    prompt: str,
    sinais_sensoriais: Optional[dict[str, Any]] = None,
    top_k: int = 4,
    atualizar_plasticidade: bool = False,
) -> dict[str, Any]:
    """
    Executa o connectoma 256 camadas (65.536 sinapses) e seleciona os `top_k`
    especialistas MoE combinando energia de bloco (B01..B16) e afinidade lexical real.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]

    sinais = sinais_sensoriais or {}
    tel = executar_rede_100_camadas(
        prompt,
        sinais_sensoriais=sinais,
        atualizar_plasticidade=atualizar_plasticidade,
    )
    energias_bloco: dict[str, float] = tel.get("macro_blocks_energy", {})
    low = (prompt or "").lower()

    # Sinais diretos para desempate fino entre especialistas especializados
    bonus_por_bloco: dict[str, float] = {bid: 0.0 for bid in BLOCK_EXPERT_MAP}
    if any(k in low for k in ("owasp", "cve", "segurança", "seguranca", "invas", "xss", "sqli", "vulnerab", "ast")):
        bonus_por_bloco["B02"] += 0.25
        bonus_por_bloco["B15"] += 0.28
    if any(k in low for k in ("lógica", "logica", "sat", "tautologia", "premissa", "silogismo", "paradoxo", "prova")):
        bonus_por_bloco["B04"] += 0.30
    if any(k in low for k in ("matemática", "matematica", "bhaskara", "equação", "equacao", "derivada", "integral", "bncc", "geometria", "álgebra")):
        bonus_por_bloco["B13"] += 0.32
    if any(k in low for k in ("futuro", "cenário", "cenario", "efeito", "impacto", "simule", "simular", "4d", "tesseracto", "horizonte")):
        bonus_por_bloco["B11"] += 0.30
    if any(k in low for k in ("física", "fisica", "gravidade", "energia", "mundo", "causal", "rlhf", "biologia", "clima")):
        bonus_por_bloco["B14"] += 0.26
    if any(k in low for k in ("6d", "multidimensional", "sintese", "síntese", "crie", "analogia", "estratégia")):
        bonus_por_bloco["B16"] += 0.28
        bonus_por_bloco["B12"] += 0.18
    if any(k in low for k in ("evolu", "neuroplastic", "sinapse", "outras ias", "cross")):
        bonus_por_bloco["B10"] += 0.28
        bonus_por_bloco["B15"] += 0.20

    ranqueados: list[dict[str, Any]] = []
    for bid, meta in BLOCK_EXPERT_MAP.items():
        e_base = float(energias_bloco.get(bid, 0.5))
        score = round(min(1.0, e_base * 0.72 + bonus_por_bloco.get(bid, 0.0)), 4)
        ranqueados.append({
            "block_id": bid,
            "expert": meta["expert"],
            "skill": meta["skill"],
            "dimension": meta["dim"],
            "block_energy": round(e_base, 4),
            "moe_score": score,
        })

    ranqueados.sort(key=lambda item: item["moe_score"], reverse=True)
    k = max(1, min(len(ranqueados), int(top_k)))
    selecionados = ranqueados[:k]

    soma_scores = sum(item["moe_score"] for item in selecionados) or 1.0
    for item in selecionados:
        item["gate_weight"] = round(item["moe_score"] / soma_scores, 4)

    return {
        "ok": True,
        "connectome_layers": tel["layers_traversed"],
        "interlaced_synapses": tel["interlaced_synapses"],
        "dominant_dimension": tel["dominant_dimension"],
        "secondary_dimension": tel["secondary_dimension"],
        "selected_experts": selecionados,
        "recommended_skills": list(dict.fromkeys(item["skill"] for item in selecionados)),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida roteamento MoE sobre os 16 macro-blocos (256 camadas)."""
    r1 = rotear_especialistas_moe("calcule bhaskara e derivada segundo a bncc")
    assert r1["connectome_layers"] == 256
    assert "bncc_math_analyzer" in r1["recommended_skills"]

    r2 = rotear_especialistas_moe("auditoria owasp cve log4shell e protecao de seguranca")
    assert any(s in r2["recommended_skills"] for s in ("threat_intel_defense", "ai_cross_evolution"))

    r3 = rotear_especialistas_moe("simule cenarios futuros em 4d com efeitos de segunda ordem")
    assert "tesseract_4d_simulator" in r3["recommended_skills"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador MoE dos 16 Macro-Blocos da ONIX.")
    parser.add_argument("prompt", nargs="*", help="Entrada para roteamento MoE.")
    parser.add_argument("--top-k", type=int, default=4, help="Número de especialistas selecionados.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("moe_cortex_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.prompt).strip() or "auditoria de segurança OWASP + raciocínio lógico"
    print(json.dumps(rotear_especialistas_moe(q, top_k=args.top_k), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
