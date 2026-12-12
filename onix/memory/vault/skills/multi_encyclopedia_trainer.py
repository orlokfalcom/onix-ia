#!/usr/bin/env python3
"""
ONIX Skill — Treinador Multi-Enciclopédico & Bases Abertas (multi_encyclopedia_trainer.py)

Treina a ONIX utilizando múltiplas enciclopédias abertas, projetos irmãos da Wikimedia
e acervos acadêmicos (100% Python stdlib, sem API keys, proteção anti-SSRF via cyber_shield):
  - Enciclopédias e Bases Gerais: Encyclopedia Britannica, Internet Archive,
    Base Acadêmica Aberta (OpenAlex — equivalente aberto ao Google Acadêmico), Baidu Baike;
  - Projetos Irmãos da Wikimedia: Wikidata, Wikcionário (Wiktionary), Wikilivros (Wikibooks),
    Wikiversidade (Wikiversity);
  - Enciclopédias Especializadas: Stanford Encyclopedia of Philosophy (SEP),
    Scholarpedia, Citizendium.

Armazena em SQLite WAL + FTS5 (`memory/multi_encyclopedia_knowledge.db`), gera dataset
JSONL (`memory/onix_encyclopedia_dataset.jsonl`), alimenta a Memória Semântica e realiza
replay neuroplástico no Núcleo Decadimensional (10D / P-FIT 48 tratos).

Uso CLI:
  python onix/skills/multi_encyclopedia_trainer.py --train
  python onix/skills/multi_encyclopedia_trainer.py --search "filosofia"
  python onix/skills/multi_encyclopedia_trainer.py --stats
  python onix/skills/multi_encyclopedia_trainer.py --test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import html
import json
import re
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
ENCYC_DB = MEMORY_DIR / "multi_encyclopedia_knowledge.db"
ENCYC_DATASET = MEMORY_DIR / "onix_encyclopedia_dataset.jsonl"
ENCYC_LEDGER = MEMORY_DIR / "multi_encyclopedia_ledger.json"
USER_AGENT = "ONIX-MultiEncyclopedia/4.0 (Educational Local Knowledge Engine; +https://github.com/)"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def _limpar_html(txt: str) -> str:
    sem_tags = re.sub(r"<[^>]+>", " ", txt or "")
    return " ".join(html.unescape(sem_tags).split()).strip()


def _validar_url(url: str) -> bool:
    try:
        from cyber_shield import validar_url_externa_segura  # type: ignore[import-not-found]
        return bool(validar_url_externa_segura(url))
    except Exception:
        return url.startswith("https://")


def _http_get(url: str, timeout_s: float = 8.0) -> tuple[Optional[bytes], str]:
    if not _validar_url(url):
        return None, "blocked_ssrf"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json,text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = resp.read(262144)  # máx 256 KB por página
            low = data[:4096].lower()
            if b"captcha" in low or b"verify you are human" in low or b"cf-turnstile" in low:
                return None, "captcha_gated"
            return data, "ok"
    except urllib.error.HTTPError as exc:
        return None, f"http_{exc.code}"
    except Exception as exc:
        return None, f"err_{type(exc).__name__}"


@contextlib.contextmanager
def _conectar_db(db_path: Path = ENCYC_DB) -> Generator[sqlite3.Connection, None, None]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS encyclopedia_entries (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                category TEXT NOT NULL,
                lang TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                url TEXT NOT NULL,
                fetched_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS encyclopedia_fts
            USING fts5(title, summary, source, content='encyclopedia_entries', content_rowid='rowid')
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS encyc_ai AFTER INSERT ON encyclopedia_entries BEGIN
                INSERT INTO encyclopedia_fts(rowid, title, summary, source)
                VALUES (new.rowid, new.title, new.summary, new.source);
            END;
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS encyc_ad AFTER DELETE ON encyclopedia_entries BEGIN
                INSERT INTO encyclopedia_fts(encyclopedia_fts, rowid, title, summary, source)
                VALUES('delete', old.rowid, old.title, old.summary, old.source);
            END;
            """
        )
        conn.commit()
        yield conn
    finally:
        conn.close()


def _extrair_meta_html(raw: bytes) -> tuple[str, str]:
    txt = raw.decode("utf-8", errors="ignore")
    m_title = re.search(r"<title[^>]*>(.*?)</title>", txt, re.IGNORECASE | re.DOTALL)
    title = _limpar_html(m_title.group(1)) if m_title else ""
    m_desc = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        txt,
        re.IGNORECASE | re.DOTALL,
    )
    if not m_desc:
        m_desc = re.search(
            r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']',
            txt,
            re.IGNORECASE | re.DOTALL,
        )
    desc = _limpar_html(m_desc.group(1)) if m_desc else ""
    if len(desc) < 40:
        m_pre = re.search(r'<div[^>]+id=["\']preamble["\'][^>]*>(.*?)</div>', txt, re.IGNORECASE | re.DOTALL)
        if m_pre:
            desc = _limpar_html(m_pre.group(1))[:600]
    if len(desc) < 40:
        paras = re.findall(r"<p[^>]*>(.*?)</p>", txt, re.IGNORECASE | re.DOTALL)
        for p in paras:
            c = _limpar_html(p)
            if len(c) >= 60:
                desc = c[:600]
                break
    return title[:180], desc[:700]


def _coletar_wikidata(timeout_s: float) -> tuple[list[dict[str, str]], str]:
    itens: list[dict[str, str]] = []
    status = "ok"
    for termo in ("inteligência artificial", "neurociência", "física quântica", "filosofia", "cibersegurança"):
        q = urllib.parse.quote(termo)
        url = f"https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=pt&limit=3&search={q}"
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        try:
            data = json.loads(raw.decode("utf-8", errors="ignore"))
            for row in data.get("search", []):
                lbl = str(row.get("label", "")).strip()
                desc = str(row.get("description", "")).strip()
                qid = str(row.get("id", "")).strip()
                if lbl and desc:
                    itens.append({
                        "source": "Wikidata",
                        "category": "wikimedia",
                        "lang": "pt",
                        "title": f"{lbl} ({qid})",
                        "summary": f"Entidade estruturada Wikidata {qid}: {lbl} — {desc}.",
                        "url": f"https://www.wikidata.org/wiki/{qid}",
                    })
        except Exception:
            status = "parse_error"
    return itens, ("ok" if itens else status)


def _coletar_wiktionary(timeout_s: float) -> tuple[list[dict[str, str]], str]:
    itens: list[dict[str, str]] = []
    status = "ok"
    termos = ("epistemologia", "sinapse", "heurística", "algoritmo", "empatia", "cibernética")
    for termo in termos:
        q = urllib.parse.quote(termo)
        url = f"https://pt.wiktionary.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&format=json&titles={q}"
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        try:
            pages = json.loads(raw.decode("utf-8", errors="ignore")).get("query", {}).get("pages", {})
            for p in pages.values():
                tit = str(p.get("title", "")).strip()
                ext = " ".join(str(p.get("extract", "")).split())[:550]
                if tit and len(ext) >= 20:
                    itens.append({
                        "source": "Wikcionário",
                        "category": "wikimedia",
                        "lang": "pt",
                        "title": tit,
                        "summary": ext,
                        "url": f"https://pt.wiktionary.org/wiki/{urllib.parse.quote(tit)}",
                    })
        except Exception:
            status = "parse_error"
    return itens, ("ok" if itens else status)


def _coletar_mediawiki_busca(
    source_name: str,
    category: str,
    lang: str,
    api_base: str,
    wiki_base: str,
    termos: tuple[str, ...],
    timeout_s: float,
) -> tuple[list[dict[str, str]], str]:
    itens: list[dict[str, str]] = []
    status = "ok"
    for termo in termos:
        q = urllib.parse.quote(termo)
        url = f"{api_base}?action=query&list=search&format=json&srlimit=3&srsearch={q}"
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        try:
            hits = json.loads(raw.decode("utf-8", errors="ignore")).get("query", {}).get("search", [])
            for h in hits:
                tit = str(h.get("title", "")).strip()
                snip = _limpar_html(str(h.get("snippet", "")))
                if tit and len(snip) >= 20:
                    itens.append({
                        "source": source_name,
                        "category": category,
                        "lang": lang,
                        "title": tit,
                        "summary": snip[:600],
                        "url": f"{wiki_base}{urllib.parse.quote(tit.replace(' ', '_'))}",
                    })
        except Exception:
            status = "parse_error"
    return itens, ("ok" if itens else status)


def _coletar_internet_archive(timeout_s: float) -> tuple[list[dict[str, str]], str]:
    itens: list[dict[str, str]] = []
    status = "ok"
    for query in ("artificial intelligence neuroscience", "computer science algorithms", "philosophy logic"):
        q = urllib.parse.quote(f"({query}) AND mediatype:texts")
        url = (
            f"https://archive.org/advancedsearch.php?q={q}"
            "&fl[]=identifier&fl[]=title&fl[]=description&fl[]=creator&rows=4&output=json"
        )
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        try:
            docs = json.loads(raw.decode("utf-8", errors="ignore")).get("response", {}).get("docs", [])
            for d in docs:
                ident = str(d.get("identifier", "")).strip()
                tit = d.get("title", "")
                if isinstance(tit, list):
                    tit = tit[0] if tit else ""
                desc = d.get("description", "")
                if isinstance(desc, list):
                    desc = " ".join(str(x) for x in desc)
                tit_s = _limpar_html(str(tit))[:180]
                desc_s = _limpar_html(str(desc))[:600]
                if ident and tit_s:
                    itens.append({
                        "source": "Internet Archive",
                        "category": "geral",
                        "lang": "en",
                        "title": tit_s,
                        "summary": desc_s or f"Obra digital no acervo aberto Internet Archive ({ident}): {tit_s}.",
                        "url": f"https://archive.org/details/{urllib.parse.quote(ident)}",
                    })
        except Exception:
            status = "parse_error"
    return itens, ("ok" if itens else status)


def _coletar_openalex_academico(timeout_s: float) -> tuple[list[dict[str, str]], str]:
    """Base acadêmica aberta (OpenAlex — artigos científicos, teses e citações sem CAPTCHA)."""
    itens: list[dict[str, str]] = []
    status = "ok"
    for tema in ("parieto-frontal integration theory intelligence", "neuroplasticity BCM metaplasticity", "zero trust cybersecurity LLM"):
        q = urllib.parse.quote(tema)
        url = f"https://api.openalex.org/works?search={q}&per-page=4&select=id,title,publication_year,cited_by_count,doi"
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        try:
            works = json.loads(raw.decode("utf-8", errors="ignore")).get("results", [])
            for w in works:
                tit = str(w.get("title", "") or "").strip()
                ano = w.get("publication_year", "")
                cites = w.get("cited_by_count", 0)
                link = str(w.get("doi") or w.get("id") or "")
                if tit:
                    itens.append({
                        "source": "OpenAlex (Acadêmico)",
                        "category": "academico",
                        "lang": "en",
                        "title": tit[:180],
                        "summary": f"Artigo científico ({ano}, {cites} citações) indexado na base acadêmica aberta OpenAlex sobre '{tema}': {tit}.",
                        "url": link or "https://openalex.org/",
                    })
        except Exception:
            status = "parse_error"
    return itens, ("ok" if itens else status)


def _coletar_paginas_html(
    source_name: str,
    category: str,
    lang: str,
    urls: list[str],
    timeout_s: float,
) -> tuple[list[dict[str, str]], str]:
    itens: list[dict[str, str]] = []
    status = "ok"
    for url in urls:
        raw, st = _http_get(url, timeout_s=timeout_s)
        if raw is None:
            status = st
            continue
        tit, desc = _extrair_meta_html(raw)
        if tit and len(desc) >= 25:
            itens.append({
                "source": source_name,
                "category": category,
                "lang": lang,
                "title": tit,
                "summary": desc,
                "url": url,
            })
    return itens, ("ok" if itens else status)


def treinar_multi_enciclopedias(
    timeout_s: float = 8.0,
    db_path: Path = ENCYC_DB,
    dataset_path: Path = ENCYC_DATASET,
    ledger_path: Path = ENCYC_LEDGER,
    replay_10d: bool = True,
) -> dict[str, Any]:
    """
    Executa absorção paralela nas 10+ fontes enciclopédicas/acadêmicas abertas,
    salva em SQLite FTS5 + JSONL e consolida no Núcleo Decadimensional (10D).
    """
    t0 = time.perf_counter()
    tarefas: dict[str, Any] = {
        "Wikidata": lambda: _coletar_wikidata(timeout_s),
        "Wikcionário": lambda: _coletar_wiktionary(timeout_s),
        "Wikilivros": lambda: _coletar_mediawiki_busca(
            "Wikilivros", "wikimedia", "pt",
            "https://pt.wikibooks.org/w/api.php", "https://pt.wikibooks.org/wiki/",
            ("Algoritmos", "Programação", "Física", "Matemática"), timeout_s,
        ),
        "Wikiversidade": lambda: _coletar_mediawiki_busca(
            "Wikiversidade", "wikimedia", "pt",
            "https://pt.wikiversity.org/w/api.php", "https://pt.wikiversity.org/wiki/",
            ("Inteligência Artificial", "Lógica", "Neurociência", "Filosofia"), timeout_s,
        ),
        "Internet Archive": lambda: _coletar_internet_archive(timeout_s),
        "OpenAlex (Acadêmico)": lambda: _coletar_openalex_academico(timeout_s),
        "Stanford Encyclopedia of Philosophy": lambda: _coletar_paginas_html(
            "Stanford Encyclopedia of Philosophy", "especializada", "en",
            [
                "https://plato.stanford.edu/entries/artificial-intelligence/",
                "https://plato.stanford.edu/entries/consciousness/",
                "https://plato.stanford.edu/entries/epistemology/",
                "https://plato.stanford.edu/entries/logic-classical/",
                "https://plato.stanford.edu/entries/scientific-method/",
            ],
            timeout_s,
        ),
        "Scholarpedia": lambda: _coletar_mediawiki_busca(
            "Scholarpedia", "especializada", "en",
            "https://www.scholarpedia.org/w/api.php", "https://www.scholarpedia.org/article/",
            ("neuroplasticity", "neural network", "cognitive", "entropy"), timeout_s,
        ),
        "Citizendium": lambda: _coletar_mediawiki_busca(
            "Citizendium", "especializada", "en",
            "https://en.citizendium.org/wiki/api.php", "https://en.citizendium.org/wiki/",
            ("artificial intelligence", "neuroscience", "epistemology"), timeout_s,
        ),
        "Encyclopedia Britannica": lambda: _coletar_paginas_html(
            "Encyclopedia Britannica", "geral", "en",
            [
                "https://www.britannica.com/technology/artificial-intelligence",
                "https://www.britannica.com/science/neuroscience",
                "https://www.britannica.com/topic/philosophy",
            ],
            timeout_s,
        ),
        "Baidu Baike": lambda: _coletar_paginas_html(
            "Baidu Baike", "geral", "zh",
            [
                "https://baike.baidu.com/item/%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD",
            ],
            timeout_s,
        ),
    }

    coletados: list[dict[str, str]] = []
    status_fontes: dict[str, dict[str, Any]] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fn): name for name, fn in tarefas.items()}
        for fut in concurrent.futures.as_completed(futs):
            name = futs[fut]
            try:
                itens, st = fut.result()
                coletados.extend(itens)
                status_fontes[name] = {"status": st, "items_fetched": len(itens)}
            except Exception as exc:
                status_fontes[name] = {"status": f"err_{type(exc).__name__}", "items_fetched": 0}

    now_iso = datetime.now(timezone.utc).isoformat()
    inseridos = 0
    dataset_linhas: list[str] = []

    with _conectar_db(db_path) as conn:
        for item in coletados:
            eid = hashlib.sha256(f"{item['source']}|{item['title']}".encode("utf-8")).hexdigest()[:24]
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO encyclopedia_entries
                (id, source, category, lang, title, summary, url, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (eid, item["source"], item["category"], item["lang"], item["title"], item["summary"], item["url"], now_iso),
            )
            if cur.rowcount > 0:
                inseridos += 1
                dataset_linhas.append(
                    json.dumps(
                        {
                            "instruction": f"Explique '{item['title']}' segundo {item['source']}.",
                            "output": item["summary"],
                            "source": item["source"],
                            "category": item["category"],
                            "lang": item["lang"],
                            "url": item["url"],
                        },
                        ensure_ascii=False,
                    )
                )
        conn.commit()
        total_stored = int(conn.execute("SELECT COUNT(*) FROM encyclopedia_entries").fetchone()[0])

    if dataset_linhas:
        dataset_path.parent.mkdir(parents=True, exist_ok=True)
        with dataset_path.open("a", encoding="utf-8") as fh:
            for ln in dataset_linhas:
                fh.write(ln + "\n")

    # Alimenta Memória Semântica local (offline) com amostra dos novos verbetes
    sem_added = 0
    if inseridos > 0:
        try:
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            sem = SemanticMemory(use_ollama=False)
            for item in coletados[:24]:
                sem.adicionar(
                    f"[{item['source']}] {item['title']}: {item['summary'][:320]}",
                    tags=["multi_enciclopedia", item["category"], item["source"].lower().replace(" ", "_")],
                )
                sem_added += 1
        except Exception:
            pass

    # Replay neuroplástico no Núcleo Decadimensional 10D (D0..D9 + P-FIT 48 tratos)
    neural_replay: dict[str, Any] = {}
    if replay_10d and coletados:
        try:
            from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            amostra_txt = " | ".join(f"{it['source']}: {it['title']}" for it in coletados[:18])
            net = executar_rede_100_camadas(
                f"Treinamento enciclopédico decadimensional 10D: {amostra_txt}",
                sinais_sensoriais={"wiki_hits": len(coletados)},
                atualizar_plasticidade=True,
            )
            notificar_evento_neuroplasticidade(
                "global_knowledge_absorbed",
                sucesso=True,
                detalhe=f"multi_encyclopedia:{inseridos}_new/{total_stored}_total",
            )
            neural_replay = {
                "dominant_dimension": net.get("dominant_dimension"),
                "pfit_integration_score": net.get("pfit_integration_score"),
                "pfit_mean_myelination": net.get("pfit_mean_myelination"),
                "cross_dimensional_synergy": net.get("cross_dimensional_synergy"),
                "total_passes": net.get("total_passes"),
            }
        except Exception:
            pass

    fontes_ativas = [k for k, v in status_fontes.items() if v.get("items_fetched", 0) > 0]
    resumo = {
        "ok": True,
        "timestamp": now_iso,
        "sources_queried": len(tarefas),
        "sources_active": len(fontes_ativas),
        "active_source_names": sorted(fontes_ativas),
        "items_fetched_now": len(coletados),
        "new_items_stored": inseridos,
        "total_stored": total_stored,
        "semantic_memory_added": sem_added,
        "source_report": status_fontes,
        "neural_10d_replay": neural_replay,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    try:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    return resumo


def buscar_enciclopedias(consulta: str, limite: int = 8, db_path: Path = ENCYC_DB) -> list[dict[str, Any]]:
    """Pesquisa instantânea offline (FTS5) na base multi-enciclopédica local."""
    if not db_path.is_file():
        return []
    termos = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9]{2,}", consulta or "")][:8]
    if not termos:
        return []
    fts_q = " OR ".join(f'"{t}"' for t in termos)
    with _conectar_db(db_path) as conn:
        rows = conn.execute(
            """
            SELECT e.source, e.category, e.lang, e.title, e.summary, e.url
            FROM encyclopedia_fts f
            JOIN encyclopedia_entries e ON e.rowid = f.rowid
            WHERE encyclopedia_fts MATCH ?
            LIMIT ?
            """,
            (fts_q, max(1, min(30, limite))),
        ).fetchall()
    return [
        {"source": r[0], "category": r[1], "lang": r[2], "title": r[3], "summary": r[4], "url": r[5]}
        for r in rows
    ]


def estatisticas_enciclopedias(db_path: Path = ENCYC_DB) -> dict[str, Any]:
    if not db_path.is_file():
        return {"total_entries": 0, "by_source": {}}
    with _conectar_db(db_path) as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM encyclopedia_entries").fetchone()[0])
        rows = conn.execute(
            "SELECT source, COUNT(*) FROM encyclopedia_entries GROUP BY source ORDER BY COUNT(*) DESC"
        ).fetchall()
    return {"total_entries": total, "by_source": {str(r[0]): int(r[1]) for r in rows}}


def self_test() -> bool:
    """Valida banco FTS5, busca offline e estrutura do treinador sem depender de rede."""
    with tempfile.TemporaryDirectory() as td:
        tmp_db = Path(td) / "test_encyc.db"
        now_iso = datetime.now(timezone.utc).isoformat()
        with _conectar_db(tmp_db) as conn:
            conn.execute(
                """
                INSERT INTO encyclopedia_entries
                (id, source, category, lang, title, summary, url, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "t1", "Stanford Encyclopedia of Philosophy", "especializada", "en",
                    "Artificial Intelligence", "Philosophical foundations of intelligence and computation.",
                    "https://plato.stanford.edu/entries/artificial-intelligence/", now_iso,
                ),
            )
            conn.commit()
        hits = buscar_enciclopedias("intelligence computation", db_path=tmp_db)
        assert len(hits) == 1 and hits[0]["source"] == "Stanford Encyclopedia of Philosophy"
        st = estatisticas_enciclopedias(db_path=tmp_db)
        assert st["total_entries"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Treinador Multi-Enciclopédico & Bases Abertas da ONIX.")
    parser.add_argument("--train", action="store_true", help="Executa absorção e treino nas enciclopédias abertas.")
    parser.add_argument("--search", type=str, default="", help="Busca offline na base multi-enciclopédica.")
    parser.add_argument("--stats", action="store_true", help="Exibe estatísticas da base local.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("multi_encyclopedia_trainer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.stats:
        print(json.dumps(estatisticas_enciclopedias(), ensure_ascii=False, indent=2))
        return 0
    if args.search:
        print(json.dumps(buscar_enciclopedias(args.search), ensure_ascii=False, indent=2))
        return 0
    if args.train:
        print(json.dumps(treinar_multi_enciclopedias(), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
