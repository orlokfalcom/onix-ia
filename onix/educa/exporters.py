"""Exportadores Reais Verificados do ONIX EDUCA (100% Python stdlib: MD, HTML, DOCX OOXML, CSV, SCORM 1.2, SVG)."""

from __future__ import annotations

import csv
import hashlib
import html
import io
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape


def _verificar_arquivo(p: Path) -> dict[str, Any]:
    exists = p.is_file()
    size = p.stat().st_size if exists else 0
    sha = hashlib.sha256(p.read_bytes()).hexdigest()[:16] if exists and size > 0 else ""
    return {"path": str(p), "name": p.name, "ok": exists and size > 0, "size_bytes": size, "sha256": sha}


def _escrever_docx_ooxml(dest: Path, titulo: str, paragrafos: list[str]) -> None:
    """Gera arquivo `.docx` OOXML real válido sem dependências externas."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    body_xml = [f"<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>{xml_escape(titulo)}</w:t></w:r></w:p>"]
    for par in paragrafos:
        body_xml.append(f"<w:p><w:r><w:t xml:space=\"preserve\">{xml_escape(par)}</w:t></w:r></w:p>")
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(body_xml)}<w:sectPr/></w:body></w:document>"
    )
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def _escrever_scorm12_zip(dest: Path, slug: str, titulo: str, html_body: str, svg_body: str) -> None:
    """Gera pacote SCORM 1.2 válido (imsmanifest.xml + index.html + diagrama.svg) para Moodle/Canvas."""
    manifest = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<manifest identifier="ONIX_{xml_escape(slug)}" version="1.0" '
        'xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" '
        'xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2">\n'
        "  <metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>\n"
        '  <organizations default="ORG1">\n'
        f'    <organization identifier="ORG1"><title>{xml_escape(titulo)}</title>'
        f'<item identifier="ITEM1" identifierref="RES1"><title>{xml_escape(titulo)}</title></item></organization>\n'
        "  </organizations>\n"
        '  <resources><resource identifier="RES1" type="webcontent" adlcp:scormtype="sco" href="index.html">'
        '<file href="index.html"/><file href="diagrama.svg"/></resource></resources>\n'
        "</manifest>\n"
    )
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("imsmanifest.xml", manifest)
        zf.writestr("index.html", html_body)
        zf.writestr("diagrama.svg", svg_body)


def exportar_pacote_educacional(
    *,
    out_dir: Path,
    slug: str,
    curriculum: dict[str, Any],
    content: dict[str, Any],
    adaptation: dict[str, Any],
    assessment: dict[str, Any],
    visual: dict[str, Any],
) -> dict[str, Any]:
    """Exporta e verifica a integridade de todos os artefatos reais em disco."""
    out_dir.mkdir(parents=True, exist_ok=True)
    titulo = f"{content['topic']} — {curriculum['level_label']}"

    # 1. SVG Didático
    svg_path = out_dir / "diagrama.svg"
    svg_path.write_text(visual["svg_content"], encoding="utf-8")

    # 2. Markdown Completo
    md_lines = [
        f"# {titulo}",
        "",
        f"- **Disciplina:** {curriculum['discipline']} ({curriculum['area_label']})",
        f"- **Referência Curricular:** {', '.join(curriculum['official_sources'])}",
        f"- **Profundidade:** {adaptation['depth_label']} | **Estratégia:** {adaptation['pedagogical_strategy']}",
        "",
        "## Objetivos de Aprendizagem",
        *[f"- {o}" for o in curriculum["learning_objectives"]],
        "",
    ]
    for sec in content["sections"]:
        md_lines.extend([f"## {sec['title']}", sec["body"], ""])
    md_lines.extend([
        "## Versão Simplificada e Acessível (DUA)",
        adaptation["dua_accessibility"]["plain_language_version"],
        "",
        f"## Mapa Conceitual Visual\n![{visual['alt_text']}](diagrama.svg)",
        "",
        f"## Avaliação ({assessment['assessment_type']})",
    ])
    for q in assessment["questions"]:
        md_lines.append(f"**Questão {q['number']} ({q['difficulty']}):** {q['stem']}")
        for lt, txt in q["options"].items():
            md_lines.append(f"- {lt}) {txt}")
        md_lines.append("")
    md_lines.append("## Gabarito Comentado (Separado)")
    for g in assessment["answer_key_separated"]:
        md_lines.append(f"- **Q{g['number']}: {g['correct_option']}** — {g['commented_rationale']}")
    md_lines.extend(["", "## Referências", *[f"- {r}" for r in content["references"]]])
    md_text = "\n".join(md_lines) + "\n"
    md_path = out_dir / f"{slug}.md"
    md_path.write_text(md_text, encoding="utf-8")

    # 3. HTML5 Acessível (WCAG/DUA + print-ready)
    html_sections = "".join(
        f"<section><h2>{html.escape(s['title'])}</h2><p>{html.escape(s['body']).replace(chr(10), '<br/>')}</p></section>"
        for s in content["sections"]
    )
    html_qs = "".join(
        f"<article><h3>Questão {q['number']} ({html.escape(q['difficulty'])})</h3><p>{html.escape(q['stem'])}</p><ul>"
        + "".join(f"<li><b>{lt})</b> {html.escape(txt)}</li>" for lt, txt in q["options"].items())
        + "</ul></article>"
        for q in assessment["questions"]
    )
    html_gab = "".join(
        f"<li><b>Q{g['number']}: {g['correct_option']}</b> — {html.escape(g['commented_rationale'])}</li>"
        for g in assessment["answer_key_separated"]
    )
    html_doc = (
        f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'/>"
        f"<meta name='viewport' content='width=device-width,initial-scale=1'/>"
        f"<title>{html.escape(titulo)}</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;line-height:1.6;color:#0f172a;background:#f8fafc}"
        "header{border-bottom:2px solid #0284c7;padding-bottom:12px;margin-bottom:20px}section,article{background:#fff;padding:16px;border-radius:10px;border:1px solid #cbd5e1;margin-bottom:14px}"
        "@media print{body{background:#fff}section,article{break-inside:avoid}}</style></head><body>"
        f"<header role='banner'><h1>{html.escape(titulo)}</h1><p>{html.escape(curriculum['discipline'])} • {html.escape(adaptation['depth_label'])}</p></header>"
        f"<main role='main'>{html_sections}<section><h2>Mapa Conceitual</h2><img src='diagrama.svg' alt='{html.escape(visual['alt_text'])}' style='max-width:100%'/></section>"
        f"<section><h2>Versão Acessível (DUA)</h2><p>{html.escape(adaptation['dua_accessibility']['plain_language_version']).replace(chr(10), '<br/>')}</p></section>"
        f"<section><h2>Avaliação</h2>{html_qs}</section>"
        f"<section><h2>Gabarito Comentado</h2><ul>{html_gab}</ul></section></main></body></html>"
    )
    html_path = out_dir / f"{slug}.html"
    html_path.write_text(html_doc, encoding="utf-8")

    # 4. CSV (Banco de Questões para Excel / Google Forms / Moodle)
    csv_path = out_dir / f"{slug}_avaliacao.csv"
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["numero", "dificuldade", "enunciado", "A", "B", "C", "D", "gabarito", "comentario"])
    for q, g in zip(assessment["questions"], assessment["answer_key_separated"]):
        writer.writerow([q["number"], q["difficulty"], q["stem"], q["options"]["A"], q["options"]["B"], q["options"]["C"], q["options"]["D"], g["correct_option"], g["commented_rationale"]])
    csv_path.write_text(buf.getvalue(), encoding="utf-8")

    # 5. DOCX OOXML Real (Word / LibreOffice / Google Docs)
    docx_path = out_dir / f"{slug}.docx"
    docx_pars = [f"Disciplina: {curriculum['discipline']} | Nível: {curriculum['level_label']}"]
    for s in content["sections"]:
        docx_pars.extend([s["title"], s["body"]])
    docx_pars.append(adaptation["dua_accessibility"]["plain_language_version"])
    _escrever_docx_ooxml(docx_path, titulo, docx_pars)

    # 6. SCORM 1.2 ZIP Real (Moodle / Canvas / Blackboard)
    scorm_path = out_dir / f"{slug}_scorm12.zip"
    _escrever_scorm12_zip(scorm_path, slug, titulo, html_doc, visual["svg_content"])

    verified = [_verificar_arquivo(p) for p in (md_path, html_path, docx_path, csv_path, scorm_path, svg_path)]
    return {
        "ok": all(v["ok"] for v in verified),
        "output_dir": str(out_dir),
        "files": verified,
        "unsupported_without_external_libs": ["pdf_native (use print-to-PDF no HTML)", "pptx_native", "xlsx_native"],
    }
