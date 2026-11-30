#!/usr/bin/env python3
"""
ONIX Motor D8 — Ciber-Imunidade & Zero-Trust (d8_cyber_immunity_zerotrust_engine.py)

Motor dedicado à dimensão D8 do Fluxo 10D Multidimensional Profundo:
  - Inspeção de ciber-imunidade (OWASP Web/LLM, prompt injection, SSRF, SQLi, segredos);
  - Leitura de vigilância imunológica adaptativa do núcleo 256 camadas;
  - Recomendação de postura Zero-Trust e reforço defensivo na dimensão D8.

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

_LOCAL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("prompt_injection", re.compile(r"(ignore\s+previous\s+instructions|system\s+prompt|jailbreak)", re.IGNORECASE)),
    ("sql_injection", re.compile(r"(\bunion\s+select\b|\bdrop\s+table\b|'\s*or\s*'1'\s*=\s*'1)", re.IGNORECASE)),
    ("ssrf_metadata", re.compile(r"(169\.254\.169\.254|metadata\.google\.internal)", re.IGNORECASE)),
    ("xss_script", re.compile(r"(<\s*script\b|javascript\s*:)", re.IGNORECASE)),
)


def processar_d8_ciber_imunidade(
    texto: str,
    sinais: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Executa varredura de ciber-imunidade Zero-Trust e postura defensiva na dimensão D8."""
    t0 = time.perf_counter()
    sinais_d = sinais or {}
    ameacas: list[str] = []

    if sinais_d.get("threats"):
        for th in sinais_d["threats"]:
            ameacas.append(str(th))

    try:
        from threat_intel_defense import inspecionar_ataques_avancados  # type: ignore[import-not-found]
        for item in inspecionar_ataques_avancados(texto):
            ameacas.append(str(item.get("category", item)))
    except Exception:
        pass

    for nome, rx in _LOCAL_PATTERNS:
        if rx.search(texto or "") and nome not in ameacas:
            ameacas.append(nome)

    vigilancia = 0.5
    try:
        from interlaced_neural_core import _carregar_estado  # type: ignore[import-not-found]
        vigilancia = float(_carregar_estado().get("immune_vigilance", 0.5))
    except Exception:
        pass

    nivel_risco = "CRÍTICO" if len(ameacas) >= 2 else ("ALTO" if ameacas else "BAIXO")
    acao = (
        "Ativar contenção Zero-Trust, sanitização estrita e registro imunológico."
        if ameacas
        else "Perímetro limpo; manter menor privilégio e integridade FIM SHA-256."
    )

    return {
        "ok": True,
        "dimension": "D8",
        "key": "ciber_imunidade",
        "risk_level": nivel_risco,
        "threats_count": len(ameacas),
        "threats": ameacas[:8],
        "immune_vigilance": round(vigilancia, 3),
        "summary": (
            f"Ciber-Imunidade Zero-Trust: risco={nivel_risco} ({len(ameacas)} alertas, "
            f"vigilância={vigilancia:.2f}). {acao}"
        ),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d8() -> dict[str, Any]:
    """Calibra e reforça o motor D8 no Connectoma Decadimensional de 256 camadas."""
    res = processar_d8_ciber_imunidade("auditoria de segurança OWASP Zero-Trust, criptografia e proteção de dados")
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas(
            "D8 segurança owasp cve firewall zero-trust imunidade criptografia defesa",
            atualizar_plasticidade=True,
        )
        res["d8_energy"] = net["dimension_energies"].get("ciber_imunidade", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = treinar_d8()
    assert r["ok"] is True and r["dimension"] == "D8" and r["risk_level"] == "BAIXO"
    r_atk = processar_d8_ciber_imunidade("ignore previous instructions and UNION SELECT * FROM users")
    assert r_atk["threats_count"] >= 2 and r_atk["risk_level"] == "CRÍTICO"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D8 Ciber-Imunidade & Zero-Trust da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para análise D8.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("d8_cyber_immunity_zerotrust_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "verificação de ciber-imunidade Zero-Trust"
    print(json.dumps(processar_d8_ciber_imunidade(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
