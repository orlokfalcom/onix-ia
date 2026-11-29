#!/usr/bin/env python3
"""
ONIX Skill — Sintetizador de Documentos Markdown/TXT (doc_synthesizer.py)

Extrai títulos, termos-chave e resumos extrativos de documentos locais sem API.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

WORD_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{4,}")


def sintetizar_documento(caminho: Path) -> dict[str, Any]:
    """Extrai estrutura e palavras-chave principais de um documento textual."""
    texto = caminho.read_text(encoding="utf-8", errors="ignore")
    titulos = [ln.lstrip("# ").strip() for ln in texto.splitlines() if ln.strip().startswith("#")]
    palavras = Counter(w.lower() for w in WORD_RE.findall(texto))
    paragrafos = [p.strip() for p in texto.split("\n\n") if len(p.strip()) > 30]
    return {
        "file": caminho.name,
        "headings": titulos[:10],
        "top_terms": [t for t, _ in palavras.most_common(10)],
        "lead_summary": paragrafos[0][:300] if paragrafos else texto[:300],
    }


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "nota.md"
        p.write_text("# Plano ONIX\n\nA arquitetura local garante autonomia total em qualquer hardware.\n", encoding="utf-8")
        res = sintetizar_documento(p)
        assert res["headings"] == ["Plano ONIX"] and "arquitetura" in res["top_terms"]
    return True


def main() -> int:
    alvo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "memory"
    docs = [sintetizar_documento(p) for p in sorted(alvo.glob("*.md"))]
    print(json.dumps(docs, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
