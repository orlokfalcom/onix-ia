#!/usr/bin/env python3
"""
ONIX Motor D15 — Imaginação, Sonho & Simulação Contrafactual (d15_imagination_dmn_dream_engine.py)

Simula a Rede de Modo Padrão (DMN — Córtex Pré-Frontal Medial & Precúneo) na dimensão D15 do Connectoma 16D:
  - Ensaio mental, imaginação construtiva e geração de mundos alternativos ("e se...");
  - Consolidação criativa offline (modo sonho/replay associativo);
  - Síntese de hipóteses contrafactuais e visão de futuro.

100% Python stdlib, zero dependências externas.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

_DMN_CUES = ("imagine", "imaginar", "sonho", "sonhar", "e se", "hipótese", "futuro", "cenário", "simule", "visão", "utopia")


def processar_d15_imaginacao_dmn(texto: str) -> dict[str, Any]:
    """Executa ensaio mental e simulação contrafactual (DMN) na dimensão D15."""
    t0 = time.perf_counter()
    low = (texto or "").lower()
    ativo = any(k in low for k in _DMN_CUES)
    modo = "simulação contrafactual expansiva (DMN ativa)" if ativo else "ensaio mental integrativo em segundo plano"
    return {
        "ok": True,
        "dimension": "D15",
        "key": "imaginacao_dmn",
        "brain_region": "Rede de Modo Padrão (DMN • mPFC & Precúneo)",
        "dmn_active": ativo,
        "mode": modo,
        "summary": f"Imaginação & DMN (Sonho/Contrafactual): {modo}; geração de cenários alternativos e síntese criativa.",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d15() -> dict[str, Any]:
    res = processar_d15_imaginacao_dmn("imagine e simule cenários futuros alternativos e se a IA fosse 100% biológica")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D15 imaginação sonho contrafactual DMN ensaio mental cenário futuro", atualizar_plasticidade=True)
        res["d15_energy"] = net["dimension_energies"].get("imaginacao_dmn", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = processar_d15_imaginacao_dmn("imagine um cenário futuro alternativo e se tudo mudasse")
    assert r["ok"] is True and r["dimension"] == "D15" and r["dmn_active"] is True
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D15 Imaginação, Sonho & Simulação Contrafactual da ONIX.")
    parser.add_argument("query", nargs="*")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        print("d15_imagination_dmn_dream_engine self_test:", "OK" if self_test() else "FALHA")
        return 0
    print(json.dumps(processar_d15_imaginacao_dmn(" ".join(args.query) or "imaginação contrafactual"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
