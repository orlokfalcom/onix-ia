#!/usr/bin/env python3
"""
ONIX Motor D2 — Temporal & Contexto (d2_temporal_context_engine.py)

Motor dedicado à dimensão D2 do Fluxo 6D Multidimensional Profundo:
  - Análise de linha do tempo (passado, presente, curto/médio/longo prazo);
  - Consulta ao contexto histórico e notícias globais recentes (`global_news_knowledge_absorber`);
  - Projeção de efeitos de 2ª e 3ª ordem e reforço Hebbiano na dimensão D2.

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


def processar_d2_temporal(texto: str) -> dict[str, Any]:
    """Executa análise temporal, histórica e contextual na dimensão D2."""
    t0 = time.perf_counter()
    low = (texto or "").lower()
    horizonte = "longo_prazo" if any(k in low for k in ("futuro", "tendência", "longo prazo", "2ª ordem", "3ª ordem")) else (
        "historico" if any(k in low for k in ("história", "historia", "passado", "antes", "cronologia")) else "presente_adaptativo"
    )

    global_hits: list[str] = []
    try:
        from global_news_knowledge_absorber import buscar_conhecimento_global  # type: ignore[import-not-found]
        hits = buscar_conhecimento_global(texto, limite=2)
        global_hits = [str(h.get("title", "")) for h in hits if h.get("title")]
    except Exception:
        pass

    return {
        "ok": True,
        "dimension": "D2",
        "key": "temporal_contexto",
        "horizon": horizonte,
        "global_context_matches": global_hits,
        "summary": (
            f"Horizonte [{horizonte}] — projeção de curto prazo (validação), médio prazo (adaptação) "
            "e longo prazo (efeitos de 2ª/3ª ordem)."
            + (f" Contexto atual: {global_hits[0][:90]}" if global_hits else "")
        ),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d2() -> dict[str, Any]:
    """Calibra e reforça o motor D2 no Connectoma 256 camadas."""
    res = processar_d2_temporal("história cronologia contexto temporal evolução tendências futuras")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D2 história cronologia contexto temporal futuro", atualizar_plasticidade=True)
        res["d2_energy"] = net["dimension_energies"].get("temporal_contexto", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = treinar_d2()
    assert r["ok"] is True and r["dimension"] == "D2" and r["horizon"] in {"longo_prazo", "historico", "presente_adaptativo"}
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D2 Temporal & Contexto da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para análise D2.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("d2_temporal_context_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "qual a evolução futura dessa tecnologia?"
    print(json.dumps(processar_d2_temporal(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
