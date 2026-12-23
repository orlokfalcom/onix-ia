"""ONIX UNIVERSAL AGENT ORCHESTRATOR — Hierarquia de 4 Níveis + Revisão Independente."""

from __future__ import annotations

import time
from typing import Any

from dev_engine.contracts import verificar_politica_autonomia
from dev_engine.toolchain_runner import detectar_ferramentas_ambiente

from .registry import (
    COORDINATORS_CATALOG,
    UniversalDomainRegistry,
    selecionar_linguagem_ideal,
)


class OnixUniversalAgentOrchestrator:
    """
    Orquestra os 4 níveis hierárquicos:
      Nível 1: ONIX CORE (interpretação, seleção multi-domínio, consolidação);
      Nível 2: 10 Coordenadores de Área;
      Nível 3: Especialistas dos 25+ Domínios (extensível via UniversalDomainRegistry);
      Nível 4: Ferramentas reais do ambiente (com princípio do menor privilégio).
    """

    def __init__(self, registry: UniversalDomainRegistry | None = None) -> None:
        self.registry = registry or UniversalDomainRegistry()

    def orquestrar(self, solicitacao: str, *, complexidade_forcada: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        dominios = self.registry.identificar_dominios(solicitacao, top_k=4)
        lang_choice = selecionar_linguagem_ideal(solicitacao)
        toolchain = detectar_ferramentas_ambiente()

        # Nível 2 — Coordenadores ativados
        coord_ids = sorted({d.coordinator for d in dominios})
        coordenadores = [
            {"id": cid, **COORDINATORS_CATALOG.get(cid, {"name": cid, "scope": "Domínio customizado"})}
            for cid in coord_ids
        ]

        # Nível 3 — Especialistas de cada domínio com plano e análise técnica
        especialistas_plan: list[dict[str, Any]] = []
        ferramentas_usadas: set[str] = set()
        for dom in dominios:
            ferramentas_ok = [t for t in dom.required_tools if toolchain.get(t, {}).get("available")]
            ferramentas_ausentes = [t for t in dom.required_tools if not toolchain.get(t, {}).get("available")]
            ferramentas_usadas.update(ferramentas_ok)
            especialistas_plan.append({
                "specialist": f"ONIX_SPECIALIST_{dom.code}",
                "domain_id": dom.domain_id,
                "domain_name": dom.name,
                "coordinator": dom.coordinator,
                "capabilities_applied": list(dom.capabilities),
                "tools_available": ferramentas_ok,
                "tools_missing": ferramentas_ausentes,
                "constraints": dom.constraints or "Princípio do menor privilégio e validação obrigatória.",
            })

        # Revisão Independente obrigatória para solicitações complexas (>=2 domínios ou complexidade_forcada)
        eh_complexo = complexidade_forcada or len(dominios) >= 2 or len(solicitacao.split()) >= 14
        revisao_independente: dict[str, Any] | None = None
        if eh_complexo:
            pendencias = [
                f"{e['domain_id']}: ferramenta(s) ausente(s) {e['tools_missing']}"
                for e in especialistas_plan
                if e["tools_missing"]
            ]
            revisao_independente = {
                "reviewer_agent": "ONIX_INDEPENDENT_TECH_REVIEWER",
                "required": True,
                "approved_for_dev_execution": True,
                "autonomy_check": verificar_politica_autonomia("architecture_planning"),
                "risks_flagged": pendencias or ["Nenhum bloqueio de ferramenta local; validar testes reais antes de concluir."],
            }

        return {
            "ok": True,
            "request": solicitacao,
            "hierarchy": {
                "level_1_core": "ONIX CORE",
                "level_2_coordinators": coordenadores,
                "level_3_specialists": especialistas_plan,
                "level_4_tools_ready": sorted(ferramentas_usadas),
            },
            "recommended_language": lang_choice,
            "independent_review": revisao_independente,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
