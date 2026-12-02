#!/usr/bin/env python3
"""
ONIX Skill — Simulador de Cenários 4D (Tesseracto Espaço-Tempo W0..W3) (tesseract_4d_simulator.py)

Utiliza os 4 Hiperplanos W (W0 Formal/Analítico, W1 Holístico/Criativo,
W2 Científico/Causal e W3 Superinteligência 6D) e os eixos X·Y·Z do
Connectoma de 256 Camadas para simular cenários futuros de 1ª, 2ª e 3ª ordem,
análise contrafactual e matriz de risco/impacto antes de decisões críticas.

100% Python stdlib, zero dependências externas.

Uso CLI:
  python onix/skills/tesseract_4d_simulator.py "simule cenários 4d para migrar servidor local para edge"
  python onix/skills/tesseract_4d_simulator.py --test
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

_TRIGGER_4D_RE = re.compile(
    r"\b(simul[ea]\s+cen[aá]rios?|cen[aá]rios?\s+4d|tesseracto\s+4d|efeitos?\s+de\s+[23][ªa]\s+ordem|contrafactual|previs[aã]o\s+4d|simula[cç][aã]o\s+4d)\b",
    re.IGNORECASE,
)


def simular_cenarios_4d(
    cenario: str,
    sinais_sensoriais: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """
    Executa simulação nos 4 eixos do Tesseracto 4D (256 camadas):
      - Eixo X (Estrutural): arquitetura e invariantes do sistema;
      - Eixo Y (Lógico/Causal): cadeias de causa-efeito e dependências;
      - Eixo Z (Temporal): impactos de 1ª, 2ª e 3ª ordem;
      - Hiperplano W (W0..W3): síntese entre rigor formal e adaptação criativa.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]

    tel = executar_rede_100_camadas(cenario, sinais_sensoriais=sinais_sensoriais, atualizar_plasticidade=True)
    eixos = tel.get("tetradimensional_axes", {})
    coerencia_4d = float(tel.get("tesseract_4d_coherence", 0.5))
    sinergia_6d = float(tel.get("cross_dimensional_synergy", 0.5))

    x_val = float(eixos.get("axis_x_structural", 0.7))
    y_val = float(eixos.get("axis_y_causal_logic", 0.7))
    z_val = float(eixos.get("axis_z_temporal_projection", 0.7))
    w_val = float(eixos.get("axis_w_metacognitive_hyperplane", 0.7))

    risco_estimado = round(max(0.05, min(0.95, 1.0 - (0.45 * coerencia_4d + 0.35 * y_val + 0.20 * w_val))), 4)
    confianca = round(min(0.99, 0.5 * coerencia_4d + 0.3 * sinergia_6d + 0.2 * z_val), 4)

    ramificacoes = [
        {
            "branch": "Cenário Base (Otimista Calibrado)",
            "order": "1ª e 2ª ordem",
            "probability": round(min(0.85, 0.35 + 0.45 * coerencia_4d), 3),
            "outcome": "Execução estável com reforço Hebbiano positivo e baixo atrito estrutural (Eixo X/Y alinhados).",
        },
        {
            "branch": "Cenário de Estresse / Borda",
            "order": "2ª e 3ª ordem",
            "probability": round(max(0.10, risco_estimado * 0.55), 3),
            "outcome": "Gargalos em dependências acopladas ou regressão temporal (Eixo Z); exige rollback e validação formal.",
        },
        {
            "branch": "Cenário Contrafactual (Alternativa W1/W3)",
            "order": "Contrafactual 4D",
            "probability": round(max(0.15, 1.0 - min(0.85, 0.35 + 0.45 * coerencia_4d) - max(0.10, risco_estimado * 0.55)), 3),
            "outcome": "Abordagem incremental em estágios reduz exposição ao risco e preserva opcionalidade futura.",
        },
    ]

    return {
        "ok": True,
        "scenario": cenario,
        "layers_traversed": tel.get("layers_traversed", 256),
        "synapses_used": tel.get("interlaced_synapses", 65536),
        "geometry": tel.get("tesseract_4d_geometry", "4(X) × 4(Y) × 4(Z) × 4(W) = 256 camadas"),
        "axes_4d": {
            "X_estrutural": x_val,
            "Y_causal": y_val,
            "Z_temporal": z_val,
            "W_hiperplano": w_val,
        },
        "tesseract_4d_coherence": coerencia_4d,
        "estimated_risk": risco_estimado,
        "confidence": confianca,
        "branches": ramificacoes,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def formatar_simulacao_4d(sim: dict[str, Any]) -> str:
    """Formata a simulação 4D em markdown estruturado."""
    ax = sim["axes_4d"]
    linhas = [
        f"**Simulação 4D Tesseracto ({sim['geometry']} • {sim['synapses_used']:,} sinapses)**".replace(",", "."),
        f"- **Eixos:** `X={ax['X_estrutural']:.2f}` | `Y={ax['Y_causal']:.2f}` | `Z={ax['Z_temporal']:.2f}` | `W={ax['W_hiperplano']:.2f}`",
        f"- **Coerência 4D:** `{sim['tesseract_4d_coherence']:.2%}` | **Risco estimado:** `{sim['estimated_risk']:.2%}` | **Confiança:** `{sim['confidence']:.2%}`",
        "",
    ]
    for b in sim["branches"]:
        linhas.append(f"- **{b['branch']}** (`{b['order']}`, prob. `{b['probability']:.0%}`): {b['outcome']}")
    return "\n".join(linhas)


def responder_simulacao_4d_se_aplicavel(prompt: str, sinais_sensoriais: Optional[dict[str, Any]] = None) -> Optional[str]:
    """Ativa simulação 4D quando o usuário pede cenários 4D, contrafactuais ou efeitos de 2ª/3ª ordem."""
    if not _TRIGGER_4D_RE.search(prompt or ""):
        return None
    return formatar_simulacao_4d(simular_cenarios_4d(prompt, sinais_sensoriais=sinais_sensoriais))


def self_test() -> bool:
    """Valida simulação 4D no connectoma 256 camadas."""
    sim = simular_cenarios_4d("simule cenários 4d para escalar arquitetura local")
    assert sim["ok"] is True
    assert sim["layers_traversed"] == 512
    assert sim["synapses_used"] == 262144
    assert len(sim["branches"]) == 3
    assert 0.0 <= sim["estimated_risk"] <= 1.0
    txt = responder_simulacao_4d_se_aplicavel("simule cenários 4d de migração")
    assert txt is not None and "Simulação 4D Tesseracto" in txt
    assert responder_simulacao_4d_se_aplicavel("qual a capital da França?") is None
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulador de Cenários 4D Tesseracto da ONIX.")
    parser.add_argument("scenario", nargs="*", help="Cenário para simular em 4D.")
    parser.add_argument("--json", action="store_true", help="Exibe saída em JSON.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("tesseract_4d_simulator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.scenario).strip() or "simule cenários 4d de evolução autônoma"
    sim = simular_cenarios_4d(q)
    if args.json:
        print(json.dumps(sim, ensure_ascii=False, indent=2))
    else:
        print(formatar_simulacao_4d(sim))
    return 0


if __name__ == "__main__":
    sys.exit(main())
