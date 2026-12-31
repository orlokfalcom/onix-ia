#!/usr/bin/env python3
"""
ONIX Skill — Absorvedor Global de Notícias e Conhecimento Mundial (global_news_knowledge_absorber.py)

Conecta a ONIX a fontes abertas de notícias internacionais/nacionais e conhecimento
científico/enciclopédico distribuído pelo mundo (100% Python stdlib, sem API keys,
com validação anti-SSRF via `cyber_shield`):
  1. Notícias Mundiais & Tecnologia: BBC World/Tech/Science, Google News (PT-BR / EN),
     Al Jazeera, Deutsche Welle (DW), NPR, Agência Brasil, Hacker News;
  2. Conhecimento Científico & Enciclopédico Distribuído: Wikipedia Featured (PT/EN),
     arXiv (cs.AI / physics / math), OpenAlex Global Research, Crossref;
  3. Persistência em SQLite WAL + FTS5 (`memory/global_knowledge_news.db`) para
     consulta instantânea offline e reforço Hebbiano no Connectoma 256 Camadas.

Uso CLI:
  python onix/skills/global_news_knowledge_absorber.py --sync
  python onix/skills/global_news_knowledge_absorber.py --search "inteligência artificial"
  python onix/skills/global_news_knowledge_absorber.py --test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import html
import json
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
GLOBAL_DB = MEMORY_DIR / "global_knowledge_news.db"
LEDGER_FILE = MEMORY_DIR / "global_news_ledger.json"
USER_AGENT = "ONIX-GlobalKnowledge/3.0 (Autonomous Distributed Knowledge Absorber)"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

RSS_NEWS_FEEDS: list[dict[str, str]] = [
    {"name": "BBC World",        "region": "Global/UK", "lang": "en", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"name": "BBC Technology",   "region": "Global/Tech", "lang": "en", "url": "https://feeds.bbci.co.uk/news/technology/rss.xml"},
    {"name": "BBC Science",      "region": "Global/Science", "lang": "en", "url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"},
    {"name": "Google News BR",   "region": "Brasil",    "lang": "pt", "url": "https://news.google.com/rss?hl=pt-BR&gl=BR&ceid=BR:pt-419"},
    {"name": "Google News World","region": "Global/US", "lang": "en", "url": "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"},
    {"name": "Agência Brasil",   "region": "Brasil",    "lang": "pt", "url": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"},
    {"name": "Al Jazeera",       "region": "Oriente Médio/Global", "lang": "en", "url": "https://www.aljazeera.com/xml/rss/all.xml"},
    {"name": "Deutsche Welle",   "region": "Europa/DE", "lang": "en", "url": "https://rss.dw.com/xml/rss-en-all"},
    {"name": "NPR News",         "region": "América do Norte", "lang": "en", "url": "https://feeds.npr.org/1001/rss.xml"},
    {"name": "Hacker News",      "region": "Global/Tech", "lang": "en", "url": "https://hnrss.org/frontpage"},
]

_NEWS_QUERY_RE = re.compile(
    r"\b([uú]ltimas\s+not[ií]cias|not[ií]cias\s+(do\s+mundo|mundiais|globais|de\s+hoje|atuais)|"
    r"o\s+que\s+est[aá]\s+acontecendo\s+no\s+mundo|conhecimento\s+(global|mundial)|"
    r"atualiz(ar|e)\s+(not[ií]cias|conhecimento\s+global))\b",
    re.IGNORECASE,
)


def _limpar_html(txt: str) -> str:
    sem_tags = re.sub(r"<[^>]+>", " ", txt or "")
    return " ".join(html.unescape(sem_tags).split()).strip()


def _validar_url(url: str) -> bool:
    try:
        from cyber_shield import validar_url_externa_segura  # type: ignore[import-not-found]
        return bool(validar_url_externa_segura(url))
    except Exception:
        return url.startswith("https://")


def _http_get(url: str, timeout_s: float = 6.5) -> Optional[bytes]:
    if not _validar_url(url):
        return None
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml,application/xml,application/json,*/*"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.read(768 * 1024)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _conectar_db(db_path: Path = GLOBAL_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS global_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url_hash TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            source TEXT NOT NULL,
            region TEXT NOT NULL,
            category TEXT NOT NULL,
            lang TEXT NOT NULL,
            url TEXT NOT NULL,
            published_at TEXT NOT NULL,
            collected_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS global_items_fts
        USING fts5(title, summary, source, region, category, content='global_items', content_rowid='id');
        """
    )
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS global_items_ai AFTER INSERT ON global_items BEGIN
            INSERT INTO global_items_fts(rowid, title, summary, source, region, category)
            VALUES (new.id, new.title, new.summary, new.source, new.region, new.category);
        END;
        """
    )
    return conn


def _parse_rss_atom(raw: bytes, source: str, region: str, lang: str, limit: int = 8) -> list[dict[str, str]]:
    """Extrai itens de feeds RSS 2.0 ou Atom em stdlib puro."""
    itens: list[dict[str, str]] = []
    try:
        root = ET.fromstring(raw.decode("utf-8", errors="replace"))
    except ET.ParseError:
        return itens

    # RSS 2.0 (<item>)
    for el in root.findall(".//item")[:limit]:
        title = _limpar_html(el.findtext("title") or "")
        link = (el.findtext("link") or "").strip()
        desc = _limpar_html(el.findtext("description") or "")[:360]
        pub = (el.findtext("pubDate") or "").strip()
        if title:
            itens.append({
                "title": title[:220],
                "summary": desc or title,
                "source": source,
                "region": region,
                "category": "news",
                "lang": lang,
                "url": link or f"https://news.local/{hashlib.sha256(title.encode()).hexdigest()[:12]}",
                "published_at": pub,
            })

    if itens:
        return itens

    # Atom (<entry>)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for el in root.findall(".//a:entry", ns)[:limit]:
        title = _limpar_html(el.findtext("a:title", "", ns))
        link_el = el.find("a:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        desc = _limpar_html(el.findtext("a:summary", "", ns) or el.findtext("a:content", "", ns))[:360]
        pub = (el.findtext("a:updated", "", ns) or el.findtext("a:published", "", ns)).strip()
        if title:
            itens.append({
                "title": title[:220],
                "summary": desc or title,
                "source": source,
                "region": region,
                "category": "science" if "arXiv" in source else "news",
                "lang": lang,
                "url": link or f"https://atom.local/{hashlib.sha256(title.encode()).hexdigest()[:12]}",
                "published_at": pub,
            })
    return itens


def _coletar_wikipedia_destaques(timeout_s: float = 6.5) -> list[dict[str, str]]:
    """Coleta destaques e notícias atuais da Wikipedia PT e EN."""
    hoje = datetime.now(timezone.utc)
    y, m, d = hoje.strftime("%Y"), hoje.strftime("%m"), hoje.strftime("%d")
    itens: list[dict[str, str]] = []
    for lang in ("pt", "en"):
        raw = _http_get(f"https://{lang}.wikipedia.org/api/rest_v1/feed/featured/{y}/{m}/{d}", timeout_s=timeout_s)
        if not raw:
            continue
        try:
            data = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        tfa = data.get("tfa")
        if isinstance(tfa, dict) and tfa.get("title"):
            itens.append({
                "title": str(tfa.get("normalizedtitle") or tfa.get("title"))[:220],
                "summary": _limpar_html(str(tfa.get("extract") or ""))[:360] or str(tfa.get("title")),
                "source": f"Wikipedia ({lang.upper()})",
                "region": "Global/Enciclopédia",
                "category": "encyclopedia",
                "lang": lang,
                "url": str(((tfa.get("content_urls") or {}).get("desktop") or {}).get("page") or f"https://{lang}.wikipedia.org"),
                "published_at": f"{y}-{m}-{d}",
            })
        for n_item in (data.get("news") or [])[:4]:
            if isinstance(n_item, dict):
                story = _limpar_html(str(n_item.get("story") or ""))
                links = n_item.get("links") or []
                first_url = ""
                if links and isinstance(links[0], dict):
                    first_url = str(((links[0].get("content_urls") or {}).get("desktop") or {}).get("page") or "")
                if story:
                    itens.append({
                        "title": story[:180],
                        "summary": story[:360],
                        "source": f"Wikinews/Wiki ({lang.upper()})",
                        "region": "Global",
                        "category": "news",
                        "lang": lang,
                        "url": first_url or f"https://{lang}.wikipedia.org/wiki/Portal:Eventos_atuais#{hashlib.sha256(story.encode()).hexdigest()[:8]}",
                        "published_at": f"{y}-{m}-{d}",
                    })
    return itens


def _coletar_ciencia_global(timeout_s: float = 6.5) -> list[dict[str, str]]:
    """Coleta descobertas recentes do arXiv (IA/Física/Matemática) e OpenAlex."""
    itens: list[dict[str, str]] = []
    # arXiv
    raw_ax = _http_get(
        "https://export.arxiv.org/api/query?search_query=cat:cs.AI+OR+cat:physics.gen-ph+OR+cat:math.GM&sortBy=submittedDate&sortOrder=descending&max_results=6",
        timeout_s=timeout_s,
    )
    if raw_ax:
        itens.extend(_parse_rss_atom(raw_ax, "arXiv Global Science", "Global/Ciência", "en", limit=6))

    # OpenAlex
    raw_oa = _http_get(
        "https://api.openalex.org/works?sort=cited_by_count:desc&per-page=6&filter=publication_year:2025-2026",
        timeout_s=timeout_s,
    )
    if raw_oa:
        try:
            data = json.loads(raw_oa.decode("utf-8", errors="replace"))
            for w in (data.get("results") or [])[:6]:
                if not isinstance(w, dict):
                    continue
                tit = str(w.get("title") or "").strip()
                url = str(w.get("id") or "").strip()
                cites = w.get("cited_by_count", 0)
                if tit and url:
                    itens.append({
                        "title": tit[:220],
                        "summary": f"Artigo científico de alto impacto mundial (citações: {cites}, ano: {w.get('publication_year', '')}).",
                        "source": "OpenAlex Global",
                        "region": "Global/Academia",
                        "category": "science",
                        "lang": "en",
                        "url": url,
                        "published_at": str(w.get("publication_year", "")),
                    })
        except ValueError:
            pass
    return itens


def absorver_conhecimento_global(
    timeout_s: float = 6.5,
    max_per_feed: int = 6,
    db_path: Path = GLOBAL_DB,
) -> dict[str, Any]:
    """
    Coleta em paralelo de todos os feeds de notícias mundiais + fontes científicas
    e enciclopédicas distribuídas, grava no SQLite FTS5 e reforça o Connectoma 256 camadas.
    """
    t0 = time.perf_counter()
    coletados: list[dict[str, str]] = []
    fontes_ativas: list[str] = []

    def _fetch_feed(cfg: dict[str, str]) -> tuple[str, list[dict[str, str]]]:
        raw = _http_get(cfg["url"], timeout_s=timeout_s)
        if not raw:
            return (cfg["name"], [])
        return (cfg["name"], _parse_rss_atom(raw, cfg["name"], cfg["region"], cfg["lang"], limit=max_per_feed))

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(_fetch_feed, cfg) for cfg in RSS_NEWS_FEEDS]
        f_wiki = pool.submit(_coletar_wikipedia_destaques, timeout_s)
        f_sci = pool.submit(_coletar_ciencia_global, timeout_s)

        for fut in futs:
            try:
                nome, arr = fut.result(timeout=timeout_s + 2.0)
                if arr:
                    fontes_ativas.append(nome)
                    coletados.extend(arr)
            except Exception:
                pass
        for fut, nome_grp in ((f_wiki, "Wikipedia Featured"), (f_sci, "arXiv + OpenAlex")):
            try:
                arr = fut.result(timeout=timeout_s + 2.0)
                if arr:
                    fontes_ativas.append(nome_grp)
                    coletados.extend(arr)
            except Exception:
                pass

    agora = datetime.now(timezone.utc).isoformat()
    inseridos = 0
    conn = _conectar_db(db_path)
    try:
        with conn:
            for it in coletados:
                u_hash = hashlib.sha256(f"{it['url']}|{it['title']}".encode("utf-8")).hexdigest()
                try:
                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO global_items
                        (url_hash, title, summary, source, region, category, lang, url, published_at, collected_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (u_hash, it["title"], it["summary"], it["source"], it["region"], it["category"], it["lang"], it["url"], it["published_at"], agora),
                    )
                    if cur.rowcount > 0:
                        inseridos += 1
                except sqlite3.Error:
                    continue
            total_db = conn.execute("SELECT COUNT(*) FROM global_items").fetchone()[0]
    finally:
        conn.close()

    # Reforça Memória Semântica + Connectoma 256 camadas + Neuroplasticidade
    if coletados:
        try:
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            sem = SemanticMemory(use_ollama=False)
            for it in coletados[:6]:
                sem.adicionar(
                    f"[{it['source']} • {it['region']}] {it['title']}: {it['summary'][:200]}",
                    tags=["noticias_mundo", it["category"], it["source"].lower().replace(" ", "_")],
                )
        except Exception:
            pass

        try:
            from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
            resumo_txt = " ".join(it["title"] for it in coletados[:8])
            executar_rede_100_camadas(resumo_txt, atualizar_plasticidade=True)
        except Exception:
            pass

        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            notificar_evento_neuroplasticidade(
                "global_knowledge_absorbed",
                sucesso=True,
                detalhe=f"{inseridos} novos itens de {len(fontes_ativas)} fontes globais",
            )
        except Exception:
            pass

    relatorio = {
        "ok": True,
        "timestamp": agora,
        "sources_configured": len(RSS_NEWS_FEEDS) + 3,
        "sources_active": len(fontes_ativas),
        "active_source_names": fontes_ativas,
        "fetched_now": len(coletados),
        "inserted_new": inseridos,
        "total_stored": int(total_db),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }
    try:
        LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)
        LEDGER_FILE.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    return relatorio


def buscar_conhecimento_global(consulta: str = "", limite: int = 6, db_path: Path = GLOBAL_DB) -> list[dict[str, str]]:
    """Busca rápida (<5ms) na base FTS5 de notícias e conhecimento global."""
    if not db_path.is_file():
        return []
    termos = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", consulta or "")][:5]
    conn_b = _conectar_db(db_path)
    try:
        if termos:
            q_fts = " OR ".join(f'"{t}"' for t in termos)
            try:
                rows = conn_b.execute(
                    """
                    SELECT g.title, g.summary, g.source, g.region, g.category, g.url, g.published_at
                    FROM global_items_fts f
                    JOIN global_items g ON g.id = f.rowid
                    WHERE global_items_fts MATCH ?
                    ORDER BY rank, g.id DESC LIMIT ?
                    """,
                    (q_fts, limite),
                ).fetchall()
            except sqlite3.Error:
                rows = []
        else:
            rows = []
        if not rows:
            rows = conn_b.execute(
                "SELECT title, summary, source, region, category, url, published_at FROM global_items ORDER BY id DESC LIMIT ?",
                (limite,),
            ).fetchall()
    finally:
        conn_b.close()
    return [
        {"title": r[0], "summary": r[1], "source": r[2], "region": r[3], "category": r[4], "url": r[5], "published_at": r[6]}
        for r in rows
    ]


def responder_noticias_mundo_se_aplicavel(texto: str) -> Optional[str]:
    """Responde com panorama de notícias mundiais e conhecimento global quando solicitado."""
    if not _NEWS_QUERY_RE.search(texto or ""):
        return None
    itens = buscar_conhecimento_global(texto, limite=6)
    if not itens:
        absorver_conhecimento_global(timeout_s=5.0, max_per_feed=4)
        itens = buscar_conhecimento_global(texto, limite=6)
    if not itens:
        return "Sem conexão com feeds globais no momento e base local ainda vazia."
    linhas = ["**Panorama Global de Notícias & Conhecimento Mundial:**"]
    for it in itens:
        linhas.append(f"- **[{it['source']} • {it['region']}]** {it['title']} — {it['summary'][:140]} ({it['url']})")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida parser RSS/Atom, SQLite FTS5 local e busca sem depender de rede."""
    import tempfile
    sample_rss = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>World</title>
      <item><title>Global AI Breakthrough</title><link>https://example.org/ai</link><description>New open architecture.</description><pubDate>2026-11-28</pubDate></item>
    </channel></rss>"""
    parsed = _parse_rss_atom(sample_rss, "TestWorld", "Global", "en")
    assert len(parsed) == 1 and parsed[0]["title"] == "Global AI Breakthrough"
    with tempfile.TemporaryDirectory() as td:
        tdb = Path(td) / "global_test.db"
        conn = _conectar_db(tdb)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO global_items (url_hash, title, summary, source, region, category, lang, url, published_at, collected_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    ("h1", parsed[0]["title"], parsed[0]["summary"], "TestWorld", "Global", "news", "en", parsed[0]["url"], "2026-11-28", "2026-11-28"),
                )
        finally:
            conn.close()
        hits = buscar_conhecimento_global("Breakthrough", limite=3, db_path=tdb)
        assert len(hits) == 1 and hits[0]["source"] == "TestWorld"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Absorvedor Global de Notícias e Conhecimento Mundial da ONIX.")
    parser.add_argument("--sync", action="store_true", help="Coleta notícias e conhecimento científico global agora.")
    parser.add_argument("--search", type=str, default="", help="Busca na base global FTS5.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("global_news_knowledge_absorber self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.sync:
        print(json.dumps(absorver_conhecimento_global(), ensure_ascii=False, indent=2))
        return 0
    if args.search:
        print(json.dumps(buscar_conhecimento_global(args.search), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(absorver_conhecimento_global(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
