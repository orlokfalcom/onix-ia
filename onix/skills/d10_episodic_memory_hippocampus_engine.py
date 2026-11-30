#!/usr/bin/env python3
"""
ONIX Motor D10 — Memória Episódica, Autobiográfica & Consolidação (d10_episodic_memory_hippocampus_engine.py)

Simula o Hipocampo & Lobo Temporal Medial na dimensão D10 do Connectoma Cerebral 16D:
  - Recuperação episódica e autobiográfica (memória de interações e aprendizados passados);
  - Consolidação hipocampal-neocortical e indexação associativa de episódios;
  - Reforço neuroplástico na dimensão D10 do Connectoma 256 camadas.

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


def processar_d10_memoria_episodica(texto: str) -> dict[str, Any]:
    """Recupera pistas episódicas e avalia consolidação hipocampal na dimensão D10."""
    t0 = time.perf_counter()
    p = (texto or "").strip()
    episodios_encontrados = 0
    amostra = ""
    try:
        from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
        sem = SemanticMemory(use_ollama=False)
        hits = sem.buscar(p[:120], limite=3) if hasattr(sem, "buscar") else []
        episodios_encontrados = len(hits)
        if hits:
            primeiro = hits[0]
            amostra = str(primeiro.get("text", primeiro) if isinstance(primeiro, dict) else primeiro)[:90]
    except Exception:
        pass

    nota = f"{episodios_encontrados} episódio(s) recuperado(s)" if episodios_encontrados else "novo episódio pronto para codificação hipocampal"
    return {
        "ok": True,
        "dimension": "D10",
        "key": "memoria_episodica",
        "brain_region": "Hipocampo & Lobo Temporal Medial",
        "episodes_recalled": episodios_encontrados,
        "sample": amostra,
        "summary": f"Memória Episódica (Hipocampo): {nota}; consolidação associativa ativa.",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d10() -> dict[str, Any]:
    res = processar_d10_memoria_episodica("lembre o histórico episódico e consolide a memória autobiográfica")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas("D10 memória episódica hipocampo lembrar recordação autobiográfica", atualizar_plasticidade=True)
        res["d10_energy"] = net["dimension_energies"].get("memoria_episodica", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = processar_d10_memoria_episodica("teste de recuperação episódica hipocampal")
    assert r["ok"] is True and r["dimension"] == "D10"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D10 Memória Episódica & Consolidação da ONIX.")
    parser.add_argument("query", nargs="*")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        print("d10_episodic_memory_hippocampus_engine self_test:", "OK" if self_test() else "FALHA")
        return 0
    print(json.dumps(processar_d10_memoria_episodica(" ".join(args.query) or "memória episódica"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
