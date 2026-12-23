# ONIX EDUCA — Universal Education Engine (Diagnóstico & Arquitetura)

## 1. Diagnóstico do Ambiente e Integração com o ONIX CORE / UTE

- **Núcleo Reaproveitado:** Integrado diretamente ao `ONIX CORE` e ao `ONIX UNIVERSAL TECHNOLOGY ENGINE (UTE)` (`onix/ute/`), compartilhando orquestração, segurança AST (`safety_guard`), pesquisa online Cache-First (`online_autonomous_research_engine.py`), memória técnica e servidor Web (`web_ui.py`).
- **Bibliotecas Documentais no Host:** `python-docx`, `reportlab`, `python-pptx`, `openpyxl` e `weasyprint` não estão instaladas localmente.
- **Exportadores Reais 100% Python Stdlib (verificados por integridade & SHA-256):**
  - `.md` (Markdown estruturado)
  - `.html` (HTML5 acessível WCAG/DUA, pronto para impressão/PDF e leitores de tela)
  - `.docx` (OOXML real gerado via `zipfile` + `word/document.xml`, compatível com Word/LibreOffice/Google Docs)
  - `.csv` (Banco de questões e gabaritos compatível com Excel/Google Sheets/Moodle)
  - `_scorm12.zip` (Pacote SCORM 1.2 real com `imsmanifest.xml` para Moodle/Canvas/Blackboard)
  - `.svg` (Diagramas conceituais didáticos com `<title>`, `<desc>` e `aria-label`)
- **Formatos que dependem de biblioteca externa (não simulados):** PDF nativo via `weasyprint`/`reportlab`, PPTX via `python-pptx` e XLSX nativo via `openpyxl`.

---

## 2. Arquitetura do Pacote `onix/educa/`

```text
onix/educa/
├── __init__.py       # Exportações públicas
├── curriculum.py     # ONIX CURRICULUM INTELLIGENCE (7 níveis, 12 áreas expansíveis, LDB/BNCC/CNCT/DCN sem inventar códigos)
├── engines.py        # Didactic Content + Adaptive Learning (Níveis 1..6 + DUA) + Assessment + Visual SVG
├── exporters.py      # Exportadores reais verificados (MD, HTML, DOCX OOXML, CSV, SCORM 1.2 ZIP, SVG)
├── agents.py         # 15 Agentes Especializados + Controle de Qualidade Educacional (13 critérios)
└── orchestrator.py   # Fluxo automatizado de 8 Etapas + colaboração com especialistas do ONIX UTE
```

---

## 3. Política de Rigor Curricular, Científico e Inclusivo

- **Zero códigos BNCC inventados:** referencia apenas documentos oficiais verificáveis (LDB Lei nº 9.394/1996, BNCC MEC 2018, CNCT MEC, DCNs CNE/CES) e sinaliza campos de adaptação curricular estadual/municipal.
- **Integridade científica:** nunca fabrica experimentos, dados empíricos, citações ou resultados.
- **Limites profissionais explícitos:** materiais de Saúde e Direito possuem caráter estritamente educacional e não substituem protocolos clínicos ou pareceres jurídicos.
- **DUA & Acessibilidade:** todo material inclui versão simplificada, descrição textual de diagramas SVG, contraste adequado e estrutura compatível com leitores de tela.
