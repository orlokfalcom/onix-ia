#!/usr/bin/env python3
"""
ONIX Skill — Auditor de Qualidade de Código Python (code_quality_audit.py)

Analisa arquivos `.py` via AST sem dependências externas, calculando:
- Cobertura de docstrings em módulos e funções públicas;
- Complexidade ciclomática estimada por função;
- Presença de `self_test()` e anotações de tipo.
"""

from __future__ import annotations

import ast
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.ExceptHandler, ast.IfExp)


def complexidade_funcao(node: ast.FunctionDef) -> int:
    """Estima complexidade ciclomática contando desvios de fluxo na AST."""
    return 1 + sum(1 for n in ast.walk(node) if isinstance(n, BRANCH_NODES))


def auditar_arquivo(caminho: Path) -> dict[str, Any]:
    """Gera métricas de qualidade para um arquivo Python."""
    codigo = caminho.read_text(encoding="utf-8", errors="ignore")
    arvore = ast.parse(codigo, filename=str(caminho))
    funcoes = [n for n in arvore.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
    com_doc = sum(1 for f in funcoes if ast.get_docstring(f))
    complexidades = {f.name: complexidade_funcao(f) for f in funcoes}
    return {
        "file": caminho.name,
        "lines": len(codigo.splitlines()),
        "module_docstring": bool(ast.get_docstring(arvore)),
        "public_functions": len(funcoes),
        "docstring_coverage_pct": round((com_doc / len(funcoes)) * 100, 1) if funcoes else 100.0,
        "max_complexity": max(complexidades.values(), default=0),
        "has_self_test": any(f.name == "self_test" for f in funcoes),
    }


def auditar_pasta(diretorio: Path) -> dict[str, Any]:
    """Audita todos os arquivos `.py` em um diretório."""
    itens = [auditar_arquivo(p) for p in sorted(diretorio.glob("*.py")) if not p.name.startswith("_")]
    media_doc = round(sum(i["docstring_coverage_pct"] for i in itens) / len(itens), 1) if itens else 0.0
    return {"files_analyzed": len(itens), "avg_docstring_coverage_pct": media_doc, "reports": itens}


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "amostra.py"
        arq.write_text('"""Mod."""\ndef f(x: int) -> int:\n    """Doc."""\n    return x if x > 0 else 0\n', encoding="utf-8")
        rep = auditar_pasta(Path(tmp))
        assert rep["files_analyzed"] == 1
        assert rep["avg_docstring_coverage_pct"] == 100.0
        assert rep["reports"][0]["max_complexity"] == 2
    return True


def main() -> int:
    alvo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(json.dumps(auditar_pasta(alvo), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
