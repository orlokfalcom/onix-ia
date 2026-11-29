#!/usr/bin/env python3
"""
ONIX Skill — Radar Global de IAs & GitHub Ecosystem Fetcher (ai_radar.py)

Consulta a API pública do GitHub (`https://api.github.com/repos/...`) usando
apenas a biblioteca padrão do Python 3.10+ (`urllib`), baixa metadados reais
(estrelas, descrição, linguagem, licença, tópicos e atualização) das principais
IAs, LLMs e frameworks de agentes open-source do mundo, salva em
`./memory/ai_ecosystem_catalog.json` e gera `./memory/knowledge_ai_ecosystem.md`
em linguagem humana para o auto-treino e evolução da ONIX.

Possui fallback offline completo caso a máquina esteja sem internet ou atinja
limite de taxa da API pública do GitHub.

Uso CLI:
  python3 skills/ai_radar.py sync
  python3 skills/ai_radar.py test
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
CATALOG_JSON = MEMORY_DIR / "ai_ecosystem_catalog.json"
KNOWLEDGE_MD = MEMORY_DIR / "knowledge_ai_ecosystem.md"

# Catálogo curado das principais IAs, LLMs, agentes e protocolos no GitHub
AI_REPOSITORIES: list[dict[str, str]] = [
    {"repo": "deepseek-ai/DeepSeek-R1", "category": "LLM / Reasoning", "feature_for_onix": "Raciocínio Chain-of-Thought nativo e auto-verificação antes de responder."},
    {"repo": "deepseek-ai/DeepSeek-V3", "category": "LLM / MoE", "feature_for_onix": "Eficiência Mixture-of-Experts para alta qualidade com baixo custo computacional."},
    {"repo": "QwenLM/Qwen3", "category": "LLM / Coding & General", "feature_for_onix": "Modelos open-weight Apache 2.0 otimizados para inferência local e código."},
    {"repo": "QwenLM/Qwen2.5-Coder", "category": "LLM / Coding", "feature_for_onix": "Especialista compacto em engenharia de software local (1.5B a 32B)."},
    {"repo": "meta-llama/llama-models", "category": "LLM / Foundation", "feature_for_onix": "Janelas de contexto extensas e compatibilidade universal em runtimes locais."},
    {"repo": "ollama/ollama", "category": "Inference Engine", "feature_for_onix": "Execução local-first de LLMs e embeddings em CPU ou GPU sem depender de nuvem."},
    {"repo": "ggml-org/llama.cpp", "category": "Inference Engine", "feature_for_onix": "Quantização GGUF e inferência eficiente em CPU/ARM/hardware modesto."},
    {"repo": "open-jarvis/OpenJarvis", "category": "Autonomous Agent", "feature_for_onix": "Agente contínuo `operative`, traces locais e loop de auto-melhoria."},
    {"repo": "All-Hands-AI/OpenHands", "category": "Coding Agent", "feature_for_onix": "Engenharia de software autônoma em sandbox com edição, testes e terminal."},
    {"repo": "langchain-ai/langgraph", "category": "Agent Orchestration", "feature_for_onix": "Grafos cíclicos com estado persistente, checkpoints e controle determinístico."},
    {"repo": "crewAIInc/crewAI", "category": "Multi-Agent", "feature_for_onix": "Equipes multi-agente baseadas em papéis (Pesquisador, Arquiteto, Engenheiro, Revisor)."},
    {"repo": "microsoft/autogen", "category": "Multi-Agent", "feature_for_onix": "Colaboração conversacional entre agentes e execução iterativa de código."},
    {"repo": "huggingface/smolagents", "category": "Code-as-Actions", "feature_for_onix": "Agentes minimalistas que expressam ações diretamente como código Python seguro."},
    {"repo": "pydantic/pydantic-ai", "category": "Type-Safe Agents", "feature_for_onix": "Validação estrita de entradas/saídas e contratos tipados para reduzir alucinações."},
    {"repo": "browser-use/browser-use", "category": "Web Automation", "feature_for_onix": "Interação autônoma com páginas web e fluxos visuais via DOM."},
    {"repo": "Aider-AI/aider", "category": "Coding Agent", "feature_for_onix": "Edição multi-arquivo orientada a Git com diffs limpos e validação automática."},
    {"repo": "cline/cline", "category": "Coding Agent", "feature_for_onix": "Agente de desenvolvimento iterativo com leitura/escrita controlada e aprovação segura."},
    {"repo": "letta-ai/letta", "category": "Agent Memory", "feature_for_onix": "Memória estilo sistema operacional (core memory + archival storage entre sessões)."},
    {"repo": "mem0ai/mem0", "category": "Agent Memory", "feature_for_onix": "Recuperação multi-sinal combinando vetores semânticos, lexical e grafo de entidades."},
    {"repo": "stanfordnlp/dspy", "category": "Self-Optimization", "feature_for_onix": "Otimização programática de prompts e pipelines baseada em métricas reais (Evals)."},
    {"repo": "modelcontextprotocol/servers", "category": "Tool Protocol (MCP)", "feature_for_onix": "Protocolo padronizado MCP para conectar agentes a arquivos, Git, bancos e APIs."},
    {"repo": "microsoft/graphrag", "category": "GraphRAG", "feature_for_onix": "Extração de entidades e relações em grafo para raciocínio multi-salto sobre documentos."},
]


def buscar_repo_github(repo: str, timeout_s: float = 4.0) -> dict[str, Any]:
    """Consulta metadados públicos de um repositório na API do GitHub."""
    url = f"https://api.github.com/repos/{repo}"
    headers = {
        "User-Agent": "ONIX-AI-Radar/2.5",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
            lic = d.get("license") or {}
            return {
                "fetched_live": True,
                "stars": int(d.get("stargazers_count", 0)),
                "language": d.get("language") or "N/A",
                "license": lic.get("spdx_id") or "N/A",
                "description": (d.get("description") or "").strip(),
                "topics": d.get("topics") or [],
                "updated_at": str(d.get("pushed_at") or "")[:10],
                "url": d.get("html_url") or f"https://github.com/{repo}",
            }
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return {
            "fetched_live": False,
            "stars": 0,
            "language": "N/A",
            "license": "N/A",
            "description": "",
            "topics": [],
            "updated_at": "",
            "url": f"https://github.com/{repo}",
        }


def sincronizar_ecossistema(
    online: bool = True,
    catalog_path: Path = CATALOG_JSON,
    knowledge_path: Path = KNOWLEDGE_MD,
) -> dict[str, Any]:
    """Baixa metadados do GitHub e gera catálogo JSON + base Markdown para a ONIX."""
    itens: list[dict[str, Any]] = []
    live_ok = 0

    for entry in AI_REPOSITORIES:
        meta = buscar_repo_github(entry["repo"]) if online else {
            "fetched_live": False,
            "stars": 0,
            "language": "N/A",
            "license": "N/A",
            "description": "",
            "topics": [],
            "updated_at": "",
            "url": f"https://github.com/{entry['repo']}",
        }
        if meta["fetched_live"]:
            live_ok += 1
        itens.append({**entry, **meta})

    itens.sort(key=lambda x: x["stars"], reverse=True)
    catalogo = {
        "synced_at": dt.datetime.now().isoformat(timespec="seconds"),
        "total_repositories": len(itens),
        "fetched_live_count": live_ok,
        "repositories": itens,
    }

    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(catalogo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    linhas = [
        "# Ecossistema Global de IAs Open-Source no GitHub (Base ONIX)",
        "",
        f"Sincronizado em {catalogo['synced_at']} ({live_ok}/{len(itens)} repositórios consultados ao vivo via GitHub API).",
        "",
        "| Repositório | Categoria | Estrelas | Linguagem | Licença | Característica absorvida pela ONIX |",
        "|---|---|---:|---|---|---|",
    ]
    for it in itens:
        estrelas = f"{it['stars']:,}".replace(",", ".") if it["stars"] else "offline"
        linhas.append(
            f"| [{it['repo']}]({it['url']}) | {it['category']} | {estrelas} | "
            f"{it['language']} | {it['license']} | {it['feature_for_onix']} |"
        )

    linhas.append("\n## Detalhes Técnicos Coletados\n")
    for it in itens:
        desc = it["description"] or it["feature_for_onix"]
        topicos = ", ".join(it["topics"][:6]) if it["topics"] else it["category"]
        linhas.append(f"### {it['repo']} ({it['category']})")
        linhas.append(f"- **Descrição:** {desc}")
        linhas.append(f"- **Tópicos:** {topicos}")
        linhas.append(f"- **Recurso integrado na ONIX:** {it['feature_for_onix']}\n")

    knowledge_path.write_text("\n".join(linhas), encoding="utf-8")
    return catalogo


def self_test() -> bool:
    """Valida geração offline do catálogo e base Markdown em diretório temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        cat_p = tdp / "cat.json"
        md_p = tdp / "know.md"
        res = sincronizar_ecossistema(online=False, catalog_path=cat_p, knowledge_path=md_p)
        assert res["total_repositories"] >= 20
        assert cat_p.exists() and md_p.exists()
        assert "DeepSeek-R1" in md_p.read_text(encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Radar Global de IAs no GitHub da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_sync = sub.add_parser("sync", help="Baixa dados das principais IAs no GitHub.")
    p_sync.add_argument("--offline", action="store_true", help="Gera base sem consultar a internet.")
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("ai_radar self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    res = sincronizar_ecossistema(online=not args.offline)
    print(
        f"Sincronização concluída: {res['total_repositories']} IAs/frameworks catalogados "
        f"({res['fetched_live_count']} baixados ao vivo da API do GitHub)."
    )
    print(f"Catálogo JSON: {CATALOG_JSON}")
    print(f"Base de conhecimento: {KNOWLEDGE_MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
