"""Orquestrador do ONIX EDUCA — Fluxo Automatizado de 8 Etapas integrado ao ONIX UTE."""

from __future__ import annotations

import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Optional

from .agents import EDUCA_AGENTS, executar_controle_qualidade_educacional
from .curriculum import EDUCATION_LEVELS, KNOWLEDGE_AREAS, OnixCurriculumIntelligence
from .engines import (
    OnixAdaptiveLearningEngine,
    OnixAssessmentEngine,
    OnixDidacticContentEngine,
    OnixEducationalVisualEngine,
)
from .exporters import exportar_pacote_educacional

DEFAULT_EDUCA_OUT = Path(__file__).resolve().parent.parent / "generated_projects" / "onix_educa"


def _slugify(texto: str) -> str:
    nfkd = unicodedata.normalize("NFD", (texto or "").lower())
    clean = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", clean).strip("_")[:42] or "material_onix_educa"


class OnixEducaOrchestrator:
    """Executa o pipeline completo de 8 Etapas com colaboração dos especialistas do ONIX UTE."""

    def __init__(self, output_root: Path = DEFAULT_EDUCA_OUT) -> None:
        self.output_root = Path(output_root)
        self.curriculum_engine = OnixCurriculumIntelligence()
        self.didactic_engine = OnixDidacticContentEngine()
        self.adaptive_engine = OnixAdaptiveLearningEngine()
        self.assessment_engine = OnixAssessmentEngine()
        self.visual_engine = OnixEducationalVisualEngine()

    def status(self) -> dict[str, Any]:
        return {
            "ok": True,
            "engine": "ONIX EDUCA — Universal Education Engine",
            "agents_count": len(EDUCA_AGENTS),
            "agents": EDUCA_AGENTS,
            "levels_supported": list(EDUCATION_LEVELS.keys()),
            "areas_supported": list(KNOWLEDGE_AREAS.keys()),
            "export_formats_real": ["md", "html_wcag_dua", "docx_ooxml", "csv_lms", "scorm_1_2_zip", "svg_accessible"],
        }

    def produzir(
        self,
        *,
        topic: str,
        level: str = "ensino_medio",
        area: str = "tecnologia_computacao",
        discipline: str = "",
        material_type: str = "sequencia_didatica",
        depth_level: Optional[int] = None,
        duration_minutes: int = 50,
        assessment_type: str = "formativa",
        output_root: Optional[Path] = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        slug = _slugify(f"{level}_{topic}")
        out_dir = (Path(output_root) if output_root else self.output_root) / slug

        # Colaboração automática com o ONIX UTE (Seção 15 — integração real sem plataforma isolada)
        ute_collab: dict[str, Any] | None = None
        if area in {"tecnologia_computacao", "engenharias", "matematica_exatas"}:
            try:
                from ute import OnixUniversalTechnologyEngine  # type: ignore[import-not-found]
                ute_collab = OnixUniversalTechnologyEngine().orchestrate(f"{topic} {discipline}")
            except Exception:
                ute_collab = None

        # ETAPA 1 & 2 — Identificação e Currículo
        curriculum = self.curriculum_engine.analisar_curriculo(topic=topic, level=level, area=area, discipline=discipline)
        lv = depth_level if depth_level is not None else int(curriculum["recommended_depth_level"])

        # ETAPA 3 & 4 — Planejamento e Produção (Didático + Avaliação + Visual SVG)
        content = self.didactic_engine.produzir(
            topic=topic,
            curriculum=curriculum,
            material_type=material_type,
            duration_minutes=duration_minutes,
            ute_collaboration=ute_collab,
        )
        assessment = self.assessment_engine.gerar_avaliacao(
            topic=topic,
            curriculum=curriculum,
            assessment_type=assessment_type,
            num_questions=3,
        )
        visual = self.visual_engine.gerar_diagrama_svg(topic, curriculum["learning_objectives"])

        # ETAPA 5 — Adaptação Pedagógica (Níveis 1..6 + DUA)
        adaptation = self.adaptive_engine.adaptar(content, depth_level=lv)

        # ETAPA 8 (Exportação física) + ETAPA 6 & 7 (Revisão & Validação QA Educacional 13 critérios)
        exports = exportar_pacote_educacional(
            out_dir=out_dir,
            slug=slug,
            curriculum=curriculum,
            content=content,
            adaptation=adaptation,
            assessment=assessment,
            visual=visual,
        )
        qa_report = executar_controle_qualidade_educacional(
            curriculum=curriculum,
            content=content,
            adaptation=adaptation,
            assessment=assessment,
            visual=visual,
            exports=exports,
        )

        stages = [
            {"step": 1, "stage": "IDENTIFICAÇÃO", "ok": True},
            {"step": 2, "stage": "CURRÍCULO", "ok": bool(curriculum["official_sources"])},
            {"step": 3, "stage": "PLANEJAMENTO", "ok": True},
            {"step": 4, "stage": "PRODUÇÃO", "ok": True},
            {"step": 5, "stage": "ADAPTAÇÃO (DUA)", "ok": True},
            {"step": 6, "stage": "REVISÃO", "ok": qa_report["ok"]},
            {"step": 7, "stage": "VALIDAÇÃO (13 critérios)", "ok": qa_report["ok"]},
            {"step": 8, "stage": "PUBLICAÇÃO VERIFICADA", "ok": exports["ok"]},
        ]

        return {
            "ok": bool(exports["ok"] and qa_report["ok"]),
            "slug": slug,
            "stages": stages,
            "agents_count": len(EDUCA_AGENTS),
            "ute_collaboration_active": ute_collab is not None,
            "curriculum": curriculum,
            "content": content,
            "adaptation": adaptation,
            "assessment": assessment,
            "visual_alt_text": visual["alt_text"],
            "exports": exports,
            "quality_report": qa_report,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }


def produzir_material_educacional(**kwargs: Any) -> dict[str, Any]:
    return OnixEducaOrchestrator().produzir(**kwargs)


def gerar_html_educa_studio() -> str:
    """Painel Web interativo do ONIX EDUCA em `/educa`."""
    lvl_opts = "".join(f"<option value='{k}'>{v['label']}</option>" for k, v in EDUCATION_LEVELS.items())
    area_opts = "".join(f"<option value='{k}'>{v['label']}</option>" for k, v in KNOWLEDGE_AREAS.items())
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>ONIX EDUCA — Universal Education Engine</title>
<link rel="icon" type="image/svg+xml" href="/onix-icon.svg" />
<style>
  body {{ margin:0; background:#070c17; color:#e2e8f0; font-family:system-ui,sans-serif; padding:24px; }}
  .wrap {{ max-width:980px; margin:0 auto; }}
  .card {{ background:#0f172a; border:1px solid #1e293b; border-radius:14px; padding:18px; margin-bottom:16px; }}
  label {{ display:block; font-size:0.84rem; color:#94a3b8; margin-bottom:4px; }}
  input, select {{ width:100%; padding:10px; border-radius:8px; border:1px solid #334155; background:#090d16; color:#f1f5f9; margin-bottom:10px; }}
  button {{ background:#0284c7; color:#fff; border:none; border-radius:8px; padding:10px 18px; font-weight:700; cursor:pointer; }}
  pre {{ background:#020617; padding:14px; border-radius:10px; overflow:auto; max-height:420px; font-size:0.82rem; }}
</style>
</head>
<body>
<div class="wrap">
  <h1 style="color:#38bdf8;margin-top:0">🎓 ONIX EDUCA — Universal Education Engine</h1>
  <p style="color:#94a3b8">15 Agentes Educacionais • 8 Etapas • 7 Níveis de Ensino • 12 Áreas • DUA • Exportação Real (MD, HTML, DOCX, CSV, SCORM 1.2, SVG).</p>
  <div class="card">
    <label>Assunto / Tema</label>
    <input id="topic" value="Introdução à Ciência de Dados e Estatística" />
    <label>Nível de Ensino</label>
    <select id="level">{lvl_opts}</select>
    <label>Área do Conhecimento</label>
    <select id="area">{area_opts}</select>
    <button onclick="gerar()">✨ Produzir Material Completo (8 Etapas + Exportação)</button>
  </div>
  <div class="card">
    <h3 style="margin-top:0">Resultado e Relatório de Qualidade</h3>
    <pre id="out">Clique no botão acima para gerar e validar um pacote educacional completo.</pre>
  </div>
</div>
<script>
async function gerar() {{
  const out = document.getElementById('out');
  out.textContent = 'Executando 8 etapas com os 15 agentes do ONIX EDUCA...';
  const hdrs = {{ 'Content-Type': 'application/json' }};
  const tok = localStorage.getItem('onix_token') || '';
  if (tok) hdrs['X-Onix-Token'] = tok;
  const r = await fetch('/api/v1/educa/produce', {{
    method: 'POST',
    credentials: 'same-origin',
    headers: hdrs,
    body: JSON.stringify({{
      topic: document.getElementById('topic').value,
      level: document.getElementById('level').value,
      area: document.getElementById('area').value
    }})
  }});
  const data = await r.json();
  out.textContent = r.status === 401 ? 'Faça login no painel principal (/) antes de produzir materiais.' : JSON.stringify(data, null, 2);
}}
</script>
</body>
</html>"""
