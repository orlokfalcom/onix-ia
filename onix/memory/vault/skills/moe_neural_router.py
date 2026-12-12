#!/usr/bin/env python3
"""
ONIX Skill — Roteador Neural Mixture-of-Experts 16×256 (moe_neural_router.py)

Mapeia os 16 Macro-Blocos (B01..B16) do Connectoma de 256 Camadas e 65.536 Sinapses
como especialistas (Mixture-of-Experts / MoE) com seleção Top-K esparsa e
ponderada pela energia real do Fluxo 6D e da Inibição Lateral Talâmica.

Permite ao sistema saber exatamente quais especialistas (Matemática/BNCC,
Lógica Formal, Cyber-Imune, Modelo de Mundo, Deep Research, Wikipedia,
Neuroplasticidade B10 ou Superinteligência 6D) devem ser acionados para cada
entrada do usuário.

100% Python stdlib, zero dependências externas.

Uso CLI:
  python onix/skills/moe_neural_router.py "auditoria OWASP e cálculo de entropia"
  python onix/skills/moe_neural_router.py --test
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

_BLOCO_PARA_ESPECIALISTA: dict[str, dict[str, str]] = {
    "B01": {"expert": "percepcao_sensorial",    "skill": "offline_brain"},
    "B02": {"expert": "seguranca_imunidade",    "skill": "cyber_shield"},
    "B03": {"expert": "semantica_dominios",     "skill": "cognitive_router"},
    "B04": {"expert": "logica_system2",         "skill": "formal_logic_engine"},
    "B05": {"expert": "enciclopedia_wiki",      "skill": "wikipedia_learner"},
    "B06": {"expert": "fusao_rag_memoria",      "skill": "semantic_memory"},
    "B07": {"expert": "deep_research_web",      "skill": "web_deep_researcher"},
    "B08": {"expert": "cortex_executivo",       "skill": "neural_pipeline"},
    "B09": {"expert": "metacognicao_confianca", "skill": "hyper_6d_synthesizer"},
    "B10": {"expert": "neuroplasticidade_hub",  "skill": "neuroplasticity_hub"},
    "B11": {"expert": "espacotempo_4d",         "skill": "tesseract_4d_simulator"},
    "B12": {"expert": "unificacao_hiperplano",  "skill": "formal_logic_engine"},
    "B13": {"expert": "matematica_bncc",        "skill": "bncc_math_analyzer"},
    "B14": {"expert": "modelo_mundo_rlhf",      "skill": "world_model_cognition"},
    "B15": {"expert": "cyber_cross_ia",         "skill": "threat_intel_defense"},
    "B16": {"expert": "superinteligencia_6d",   "skill": "hyper_6d_synthesizer"},
}


def rotear_especialistas_moe(
    texto: str,
    sinais_sensoriais: Optional[dict[str, Any]] = None,
    top_k: int = 4,
    telemetry: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """
    Seleciona os Top-K especialistas MoE dentre os 16 Macro-Blocos (B01..B16)
    usando as energias pós-inibição lateral do connectoma 256 camadas.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import MACRO_BLOCKS, executar_rede_100_camadas  # type: ignore[import-not-found]

    tel = telemetry if telemetry is not None else executar_rede_100_camadas(
        texto, sinais_sensoriais=sinais_sensoriais, atualizar_plasticidade=False
    )
    energias_bloco: dict[str, float] = tel.get("macro_blocks_energy", {})
    mapa_blk = {b["id"]: b for b in MACRO_BLOCKS}

    candidatos: list[dict[str, Any]] = []
    for bid, energia in energias_bloco.items():
        esp = _BLOCO_PARA_ESPECIALISTA.get(bid, {"expert": "geral", "skill": "offline_brain"})
        blk_info = mapa_blk.get(bid, {})
        candidatos.append({
            "block_id": bid,
            "block_name": blk_info.get("name", bid),
            "area": blk_info.get("area", ""),
            "expert": esp["expert"],
            "skill": esp["skill"],
            "energy": round(float(energia), 4),
        })

    candidatos.sort(key=lambda x: x["energy"], reverse=True)
    k = max(1, min(len(candidatos), int(top_k)))
    selecionados = candidatos[:k]
    soma_e = sum(c["energy"] for c in selecionados) or 1.0
    for c in selecionados:
        c["gating_weight"] = round(c["energy"] / soma_e, 4)

    return {
        "ok": True,
        "layers_used": tel.get("layers_traversed", 256),
        "synapses_used": tel.get("interlaced_synapses", 65536),
        "dominant_dimension": tel.get("dominant_dimension", "semantica"),
        "secondary_dimension": tel.get("secondary_dimension", "metacognitiva"),
        "top_k": k,
        "selected_experts": selecionados,
        "recommended_skills": list(dict.fromkeys(c["skill"] for c in selecionados)),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida roteamento MoE Top-K sobre os 16 Macro-Blocos (256 camadas)."""
    r1 = rotear_especialistas_moe("auditoria owasp seguranca cve e protecao", top_k=4)
    assert r1["ok"] is True
    assert r1["layers_used"] == 512
    assert r1["synapses_used"] == 262144
    assert len(r1["selected_experts"]) == 4
    soma_w = sum(e["gating_weight"] for e in r1["selected_experts"])
    assert 0.98 <= soma_w <= 1.02

    r2 = rotear_especialistas_moe("calcule bhaskara matematica bncc geometria", top_k=3)
    assert len(r2["selected_experts"]) == 3
    assert len(r2["recommended_skills"]) >= 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador Neural Mixture-of-Experts 16×256 da ONIX.")
    parser.add_argument("query", nargs="*", help="Consulta para rotear entre os 16 especialistas.")
    parser.add_argument("--top-k", type=int, default=4, help="Número de especialistas Top-K.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("moe_neural_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.query).strip() or "arquitetura de segurança e raciocínio lógico"
    print(json.dumps(rotear_especialistas_moe(q, top_k=args.top_k), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
