"""Catálogo dos 19 Agentes Criativos e ONIX CREATION CAPABILITY CENTER (Nível 0..5 honesto)."""

from __future__ import annotations

import shutil
from typing import Any

CREATIVE_AGENTS: list[dict[str, str]] = [
    {"id": "C01", "name": "ONIX CONTENT", "role": "Conteúdo editorial, livros, e-books, relatórios e roteiros."},
    {"id": "C02", "name": "ONIX DESIGN", "role": "Identidade visual, logotipos SVG, banners e Design Systems."},
    {"id": "C03", "name": "ONIX IMAGE", "role": "Ilustrações vetoriais, infográficos, ícones e mockups."},
    {"id": "C04", "name": "ONIX VIDEO", "role": "Storyboards, roteiros, legendas SRT e cenas animadas HTML5."},
    {"id": "C05", "name": "ONIX AUDIO", "role": "Áudio WAV PCM original, vinhetas sonoras e roteiros de locução."},
    {"id": "C06", "name": "ONIX PRESENTATION", "role": "Apresentações executivas/pitch decks interativos HTML5."},
    {"id": "C07", "name": "ONIX 3D", "role": "Modelos 3D reais em Wavefront OBJ e STL para impressão 3D."},
    {"id": "C08", "name": "ONIX CAD", "role": "Modelagem paramétrica OpenSCAD, memorial descritivo e plantas conceituais."},
    {"id": "C09", "name": "ONIX ENGINEERING", "role": "Engenharia de produtos, listas de materiais (BOM) e manufatura."},
    {"id": "C10", "name": "ONIX ELECTRONICS", "role": "Circuitos SPICE, firmware Arduino/ESP32 (.ino) e BOM eletrônico."},
    {"id": "C11", "name": "ONIX AI FACTORY", "role": "Integração com pipelines de IA, RAG e modelos híbridos ONIX."},
    {"id": "C12", "name": "ONIX GAME", "role": "Jogos 2D HTML5 Canvas jogáveis e simuladores interativos."},
    {"id": "C13", "name": "ONIX WORKFLOW", "role": "Automações de processos, pipelines e workflows estruturados."},
    {"id": "C14", "name": "ONIX DATA PRODUCT", "role": "Planilhas analíticas CSV, simuladores financeiros e dashboards."},
    {"id": "C15", "name": "ONIX BUSINESS", "role": "Planos de negócios, propostas comerciais e catálogos (sem dados inventados)."},
    {"id": "C16", "name": "ONIX RESEARCH", "role": "Projetos de pesquisa, protocolos metodológicos e integridade científica."},
    {"id": "C17", "name": "ONIX DOCUMENT", "role": "Documentos reais MD, HTML, DOCX OOXML, CSV e pacotes ZIP."},
    {"id": "C18", "name": "ONIX EXPERIENCE", "role": "Experiências interativas, laboratórios virtuais e gêmeos digitais."},
    {"id": "C19", "name": "ONIX CREATIVE QA", "role": "Revisão de integridade, formato, acessibilidade, originalidade e direitos."},
]

CREATIVE_CAPABILITIES: list[dict[str, Any]] = [
    {"id": "content", "name": "ONIX CONTENT STUDIO", "formats": ["md", "html", "docx"], "ext_tool": None, "level_stdlib": 5},
    {"id": "design", "name": "ONIX DESIGN & IMAGE STUDIO", "formats": ["svg", "html", "css"], "ext_tool": "inkscape", "level_stdlib": 5},
    {"id": "presentation", "name": "ONIX PRESENTATION ENGINE", "formats": ["html_slides", "md"], "ext_tool": None, "level_stdlib": 5},
    {"id": "audio", "name": "ONIX AUDIO STUDIO", "formats": ["wav_pcm16", "md"], "ext_tool": "ffmpeg", "level_stdlib": 5},
    {"id": "video", "name": "ONIX VIDEO STUDIO", "formats": ["srt", "json_storyboard", "html_canvas"], "ext_tool": "ffmpeg", "level_stdlib": 3},
    {"id": "model_3d", "name": "ONIX 3D CREATOR", "formats": ["obj", "stl"], "ext_tool": "blender", "level_stdlib": 4},
    {"id": "cad_engineering", "name": "ONIX ENGINEERING & PRODUCT ENGINE", "formats": ["scad", "csv_bom", "md"], "ext_tool": "openscad", "level_stdlib": 3},
    {"id": "electronics", "name": "ONIX ELECTRONICS LAB", "formats": ["ino", "cir_spice", "csv_bom"], "ext_tool": "kicad-cli", "level_stdlib": 3},
    {"id": "game", "name": "ONIX GAME STUDIO", "formats": ["html5_game"], "ext_tool": None, "level_stdlib": 5},
    {"id": "data_product", "name": "ONIX DATA PRODUCT STUDIO", "formats": ["csv", "html_dashboard"], "ext_tool": None, "level_stdlib": 5},
    {"id": "business", "name": "ONIX BUSINESS CREATOR", "formats": ["md", "html"], "ext_tool": None, "level_stdlib": 5},
    {"id": "research", "name": "ONIX RESEARCH STUDIO", "formats": ["md", "json_protocol"], "ext_tool": None, "level_stdlib": 5},
    {"id": "workflow", "name": "ONIX WORKFLOW FACTORY", "formats": ["json_workflow", "py"], "ext_tool": None, "level_stdlib": 5},
    {"id": "software", "name": "ONIX TECHNOLOGY / DEV ENGINE", "formats": ["fullstack_repo", "zip"], "ext_tool": None, "level_stdlib": 5},
]

CREATION_LEVEL_LABELS: dict[int, str] = {
    0: "NÍVEL 0 — Não disponível",
    1: "NÍVEL 1 — Conhecimento conceitual",
    2: "NÍVEL 2 — Geração de conteúdo",
    3: "NÍVEL 3 — Criação de arquivos",
    4: "NÍVEL 4 — Edição e execução",
    5: "NÍVEL 5 — Produção integrada, testada e validada",
}


def detectar_ferramentas_criativas() -> dict[str, dict[str, Any]]:
    tools = ("ffmpeg", "blender", "openscad", "freecadcmd", "kicad-cli", "inkscape", "magick")
    return {t: {"available": bool(shutil.which(t)), "path": shutil.which(t)} for t in tools}


def gerar_creation_capability_center() -> dict[str, Any]:
    tools = detectar_ferramentas_criativas()
    caps = []
    for c in CREATIVE_CAPABILITIES:
        ext = c["ext_tool"]
        ext_ok = bool(ext and tools.get(ext, {}).get("available"))
        lv = 5 if ext_ok else int(c["level_stdlib"])
        caps.append({
            "id": c["id"],
            "name": c["name"],
            "formats_supported": c["formats"],
            "optional_external_tool": ext,
            "external_tool_installed": ext_ok,
            "maturity_level": lv,
            "maturity_label": CREATION_LEVEL_LABELS[lv],
            "estimated_cost": "R$ 0,00 (execução local 100% stdlib)",
            "restrictions": "Sem reprodução de obras/marcas/vozes de terceiros; projetos técnicos exigem validação por profissional habilitado.",
        })
    return {
        "ok": True,
        "panel": "ONIX CREATION CAPABILITY CENTER",
        "agents_count": len(CREATIVE_AGENTS),
        "capabilities_total": len(caps),
        "external_tools": tools,
        "capabilities": caps,
    }
