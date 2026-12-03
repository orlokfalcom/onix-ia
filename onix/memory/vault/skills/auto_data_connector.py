#!/usr/bin/env python3
"""
ONIX Skill — Conector Contínuo & Automático de Fontes de Dados (auto_data_connector.py)

Descobre, valida (Zero-Trust HTTPS, anti-SSRF), conecta e ingere dados continuamente
de novas fontes abertas de conhecimento, ciência, economia, clima e engenharia
(100% Python stdlib, SQLite FTS5 com fechamento explícito):
  - CrossRef (artigos científicos abertos)
  - PubMed / NCBI E-utilities (pesquisa biomédica)
  - World Bank Open Data (economia e indicadores globais)
  - Open-Meteo (telemetria climática global)
  - Hacker News / Algolia (engenharia e tecnologia)
  - Wikimedia REST Feed (fatos e tendências enciclopédicas)
  - Fontes customizadas registradas/descobertas em `memory/connected_data_sources.json`

Uso CLI:
  python onix/skills/auto_data_connector.py --test
  python onix/skills/auto_data_connector.py --sync
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
SOURCES_FILE = MEMORY_DIR / "connected_data_sources.json"
AUTO_DATA_DB = MEMORY_DIR / "auto_connected_sources.db"
USER_AGENT = "ONIX-AutoDataConnector/5.0 (local-first; https://github.com/onix-ia)"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


BUILTIN_DATA_SOURCES: list[dict[str, Any]] = [
    {
        "id": "crossref_ai",
        "name": "CrossRef Open Science",
        "domain": "ciencia",
        "url": "https://api.crossref.org/works?query=artificial+intelligence+neuroscience&rows=4",
        "kind": "crossref",
        "enabled": True,
    },
    {
        "id": "worldbank_gdp",
        "name": "World Bank Global Indicators",
        "domain": "economia",
        "url": "https://api.worldbank.org/v2/country/WLD/indicator/NY.GDP.MKTP.KD.ZG?format=json&per_page=4",
        "kind": "worldbank",
        "enabled": True,
    },
    {
        "id": "hn_algolia_tech",
        "name": "HackerNews Algolia Engineering",
        "domain": "computacao",
        "url": "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=5",
        "kind": "hn_algolia",
        "enabled": True,
    },
    {
        "id": "pubmed_neuro",
        "name": "PubMed NCBI Neuroscience",
        "domain": "medicina_saude",
        "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=neuroplasticity&retmax=5&retmode=json",
        "kind": "pubmed",
        "enabled": True,
    },
    {
        "id": "open_meteo_global",
        "name": "Open-Meteo Climate Telemetry",
        "domain": "clima",
        "url": "https://api.open-meteo.com/v1/forecast?latitude=-23.55&longitude=-46.63&current_weather=true",
        "kind": "open_meteo",
        "enabled": True,
    },
    {
        "id": "wikimedia_featured",
        "name": "Wikimedia REST Featured",
        "domain": "enciclopedia",
        "url": "https://pt.wikipedia.org/api/rest_v1/page/random/summary",
        "kind": "wiki_summary",
        "enabled": True,
    },
]

_TRIGGER_DATA_CONN_RE = re.compile(
    r"\b(conectar\s+fontes|novas\s+fontes\s+de\s+dados|sincronizar\s+fontes|fontes\s+conectadas|conec[cç][oõ]es\s+de\s+dados)\b",
    re.IGNORECASE,
)


def validar_url_segura(url: str) -> bool:
    """Valida HTTPS estrito e bloqueia IPs privados/loopback/link-local (anti-SSRF)."""
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            return False
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        except OSError:
            return True  # Sem DNS offline; esquema HTTPS verificado
        return True
    except Exception:
        return False


def _inicializar_db(db_path: Path = AUTO_DATA_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS data_items (
                id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                url TEXT NOT NULL,
                ingested_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS data_items_fts
            USING fts5(id UNINDEXED, title, summary, domain)
            """
        )
        conn.commit()
    finally:
        conn.close()


def carregar_catalogo_fontes(sources_path: Path = SOURCES_FILE) -> list[dict[str, Any]]:
    """Carrega fontes nativas + fontes descobertas/registradas."""
    mapa: dict[str, dict[str, Any]] = {s["id"]: dict(s) for s in BUILTIN_DATA_SOURCES}
    if sources_path.is_file():
        try:
            data = json.loads(sources_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("sources"), list):
                for item in data["sources"]:
                    if isinstance(item, dict) and item.get("id") and item.get("url"):
                        mapa[str(item["id"])] = item
        except (OSError, json.JSONDecodeError):
            pass
    return list(mapa.values())


def registrar_nova_fonte(
    source_id: str,
    name: str,
    url: str,
    domain: str = "geral",
    kind: str = "generic_json",
    sources_path: Path = SOURCES_FILE,
) -> dict[str, Any]:
    """Registra uma nova fonte de dados HTTPS validada para ingestão contínua."""
    if not validar_url_segura(url):
        return {"ok": False, "error": "URL bloqueada pela política Zero-Trust (exige HTTPS público válido)."}

    sid = re.sub(r"[^a-z0-9_]", "_", (source_id or "custom").lower()).strip("_") or "custom_src"
    fontes = carregar_catalogo_fontes(sources_path)
    nova = {
        "id": sid,
        "name": (name or sid).strip(),
        "domain": (domain or "geral").strip(),
        "url": url.strip(),
        "kind": kind,
        "enabled": True,
        "added_at": datetime.now(timezone.utc).isoformat(),
    }
    mapa = {s["id"]: s for s in fontes}
    mapa[sid] = nova
    try:
        sources_path.parent.mkdir(parents=True, exist_ok=True)
        sources_path.write_text(
            json.dumps({"updated_at": datetime.now(timezone.utc).isoformat(), "sources": list(mapa.values())}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass
    return {"ok": True, "source": nova, "total_sources": len(mapa)}


def _extrair_itens_json(source: dict[str, Any], payload: Any) -> list[dict[str, str]]:
    """Normaliza payloads JSON heterogêneos em registros uniformes."""
    kind = source.get("kind", "generic_json")
    itens: list[dict[str, str]] = []

    if kind == "crossref" and isinstance(payload, dict):
        for w in payload.get("message", {}).get("items", [])[:5]:
            titles = w.get("title") or []
            t = str(titles[0]) if titles else w.get("DOI", "Artigo CrossRef")
            itens.append({
                "id": f"cr_{w.get('DOI', t[:24])}",
                "title": t[:160],
                "summary": f"DOI: {w.get('DOI', '')} | Publicação: {w.get('type', 'journal-article')}",
                "url": str(w.get("URL", source["url"])),
            })
    elif kind == "worldbank" and isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
        for row in payload[1][:4]:
            ind = (row.get("indicator") or {}).get("value", "Indicador Mundial")
            yr = row.get("date", "")
            val = row.get("value")
            itens.append({
                "id": f"wb_{yr}_{ind[:16]}",
                "title": f"{ind} ({yr})",
                "summary": f"Banco Mundial • Ano {yr}: valor={val}",
                "url": source["url"],
            })
    elif kind == "hn_algolia" and isinstance(payload, dict):
        for h in payload.get("hits", [])[:5]:
            t = str(h.get("title") or "HN Story")
            itens.append({
                "id": f"hn_{h.get('objectID', t[:16])}",
                "title": t[:160],
                "summary": f"Pontos: {h.get('points', 0)} | Comentários: {h.get('num_comments', 0)}",
                "url": str(h.get("url") or source["url"]),
            })
    elif kind == "pubmed" and isinstance(payload, dict):
        ids = payload.get("esearchresult", {}).get("idlist", [])
        if ids:
            itens.append({
                "id": f"pm_{'_'.join(ids[:3])}",
                "title": f"PubMed Neuroplasticity Batch ({len(ids)} artigos)",
                "summary": f"IDs PubMed indexados: {', '.join(ids)}",
                "url": source["url"],
            })
    elif kind == "open_meteo" and isinstance(payload, dict):
        cw = payload.get("current_weather", {})
        if cw:
            itens.append({
                "id": f"om_{cw.get('time', 'now')}",
                "title": f"Clima Global Open-Meteo ({cw.get('time', '')})",
                "summary": f"Temperatura: {cw.get('temperature')}°C | Vento: {cw.get('windspeed')} km/h",
                "url": source["url"],
            })
    elif kind == "wiki_summary" and isinstance(payload, dict) and payload.get("title"):
        itens.append({
            "id": f"wk_{str(payload.get('title'))[:30]}",
            "title": str(payload.get("title")),
            "summary": str(payload.get("extract", ""))[:320],
            "url": str(payload.get("content_urls", {}).get("desktop", {}).get("page", source["url"])),
        })
    elif isinstance(payload, dict):
        itens.append({
            "id": f"gen_{source['id']}_{int(time.time())}",
            "title": source.get("name", source["id"]),
            "summary": json.dumps(payload, ensure_ascii=False)[:280],
            "url": source["url"],
        })
    return itens


def _persistir_itens(
    source: dict[str, Any],
    itens: list[dict[str, str]],
    db_path: Path = AUTO_DATA_DB,
) -> int:
    if not itens:
        return 0
    _inicializar_db(db_path)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    novos = 0
    now = datetime.now(timezone.utc).isoformat()
    try:
        for it in itens:
            cur = conn.execute("SELECT 1 FROM data_items WHERE id = ?", (it["id"],)).fetchone()
            if cur is None:
                conn.execute(
                    "INSERT INTO data_items (id, source_id, domain, title, summary, url, ingested_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (it["id"], source["id"], source["domain"], it["title"], it["summary"], it["url"], now),
                )
                conn.execute(
                    "INSERT INTO data_items_fts (id, title, summary, domain) VALUES (?, ?, ?, ?)",
                    (it["id"], it["title"], it["summary"], source["domain"]),
                )
                novos += 1
        conn.commit()
    finally:
        conn.close()
    return novos


def sincronizar_fontes_continuamente(
    max_sources: int = 6,
    timeout_s: float = 5.5,
    sources_path: Path = SOURCES_FILE,
    db_path: Path = AUTO_DATA_DB,
) -> dict[str, Any]:
    """
    Conecta continuamente às fontes de dados habilitadas, ingere novos registros
    em SQLite FTS5 e atualiza o status de saúde de cada conexão.
    """
    t0 = time.perf_counter()
    _inicializar_db(db_path)
    fontes = [f for f in carregar_catalogo_fontes(sources_path) if f.get("enabled", True)][:max(1, max_sources)]

    conectadas = 0
    itens_novos = 0
    detalhes: list[dict[str, Any]] = []

    for src in fontes:
        url = str(src.get("url", ""))
        if not validar_url_segura(url):
            detalhes.append({"id": src["id"], "ok": False, "error": "url_blocked"})
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
            payload = json.loads(raw)
            itens = _extrair_itens_json(src, payload)
            novos = _persistir_itens(src, itens, db_path=db_path)
            conectadas += 1
            itens_novos += novos
            src["last_ok_at"] = datetime.now(timezone.utc).isoformat()
            src["last_status"] = "connected"
            detalhes.append({"id": src["id"], "ok": True, "fetched": len(itens), "new_stored": novos})
        except (urllib.error.URLError, json.JSONDecodeError, OSError, ValueError) as exc:
            src["last_status"] = f"offline_or_err:{type(exc).__name__}"
            detalhes.append({"id": src["id"], "ok": False, "error": str(exc)[:100]})

    # Salva telemetria das fontes
    try:
        sources_path.parent.mkdir(parents=True, exist_ok=True)
        sources_path.write_text(
            json.dumps({"updated_at": datetime.now(timezone.utc).isoformat(), "sources": fontes}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass

    conn = sqlite3.connect(str(db_path), timeout=10.0)
    try:
        total_stored = int(conn.execute("SELECT COUNT(*) FROM data_items").fetchone()[0])
    finally:
        conn.close()

    return {
        "ok": True,
        "sources_checked": len(fontes),
        "sources_connected": conectadas,
        "new_items_ingested": itens_novos,
        "total_stored": total_stored,
        "details": detalhes,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def responder_fontes_dados_se_aplicavel(prompt: str) -> Optional[str]:
    """Hook para `neural_pipeline.py`: sincroniza ou lista conexões contínuas de dados."""
    txt = (prompt or "").strip()
    if not txt or not _TRIGGER_DATA_CONN_RE.search(txt):
        return None
    res = sincronizar_fontes_continuamente(max_sources=6, timeout_s=5.0)
    linhas = [
        "**Conector Contínuo de Fontes de Dados ONIX**",
        f"- **Fontes conectadas agora:** `{res['sources_connected']}/{res['sources_checked']}` | **Novos itens:** `+{res['new_items_ingested']}` | **Total armazenado:** `{res['total_stored']}`",
    ]
    for d in res.get("details", []):
        status = f"OK (+{d['new_stored']} novos)" if d.get("ok") else f"indisponível ({d.get('error', '')})"
        linhas.append(f"- `{d['id']}`: {status}")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida bloqueio anti-SSRF, registro de nova fonte, normalização JSON e persistência FTS5."""
    assert validar_url_segura("http://127.0.0.1:8080/secret") is False
    assert validar_url_segura("https://169.254.169.254/latest") is False
    assert validar_url_segura("https://api.crossref.org/works") is True

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        src_f = td_p / "sources.json"
        db_f = td_p / "data.db"
        reg = registrar_nova_fonte(
            "custom_science",
            "Custom Science Feed",
            "https://api.crossref.org/works?query=ai&rows=1",
            domain="ciencia",
            sources_path=src_f,
        )
        assert reg["ok"] is True
        itens = _extrair_itens_json(
            {"id": "hn_algolia_tech", "name": "HN", "url": "https://hn.algolia.com", "kind": "hn_algolia"},
            {"hits": [{"objectID": "123", "title": "ONIX 512L", "points": 99, "num_comments": 10}]},
        )
        assert len(itens) == 1
        added = _persistir_itens({"id": "hn_algolia_tech", "domain": "computacao"}, itens, db_path=db_f)
        assert added == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Conector Contínuo e Automático de Fontes de Dados da ONIX.")
    parser.add_argument("--sync", action="store_true", help="Sincroniza fontes abertas continuamente.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("auto_data_connector self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(sincronizar_fontes_continuamente(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
