# ONIX CREATIVE ENGINE — Diagnóstico & Arquitetura Multimodal

## 1. Diagnóstico das Capacidades Existentes e Ferramentas no Host

- **Motores já operacionais reutilizados (zero duplicação):**
  - `ONIX CORE` + `web_ui.py` (servidor HTTP endurecido, RBAC, WAF, probes).
  - `ONIX DEV ENGINE` (`onix/dev_engine/`) para criação completa de software/apps/APIs/Git/ZIP.
  - `ONIX UTE` (`onix/ute/`) para os 25 domínios tecnológicos e 34 linguagens.
  - `ONIX EDUCA` (`onix/educa/`) para materiais didáticos, DOCX OOXML e SCORM 1.2.
- **Ferramentas externas de mídia/CAD:** `ffmpeg`, `blender`, `openscad`, `freecadcmd`, `kicad-cli`, `inkscape`, `imagemagick` são sondadas dinamicamente em runtime. Quando ausentes no host, o **ONIX CREATIVE ENGINE** gera **arquivos-fonte reais e editáveis** em Python 100% stdlib (`.svg`, `.wav` PCM 16-bit, `.srt`, `.obj`, `.stl`, `.scad`, `.ino`, `.cir`, `.csv`, `.html` interativo, `.md`, `.docx`) e classifica honestamente a maturidade no **ONIX CREATION CAPABILITY CENTER** (Nível 0..5).

---

## 2. Pacote Modular `onix/creative/`

```text
onix/creative/
├── __init__.py
├── catalog.py       # 19 Agentes Criativos + ONIX CREATION CAPABILITY CENTER (Nível 0..5)
├── studios.py       # Produtores reais de artefatos editáveis e verificáveis (SHA-256)
└── orchestrator.py  # ONIX UNIVERSAL CREATION ORCHESTRATOR (15 etapas + multi-domínio + QA + Painel `/creative`)
```

---

## 3. Segurança, Direitos Autorais e Validação Técnica

- Nunca reproduzir marcas, obras protegidas ou vozes/identidades sem autorização.
- Projetos de engenharia/arquitetura incluem aviso explícito de validação por profissional habilitado (CREA/CAU) quando exigirem responsabilidade técnica.
- Projetos comerciais e científicos nunca inventam clientes, faturamento, experimentos ou resultados empíricos.
- Todo artefato gerado passa por verificação física de existência, tamanho > 0 e hash `SHA-256`.
