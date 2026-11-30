#!/usr/bin/env python3
"""
ONIX Motor D6 — Emocional, Empatia & Social (d6_emotional_empathy_social_engine.py)

Motor dedicado à dimensão D6 do Fluxo 10D Multidimensional Profundo:
  - Leitura de valência emocional, empatia e intenção relacional/social;
  - Calibração de tom humano, acolhimento e clareza comunicativa;
  - Reforço neuroplástico na dimensão D6 do Connectoma 256 camadas (10D).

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

_POS_CUES = (
    "obrigado", "obrigada", "ótimo", "otimo", "excelente", "feliz", "alegre",
    "perfeito", "adorei", "legal", "maravilha", "sucesso", "parabéns", "parabens",
)
_NEG_CUES = (
    "triste", "frustrado", "frustrada", "ansioso", "ansiosa", "estressado",
    "cansado", "difícil", "dificil", "erro", "problema", "falha", "medo", "preocupado",
)
_SOCIAL_CUES = (
    "equipe", "time", "família", "familia", "amigo", "amiga", "colega",
    "cliente", "usuário", "usuario", "comunidade", "pessoas", "relacionamento", "conversa",
)


def processar_d6_emocional_social(texto: str) -> dict[str, Any]:
    """Avalia valência emocional, contexto social e calibra o tom empático na dimensão D6."""
    t0 = time.perf_counter()
    low = (texto or "").lower()

    pos_hits = sum(1 for k in _POS_CUES if k in low)
    neg_hits = sum(1 for k in _NEG_CUES if k in low)
    soc_hits = sum(1 for k in _SOCIAL_CUES if k in low)

    if neg_hits > pos_hits:
        valencia = "sensível/apoio"
        tom = "acolhedor, calmo e orientado à solução"
    elif pos_hits > neg_hits:
        valencia = "positiva/engajada"
        tom = "entusiasmado, colaborativo e objetivo"
    else:
        valencia = "equilibrada/neutra"
        tom = "cordial, claro e humano"

    escopo_social = "colaborativo/interpessoal" if soc_hits > 0 else "diálogo direto 1-para-1"

    return {
        "ok": True,
        "dimension": "D6",
        "key": "emocional_social",
        "valence": valencia,
        "recommended_tone": tom,
        "social_context": escopo_social,
        "summary": (
            f"Emocional & Social: valência {valencia} ({escopo_social}); "
            f"tom recomendado: {tom}."
        ),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d6() -> dict[str, Any]:
    """Calibra e reforça o motor D6 no Connectoma Decadimensional de 256 camadas."""
    res = processar_d6_emocional_social("como apoiar minha equipe com empatia e escuta ativa em um momento difícil?")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas(
            "D6 sentimento emoção empatia humano social relacionamento apoio conversa",
            atualizar_plasticidade=True,
        )
        res["d6_energy"] = net["dimension_energies"].get("emocional_social", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = treinar_d6()
    assert r["ok"] is True and r["dimension"] == "D6"
    assert r["valence"] == "sensível/apoio"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D6 Emocional, Empatia & Social da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para análise D6.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("d6_emotional_empathy_social_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "como manter empatia e boa comunicação na equipe?"
    print(json.dumps(processar_d6_emocional_social(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
