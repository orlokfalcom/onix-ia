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
    r"\b(an[aá]lise\s*6d|fluxo\s*6d|6\s*dimens[oõ]es|multidimensional|sintetize\s+em\s+6d|vis[aã]o\s+6d|s[ií]ntese\s+6d)\b",
    re.IGNORECASE,
)


def _analisar_dimensao(dim_key: str, prompt: str, sinais: dict[str, Any]) -> str:
    """Delega cada dimensão (D0..D5) para seu motor dedicado, com fallback local seguro."""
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
        from d5_metacognition_creative_engine import processar_d5_metacognicao  # type: ignore[import-not-found]
        return str(processar_d5_metacognicao(p_limpo)["summary"])
    except Exception:
        return f"Análise multidimensional na dimensão '{dim_key}' para '{p_limpo[:80]}'."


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
            "energy": round(energia, 4),
            "attention_gain": round(ganho, 4),
            "insight": _analisar_dimensao(key, prompt, sinais),
        })

    dimensoes_ord = sorted(dimensoes_saida, key=lambda x: x["energy"], reverse=True)
    return {
        "ok": True,
        "prompt": prompt,
        "connectome_layers": tel["layers_traversed"],
        "interlaced_synapses": tel["interlaced_synapses"],
        "tensor_6d_micro_synapses": tel.get("tensor_6d_micro_synapses", 2359296),
        "dominant_dimension": tel["dominant_dimension"],
        "secondary_dimension": tel["secondary_dimension"],
        "cross_dimensional_synergy": tel["cross_dimensional_synergy"],
        "tesseract_4d_coherence": tel["tesseract_4d_coherence"],
        "top_active_blocks": tel["top_active_blocks"],
        "dimensions_ranked": dimensoes_ord,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def formatar_sintese_6d(res: dict[str, Any]) -> str:
    """Formata a síntese 6D em markdown limpo e direto para o usuário."""
    linhas = [
        f"**Síntese 6D Multidimensional Profunda** ({res['connectome_layers']} camadas • "
        f"{res['interlaced_synapses']:,} sinapses • {res['tensor_6d_micro_synapses']:,} micro-sinapses 6D)".replace(",", "."),
        f"- **Dimensão dominante:** `{res['dominant_dimension']}` | **Secundária:** `{res['secondary_dimension']}` "
        f"| **Sinergia 6D:** `{res['cross_dimensional_synergy']:.2%}` | **Coerência 4D:** `{res['tesseract_4d_coherence']:.2%}`",
        "",
    ]
    for d in res["dimensions_ranked"]:
        linhas.append(f"- **{d['id']} {d['name']}** (`energia={d['energy']:.2f}`, `atenção={d['attention_gain']:.2f}`): {d['insight']}")
    return "\n".join(linhas)


def responder_sintese_6d_se_aplicavel(prompt: str, sinais_sensoriais: Optional[dict[str, Any]] = None) -> Optional[str]:
    """Ativa resposta completa de Síntese 6D quando o usuário pede análise multidimensional/6D."""
    if not _TRIGGER_6D_RE.search(prompt or ""):
        return None
    res = sintetizar_6d(prompt, sinais_sensoriais=sinais_sensoriais)
    return formatar_sintese_6d(res)


def self_test() -> bool:
    """Valida a síntese 6D sobre o connectoma 256 camadas / 65.536 sinapses."""
    res = sintetizar_6d("análise 6d sobre segurança OWASP, lógica causal e futuro da IA local")
    assert res["ok"] is True
    assert res["connectome_layers"] == 256
    assert res["interlaced_synapses"] == 65536
    assert len(res["dimensions_ranked"]) == 6
    txt = responder_sintese_6d_se_aplicavel("faça uma análise 6d de energia renovável e física")
    assert txt is not None and "Síntese 6D" in txt and "D4" in txt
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
