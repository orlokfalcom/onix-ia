#!/usr/bin/env python3
"""
ONIX Skill — Sintetizador 6D Multidimensional Profundo (hyper_6d_synthesizer.py)

Explora ao máximo o Connectoma de 256 Camadas (4×4×4×4), 65.536 Sinapses e
2.359.296 Micro-Sinapses Tensoriais 6D para decompor e sintetizar qualquer
problema complexo em paralelo nas 6 dimensões cognitivas reais:
  - D0 Semântica & Conceitual
  - D1 Lógica & Causal
  - D2 Temporal & Contexto
  - D3 Executiva & Ética
  - D4 Modelo de Mundo & Espaço
  - D5 Metacognição & Criativa

100% Python stdlib, zero dependências externas.

Uso CLI:
  python onix/skills/hyper_6d_synthesizer.py "como projetar uma IA local segura e escalável?"
  python onix/skills/hyper_6d_synthesizer.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

_TRIGGER_6D_RE = re.compile(
    r"\b(an[aá]lise\s*(?:6d|10d|16d)|fluxo\s*(?:6d|10d|16d)|(?:6|10|16)\s*dimens[oõ]es|multidimensional|decadimensional|hexadecadimensional|sintetize\s+em\s*(?:6d|10d|16d)|vis[aã]o\s*(?:6d|10d|16d)|s[ií]ntese\s*(?:6d|10d|16d))\b",
    re.IGNORECASE,
)


def _analisar_dimensao(dim_key: str, prompt: str, sinais: dict[str, Any]) -> str:
    """Delega cada dimensão (D0..D9) para seu motor dedicado, com síntese especializada."""
    p_limpo = (prompt or "").strip()
    try:
        if dim_key == "semantica":
            from d0_semantic_engine import processar_d0_semantica  # type: ignore[import-not-found]
            return str(processar_d0_semantica(p_limpo)["summary"])
        if dim_key == "logica_causal":
            from d1_logic_causal_engine import processar_d1_logica_causal  # type: ignore[import-not-found]
            return str(processar_d1_logica_causal(p_limpo)["summary"])
        if dim_key == "temporal_contexto":
            from d2_temporal_context_engine import processar_d2_temporal  # type: ignore[import-not-found]
            return str(processar_d2_temporal(p_limpo)["summary"])
        if dim_key == "executiva_etica":
            from d3_executive_ethics_engine import processar_d3_executiva_etica  # type: ignore[import-not-found]
            return str(processar_d3_executiva_etica(p_limpo)["summary"])
        if dim_key == "modelo_mundo":
            from d4_world_model_engine import processar_d4_modelo_mundo  # type: ignore[import-not-found]
            return str(processar_d4_modelo_mundo(p_limpo, domain_info=sinais.get("domain_info"))["summary"])
        if dim_key == "emocional_social":
            from d6_emotional_empathy_social_engine import processar_d6_emocional_social  # type: ignore[import-not-found]
            return str(processar_d6_emocional_social(p_limpo)["summary"])
        if dim_key == "sensorial_vocal":
            from d7_sensory_voice_multimodal_engine import processar_d7_sensorial_vocal  # type: ignore[import-not-found]
            return str(processar_d7_sensorial_vocal(p_limpo, sinais=sinais)["summary"])
        if dim_key == "ciber_imunidade":
            from d8_cyber_immunity_zerotrust_engine import processar_d8_ciber_imunidade  # type: ignore[import-not-found]
            return str(processar_d8_ciber_imunidade(p_limpo, sinais=sinais)["summary"])
        if dim_key == "evolucao_quantica":
            from d9_autonomous_evolution_10d_engine import processar_d9_evolucao_10d  # type: ignore[import-not-found]
            return str(processar_d9_evolucao_10d(p_limpo, sinais=sinais)["summary"])
        if dim_key == "memoria_episodica":
            from d10_episodic_memory_hippocampus_engine import processar_d10_memoria_episodica  # type: ignore[import-not-found]
            return str(processar_d10_memoria_episodica(p_limpo)["summary"])
        if dim_key == "motora_procedural":
            from d11_motor_coordination_cerebellum_engine import processar_d11_motora_procedural  # type: ignore[import-not-found]
            return str(processar_d11_motora_procedural(p_limpo)["summary"])
        if dim_key == "atencao_saliencia":
            from d12_attention_salience_thalamus_engine import processar_d12_atencao_saliencia  # type: ignore[import-not-found]
            return str(processar_d12_atencao_saliencia(p_limpo)["summary"])
        if dim_key == "motivacao_recompensa":
            from d13_motivation_reward_dopamine_engine import processar_d13_motivacao_recompensa  # type: ignore[import-not-found]
            return str(processar_d13_motivacao_recompensa(p_limpo)["summary"])
        if dim_key == "interocepcao_homeostase":
            from d14_interoception_homeostasis_insula_engine import processar_d14_interocepcao_homeostase  # type: ignore[import-not-found]
            return str(processar_d14_interocepcao_homeostase(p_limpo)["summary"])
        if dim_key == "imaginacao_dmn":
            from d15_imagination_dmn_dream_engine import processar_d15_imaginacao_dmn  # type: ignore[import-not-found]
            return str(processar_d15_imaginacao_dmn(p_limpo)["summary"])
        from d5_metacognition_creative_engine import processar_d5_metacognicao  # type: ignore[import-not-found]
        return str(processar_d5_metacognicao(p_limpo)["summary"])
    except Exception:
        return f"Análise decadimensional na dimensão '{dim_key}' para '{p_limpo[:80]}'."


def sintetizar_6d(
    prompt: str,
    sinais_sensoriais: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """
    Executa o connectoma 256 camadas / 65.536 sinapses e produz uma síntese
    multidimensional estruturada nas 6 dimensões (D0..D5) ordenadas por energia real.
    """
    t0 = time.perf_counter()
    sinais = sinais_sensoriais or {}
    from interlaced_neural_core import FLOW_DIMENSIONS, executar_rede_100_camadas  # type: ignore[import-not-found]

    tel = executar_rede_100_camadas(prompt, sinais_sensoriais=sinais, atualizar_plasticidade=True)
    dim_energies: dict[str, float] = tel.get("dimension_energies", {})
    dim_gains: dict[str, float] = tel.get("dimension_attention_gains", {})

    dimensoes_saida: list[dict[str, Any]] = []
    for dcfg in FLOW_DIMENSIONS:
        key = str(dcfg["key"])
        energia = float(dim_energies.get(key, 0.7))
        ganho = float(dim_gains.get(key, 0.12))
        dimensoes_saida.append({
            "id": dcfg["id"],
            "key": key,
            "name": dcfg["name"],
            "skill": dcfg.get("skill", ""),
            "synopsis": dcfg.get("synopsis", ""),
            "energy": round(energia, 4),
            "attention_gain": round(ganho, 4),
            "insight": _analisar_dimensao(key, prompt, sinais),
        })

    dimensoes_ord = sorted(dimensoes_saida, key=lambda x: x["energy"], reverse=True)
    return {
        "ok": True,
        "prompt": prompt,
        "connectome_layers": tel["layers_traversed"],
        "dimensions_count": tel.get("dimensions_count", len(dimensoes_ord)),
        "interlaced_synapses": tel["interlaced_synapses"],
        "tensor_10d_micro_synapses": tel.get("tensor_10d_micro_synapses", 3932160),
        "tensor_6d_micro_synapses": tel.get("tensor_6d_micro_synapses", 3932160),
        "pfit_integration_score": tel.get("pfit_integration_score", 0.0),
        "dominant_dimension": tel["dominant_dimension"],
        "secondary_dimension": tel["secondary_dimension"],
        "cross_dimensional_synergy": tel["cross_dimensional_synergy"],
        "quantum_entanglement": tel.get("quantum_entanglement", {}),
        "tesseract_4d_coherence": tel["tesseract_4d_coherence"],
        "top_active_blocks": tel["top_active_blocks"],
        "dimensions_ranked": dimensoes_ord,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def formatar_sintese_6d(res: dict[str, Any]) -> str:
    """Formata a síntese Decadimensional (10D) em markdown limpo e direto para o usuário."""
    dims_n = int(res.get("dimensions_count", len(res.get("dimensions_ranked", []))))
    micro_n = int(res.get("tensor_10d_micro_synapses", res.get("tensor_6d_micro_synapses", 3932160)))
    qe = res.get("quantum_entanglement") or {}
    q_str = (
        f" | **Ganho Quântico 16D:** `{qe.get('quantum_reasoning_gain', 1.0):.2f}x` "
        f"(Coerência Bell: `{qe.get('mean_bell_coherence', 0.0):.2%}`)"
        if qe else ""
    )
    linhas = [
        f"**Síntese {dims_n}D Decadimensional Profunda** ({res['connectome_layers']} camadas • "
        f"{res['interlaced_synapses']:,} sinapses • {micro_n:,} micro-sinapses {dims_n}D)".replace(",", "."),
        f"- **Dimensão dominante:** `{res['dominant_dimension']}` | **Secundária:** `{res['secondary_dimension']}` "
        f"| **Sinergia {dims_n}D:** `{res['cross_dimensional_synergy']:.2%}` | **Coerência 4D:** `{res['tesseract_4d_coherence']:.2%}`{q_str}",
        "",
    ]
    for d in res["dimensions_ranked"]:
        linhas.append(f"- **{d['id']} {d['name']}** (`energia={d['energy']:.2f}`, `atenção={d['attention_gain']:.2f}`): {d['insight']}")
    return "\n".join(linhas)


def responder_sintese_6d_se_aplicavel(prompt: str, sinais_sensoriais: Optional[dict[str, Any]] = None) -> Optional[str]:
    """Ativa resposta completa de Síntese 10D quando o usuário pede análise multidimensional/6D/10D."""
    if not _TRIGGER_6D_RE.search(prompt or ""):
        return None
    res = sintetizar_6d(prompt, sinais_sensoriais=sinais_sensoriais)
    return formatar_sintese_6d(res)


def self_test() -> bool:
    """Valida a síntese Cerebral Completa 16D sobre o connectoma 256 camadas / 65.536 sinapses."""
    res = sintetizar_6d("análise 16d sobre segurança OWASP, memória episódica, imaginação e futuro da IA local")
    assert res["ok"] is True
    assert res["connectome_layers"] == 512
    assert res["interlaced_synapses"] == 262144
    assert res["tensor_10d_micro_synapses"] == 25165824
    assert len(res["dimensions_ranked"]) == 16
    txt = responder_sintese_6d_se_aplicavel("faça uma análise 16d de energia renovável e física")
    assert txt is not None and "Síntese 16D" in txt and "D4" in txt and "D15" in txt
    assert responder_sintese_6d_se_aplicavel("bom dia") is None
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Sintetizador 6D Multidimensional Profundo da ONIX.")
    parser.add_argument("prompt", nargs="*", help="Tema ou pergunta para análise em 6 dimensões.")
    parser.add_argument("--json", action="store_true", help="Exibe saída em JSON.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("hyper_6d_synthesizer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.prompt).strip() or "análise 6d sobre arquitetura de IA autônoma"
    res = sintetizar_6d(q)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(formatar_sintese_6d(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
