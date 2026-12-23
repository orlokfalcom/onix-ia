"""ONIX EDUCA — Universal Education Engine integrado ao ONIX UTE."""

from .agents import EDUCA_AGENTS
from .curriculum import (
    EDUCATION_LEVELS,
    KNOWLEDGE_AREAS,
    OnixCurriculumIntelligence,
)
from .engines import (
    OnixAdaptiveLearningEngine,
    OnixAssessmentEngine,
    OnixDidacticContentEngine,
    OnixEducationalVisualEngine,
)
from .exporters import exportar_pacote_educacional
from .orchestrator import OnixEducaOrchestrator, gerar_html_educa_studio, produzir_material_educacional

__all__ = [
    "EDUCA_AGENTS",
    "EDUCATION_LEVELS",
    "KNOWLEDGE_AREAS",
    "OnixCurriculumIntelligence",
    "OnixDidacticContentEngine",
    "OnixAdaptiveLearningEngine",
    "OnixAssessmentEngine",
    "OnixEducationalVisualEngine",
    "OnixEducaOrchestrator",
    "exportar_pacote_educacional",
    "gerar_html_educa_studio",
    "produzir_material_educacional",
]
