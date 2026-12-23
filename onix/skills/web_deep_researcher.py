#!/usr/bin/env python3
"""
ONIX Skill — Pesquisa Online Multi-Fontes & Deep Research (web_deep_researcher.py)

Consulta em paralelo até 10 fontes abertas da internet (100% Python stdlib,
zero API keys, zero dependências externas, com proteção anti-SSRF):
  1. Wikipedia (PT + fallback EN)
  2. Wikidata (entidades estruturadas)
  3. DuckDuckGo (Web + Instant Answer)
  4. OpenAlex (artigos científicos revisados por pares)
  5. arXiv (preprints científicos de física, computação, IA e matemática)
  6. StackOverflow / StackExchange (engenharia e programação)
  7. GitHub (repositórios open-source relevantes)
  8. Hacker News (discussões técnicas e benchmarks)
  9. PubMed / NCBI (saúde, medicina e biologia)
 10. Extração profunda de conteúdo limpo (modo Deep Research)

Uso CLI:
  python onix/skills/web_deep_researcher.py "inteligencia artificial"
  python onix/skills/web_deep_researcher.py --deep "sistemas operacionais"
  python onix/skills/web_deep_researcher.py --test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html as _html
import ipaddress
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "memory" / "research_reports"
USER_AGENT = "ONIX-Autonomous/2.5 (Multi-Source Research Engine)"


def _limpar_html(bruto: str) -> str:
    sem_script = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", bruto or "", flags=re.IGNORECASE | re.DOTALL)
    sem_tags = re.sub(r"<[^>]+>", " ", sem_script)
    return " ".join(_html.unescape(sem_tags).split())


def _url_segura_publica(url: str) -> bool:
    """Proteção anti-SSRF: permite apenas HTTP/HTTPS em endereços públicos."""
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme not in {"http", "https"} or not p.hostname:
            return False
        host = p.hostname.lower()
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            return False
        ip = ipaddress.ip_address(socket.gethostbyname(host))
        return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved)
    except Exception:
        return False


def _http_get(url: str, timeout_s: float = 6.0, accept: str = "application/json") -> Optional[bytes]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.read(512 * 1024)  # Limite seguro de 512 KB por resposta
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _http_json(url: str, timeout_s: float = 6.0) -> Optional[dict[str, Any]]:
    raw = _http_get(url, timeout_s=timeout_s, accept="application/json")
    if not raw:
        return None
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
        return data if isinstance(data, dict) else None
    except ValueError:
        return None


# ==============================================================================
# Coletores Individuais (10 Fontes Abertas sem API Key)
# ==============================================================================

def _fonte_wikipedia(tema: str, timeout_s: float = 6.0) -> list[dict[str, str]]:
    """Fonte 1: Wikipedia PT com fallback EN."""
    limpo = re.sub(r"^(?:quem|qual|quais|quando|onde|por\s+que|porque|como)\s+", "", tema.strip(), flags=re.IGNORECASE).strip() or tema.strip()
    for lang in ("pt", "en"):
        q = urllib.parse.quote(limpo)
        busca = _http_json(
            f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=2&utf8=1&format=json",
            timeout_s=timeout_s,
        )
        itens = (busca or {}).get("query", {}).get("search", [])
        if not itens:
            continue
        tit = str(itens[0].get("title", "")).strip()
        if not tit:
            continue
        slug = urllib.parse.quote(tit.replace(" ", "_"))
        summ = _http_json(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{slug}", timeout_s=timeout_s)
        ext = str((summ or {}).get("extract", "")).strip()
        if len(ext) >= 40:
            url = str((summ or {}).get("content_urls", {}).get("desktop", {}).get("page") or f"https://{lang}.wikipedia.org/wiki/{slug}")
            return [{"source": f"Wikipedia ({lang.upper()})", "category": "enciclopedia", "title": tit, "snippet": ext[:900], "url": url}]
    return []


def _fonte_wikidata(tema: str, timeout_s: float = 5.0) -> list[dict[str, str]]:
    """Fonte 2: Wikidata (entidades estruturadas)."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(
        f"https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}&language=pt&uselang=pt&limit=2&format=json",
        timeout_s=timeout_s,
    )
    out: list[dict[str, str]] = []
    for item in (d or {}).get("search", [])[:2]:
        label = str(item.get("label", "")).strip()
        desc = str(item.get("description", "")).strip()
        uri = str(item.get("concepturi", "")).strip()
        if label and desc:
            out.append({"source": "Wikidata", "category": "enciclopedia", "title": label, "snippet": desc, "url": uri})
    return out


def _fonte_duckduckgo(tema: str, max_results: int = 4, timeout_s: float = 6.0) -> list[dict[str, str]]:
    """Fonte 3: DuckDuckGo Web (HTML Lite + Instant Answer JSON)."""
    out: list[dict[str, str]] = []
    q = urllib.parse.quote_plus(tema.strip())
    raw = _http_get(f"https://html.duckduckgo.com/html/?q={q}&kl=br-pt", timeout_s=timeout_s, accept="text/html")
    if raw:
        corpo = raw.decode("utf-8", errors="replace")
        blocos = re.findall(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>.*?'
            r'(?:<a[^>]+class="result__snippet"[^>]*>(.*?)</a>|<div[^>]+class="result__snippet"[^>]*>(.*?)</div>)',
            corpo,
            flags=re.IGNORECASE | re.DOTALL,
        )
        for href, tit_r, s1, s2 in blocos[:max_results]:
            link = href
            if "uddg=" in href:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                link = qs.get("uddg", [href])[0]
            tit = _limpar_html(tit_r)
            sn = _limpar_html(s1 or s2)
            if tit and link.startswith("http"):
                out.append({"source": "DuckDuckGo Web", "category": "web", "title": tit, "snippet": sn[:280], "url": link})
    if not out:
        d = _http_json(f"https://api.duckduckgo.com/?q={q}&format=json&no_html=1&skip_disambig=1", timeout_s=timeout_s)
        abst = str((d or {}).get("AbstractText", "")).strip()
        if abst:
            out.append({
                "source": "DuckDuckGo",
                "category": "web",
                "title": str((d or {}).get("Heading", tema)).strip() or tema,
                "snippet": abst[:320],
                "url": str((d or {}).get("AbstractURL", "")).strip(),
            })
    return out


def _fonte_openalex(tema: str, max_results: int = 3, timeout_s: float = 6.0) -> list[dict[str, str]]:
    """Fonte 4: OpenAlex (literatura científica multidisciplinar revisada por pares)."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(
        f"https://api.openalex.org/works?search={q}&per-page={max_results}&select=title,publication_year,doi,cited_by_count",
        timeout_s=timeout_s,
    )
    out: list[dict[str, str]] = []
    for w in (d or {}).get("results", [])[:max_results]:
        tit = str(w.get("title") or "").strip()
        ano = w.get("publication_year") or ""
        cites = w.get("cited_by_count") or 0
        doi = str(w.get("doi") or "").strip()
        if tit:
            out.append({
                "source": "OpenAlex",
                "category": "cientifico",
                "title": tit,
                "snippet": f"Artigo acadêmico ({ano}, {cites} citações).",
                "url": doi,
            })
    return out


def _fonte_arxiv(tema: str, max_results: int = 2, timeout_s: float = 6.0) -> list[dict[str, str]]:
    """Fonte 5: arXiv (artigos científicos abertos de física, IA, computação e matemática)."""
    q = urllib.parse.quote(tema.strip())
    raw = _http_get(
        f"https://export.arxiv.org/api/query?search_query=all:{q}&start=0&max_results={max_results}",
        timeout_s=timeout_s,
        accept="application/atom+xml",
    )
    if not raw:
        return []
    out: list[dict[str, str]] = []
    try:
        root = ET.fromstring(raw.decode("utf-8", errors="replace"))
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("a:entry", ns)[:max_results]:
            tit = " ".join((entry.findtext("a:title", "", ns) or "").split())
            res = " ".join((entry.findtext("a:summary", "", ns) or "").split())
            url = (entry.findtext("a:id", "", ns) or "").strip()
            if tit and res:
                out.append({"source": "arXiv", "category": "cientifico", "title": tit, "snippet": res[:300], "url": url})
    except Exception:
        pass
    return out


def _fonte_stackoverflow(tema: str, max_results: int = 2, timeout_s: float = 5.0) -> list[dict[str, str]]:
    """Fonte 6: StackOverflow / StackExchange (Q&A técnico de engenharia)."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(
        f"https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q={q}&site=stackoverflow&pagesize={max_results}",
        timeout_s=timeout_s,
    )
    out: list[dict[str, str]] = []
    for it in (d or {}).get("items", [])[:max_results]:
        tit = _limpar_html(str(it.get("title", "")))
        link = str(it.get("link", "")).strip()
        score = it.get("score", 0)
        if tit and link:
            out.append({"source": "StackOverflow", "category": "tecnico", "title": tit, "snippet": f"Discussão técnica (score {score}).", "url": link})
    return out


def _fonte_github(tema: str, max_results: int = 2, timeout_s: float = 5.0) -> list[dict[str, str]]:
    """Fonte 7: GitHub (repositórios open-source mais relevantes)."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(
        f"https://api.github.com/search/repositories?q={q}&sort=stars&per_page={max_results}",
        timeout_s=timeout_s,
    )
    out: list[dict[str, str]] = []
    for repo in (d or {}).get("items", [])[:max_results]:
        nome = str(repo.get("full_name", "")).strip()
        desc = str(repo.get("description") or "").strip()
        url = str(repo.get("html_url", "")).strip()
        stars = repo.get("stargazers_count", 0)
        if nome and url:
            out.append({"source": "GitHub", "category": "tecnico", "title": f"{nome} ({stars}★)", "snippet": desc[:220], "url": url})
    return out


def _fonte_hackernews(tema: str, max_results: int = 2, timeout_s: float = 5.0) -> list[dict[str, str]]:
    """Fonte 8: Hacker News via Algolia Open API."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(f"https://hn.algolia.com/api/v1/search?query={q}&hitsPerPage={max_results}", timeout_s=timeout_s)
    out: list[dict[str, str]] = []
    for hit in (d or {}).get("hits", [])[:max_results]:
        tit = str(hit.get("title") or "").strip()
        url = str(hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}").strip()
        pts = hit.get("points") or 0
        if tit:
            out.append({"source": "Hacker News", "category": "comunidade", "title": tit, "snippet": f"Discussão técnica ({pts} pontos).", "url": url})
    return out


def _fonte_pubmed(tema: str, max_results: int = 2, timeout_s: float = 5.0) -> list[dict[str, str]]:
    """Fonte 9: PubMed / NCBI (artigos biomédicos e de saúde)."""
    q = urllib.parse.quote(tema.strip())
    d = _http_json(
        f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={q}&retmax={max_results}&retmode=json",
        timeout_s=timeout_s,
    )
    ids = (d or {}).get("esearchresult", {}).get("idlist", [])[:max_results]
    if not ids:
        return []
    summ = _http_json(
        f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={','.join(ids)}&retmode=json",
        timeout_s=timeout_s,
    )
    res = (summ or {}).get("result", {})
    out: list[dict[str, str]] = []
    for pid in ids:
        info = res.get(str(pid), {})
        tit = str(info.get("title", "")).strip()
        pub = str(info.get("pubdate", "")).strip()
        if tit:
            out.append({
                "source": "PubMed",
                "category": "cientifico",
                "title": tit,
                "snippet": f"Publicação biomédica ({pub}).",
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pid}/",
            })
    return out


def _extrair_pagina_profunda(url: str, timeout_s: float = 5.0) -> str:
    """Fonte 10 (Deep Research): extrai parágrafos limpos de uma página pública segura."""
    if not _url_segura_publica(url):
        return ""
    raw = _http_get(url, timeout_s=timeout_s, accept="text/html")
    if not raw:
        return ""
    txt = _limpar_html(raw.decode("utf-8", errors="replace"))
    return txt[:700] if len(txt) >= 120 else ""


# ==============================================================================
# Orquestração Multi-Fontes & Deep Research Online
# ==============================================================================

def pesquisar_multi_fontes(
    tema: str,
    timeout_s: float = 6.5,
    incluir_todas_fontes: bool = True,
) -> dict[str, Any]:
    """
    Pesquisa rápida em paralelo nas principais fontes abertas da internet
    (Wikipedia, Wikidata, DuckDuckGo, OpenAlex, arXiv, StackOverflow, GitHub,
    Hacker News e PubMed) com deduplicação e formatação limpa em português.
    """
    consulta = tema.strip()
    if not consulta:
        return {"ok": False, "query": "", "sources_consulted": [], "items": [], "summary": "Informe um tema para pesquisar."}

    coletores: list[tuple[str, Any]] = [
        ("Wikipedia", lambda: _fonte_wikipedia(consulta, timeout_s=timeout_s)),
        ("Wikidata", lambda: _fonte_wikidata(consulta, timeout_s=min(5.0, timeout_s))),
        ("DuckDuckGo", lambda: _fonte_duckduckgo(consulta, max_results=4, timeout_s=timeout_s)),
        ("OpenAlex", lambda: _fonte_openalex(consulta, max_results=3, timeout_s=timeout_s)),
        ("arXiv", lambda: _fonte_arxiv(consulta, max_results=2, timeout_s=timeout_s)),
    ]
    if incluir_todas_fontes:
        coletores.extend([
            ("StackOverflow", lambda: _fonte_stackoverflow(consulta, max_results=2, timeout_s=min(5.0, timeout_s))),
            ("GitHub", lambda: _fonte_github(consulta, max_results=2, timeout_s=min(5.0, timeout_s))),
            ("Hacker News", lambda: _fonte_hackernews(consulta, max_results=2, timeout_s=min(5.0, timeout_s))),
            ("PubMed", lambda: _fonte_pubmed(consulta, max_results=2, timeout_s=min(5.0, timeout_s))),
        ])

    itens: list[dict[str, str]] = []
    fontes_ativas: list[str] = []
    vistos: set[str] = set()

    max_w = max(len(coletores), min(24, (os.cpu_count() or 4) * 2))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_w) as pool:
        futs = {pool.submit(fn): nome for nome, fn in coletores}
        for fut, nome in futs.items():
            try:
                achados = fut.result(timeout=timeout_s + 2.0)
                if achados:
                    fontes_ativas.append(nome)
                    for it in achados:
                        chave = (it.get("url") or it.get("title", "")).lower().strip()
                        if chave and chave not in vistos:
                            vistos.add(chave)
                            itens.append(it)
            except Exception:
                continue

    if not itens:
        return {
            "ok": False,
            "query": consulta,
            "sources_consulted": [],
            "items": [],
            "summary": f"Não consegui acessar resultados online para '{consulta}' no momento (verifique a conexão com a internet).",
        }

    # Auto-aprendizado (neuroplasticidade): salva artigo Wikipedia na base local offline
    wiki_principal = next((i for i in itens if i["source"].startswith("Wikipedia")), None)
    if wiki_principal:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from wikipedia_learner import salvar_artigo_wiki  # type: ignore[import-not-found]
            salvar_artigo_wiki(
                {
                    "title": wiki_principal["title"],
                    "summary": wiki_principal["snippet"],
                    "url": wiki_principal["url"],
                    "lang": "pt" if "PT" in wiki_principal["source"] else "en",
                    "related": [],
                },
                domain="geral",
            )
        except Exception:
            pass

    linhas = [
        f"Pesquisa online multi-fontes sobre: {consulta}",
        f"Fontes com resultados ({len(fontes_ativas)}): {', '.join(sorted(set(fontes_ativas)))}",
        "",
    ]

    if wiki_principal:
        linhas.append(f"Síntese ({wiki_principal['title']} — {wiki_principal['source']}):")
        linhas.append(wiki_principal["snippet"])
        linhas.append(f"Fonte: {wiki_principal['url']}")
        linhas.append("")

    grupos = [
        ("Resultados Web & Enciclopédicos", [i for i in itens if i["category"] in {"web", "enciclopedia"} and i is not wiki_principal]),
        ("Artigos Científicos & Acadêmicos", [i for i in itens if i["category"] == "cientifico"]),
        ("Engenharia, Código & Comunidade", [i for i in itens if i["category"] in {"tecnico", "comunidade"}]),
    ]
    for titulo_g, lista_g in grupos:
        if not lista_g:
            continue
        linhas.append(f"{titulo_g}:")
        for idx, it in enumerate(lista_g[:5], start=1):
            sn = f" — {it['snippet']}" if it.get("snippet") else ""
            lk = f" ({it['url']})" if it.get("url") else ""
            linhas.append(f"{idx}. [{it['source']}] {it['title']}{sn}{lk}")
        linhas.append("")

    return {
        "ok": True,
        "query": consulta,
        "sources_consulted": sorted(set(fontes_ativas)),
        "items": itens,
        "wikipedia": (
            {"title": wiki_principal["title"], "extract": wiki_principal["snippet"], "url": wiki_principal["url"], "lang": "pt"}
            if wiki_principal
            else None
        ),
        "summary": "\n".join(linhas).strip(),
    }


def pesquisar_profundo_online(
    tema: str,
    salvar_relatorio: bool = True,
    timeout_s: float = 7.0,
) -> dict[str, Any]:
    """
    Deep Research Online em múltiplas etapas:
      1. Decompõe o tema em sub-consultas complementares;
      2. Varre todas as 9 fontes abertas + base enciclopédica local em paralelo;
      3. Extrai trechos limpos das páginas web mais relevantes (anti-SSRF);
      4. Consolida dossiê estruturado e persiste conhecimento na base local.
    """
    consulta = tema.strip()
    if not consulta:
        return {"ok": False, "query": "", "summary": "Informe um tema para a pesquisa profunda."}

    # Etapa 1: Pesquisa principal em todas as fontes abertas
    base = pesquisar_multi_fontes(consulta, timeout_s=timeout_s, incluir_todas_fontes=True)

    # Etapa 2: Sub-consultas aprofundadas (arquitetura/funcionamento + avanços/aplicações)
    subconsultas = [f"{consulta} funcionamento arquitetura", f"{consulta} aplicações avanços"]
    extras: list[dict[str, str]] = []
    vistos = {(i.get("url") or i.get("title", "")).lower() for i in base.get("items", [])}

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(6, os.cpu_count() or 4)) as pool:
        futs = [
            pool.submit(_fonte_duckduckgo, subconsultas[0], 3, timeout_s),
            pool.submit(_fonte_openalex, subconsultas[1], 2, timeout_s),
            pool.submit(_fonte_arxiv, consulta, 3, timeout_s),
        ]
        for f in futs:
            try:
                for it in f.result(timeout=timeout_s + 2.0):
                    ch = (it.get("url") or it.get("title", "")).lower()
                    if ch and ch not in vistos:
                        vistos.add(ch)
                        extras.append(it)
            except Exception:
                continue

    # Etapa 3: Leitura profunda dos 2 melhores links web públicos
    links_web = [i["url"] for i in (base.get("items", []) + extras) if i.get("category") == "web" and i.get("url")][:2]
    trechos_profundos: list[tuple[str, str]] = []
    if links_web:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f_pg = {pool.submit(_extrair_pagina_profunda, u, 5.0): u for u in links_web}
            for f, u in f_pg.items():
                try:
                    t = f.result(timeout=6.0)
                    if t:
                        trechos_profundos.append((u, t))
                except Exception:
                    continue

    todos_itens = list(base.get("items", [])) + extras
    fontes_totais = sorted({i["source"] for i in todos_itens})

    linhas = [
        f"Dossiê de Pesquisa Profunda Online — {consulta}",
        f"Sub-consultas exploradas: {consulta} | {subconsultas[0]} | {subconsultas[1]}",
        f"Fontes consultadas ({len(fontes_totais)}): {', '.join(fontes_totais) or 'nenhuma disponível offline'}",
        f"Evidências coletadas: {len(todos_itens)} itens",
        "",
    ]

    if base.get("summary"):
        linhas.append(base["summary"])
        linhas.append("")

    if extras:
        linhas.append("Aprofundamento (sub-consultas complementares):")
        for idx, it in enumerate(extras[:5], start=1):
            sn = f" — {it['snippet']}" if it.get("snippet") else ""
            lk = f" ({it['url']})" if it.get("url") else ""
            linhas.append(f"{idx}. [{it['source']}] {it['title']}{sn}{lk}")
        linhas.append("")

    if trechos_profundos:
        linhas.append("Leitura aprofundada de páginas web:")
        for u, txt in trechos_profundos:
            linhas.append(f"- {u}: {txt[:420]}...")
        linhas.append("")

    relatorio_txt = "\n".join(linhas).strip()
    caminho_salvo = ""
    if salvar_relatorio and todos_itens:
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", consulta[:40]).strip("_") or "pesquisa"
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            arq = REPORTS_DIR / f"deep_{slug}_{ts}.md"
            arq.write_text(relatorio_txt + "\n", encoding="utf-8")
            caminho_salvo = str(arq)
        except OSError:
            pass

    return {
        "ok": bool(todos_itens),
        "query": consulta,
        "subqueries": subconsultas,
        "sources_consulted": fontes_totais,
        "items_count": len(todos_itens),
        "report_path": caminho_salvo,
        "summary": relatorio_txt,
    }


def self_test() -> bool:
    """Valida sanitização HTML, anti-SSRF e estrutura de retorno offline."""
    amostra_html = "<p>Olá <b>ONIX</b><" + "script>bad()</" + "script></p>"
    assert _limpar_html(amostra_html) == "Olá ONIX"
    assert _url_segura_publica("http://127.0.0.1:8765/admin") is False
    assert _url_segura_publica("http://localhost/secret") is False
    assert _url_segura_publica("file:///teste_local.txt") is False
    vazio = pesquisar_multi_fontes("")
    assert vazio["ok"] is False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Pesquisa Online Multi-Fontes & Deep Research da ONIX.")
    parser.add_argument("topic", nargs="*", help="Tema para pesquisar.")
    parser.add_argument("--deep", action="store_true", help="Ativa modo Deep Research multi-etapa.")
    parser.add_argument("--json", action="store_true", help="Saída em JSON.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("web_deep_researcher self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    tema = " ".join(args.topic).strip()
    if not tema:
        print("Informe um tema para pesquisa ou use --test.")
        return 1

    res = pesquisar_profundo_online(tema) if args.deep else pesquisar_multi_fontes(tema)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else res["summary"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
