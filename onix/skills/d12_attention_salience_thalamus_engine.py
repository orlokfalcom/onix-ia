#!/usr/bin/env python3
"""
ONIX Motor D12 — Atenção Seletiva, Saliência & Vigília (d12_attention_salience_thalamus_engine.py)

Simula o Tálamo, Rede de Saliência & Formação Reticular na dimensão D12 do Connectoma 16D:
  - Filtragem de ruído, foco seletivo e priorização de termos de maior saliência;
  - Detecção de urgência, novidade e alternância de contexto atencional;
  - Controle de nível de vigília/alerta do sistema.

100% Python stdlib, zero dependências externas.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

_URGENT_CUES = ("urgente", "crítico", "critico", "agora", "imediato", "prioridade", "foco", "atenção", "alerta")


def processar_d12_atencao_saliencia(texto: str) -> dict[str, Any]:
    """Extrai termos salientes e calibra o foco atencional talâmico na dimensão D12."""
    t0 = time.perf_counter()
    p = (texto or "").strip()
    low = p.lower()
    tokens = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9]{4,}", low)]
    unicos = list(dict.fromkeys(tokens))[:6]
    urgente = any(k in low for k in _URGENT_CUES)
    vigilia = "ALTA (foco prioritário)" if urgente else "SUSTENTADA (filtro seletivo)"
    return {
        "ok": True,
        "dimension": "D12",
        "key": "atencao_saliencia",
        "brain_region": "Tálamo, Rede de Saliência & Formação Reticular",
        "salient_tokens": unicos,
        "vigilance_level": vigilia,
        "summary": f"Atenção & Saliência (Tálamo): vigília {vigilia}; foco nos termos {unicos[:4]}.",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d12() -> dict[str, Any]:
    res = processar_d12_atencao_saliencia("prioridade urgente: mantenha foco seletivo e filtre o ruído")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D12 atenção seletiva saliência foco vigília tálamo prioridade", atualizar_plasticidade=True)
        res["d12_energy"] = net["dimension_energies"].get("atencao_saliencia", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = processar_d12_atencao_saliencia("alerta crítico de foco seletivo imediato")
    assert r["ok"] is True and r["dimension"] == "D12" and "ALTA" in r["vigilance_level"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D12 Atenção Seletiva, Saliência & Vigília da ONIX.")
    parser.add_argument("query", nargs="*")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        print("d12_attention_salience_thalamus_engine self_test:", "OK" if self_test() else "FALHA")
        return 0
    print(json.dumps(processar_d12_atencao_saliencia(" ".join(args.query) or "foco atencional"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
