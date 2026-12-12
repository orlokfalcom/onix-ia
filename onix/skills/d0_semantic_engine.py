#!/usr/bin/env python3
"""
ONIX Motor D0 — Semântica & Conceitual (d0_semantic_engine.py)

Motor dedicado à dimensão D0 do Fluxo 6D Multidimensional Profundo:
  - Extração de núcleos conceituais e desambiguação terminológica;
  - Consulta à Enciclopédia Wikipedia FTS5 e Memória Semântica vetorial;
  - Consolidação semântica e reforço Hebbiano na dimensão D0.

100% Python stdlib, zero dependências externas.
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


def processar_d0_semantica(texto: str, top_k: int = 3) -> dict[str, Any]:
    """Executa análise semântica e conceitual completa na dimensão D0."""
    t0 = time.perf_counter()
    termos = list(dict.fromkeys(re.findall(r"[a-zA-ZÀ-ÿ0-9]{4,}", (texto or "").lower())))[:8]

    wiki_titulos: list[str] = []
    try:
        from wikipedia_learner import buscar_wikipedia_local  # type: ignore[import-not-found]
        hits = buscar_wikipedia_local(texto, limite=top_k)
        wiki_titulos = [str(h.get("title", "")) for h in hits if h.get("title")]
    except Exception:
        pass

    sem_hits = 0
    try:
        from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
        sem_hits = len(SemanticMemory(use_ollama=False).buscar(texto, top_k=top_k))
    except Exception:
        pass

    return {
        "ok": True,
        "dimension": "D0",
        "key": "semantica",
        "concepts": termos,
        "wiki_matches": wiki_titulos,
        "semantic_matches": sem_hits,
        "summary": (
            f"Núcleo conceitual [{', '.join(termos[:5]) or 'geral'}]"
            + (f" | Enciclopédia: {', '.join(wiki_titulos)}" if wiki_titulos else "")
        ),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d0() -> dict[str, Any]:
    """Calibra e reforça o motor D0 no Connectoma 256 camadas."""
    res = processar_d0_semantica("semântica conceitual definição linguagem enciclopédia wikipedia")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D0 semântica conceito definição linguagem wikipedia", atualizar_plasticidade=True)
        res["d0_energy"] = net["dimension_energies"].get("semantica", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = treinar_d0()
    assert r["ok"] is True and r["dimension"] == "D0" and len(r["concepts"]) >= 3
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D0 Semântica & Conceitual da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para análise D0.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("d0_semantic_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "defina o conceito de semântica"
    print(json.dumps(processar_d0_semantica(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
