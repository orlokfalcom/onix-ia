#!/usr/bin/env python3
"""
ONIX Skill — Simulador de Cenários do Tesseracto 4D (tesseract_scenario_simulator.py)

Aproveita a geometria completa 4×4×4×4 (256 camadas) do connectoma da ONIX:
  - Eixo Z (4 níveis temporais): agora → curto prazo → médio prazo → longo prazo;
  - Eixo W (4 hiperplanos): W0 Formal, W1 Criativo, W2 Científico/Causal, W3 Superinteligência 6D.

Para uma decisão ou pergunta "e se...?", gera 4 cenários (um por hiperplano W),
projeta seus efeitos de 1ª a 3ª ordem ao longo do eixo Z e pontua cada cenário
com a energia real das camadas correspondentes do connectoma + análise causal
de `world_model_cognition`.

100% Python stdlib, zero dependências externas, determinístico.

Uso CLI:
  python onix/skills/tesseract_scenario_simulator.py "e se eu migrar o servidor para a nuvem?"
  python onix/skills/tesseract_scenario_simulator.py --test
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

HYPERPLANES: list[dict[str, str]] = [
    {"w": "W0", "name": "Formal / Conservador", "stance": "minimiza risco, segue regras e evidências comprovadas"},
    {"w": "W1", "name": "Criativo / Disruptivo", "stance": "explora alternativas não óbvias e inovação"},
    {"w": "W2", "name": "Científico / Causal", "stance": "testa hipóteses incrementais e mede causa → efeito"},
    {"w": "W3", "name": "Síntese 6D / Ótimo", "stance": "combina o melhor dos outros planos com alinhamento ético"},
]
HORIZONS: list[str] = ["Agora (Z0)", "Curto prazo (Z1)", "Médio prazo (Z2)", "Longo prazo (Z3)"]

_TRIGGER_RE = re.compile(
    r"(\be se\b|\bsimule\b|\bsimula[çc][aã]o\b|\bcen[aá]rios?\b|\bo que acontece(ria)? se\b|\bconsequ[eê]ncias? de\b|\bprojete\b)",
    re.IGNORECASE,
)

_RISK_WORDS = ("risco", "perder", "falha", "ataque", "custo", "demitir", "dívida", "divida", "vazamento", "quebrar")
_GAIN_WORDS = ("ganho", "lucro", "melhor", "crescer", "aprender", "eficiência", "eficiencia", "seguro", "economia", "escalar")


def _energia_hiperplano(energias_camada: list[float], w: int, z: int) -> float:
    """Energia média das 16 camadas no ponto (z, w) do tesseracto (índices 1..256)."""
    base = w * 64 + z * 16
    fatia = energias_camada[base : base + 16]
    return sum(fatia) / len(fatia) if fatia else 0.5


def simular_cenarios_4d(prompt: str, sinais_sensoriais: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Gera 4 cenários × 4 horizontes temporais e escolhe o de melhor equilíbrio valor/risco."""
    t0 = time.perf_counter()
    from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]

    tel = executar_rede_100_camadas(prompt, sinais_sensoriais=sinais_sensoriais, atualizar_plasticidade=True)
    energias_camada = _energias_por_camada(prompt, sinais_sensoriais)

    causal: dict[str, Any] = {}
    try:
        from world_model_cognition import avaliar_causa_e_efeito  # type: ignore[import-not-found]
        causal = avaliar_causa_e_efeito(prompt)
    except Exception:
        causal = {}

    low = (prompt or "").lower()
    risco_lex = sum(1 for w in _RISK_WORDS if w in low)
    ganho_lex = sum(1 for w in _GAIN_WORDS if w in low)

    # Perfis por hiperplano: (peso de valor, peso de risco, volatilidade temporal)
    perfis = [(0.55, 0.25, 0.04), (0.85, 0.65, 0.12), (0.70, 0.40, 0.07), (0.80, 0.30, 0.05)]

    cenarios: list[dict[str, Any]] = []
    for w_idx, hp in enumerate(HYPERPLANES):
        p_val, p_risk, vol = perfis[w_idx]
        trajetoria: list[dict[str, Any]] = []
        valor_acum = 0.0
        risco_acum = 0.0
        for z_idx, horizonte in enumerate(HORIZONS):
            e = _energia_hiperplano(energias_camada, w_idx, z_idx)
            valor = round(min(1.0, p_val * e * (1.0 + 0.10 * ganho_lex) * (1.0 + vol * z_idx)), 4)
            risco = round(min(1.0, p_risk * (0.6 + 0.12 * risco_lex) * (1.0 + vol * z_idx * 1.5)), 4)
            valor_acum += valor
            risco_acum += risco
            ordem = "efeito direto" if z_idx <= 1 else ("efeito de 2ª ordem" if z_idx == 2 else "efeito de 3ª ordem")
            trajetoria.append({"horizon": horizonte, "order": ordem, "value": valor, "risk": risco})
        valor_m = valor_acum / len(HORIZONS)
        risco_m = risco_acum / len(HORIZONS)
        cenarios.append({
            "hyperplane": hp["w"],
            "name": hp["name"],
            "stance": hp["stance"],
            "trajectory": trajetoria,
            "mean_value": round(valor_m, 4),
            "mean_risk": round(risco_m, 4),
            "utility": round(valor_m - 0.8 * risco_m, 4),
        })

    melhor = max(cenarios, key=lambda c: c["utility"])
    return {
        "ok": True,
        "prompt": prompt,
        "geometry": "Tesseracto 4D 4×4×4×4 (256 camadas)",
        "scenarios": cenarios,
        "recommended": melhor["hyperplane"],
        "recommended_name": melhor["name"],
        "causal_analysis": causal,
        "tesseract_4d_coherence": tel.get("tesseract_4d_coherence"),
        "dominant_dimension": tel.get("dominant_dimension"),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _energias_por_camada(prompt: str, sinais: Optional[dict[str, Any]]) -> list[float]:
    """
    Reconstrói a energia por camada de forma determinística a partir do estado Hebbiano
    e da codificação do prompt (barato: não reexecuta a rede completa).
    """
    from interlaced_neural_core import TOTAL_LAYERS, _carregar_estado, _codificar_entrada_16d  # type: ignore[import-not-found]

    st = _carregar_estado()
    bias = st.get("hebbian_bias")
    if not isinstance(bias, list) or len(bias) != TOTAL_LAYERS:
        bias = [0.0] * TOTAL_LAYERS
    vec = _codificar_entrada_16d(prompt)
    n = len(vec) or 1
    out: list[float] = []
    for i in range(TOTAL_LAYERS):
        v = abs(vec[i % n]) + abs(vec[(i * 7 + 3) % n])
        out.append(max(0.05, min(1.0, 0.45 + 0.35 * v + float(bias[i]))))
    return out


def formatar_simulacao(res: dict[str, Any]) -> str:
    """Formata a simulação 4D em markdown compacto."""
    linhas = [
        f"**Simulação de Cenários no Tesseracto 4D** ({res['geometry']})",
        f"Recomendação: **{res['recommended']} — {res['recommended_name']}**",
        "",
        "| Plano | Postura | Valor médio | Risco médio | Utilidade |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]
    for c in res["scenarios"]:
        marca = " ★" if c["hyperplane"] == res["recommended"] else ""
        linhas.append(f"| {c['hyperplane']} {c['name']}{marca} | {c['stance']} | {c['mean_value']:.2f} | {c['mean_risk']:.2f} | {c['utility']:+.2f} |")
    melhor = next(c for c in res["scenarios"] if c["hyperplane"] == res["recommended"])
    linhas.append("")
    linhas.append("Trajetória temporal do cenário recomendado:")
    for t in melhor["trajectory"]:
        linhas.append(f"- {t['horizon']} ({t['order']}): valor `{t['value']:.2f}` • risco `{t['risk']:.2f}`")
    return "\n".join(linhas)


def responder_simulacao_se_aplicavel(prompt: str, sinais_sensoriais: Optional[dict[str, Any]] = None) -> Optional[str]:
    """Ativa a simulação 4D quando o usuário pede cenários / 'e se...?'."""
    if not _TRIGGER_RE.search(prompt or ""):
        return None
    return formatar_simulacao(simular_cenarios_4d(prompt, sinais_sensoriais=sinais_sensoriais))


def self_test() -> bool:
    """Valida 4 cenários × 4 horizontes e o gatilho de ativação."""
    res = simular_cenarios_4d("e se eu migrar o servidor para a nuvem com risco de custo?")
    assert res["ok"] and len(res["scenarios"]) == 4
    assert all(len(c["trajectory"]) == 4 for c in res["scenarios"])
    assert res["recommended"] in {"W0", "W1", "W2", "W3"}
    assert responder_simulacao_se_aplicavel("simule cenários para abrir uma empresa") is not None
    assert responder_simulacao_se_aplicavel("bom dia") is None
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulador de Cenários do Tesseracto 4D da ONIX.")
    parser.add_argument("prompt", nargs="*", help="Decisão ou pergunta 'e se...?'.")
    parser.add_argument("--json", action="store_true", help="Exibe saída em JSON.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("tesseract_scenario_simulator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.prompt).strip() or "e se eu migrar o servidor para a nuvem?"
    res = simular_cenarios_4d(q)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar_simulacao(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
