#!/usr/bin/env python3
"""
ONIX Skill — Pesquisa Profunda Local / Deep Research (deep_researcher.py)

Inspirado em Perplexity Deep Research, Gemini Deep Research e OpenAI Deep Research:
Decompõe uma pergunta complexa em sub-perguntas focadas, cruza todas as bases
locais da ONIX (`knowledge_base.db`, `semantic_memory.db`, `knowledge_graph.db`),
deduplica evidências e gera um relatório completo em linguagem humana com citações.

Uso CLI:
  python3 skills/deep_researcher.py "arquitetura de segurança e memória da ONIX"
  python3 skills/deep_researcher.py --test
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
LOGS_DIR = BASE_DIR / "logs"
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from disk_trainer import buscar_conhecimento
except Exception:
    buscar_conhecimento = None  # type: ignore[assignment]

try:
    from knowledge_graph import consultar_grafo
except Exception:
    consultar_grafo = None  # type: ignore[assignment]

try:
    from offline_brain import resumir_texto_extrativo
except Exception:
    resumir_texto_extrativo = None  # type: ignore[assignment]


def decompor_subperguntas(tema: str) -> list[str]:
    """Gera sub-consultas complementares para ampliar cobertura da pesquisa."""
    limpo = tema.strip()
    return [
        limpo,
        f"arquitetura e funcionamento de {limpo}",
        f"segurança, qualidade e boas práticas em {limpo}",
    ]


def pesquisar_profundo(
    tema: str,
    salvar_relatorio: bool = False,
    usar_bases_locais: bool = True,
) -> dict[str, Any]:
    """Executa pesquisa multi-etapa cruzando disco, memória e grafo de conhecimento."""
    subperguntas = decompor_subperguntas(tema)
    evidencias: list[str] = []
    citacoes: list[str] = []
    conexoes_grafo: list[str] = []

    if usar_bases_locais and buscar_conhecimento is not None:
        for subq in subperguntas:
            for hit in buscar_conhecimento(subq, top_k=3):
                evidencias.append(hit["excerpt"])
                citacoes.append(f"{Path(hit['file_path']).name} (score={hit['score']})")

    if usar_bases_locais and consultar_grafo is not None:
        for termo in [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{4,}", tema)][:3]:
            g = consultar_grafo(termo, profundidade=1, limite=6)
            for rel in g.get("relations", [])[:4]:
                conexoes_grafo.append(f"{rel['src']} --{rel['rel']}--> {rel['dst']}")

    texto_base = "\n".join(evidencias)
    if texto_base and resumir_texto_extrativo is not None:
        sintese = resumir_texto_extrativo(texto_base, max_sentencas=5, consulta=tema)
    elif texto_base:
        sintese = texto_base[:600]
    else:
        sintese = (
            f"Ainda não há material indexado suficiente sobre '{tema}'. "
            "Execute `onix --train` para ampliar a base local de conhecimento."
        )

    citacoes_unicas = list(dict.fromkeys(citacoes))
    conexoes_unicas = list(dict.fromkeys(conexoes_grafo))

    relatorio: dict[str, Any] = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "topic": tema,
        "subqueries": subperguntas,
        "synthesis": sintese,
        "citations": citacoes_unicas[:10],
        "graph_connections": conexoes_unicas[:10],
        "report_file": None,
    }

    if salvar_relatorio:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", tema[:40]).strip("_") or "pesquisa"
        arq = LOGS_DIR / f"research_{slug}.md"
        arq.write_text(formatar_pesquisa_humana(relatorio) + "\n", encoding="utf-8")
        relatorio["report_file"] = str(arq)

    return relatorio


def formatar_pesquisa_humana(rel: dict[str, Any]) -> str:
    """Formata o dossiê de pesquisa profunda em português claro."""
    linhas = [
        f"# Dossiê de Pesquisa Profunda — {rel['topic']}",
        "",
        f"## Síntese Executiva",
        rel["synthesis"],
        "",
        "## Fontes Consultadas",
    ]
    if rel["citations"]:
        for c in rel["citations"]:
            linhas.append(f"- {c}")
    else:
        linhas.append("- Nenhuma fonte local específica encontrada.")

    if rel["graph_connections"]:
        linhas.append("\n## Conexões Estruturais (GraphRAG)")
        for g in rel["graph_connections"]:
            linhas.append(f"- `{g}`")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida decomposição e síntese de pesquisa profunda (modo rápido determinístico)."""
    subs = decompor_subperguntas("segurança OWASP")
    assert len(subs) == 3
    res = pesquisar_profundo("segurança OWASP", salvar_relatorio=False, usar_bases_locais=False)
    assert res["topic"] == "segurança OWASP" and isinstance(res["synthesis"], str)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Pesquisa Profunda Offline da ONIX.")
    parser.add_argument("topic", nargs="?", default="")
    parser.add_argument("--save", action="store_true", help="Salva dossiê em ./logs/.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("deep_researcher self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if not args.topic.strip():
        print("Informe um tema para pesquisa ou use --test.")
        return 1

    res = pesquisar_profundo(args.topic.strip(), salvar_relatorio=args.save)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar_pesquisa_humana(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
