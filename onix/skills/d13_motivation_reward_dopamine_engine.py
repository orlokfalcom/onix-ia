#!/usr/bin/env python3
"""
ONIX Motor D13 — Motivação, Recompensa & Curiosidade (d13_motivation_reward_dopamine_engine.py)

Simula o Sistema Mesolímbico / Núcleo Accumbens & VTA na dimensão D13 do Connectoma 16D:
  - Curiosidade intrínseca, impulso exploratório e definição de metas;
  - Leitura do tônus dopaminérgico e balanço esforço-recompensa (RL);
  - Persistência orientada a objetivos de longo prazo.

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

_CURIOSITY_CUES = ("explorar", "descobrir", "aprender", "curiosidade", "meta", "objetivo", "conquistar", "melhorar", "superar")


def processar_d13_motivacao_recompensa(texto: str) -> dict[str, Any]:
    """Avalia impulso motivacional, curiosidade e sinal dopaminérgico na dimensão D13."""
    t0 = time.perf_counter()
    low = (texto or "").lower()
    dopamina = 0.5
    try:
        from interlaced_neural_core import _carregar_estado  # type: ignore[import-not-found]
        nm = _carregar_estado().get("neuromodulators", {})
        if isinstance(nm, dict):
            dopamina = float(nm.get("dopamine", 0.5))
    except Exception:
        pass

    exploratorio = any(k in low for k in _CURIOSITY_CUES)
    impulso = "exploração curiosa ativa" if exploratorio else "execução orientada a recompensa"
    return {
        "ok": True,
        "dimension": "D13",
        "key": "motivacao_recompensa",
        "brain_region": "Sistema Mesolímbico / Núcleo Accumbens & VTA",
        "dopamine_level": round(dopamina, 4),
        "drive_mode": impulso,
        "summary": f"Motivação & Recompensa (Dopamina={dopamina:.2f}): {impulso} com persistência orientada a metas.",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d13() -> dict[str, Any]:
    res = processar_d13_motivacao_recompensa("explorar novas descobertas e conquistar metas com curiosidade")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D13 motivação recompensa dopamina curiosidade meta objetivo explorar", atualizar_plasticidade=True)
        res["d13_energy"] = net["dimension_energies"].get("motivacao_recompensa", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = processar_d13_motivacao_recompensa("descobrir e aprender com curiosidade")
    assert r["ok"] is True and r["dimension"] == "D13" and r["drive_mode"] == "exploração curiosa ativa"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D13 Motivação, Recompensa & Curiosidade da ONIX.")
    parser.add_argument("query", nargs="*")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        print("d13_motivation_reward_dopamine_engine self_test:", "OK" if self_test() else "FALHA")
        return 0
    print(json.dumps(processar_d13_motivacao_recompensa(" ".join(args.query) or "motivação"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
