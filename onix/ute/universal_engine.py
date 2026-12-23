"""Fachada Unificada do ONIX UNIVERSAL TECHNOLOGY ENGINE (UTE)."""

from __future__ import annotations

import math
import statistics
from typing import Any

from .agent_orchestrator import OnixUniversalAgentOrchestrator
from .capability_center import gerar_relatorio_capability_center
from .registry import UniversalDomainRegistry
from .tech_evolution_engine import OnixTechnologyEvolutionEngine


def analisar_dataset_estatistico(valores: list[float]) -> dict[str, Any]:
    """Motor real de Ciência de Dados (D07): estatística descritiva e detecção de outliers via Z-Score."""
    nums = [float(v) for v in valores]
    if not nums:
        return {"ok": False, "error": "Dataset vazio."}
    media = statistics.fmean(nums)
    mediana = statistics.median(nums)
    desvio = statistics.pstdev(nums) if len(nums) > 1 else 0.0
    outliers = [
        {"index": idx, "value": v, "z_score": round(abs(v - media) / desvio, 3)}
        for idx, v in enumerate(nums)
        if desvio > 1e-12 and abs(v - media) / desvio >= 2.0
    ]
    return {
        "ok": True,
        "count": len(nums),
        "min": min(nums),
        "max": max(nums),
        "mean": round(media, 4),
        "median": round(mediana, 4),
        "std_dev": round(desvio, 4),
        "outliers": outliers,
    }


def avaliar_risco_antifraude(transacao: dict[str, Any]) -> dict[str, Any]:
    """Motor explicável de Prevenção a Fraudes e Riscos (D10): regras + scoring 0..100."""
    valor = float(transacao.get("amount", 0.0))
    media_hist = max(1.0, float(transacao.get("user_avg_amount", 100.0)))
    novo_dispositivo = bool(transacao.get("new_device", False))
    pais_incomum = bool(transacao.get("unusual_country", False))
    velocidade_1h = int(transacao.get("tx_count_last_hour", 1))

    score = 0.0
    reasons: list[str] = []
    ratio = valor / media_hist
    if ratio >= 5.0:
        score += 40.0
        reasons.append(f"Valor {ratio:.1f}x acima da média histórica do usuário.")
    elif ratio >= 2.5:
        score += 20.0
        reasons.append(f"Valor {ratio:.1f}x acima da média histórica.")
    if novo_dispositivo:
        score += 20.0
        reasons.append("Dispositivo inédito sem histórico prévio.")
    if pais_incomum:
        score += 25.0
        reasons.append("Geolocalização divergente do padrão do titular.")
    if velocidade_1h >= 5:
        score += min(25.0, velocidade_1h * 3.5)
        reasons.append(f"Alta velocidade transacional ({velocidade_1h} transações/hora).")

    score = round(min(100.0, score), 2)
    decision = "BLOQUEAR_REVISAO" if score >= 70.0 else ("DESAFIO_MFA" if score >= 40.0 else "APROVAR")
    return {
        "ok": True,
        "risk_score": score,
        "decision": decision,
        "explainability": reasons or ["Comportamento dentro da linha de base histórica."],
    }


class OnixUniversalTechnologyEngine:
    """Integra UTE (25 domínios, 4 níveis, Capability Center, Evolution Engine) + Dev Engine."""

    def __init__(self) -> None:
        self.registry = UniversalDomainRegistry()
        self.orchestrator = OnixUniversalAgentOrchestrator(self.registry)
        self.evolution = OnixTechnologyEvolutionEngine()

    def capability_center(self) -> dict[str, Any]:
        return gerar_relatorio_capability_center(self.registry)

    def orchestrate(self, prompt: str) -> dict[str, Any]:
        return self.orchestrator.orquestrar(prompt)

    def evaluate_technology(self, **kwargs: Any) -> dict[str, Any]:
        return self.evolution.avaliar_nova_tecnologia(**kwargs)
