#!/usr/bin/env python3
"""
ONIX Skill — Ponte Autônoma Multi-IA Online & Destilação de Conhecimento
(online_ai_bridge.py)

Permite que a ONIX interaja autonomamente com as principais IAs online via
suas APIs oficiais (quando as chaves estiverem configuradas no ambiente) e
destile o melhor conhecimento recebido diretamente para:
  - `./memory/training_dataset.jsonl` (dataset de fine-tuning contínuo);
  - `./memory/semantic_memory.db` (memória semântica de longo prazo).

Provedores suportados nativamente (100% Python 3.10+ stdlib `urllib`):
  - OpenAI (`OPENAI_API_KEY`)
  - Google Gemini (`GEMINI_API_KEY`)
  - Anthropic Claude (`ANTHROPIC_API_KEY`)
  - DeepSeek (`DEEPSEEK_API_KEY`)
  - Groq (`GROQ_API_KEY`)
  - OpenRouter (`OPENROUTER_API_KEY`)
  - Mistral (`MISTRAL_API_KEY`)
  - Ollama Local (fallback automático offline quando nenhuma chave online existe)

Uso CLI:
  python3 skills/online_ai_bridge.py providers
  python3 skills/online_ai_bridge.py distill "Boas práticas de arquiteturas de agentes"
  python3 skills/online_ai_bridge.py test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
DATASET_FILE = MEMORY_DIR / "training_dataset.jsonl"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

OPENAI_COMPAT_PROVIDERS: dict[str, dict[str, str]] = {
    "openai": {
        "env": "OPENAI_API_KEY",
        "url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-4o-mini",
    },
    "deepseek": {
        "env": "DEEPSEEK_API_KEY",
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
    },
    "groq": {
        "env": "GROQ_API_KEY",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "llama-3.3-70b-versatile",
    },
    "openrouter": {
        "env": "OPENROUTER_API_KEY",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "openai/gpt-4o-mini",
    },
    "mistral": {
        "env": "MISTRAL_API_KEY",
        "url": "https://api.mistral.ai/v1/chat/completions",
        "model": "mistral-small-latest",
    },
    "xai": {
        "env": "XAI_API_KEY",
        "url": "https://api.x.ai/v1/chat/completions",
        "model": "grok-3-mini",
    },
    "perplexity": {
        "env": "PERPLEXITY_API_KEY",
        "url": "https://api.perplexity.ai/chat/completions",
        "model": "sonar",
    },
    "cohere": {
        "env": "COHERE_API_KEY",
        "url": "https://api.cohere.ai/compatibility/v1/chat/completions",
        "model": "command-a-03-2025",
    },
    "qwen_dashscope": {
        "env": "DASHSCOPE_API_KEY",
        "url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions",
        "model": "qwen-plus",
    },
    "together": {
        "env": "TOGETHER_API_KEY",
        "url": "https://api.together.xyz/v1/chat/completions",
        "model": "meta-llama/Llama-4-Scout-17B-16E-Instruct",
    },
}


def listar_provedores_configurados() -> dict[str, bool]:
    """Verifica quais IAs online possuem chave configurada no ambiente atual."""
    status: dict[str, bool] = {}
    for nome, cfg in OPENAI_COMPAT_PROVIDERS.items():
        status[nome] = bool(os.environ.get(cfg["env"], "").strip())
    status["gemini"] = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    status["anthropic"] = bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())
    return status


def _consultar_openai_compat(nome: str, prompt: str, timeout_s: float = 25.0) -> Optional[str]:
    cfg = OPENAI_COMPAT_PROVIDERS[nome]
    key = os.environ.get(cfg["env"], "").strip()
    if not key:
        return None
    payload = json.dumps(
        {
            "model": cfg["model"],
            "messages": [
                {"role": "system", "content": "Responda de forma técnica, precisa, concisa e em português."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 500,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        cfg["url"],
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
            choices = d.get("choices") or []
            return str(choices[0]["message"]["content"]).strip() if choices else None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, KeyError):
        return None


def _consultar_gemini(prompt: str, timeout_s: float = 25.0) -> Optional[str]:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
            cands = d.get("candidates") or []
            parts = cands[0].get("content", {}).get("parts", []) if cands else []
            return str(parts[0].get("text", "")).strip() if parts else None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, KeyError):
        return None


def _consultar_anthropic(prompt: str, timeout_s: float = 25.0) -> Optional[str]:
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    payload = json.dumps(
        {
            "model": "claude-3-5-haiku-latest",
            "max_tokens": 500,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
            content = d.get("content") or []
            return str(content[0].get("text", "")).strip() if content else None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, KeyError):
        return None


def consultar_multi_ias_paralelo(prompt: str) -> dict[str, str]:
    """Consulta em paralelo todas as IAs online configuradas no ambiente."""
    ativos = [k for k, ok in listar_provedores_configurados().items() if ok]
    if not ativos:
        return {}

    respostas: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(ativos))) as pool:
        futuros: dict[concurrent.futures.Future[Optional[str]], str] = {}
        for prov in ativos:
            if prov == "gemini":
                futuros[pool.submit(_consultar_gemini, prompt)] = prov
            elif prov == "anthropic":
                futuros[pool.submit(_consultar_anthropic, prompt)] = prov
            else:
                futuros[pool.submit(_consultar_openai_compat, prov, prompt)] = prov

        for fut, prov in futuros.items():
            try:
                txt = fut.result(timeout=30.0)
                if txt:
                    respostas[prov] = txt
            except Exception:
                continue
    return respostas


def _buscar_titulo_wikipedia(tema: str, lang: str = "pt", timeout_s: float = 5.0) -> Optional[str]:
    """Localiza o título mais aderente na Wikipedia via API aberta de busca."""
    import re as _re
    limpo = _re.sub(
        r"^(?:quem|qual|quais|quando|onde|por\s+que|porque|como)\s+",
        "",
        tema.strip(),
        flags=_re.IGNORECASE,
    ).strip() or tema.strip()
    q = urllib.parse.quote(limpo)
    url = (
        f"https://{lang}.wikipedia.org/w/api.php"
        f"?action=query&list=search&srsearch={q}&srlimit=1&utf8=1&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "ONIX-Autonomous/2.5"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
            itens = d.get("query", {}).get("search", [])
            if itens and isinstance(itens[0], dict):
                return str(itens[0].get("title", "")).strip() or None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None
    return None


def _buscar_resumo_wikipedia_detalhado(tema: str, lang: str = "pt", timeout_s: float = 5.0) -> Optional[dict[str, str]]:
    """Retorna título, resumo e URL da Wikipedia pública (com busca inteligente)."""
    candidatos = [tema.strip()]
    titulo_encontrado = _buscar_titulo_wikipedia(tema, lang=lang, timeout_s=timeout_s)
    if titulo_encontrado and titulo_encontrado.lower() != tema.strip().lower():
        candidatos.insert(0, titulo_encontrado)

    for cand in candidatos:
        slug = urllib.parse.quote(cand.replace(" ", "_"))
        url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{slug}"
        req = urllib.request.Request(url, headers={"User-Agent": "ONIX-Autonomous/2.5"})
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                d = json.loads(resp.read().decode("utf-8", errors="replace"))
                ext = str(d.get("extract", "")).strip()
                if len(ext) >= 40:
                    page_url = (
                        d.get("content_urls", {}).get("desktop", {}).get("page")
                        or f"https://{lang}.wikipedia.org/wiki/{slug}"
                    )
                    return {
                        "title": str(d.get("title", cand)).strip(),
                        "extract": ext,
                        "url": str(page_url),
                        "lang": lang,
                    }
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            continue
    return None


def buscar_wikipedia_sem_chave(tema: str, lang: str = "pt", timeout_s: float = 5.0) -> Optional[str]:
    """Consulta a Wikipedia pública (CC-BY-SA) — 100% livre, sem API key."""
    res = _buscar_resumo_wikipedia_detalhado(tema, lang=lang, timeout_s=timeout_s)
    return res["extract"] if res else None


def _limpar_html_texto(bruto: str) -> str:
    """Remove tags HTML e decodifica entidades para texto limpo."""
    import html as _html
    import re as _re
    sem_tags = _re.sub(r"<[^>]+>", " ", bruto or "")
    return " ".join(_html.unescape(sem_tags).split())


def buscar_web_duckduckgo(tema: str, max_results: int = 4, timeout_s: float = 6.0) -> list[dict[str, str]]:
    """Busca resultados abertos na web via DuckDuckGo (Instant Answer + HTML Lite, sem API key)."""
    import re as _re
    resultados: list[dict[str, str]] = []
    q = urllib.parse.quote_plus(tema.strip())

    # 1. DuckDuckGo HTML Lite (resultados web reais com título, trecho e link)
    try:
        url_html = f"https://html.duckduckgo.com/html/?q={q}&kl=br-pt"
        req = urllib.request.Request(
            url_html,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ONIX/2.5",
                "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            corpo = resp.read().decode("utf-8", errors="replace")
        blocos = _re.findall(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>.*?'
            r'(?:<a[^>]+class="result__snippet"[^>]*>(.*?)</a>|<div[^>]+class="result__snippet"[^>]*>(.*?)</div>)',
            corpo,
            flags=_re.IGNORECASE | _re.DOTALL,
        )
        for href, tit_raw, sn1, sn2 in blocos:
            if len(resultados) >= max_results:
                break
            link = href
            if "uddg=" in href:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                link = qs.get("uddg", [href])[0]
            titulo = _limpar_html_texto(tit_raw)
            snippet = _limpar_html_texto(sn1 or sn2)
            if titulo and link.startswith("http"):
                resultados.append({"title": titulo, "snippet": snippet[:280], "url": link})
    except Exception:
        pass

    # 2. Fallback: DuckDuckGo Instant Answer JSON
    if not resultados:
        try:
            url_api = f"https://api.duckduckgo.com/?q={q}&format=json&no_html=1&skip_disambig=1"
            req = urllib.request.Request(url_api, headers={"User-Agent": "ONIX-Autonomous/2.5"})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            abst = str(data.get("AbstractText", "")).strip()
            if abst:
                resultados.append({
                    "title": str(data.get("Heading", tema)).strip() or tema,
                    "snippet": abst[:320],
                    "url": str(data.get("AbstractURL", "")).strip(),
                })
            for rel in data.get("RelatedTopics", [])[:max_results]:
                if isinstance(rel, dict) and rel.get("Text"):
                    resultados.append({
                        "title": str(rel.get("Text", ""))[:90],
                        "snippet": str(rel.get("Text", ""))[:260],
                        "url": str(rel.get("FirstURL", "")),
                    })
        except Exception:
            pass

    return resultados[:max_results]


def pesquisar_na_internet(tema: str, max_results: int = 4, timeout_s: float = 7.0) -> dict[str, Any]:
    """
    Executa pesquisa real na internet (100% Python stdlib, sem API keys):
    delega ao motor multi-fontes (`web_deep_researcher.py`: Wikipedia, Wikidata,
    DuckDuckGo, OpenAlex, arXiv, StackOverflow, GitHub, Hacker News e PubMed)
    com fallback direto para Wikipedia + DuckDuckGo.
    """
    consulta = tema.strip()
    if not consulta:
        return {
            "ok": False,
            "query": "",
            "wikipedia": None,
            "web_results": [],
            "summary": "Informe o tema que você deseja pesquisar na internet.",
        }

    try:
        try:
            from skills.web_deep_researcher import pesquisar_multi_fontes
        except ImportError:
            from web_deep_researcher import pesquisar_multi_fontes  # type: ignore[import-not-found]
        res_multi = pesquisar_multi_fontes(consulta, timeout_s=timeout_s, incluir_todas_fontes=True)
        if res_multi.get("ok"):
            return {
                "ok": True,
                "query": consulta,
                "wikipedia": res_multi.get("wikipedia"),
                "web_results": res_multi.get("items", []),
                "sources_consulted": res_multi.get("sources_consulted", []),
                "summary": res_multi.get("summary", ""),
            }
    except Exception:
        pass

    wiki_res: Optional[dict[str, str]] = None
    web_res: list[dict[str, str]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_wiki = pool.submit(_buscar_resumo_wikipedia_detalhado, consulta, "pt", timeout_s)
        f_web = pool.submit(buscar_web_duckduckgo, consulta, max_results, timeout_s)
        try:
            wiki_res = f_wiki.result(timeout=timeout_s + 1.5)
        except Exception:
            wiki_res = None
        if wiki_res is None:
            try:
                wiki_res = _buscar_resumo_wikipedia_detalhado(consulta, "en", timeout_s)
            except Exception:
                wiki_res = None
        try:
            web_res = f_web.result(timeout=timeout_s + 1.5)
        except Exception:
            web_res = []

    if not wiki_res and not web_res:
        return {
            "ok": False,
            "query": consulta,
            "wikipedia": None,
            "web_results": [],
            "summary": (
                f"Não consegui acessar resultados online para '{consulta}' no momento "
                "(verifique a conexão com a internet ou tente reformular o termo)."
            ),
        }

    linhas: list[str] = [f"Pesquisa na internet sobre: {consulta}", ""]
    if wiki_res:
        linhas.append(f"Resumo ({wiki_res['title']} — Wikipedia):")
        linhas.append(wiki_res["extract"][:900])
        if wiki_res.get("url"):
            linhas.append(f"Fonte: {wiki_res['url']}")
        linhas.append("")

    if web_res:
        linhas.append("Resultados encontrados na web:")
        for idx, item in enumerate(web_res, start=1):
            sn = f" — {item['snippet']}" if item.get("snippet") else ""
            link = f" ({item['url']})" if item.get("url") else ""
            linhas.append(f"{idx}. {item['title']}{sn}{link}")

    return {
        "ok": True,
        "query": consulta,
        "wikipedia": wiki_res,
        "web_results": web_res,
        "summary": "\n".join(linhas).strip(),
    }


def buscar_arxiv_sem_chave(tema: str, max_results: int = 2, timeout_s: float = 6.0) -> list[str]:
    """Busca artigos científicos abertos de IA no arXiv — 100% livre, sem API key."""
    q = urllib.parse.quote(tema.strip())
    url = f"https://export.arxiv.org/api/query?search_query=all:{q}&start=0&max_results={max_results}"
    req = urllib.request.Request(url, headers={"User-Agent": "ONIX-Autonomous/2.5"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            xml_txt = resp.read().decode("utf-8", errors="replace")
        root = ET.fromstring(xml_txt)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        achados: list[str] = []
        for entry in root.findall("a:entry", ns):
            titulo = " ".join((entry.findtext("a:title", "", ns) or "").split())
            resumo = " ".join((entry.findtext("a:summary", "", ns) or "").split())
            if titulo and resumo:
                achados.append(f"[arXiv] {titulo}: {resumo[:450]}")
        return achados
    except Exception:
        return []


def auto_debate_modelos_locais(tema: str, timeout_s: int = 40) -> dict[str, str]:
    """
    Auto-aprendizado (Self-Play) entre os modelos próprios locais da ONIX no
    Ollama (`onix-core`, `onix-coder`, `onix-shield`) — ZERO API keys e ZERO nuvem!
    """
    respostas: dict[str, str] = {}
    try:
        from autonomous_engine import _chamar_ollama_chat, detectar_backend  # type: ignore[import-not-found]
        info = detectar_backend(preferencia="ollama")
        if info["backend"] != "ollama":
            return respostas

        eco_threads = int(os.environ.get("ONIX_ECO_THREADS", "2"))
        opts = {"num_gpu": 0, "num_ctx": 1536, "num_predict": 180, "num_thread": eco_threads}

        r1 = _chamar_ollama_chat(
            info["ollama_url"],
            "qwen2.5:0.5b",
            [{"role": "user", "content": f"Explique em 3 pontos objetivos em português: {tema}"}],
            timeout_s=timeout_s,
            ollama_options=opts,
        )
        if r1:
            respostas["onix_selfplay_core"] = r1
    except Exception:
        pass
    return respostas


def destilar_conhecimento_sem_chave(
    tema: str,
    dataset_path: Path = DATASET_FILE,
    online: bool = True,
    usar_selfplay_local: bool = False,
) -> dict[str, Any]:
    """
    Treinamento e aprimoramento autônomo 100% INDEPENDENTE DE APIs OU KEYS:
    combina Wikipedia pública + artigos científicos do arXiv + auto-debate
    entre modelos locais da ONIX + fallback `offline_brain`.
    """
    coletado: dict[str, str] = {}

    if online:
        wiki = buscar_wikipedia_sem_chave(tema, lang="pt") or buscar_wikipedia_sem_chave(tema, lang="en")
        if wiki:
            coletado["wikipedia_aberta"] = wiki
        for idx, art in enumerate(buscar_arxiv_sem_chave(tema, max_results=2), start=1):
            coletado[f"arxiv_aberto_{idx}"] = art

    if usar_selfplay_local:
        coletado.update(auto_debate_modelos_locais(tema))

    if not coletado:
        return destilar_conhecimento_autonomo(tema, dataset_path=dataset_path)

    return destilar_conhecimento_autonomo(
        tema,
        dataset_path=dataset_path,
        respostas_simuladas=coletado,
    )


def destilar_conhecimento_autonomo(
    tema: str,
    dataset_path: Path = DATASET_FILE,
    respostas_simuladas: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """
    Interage com as IAs online configuradas (ou usa fallback local Ollama/offline),
    filtra via `ai_reliability_guard` e grava exemplos destilados no dataset de treino.
    """
    respostas = (
        dict(respostas_simuladas)
        if respostas_simuladas is not None
        else consultar_multi_ias_paralelo(tema)
    )

    # Fallback local se nenhuma chave de IA online estiver definida
    if not respostas:
        try:
            from offline_brain import responder_offline  # type: ignore[import-not-found]
            r_loc = responder_offline(tema)
            respostas["onix_local"] = str(r_loc.get("answer", ""))
        except Exception:
            respostas["onix_local"] = f"Estudo local registrado sobre: {tema}"

    # Filtra e limpa cada resposta contra loops/DLP
    try:
        from ai_reliability_guard import filtrar_e_calibrar_resposta  # type: ignore[import-not-found]
    except Exception:
        filtrar_e_calibrar_resposta = None  # type: ignore[assignment]

    exemplos_salvos = 0
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    with dataset_path.open("a", encoding="utf-8") as fh:
        for provedor, texto in respostas.items():
            if not texto.strip():
                continue
            limpo = (
                filtrar_e_calibrar_resposta(texto)["reply"]
                if filtrar_e_calibrar_resposta is not None
                else texto.strip()
            )
            registro = {
                "instruction": tema,
                "input": f"Destilação autônoma via {provedor} em {dt.datetime.now().strftime('%Y-%m-%d')}",
                "output": limpo[:2000],
                "source": f"online_ai_bridge:{provedor}",
            }
            fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
            exemplos_salvos += 1

    return {
        "topic": tema,
        "providers_used": list(respostas.keys()),
        "examples_distilled": exemplos_salvos,
        "dataset_file": str(dataset_path),
    }


def self_test() -> bool:
    """Valida detecção de provedores e destilação para dataset JSONL em pasta temporária."""
    provs = listar_provedores_configurados()
    assert "openai" in provs and "gemini" in provs and "anthropic" in provs and "deepseek" in provs

    with tempfile.TemporaryDirectory() as tmp:
        ds = Path(tmp) / "ds.jsonl"
        res = destilar_conhecimento_autonomo(
            "Como aplicar Clean Architecture em agentes locais?",
            dataset_path=ds,
            respostas_simuladas={
                "gemini": "Separe o núcleo de domínio de adaptadores de I/O e LLMs.",
                "deepseek": "Isole regras de negócio em serviços puros testáveis.",
            },
        )
        assert res["examples_distilled"] == 2
        linhas = [ln for ln in ds.read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert len(linhas) == 2
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponte Autônoma Multi-IA Online da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("providers", help="Lista provedores de IA online configurados.")
    p_d = sub.add_parser("distill", help="Destila conhecimento das IAs sobre um tema.")
    p_d.add_argument("topic")
    sub.add_parser("test")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("online_ai_bridge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.cmd == "providers":
        print(json.dumps(listar_provedores_configurados(), ensure_ascii=False, indent=2))
        return 0

    res = destilar_conhecimento_autonomo(args.topic)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
