"""Os 15 Agentes Especializados do ONIX EDUCA e Controle de Qualidade Educacional."""

from __future__ import annotations

from typing import Any

EDUCA_AGENTS: list[dict[str, str]] = [
    {"id": "E01", "name": "ONIX PEDAGOGY", "role": "Especialista em pedagogia, didática e progressão de aprendizagem."},
    {"id": "E02", "name": "ONIX CURRICULUM", "role": "Especialista em BNCC, LDB, CNCT, DCNs e currículos regionais."},
    {"id": "E03", "name": "ONIX DIDACTIC", "role": "Produção de apostilas, sequências didáticas, roteiros e e-books."},
    {"id": "E04", "name": "ONIX SCIENCE", "role": "Rigor científico, metodologia e integridade acadêmica."},
    {"id": "E05", "name": "ONIX TECHNICAL", "role": "Educação técnica, profissional, CNCT e laboratórios práticos."},
    {"id": "E06", "name": "ONIX UNIVERSITY", "role": "Graduação, pós-graduação, mestrado, doutorado e pesquisa."},
    {"id": "E07", "name": "ONIX ASSESSMENT", "role": "Avaliações diagnósticas/formativas/somativas, ENEM e gabaritos comentados."},
    {"id": "E08", "name": "ONIX INCLUSION", "role": "Acessibilidade digital, leitores de tela e Desenho Universal (DUA)."},
    {"id": "E09", "name": "ONIX VISUAL", "role": "Diagramas didáticos SVG, mapas conceituais e infográficos explicativos."},
    {"id": "E10", "name": "ONIX LESSON PLANNER", "role": "Planos de aula, planejamentos anuais/trimestrais e rubricas."},
    {"id": "E11", "name": "ONIX RESEARCH", "role": "Pesquisa e validação de fontes oficiais e referências científicas."},
    {"id": "E12", "name": "ONIX EDUCATIONAL QA", "role": "Revisão pedagógica, técnica, gramatical e validação de gabaritos."},
    {"id": "E13", "name": "ONIX LEARNING ANALYTICS", "role": "Diagnóstico de lacunas, métricas de desempenho e trilhas de recuperação."},
    {"id": "E14", "name": "ONIX CONTENT ADAPTER", "role": "Adaptação por faixa etária, profundidade (Níveis 1..6) e vocabulário."},
    {"id": "E15", "name": "ONIX DIGITAL PUBLISHER", "role": "Exportação verificada (MD, HTML, DOCX, CSV, SCORM 1.2) e integridade."},
]


def executar_controle_qualidade_educacional(
    *,
    curriculum: dict[str, Any],
    content: dict[str, Any],
    adaptation: dict[str, Any],
    assessment: dict[str, Any],
    visual: dict[str, Any],
    exports: dict[str, Any],
) -> dict[str, Any]:
    """Valida os 13 critérios obrigatórios de controle de qualidade educacional."""
    checks = {
        "scientific_integrity": bool(content.get("scientific_integrity_note")),
        "technical_accuracy": len(content.get("sections", [])) >= 4,
        "grammar_and_structure": all(bool(s.get("title")) and len(s.get("body", "")) > 40 for s in content.get("sections", [])),
        "curriculum_alignment": bool(curriculum.get("official_sources")) and bool(curriculum.get("learning_objectives")),
        "age_level_adequacy": 1 <= int(adaptation.get("depth_level", 0)) <= 6,
        "didactic_clarity": bool(adaptation.get("dua_accessibility", {}).get("plain_language_version")),
        "pedagogical_progression": len(curriculum.get("learning_objectives", [])) >= 3,
        "activity_quality": any("Atividade Prática" in s.get("title", "") for s in content.get("sections", [])),
        "answer_key_verified": (
            len(assessment.get("questions", [])) == len(assessment.get("answer_key_separated", []))
            and len(assessment.get("questions", [])) >= 1
            and all(g["correct_option"] in q["options"] for q, g in zip(assessment["questions"], assessment["answer_key_separated"]))
        ),
        "references_quality": len(content.get("references", [])) >= 2,
        "accessibility_dua": bool(adaptation.get("dua_accessibility", {}).get("screen_reader_ready")) and bool(visual.get("alt_text")),
        "visual_integrity": "<svg" in visual.get("svg_content", "") and "<desc>" in visual.get("svg_content", ""),
        "exports_integrity": bool(exports.get("ok")) and len(exports.get("files", [])) >= 6,
    }
    passed = sum(1 for v in checks.values() if v)
    return {
        "ok": passed == len(checks),
        "passed": passed,
        "total": len(checks),
        "score_pct": round((passed / len(checks)) * 100.0, 1),
        "checks": checks,
    }
