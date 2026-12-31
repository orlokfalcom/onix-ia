#!/usr/bin/env python3
"""
ONIX Skill — Registro, Descoberta e Regressão de Skills (skill_registry.py)

Inspirado em Voyager, OpenHands e Model Context Protocol (MCP):
- Descobre automaticamente todos os módulos Python em `./skills/`;
- Extrai docstring, funções públicas e assinaturas via AST (sem executar código);
- Gera catálogo padronizado em `./memory/skills_catalog.json`;
- Executa suíte de regressão rodando `self_test()` de cada skill registrada.

Uso CLI:
  python3 skills/skill_registry.py index
  python3 skills/skill_registry.py verify
  python3 skills/skill_registry.py test
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
CATALOG_PATH = BASE_DIR / "memory" / "skills_catalog.json"

# P5 — Consolidação arquitetural sem quebra de retrocompatibilidade:
# mapeia skills legadas/sobrepostas para sua skill canônica preferencial.
CANONICAL_SKILL_ALIASES: dict[str, str] = {
    "moe_block_router": "moe_neural_router",
    "moe_cortex_router": "moe_neural_router",
    "tesseract_scenario_simulator": "tesseract_4d_simulator",
    "auto_treino_2026_revisar": "auto_training_orchestrator_v6",
}


def resolver_skill_canonica(nome: str) -> str:
    """Retorna o nome da skill canônica consolidada (ou o próprio nome se já for canônica)."""
    k = (nome or "").strip().removesuffix(".py")
    return CANONICAL_SKILL_ALIASES.get(k, k)


def inspecionar_arquivo_skill(caminho: Path) -> dict[str, Any]:
    """Analisa uma skill Python via AST e retorna metadados no formato de ferramenta."""
    codigo = caminho.read_text(encoding="utf-8")
    arvore = ast.parse(codigo, filename=str(caminho))
    docstring = (ast.get_docstring(arvore) or "").strip()

    funcoes: list[dict[str, Any]] = []
    possui_self_test = False

    for node in arvore.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            if node.name == "self_test":
                possui_self_test = True
            params = [arg.arg for arg in node.args.args]
            funcoes.append(
                {
                    "name": node.name,
                    "params": params,
                    "description": (ast.get_docstring(node) or "").strip().splitlines()[0]
                    if ast.get_docstring(node)
                    else "",
                }
            )

    return {
        "name": caminho.stem,
        "path": str(caminho.relative_to(caminho.parent.parent)).replace("\\", "/"),
        "summary": docstring.splitlines()[0] if docstring else "Skill sem descrição.",
        "has_self_test": possui_self_test,
        "functions": funcoes,
        "updated_at": dt.datetime.fromtimestamp(caminho.stat().st_mtime).isoformat(
            timespec="seconds"
        ),
    }


def indexar_skills(
    skills_dir: Path = SKILLS_DIR,
    catalog_path: Path = CATALOG_PATH,
    forcar: bool = False,
) -> dict[str, Any]:
    """
    Indexa todas as skills de `./skills/` e grava o catálogo JSON.
    Usa cache incremental por timestamp (`mtime_ns`) para evitar re-parse AST
    quando nenhum arquivo mudou, acelerando drasticamente a inicialização.
    """
    arquivos = (
        [a for a in sorted(skills_dir.glob("*.py")) if not a.name.startswith("_")]
        if skills_dir.exists()
        else []
    )
    assinatura = {a.name: a.stat().st_mtime_ns for a in arquivos}

    if not forcar and catalog_path.exists():
        try:
            anterior = json.loads(catalog_path.read_text(encoding="utf-8"))
            if anterior.get("mtime_signature") == assinatura:
                return anterior
        except (OSError, ValueError):
            pass

    itens: list[dict[str, Any]] = []
    for arquivo in arquivos:
        try:
            itens.append(inspecionar_arquivo_skill(arquivo))
        except SyntaxError as exc:
            itens.append(
                {
                    "name": arquivo.stem,
                    "path": str(arquivo.relative_to(arquivo.parent.parent)).replace("\\", "/"),
                    "summary": f"ERRO DE SINTAXE: {exc}",
                    "has_self_test": False,
                    "functions": [],
                    "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
                }
            )

    catalogo = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "count": len(itens),
        "canonical_aliases": dict(CANONICAL_SKILL_ALIASES),
        "mtime_signature": assinatura,
        "skills": itens,
    }
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(
        json.dumps(catalogo, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return catalogo


def verificar_skills(skills_dir: Path = SKILLS_DIR) -> dict[str, Any]:
    """Executa `self_test()` em todas as skills que expõem essa função."""
    relatorio: dict[str, Any] = {"passed": [], "failed": [], "skipped": []}
    if not skills_dir.exists():
        return relatorio

    for arquivo in sorted(skills_dir.glob("*.py")):
        if arquivo.name.startswith("_") or arquivo.name == Path(__file__).name:
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"onix_skill_{arquivo.stem}", arquivo)
            if spec is None or spec.loader is None:
                relatorio["skipped"].append(arquivo.name)
                continue
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
            fn = getattr(modulo, "self_test", None)
            if callable(fn):
                ok = bool(fn())
                if ok:
                    relatorio["passed"].append(arquivo.name)
                else:
                    relatorio["failed"].append({"skill": arquivo.name, "error": "self_test retornou False"})
            else:
                relatorio["skipped"].append(arquivo.name)
        except Exception as exc:
            relatorio["failed"].append({"skill": arquivo.name, "error": str(exc)})

    return relatorio


def self_test() -> bool:
    """Valida inspeção AST do próprio módulo."""
    meta = inspecionar_arquivo_skill(Path(__file__))
    assert meta["name"] == "skill_registry"
    assert meta["has_self_test"] is True
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Catálogo e regressão de skills da ONIX.")
    parser.add_argument("action", choices=["index", "verify", "test"])
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("skill_registry self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.action == "index":
        cat = indexar_skills()
        print(f"Catálogo atualizado: {cat['count']} skills em {CATALOG_PATH}")
        return 0

    if args.action == "verify":
        rep = verificar_skills()
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 1 if rep["failed"] else 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
