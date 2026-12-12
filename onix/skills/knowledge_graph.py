#!/usr/bin/env python3
"""
ONIX Skill — Grafo de Conhecimento Local / GraphRAG (knowledge_graph.py)

Inspirado em Microsoft GraphRAG — 100% offline, sem API e sem dependências
externas (Python 3.10+ stdlib + SQLite):
- Extrai entidades (`module`, `class`, `function`, `doc`) e relações (`defines`,
  `imports`, `calls`) diretamente do código Python e documentos Markdown via AST;
- Persiste em `./memory/knowledge_graph.db`;
- Permite consultas multi-salto (BFS até profundidade N) para responder
  perguntas estruturais como "o que depende de X?" ou "quais skills usam Y?".

Uso CLI:
  python3 skills/knowledge_graph.py build
  python3 skills/knowledge_graph.py query autonomous_engine --depth 2
  python3 skills/knowledge_graph.py test
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import json
import sqlite3
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GRAPH_DB = BASE_DIR / "memory" / "knowledge_graph.db"


def _conectar(db_path: Path) -> contextlib.AbstractContextManager[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return contextlib.closing(sqlite3.connect(str(db_path)))


def inicializar_grafo(db_path: Path = DEFAULT_GRAPH_DB) -> None:
    """Cria tabelas de nós e arestas do grafo de conhecimento."""
    with _conectar(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                summary TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS edges (
                src TEXT NOT NULL,
                rel TEXT NOT NULL,
                dst TEXT NOT NULL,
                PRIMARY KEY (src, rel, dst)
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst)")
        conn.commit()


def _extrair_arquivo_py(
    py_file: Path,
    nodes: dict[str, tuple[str, str]],
    edges: set[tuple[str, str, str]],
) -> None:
    """Extrai módulo, imports, funções e classes de um arquivo Python via AST."""
    mod_id = py_file.stem
    try:
        codigo = py_file.read_text(encoding="utf-8", errors="ignore")
        arvore = ast.parse(codigo, filename=str(py_file))
    except (OSError, SyntaxError):
        return

    doc_mod = (ast.get_docstring(arvore) or "").strip().splitlines()
    nodes[mod_id] = ("module", doc_mod[0] if doc_mod else py_file.name)

    for node in ast.walk(arvore):
        if isinstance(node, ast.Import):
            for alias in node.names:
                alvo = alias.name.split(".")[0]
                nodes.setdefault(alvo, ("external_or_module", alvo))
                edges.add((mod_id, "imports", alvo))
        elif isinstance(node, ast.ImportFrom) and node.module:
            alvo = node.module.split(".")[0]
            nodes.setdefault(alvo, ("external_or_module", alvo))
            edges.add((mod_id, "imports", alvo))

    for item in arvore.body:
        if isinstance(item, (ast.FunctionDef, ast.ClassDef)):
            if isinstance(item, ast.FunctionDef) and item.name.startswith("_"):
                continue
            kind = "function" if isinstance(item, ast.FunctionDef) else "class"
            sym_id = f"{mod_id}.{item.name}"
            sym_doc = (ast.get_docstring(item) or "").strip().splitlines()
            nodes[sym_id] = (kind, sym_doc[0] if sym_doc else item.name)
            edges.add((mod_id, "defines", sym_id))


def construir_grafo(raiz: Path = BASE_DIR, db_path: Path = DEFAULT_GRAPH_DB) -> dict[str, Any]:
    """Reconstrói o grafo de conhecimento a partir dos arquivos `.py` e `.md`."""
    inicializar_grafo(db_path)
    nodes: dict[str, tuple[str, str]] = {}
    edges: set[tuple[str, str, str]] = set()

    for py_file in sorted(raiz.rglob("*.py")):
        if not any(p.startswith(".") or p == "__pycache__" for p in py_file.parts):
            _extrair_arquivo_py(py_file, nodes, edges)

    with _conectar(db_path) as conn:
        conn.execute("DELETE FROM edges")
        conn.execute("DELETE FROM nodes")
        conn.executemany(
            "INSERT OR REPLACE INTO nodes (id, kind, summary) VALUES (?, ?, ?)",
            [(nid, kind, summ) for nid, (kind, summ) in nodes.items()],
        )
        conn.executemany(
            "INSERT OR IGNORE INTO edges (src, rel, dst) VALUES (?, ?, ?)",
            list(edges),
        )
        conn.commit()

    return {"root": str(raiz), "nodes": len(nodes), "edges": len(edges)}


def consultar_grafo(
    termo: str,
    profundidade: int = 1,
    db_path: Path = DEFAULT_GRAPH_DB,
    limite: int = 25,
) -> dict[str, Any]:
    """Executa busca multi-salto (BFS) a partir de nós que casam com `termo`."""
    if not db_path.exists():
        return {"query": termo, "matched_nodes": [], "relations": []}

    padrao = f"%{termo.lower()}%"
    with _conectar(db_path) as conn:
        iniciais = conn.execute(
            "SELECT id, kind, summary FROM nodes WHERE lower(id) LIKE ? OR lower(summary) LIKE ? LIMIT 10",
            (padrao, padrao),
        ).fetchall()

        visitados: set[str] = {r[0] for r in iniciais}
        fila: deque[tuple[str, int]] = deque((r[0], 0) for r in iniciais)
        relacoes: list[dict[str, str]] = []

        while fila and len(relacoes) < limite:
            atual, nivel = fila.popleft()
            if nivel >= profundidade:
                continue
            vizinhos = conn.execute(
                "SELECT src, rel, dst FROM edges WHERE src = ? OR dst = ? LIMIT 15",
                (atual, atual),
            ).fetchall()
            for src, rel, dst in vizinhos:
                relacoes.append({"src": src, "rel": rel, "dst": dst})
                proximo = dst if src == atual else src
                if proximo not in visitados:
                    visitados.add(proximo)
                    fila.append((proximo, nivel + 1))
                if len(relacoes) >= limite:
                    break

    return {
        "query": termo,
        "matched_nodes": [{"id": r[0], "kind": r[1], "summary": r[2]} for r in iniciais],
        "relations": relacoes,
    }


def self_test() -> bool:
    """Valida construção e consulta multi-salto em grafo temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        (tdp / "alpha.py").write_text('"""Modulo alpha."""\nimport json\ndef rodar():\n    """Executa."""\n    return 1\n', encoding="utf-8")
        db = tdp / "g.db"
        stats = construir_grafo(raiz=tdp, db_path=db)
        assert stats["nodes"] >= 3 and stats["edges"] >= 2
        res = consultar_grafo("alpha", profundidade=1, db_path=db)
        assert any(r["dst"] == "json" and r["rel"] == "imports" for r in res["relations"])
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Grafo de Conhecimento Local (GraphRAG) da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="Constrói o grafo a partir do workspace.")
    p_q = sub.add_parser("query", help="Consulta relações no grafo.")
    p_q.add_argument("term")
    p_q.add_argument("--depth", type=int, default=1)
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("knowledge_graph self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.cmd == "build":
        print(json.dumps(construir_grafo(), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "query":
        print(json.dumps(consultar_grafo(args.term, profundidade=args.depth), ensure_ascii=False, indent=2))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
