"""ONIX UNIVERSAL TECHNOLOGY ENGINE (UTE)."""

from .agent_orchestrator import OnixUniversalAgentOrchestrator
from .capability_center import gerar_html_capability_center, gerar_relatorio_capability_center
from .registry import (
    COORDINATORS_CATALOG,
    DOMAINS_CATALOG,
    LANGUAGES_CATALOG,
    DomainDefinition,
    UniversalDomainRegistry,
    selecionar_linguagem_ideal,
)
from .tech_evolution_engine import OnixTechnologyEvolutionEngine
from .universal_engine import OnixUniversalTechnologyEngine

__all__ = [
    "COORDINATORS_CATALOG",
    "DOMAINS_CATALOG",
    "LANGUAGES_CATALOG",
    "DomainDefinition",
    "UniversalDomainRegistry",
    "OnixUniversalAgentOrchestrator",
    "OnixTechnologyEvolutionEngine",
    "OnixUniversalTechnologyEngine",
    "gerar_html_capability_center",
    "gerar_relatorio_capability_center",
    "selecionar_linguagem_ideal",
]
