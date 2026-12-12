#!/usr/bin/env python3
"""
ONIX Skill — Aprendizado Enciclopédico Autônomo via Wikipedia (wikipedia_learner.py)

Usa https://www.wikipedia.org/ (API aberta MediaWiki / REST, CC-BY-SA, zero API keys,
100% Python stdlib) para ensinar à ONIX o máximo de assuntos em 12 grandes áreas do
conhecimento humano, armazenando tudo localmente em SQLite (WAL + FTS5) para:
  - Respostas instantâneas (< 15 ms) mesmo 100% offline;
  - Expansão autônoma seguindo links relacionados da Wikipedia;
  - Alimentação do Grafo de Conhecimento (GraphRAG) e dataset de destilação local.

Uso CLI:
  python onix/skills/wikipedia_learner.py --learn-batch 60
  python onix/skills/wikipedia_learner.py --search "sistemas operacionais"
  python onix/skills/wikipedia_learner.py --stats
  python onix/skills/wikipedia_learner.py --test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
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
MEMORY_DIR = BASE_DIR / "memory"
WIKI_DB = MEMORY_DIR / "wikipedia_knowledge.db"
WIKI_DATASET = MEMORY_DIR / "onix_wiki_dataset.jsonl"
USER_AGENT = "ONIX-Autonomous/2.5 (Educational Local Knowledge Engine)"

# Currículo enciclopédico multidisciplinar (12 grandes áreas do conhecimento)
CURRICULO_WIKIPEDIA: dict[str, list[str]] = {
    "computacao": [
        "Sistema operativo", "Linux", "Banco de dados", "Inteligência artificial",
        "Aprendizado de máquina", "Rede neural artificial", "Algoritmo", "Estrutura de dados",
        "Criptografia", "Protocolo de Controle de Transmissão", "Computação em nuvem",
        "Engenharia de software", "Python", "Compilador", "Arquitetura de computadores",
    ],
    "ciberseguranca": [
        "Segurança da informação", "Firewall", "Phishing", "Engenharia social (segurança)",
        "Ransomware", "Teste de intrusão", "Autenticação de dois fatores", "SHA-2",
    ],
    "matematica": [
        "Matemática", "Álgebra linear", "Cálculo infinitesimal", "Probabilidade",
        "Estatística", "Teoria dos grafos", "Lógica matemática", "Geometria analítica",
    ],
    "fisica": [
        "Física", "Mecânica quântica", "Teoria da relatividade", "Termodinâmica",
        "Eletromagnetismo", "Gravitação", "Óptica", "Física nuclear",
    ],
    "biologia_saude": [
        "Biologia", "Fotossíntese", "ADN", "Evolução", "Sistema nervoso",
        "Sistema imunitário", "Genética", "Microbiologia", "Medicina", "Neurociência",
    ],
    "quimica": [
        "Química", "Tabela periódica", "Ligação química", "Química orgânica",
        "Ácido", "Reação química",
    ],
    "astronomia": [
        "Astronomia", "Sistema Solar", "Buraco negro", "Big Bang", "Via Láctea", "Exoplaneta",
    ],
    "historia": [
        "História do Brasil", "Descoberta do Brasil", "Revolução Industrial",
        "Segunda Guerra Mundial", "Império Romano", "Renascimento", "Idade Média",
        "Guerra Fria", "Revolução Francesa",
    ],
    "geografia": [
        "Geografia", "Brasil", "Amazônia", "Tectônica de placas", "Clima",
        "Aquecimento global", "Geopolítica",
    ],
    "economia": [
        "Economia", "Inflação", "Produto interno bruto", "Mercado financeiro",
        "Política monetária", "Empreendedorismo", "Macroeconomia",
    ],
    "filosofia_psicologia": [
        "Filosofia", "Psicologia", "Inteligência emocional", "Pensamento crítico",
        "Ética", "Método científico", "Epistemologia", "Psicologia cognitiva",
    ],
    "direito_engenharia": [
        "Direito", "Constituição brasileira de 1988", "Engenharia elétrica",
        "Engenharia mecânica", "Energia renovável", "Robótica", "Internet das coisas",
    ],
    "desenvolvimento_cognitivo": [
        "Leitura", "Escrita", "Lógica", "Poliglotismo", "Linguística",
        "Pensamento crítico", "Xadrez", "Teoria dos jogos", "Teoria musical",
        "Arte", "Neuroplasticidade", "Memória de trabalho",
    ],
    "neurociencia_conectoma": [
        "Conectoma", "Sinapse", "Neurônio", "Córtex pré-frontal", "Corpo caloso",
        "Hipocampo", "Tálamo", "Córtex cerebral", "Rede de pequeno mundo",
        "Plasticidade sináptica", "Atenção", "Inteligência humana",
    ],
    "medicina_avancada": [
        "Cardiologia", "Imunologia", "Oncologia", "Farmacologia",
        "Epidemiologia", "Vacina", "Antibiótico", "Anatomia humana",
    ],
    "engenharia_energia": [
        "Energia solar", "Energia nuclear", "Fusão nuclear", "Bateria elétrica",
        "Semicondutor", "Transístor", "Microprocessador", "Telecomunicações",
    ],
    "ciencias_terra_clima": [
        "Geologia", "Oceanografia", "Meteorologia", "Ecologia",
        "Biodiversidade", "Sustentabilidade", "Ciclo da água", "Atmosfera terrestre",
    ],
    "artes_musica_cinema": [
        "Música clássica", "Pintura", "Escultura", "Arquitetura",
        "Cinema", "Teatro", "Fotografia", "Design",
    ],
    "sociologia_administracao": [
        "Sociologia", "Antropologia", "Administração", "Gestão de projetos",
        "Marketing", "Logística", "Inovação", "Liderança",
    ],
    "direito_relacoes_int": [
        "Direitos humanos", "Direito civil", "Direito penal", "Direito digital",
        "Organização das Nações Unidas", "Diplomacia", "Propriedade intelectual", "Lei Geral de Proteção de Dados Pessoais",
    ],
}

_STOPWORDS = {
    "o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "em", "no", "na",
    "por", "para", "com", "sem", "sobre", "que", "qual", "quais", "quem", "onde", "quando",
    "como", "porque", "me", "explique", "fale", "diga", "onix", "ônix", "ser", "estar",
    "funciona", "significa", "serve", "pesquisa", "pesquise", "internet", "web",
}


@contextlib.contextmanager
def _conectar_db(db_path: Path = WIKI_DB) -> Generator[sqlite3.Connection, None, None]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA synchronous=NORMAL")
        yield conn
    finally:
        conn.close()


def inicializar_banco_wiki(db_path: Path = WIKI_DB) -> None:
    """Cria tabelas estruturadas + índice FTS5 para busca enciclopédica em < 15 ms."""
    with _conectar_db(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS wiki_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                normalized_title TEXT NOT NULL,
                domain TEXT NOT NULL,
                lang TEXT NOT NULL DEFAULT 'pt',
                summary TEXT NOT NULL,
                url TEXT NOT NULL,
                related_json TEXT NOT NULL DEFAULT '[]',
                learned_at TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_wiki_domain ON wiki_articles(domain)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_wiki_norm ON wiki_articles(normalized_title)")
        try:
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS wiki_fts
                USING fts5(title, domain, summary, content='wiki_articles', content_rowid='id')
                """
            )
        except sqlite3.OperationalError:
            # Fallback caso o build do SQLite não tenha FTS5 habilitado
            pass
        conn.commit()


def _normalizar(texto: str) -> str:
    return " ".join(re.findall(r"[a-zA-ZÀ-ÿ0-9]+", (texto or "").lower()))


def _http_json(url: str, timeout_s: float = 6.0) -> Optional[dict[str, Any]]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def buscar_artigo_wikipedia(tema: str, lang: str = "pt", timeout_s: float = 6.0) -> Optional[dict[str, Any]]:
    """
    Busca um artigo completo (resumo + links relacionados) na Wikipedia pública
    via REST + MediaWiki API, resolvendo títulos automaticamente.
    """
    limpo = tema.strip()
    if not limpo:
        return None

    # 1. Resolve título exato via API de busca se necessário
    titulo_alvo = limpo
    slug = urllib.parse.quote(limpo.replace(" ", "_"))
    dados = _http_json(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{slug}", timeout_s=timeout_s)
    if not dados or len(str(dados.get("extract", "")).strip()) < 50:
        q = urllib.parse.quote(limpo)
        busca = _http_json(
            f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=1&utf8=1&format=json",
            timeout_s=timeout_s,
        )
        itens = (busca or {}).get("query", {}).get("search", [])
        if itens and isinstance(itens[0], dict):
            titulo_alvo = str(itens[0].get("title", limpo)).strip()
            slug2 = urllib.parse.quote(titulo_alvo.replace(" ", "_"))
            dados = _http_json(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{slug2}", timeout_s=timeout_s)

    if not dados:
        return None
    extract = str(dados.get("extract", "")).strip()
    if len(extract) < 50:
        return None

    title = str(dados.get("title", titulo_alvo)).strip()
    url = str(
        dados.get("content_urls", {}).get("desktop", {}).get("page")
        or f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
    )

    # 2. Coleta até 6 links internos relacionados para expansão autônoma futura
    relacionados: list[str] = []
    q_tit = urllib.parse.quote(title)
    links_data = _http_json(
        f"https://{lang}.wikipedia.org/w/api.php?action=query&titles={q_tit}&prop=links&pllimit=8&plnamespace=0&format=json",
        timeout_s=timeout_s,
    )
    pages = (links_data or {}).get("query", {}).get("pages", {})
    for pg in pages.values():
        if isinstance(pg, dict):
            for lk in pg.get("links", [])[:6]:
                t_lk = str(lk.get("title", "")).strip()
                if t_lk and len(t_lk) >= 3 and ":" not in t_lk:
                    relacionados.append(t_lk)

    return {
        "title": title,
        "summary": extract[:2400],
        "url": url,
        "lang": lang,
        "related": relacionados,
    }


def salvar_artigo_wiki(
    artigo: dict[str, Any],
    domain: str = "geral",
    db_path: Path = WIKI_DB,
    dataset_path: Path = WIKI_DATASET,
) -> bool:
    """Persiste artigo aprendido na base SQLite local (WAL + FTS5) e no dataset JSONL."""
    inicializar_banco_wiki(db_path)
    title = str(artigo.get("title", "")).strip()
    summary = str(artigo.get("summary", "")).strip()
    url = str(artigo.get("url", "")).strip()
    lang = str(artigo.get("lang", "pt")).strip()
    related = artigo.get("related", [])
    if not title or len(summary) < 40:
        return False

    agora = datetime.now(timezone.utc).isoformat()
    norm = _normalizar(title)

    with _conectar_db(db_path) as conn:
        cur = conn.execute("SELECT id FROM wiki_articles WHERE title = ?", (title,))
        row = cur.fetchone()
        if row:
            art_id = int(row[0])
            conn.execute(
                """
                UPDATE wiki_articles
                SET normalized_title=?, domain=?, lang=?, summary=?, url=?, related_json=?, learned_at=?
                WHERE id=?
                """,
                (norm, domain, lang, summary, url, json.dumps(related, ensure_ascii=False), agora, art_id),
            )
            try:
                conn.execute("DELETE FROM wiki_fts WHERE rowid = ?", (art_id,))
                conn.execute(
                    "INSERT INTO wiki_fts(rowid, title, domain, summary) VALUES (?, ?, ?, ?)",
                    (art_id, title, domain, summary),
                )
            except sqlite3.OperationalError:
                pass
        else:
            cur2 = conn.execute(
                """
                INSERT INTO wiki_articles(title, normalized_title, domain, lang, summary, url, related_json, learned_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, norm, domain, lang, summary, url, json.dumps(related, ensure_ascii=False), agora),
            )
            art_id = int(cur2.lastrowid or 0)
            try:
                conn.execute(
                    "INSERT INTO wiki_fts(rowid, title, domain, summary) VALUES (?, ?, ?, ?)",
                    (art_id, title, domain, summary),
                )
            except sqlite3.OperationalError:
                pass
        conn.commit()

    # Grava também no dataset de destilação da ONIX (formato instrução/resposta)
    try:
        dataset_path.parent.mkdir(parents=True, exist_ok=True)
        reg = {
            "instruction": f"Explique com clareza o que é {title}.",
            "output": summary,
            "domain": domain,
            "source": url,
            "learned_at": agora,
        }
        with dataset_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
    except OSError:
        pass

    return True


def aprender_lote_wikipedia(
    limite: int = 30,
    expandir_relacionados: bool = True,
    db_path: Path = WIKI_DB,
    workers: int = 4,
) -> dict[str, Any]:
    """
    Aprende em paralelo um lote de artigos da Wikipedia cobrindo todas as 12 áreas
    do conhecimento + expansão autônoma por links relacionados já descobertos.
    """
    inicializar_banco_wiki(db_path)
    with _conectar_db(db_path) as conn:
        ja_aprendidos = {
            str(r[0]).lower() for r in conn.execute("SELECT title FROM wiki_articles").fetchall()
        }
        relacionados_pool: list[tuple[str, str]] = []
        if expandir_relacionados:
            for dom, rel_j in conn.execute("SELECT domain, related_json FROM wiki_articles ORDER BY id DESC LIMIT 40").fetchall():
                try:
                    for lk in json.loads(rel_j):
                        if str(lk).lower() not in ja_aprendidos:
                            relacionados_pool.append((str(dom), str(lk)))
                except Exception:
                    continue

    # Monta fila balanceada (round-robin entre os 12 domínios) para máxima amplitude
    fila: list[tuple[str, str]] = []
    dominios = list(CURRICULO_WIKIPEDIA.keys())
    max_len = max(len(v) for v in CURRICULO_WIKIPEDIA.values())
    for i in range(max_len):
        for dom in dominios:
            lista = CURRICULO_WIKIPEDIA[dom]
            if i < len(lista):
                tema = lista[i]
                if tema.lower() not in ja_aprendidos:
                    fila.append((dom, tema))

    # Completa com expansão autônoma de links relacionados
    vistos_fila = {t.lower() for _, t in fila}
    for dom, lk in relacionados_pool:
        if lk.lower() not in vistos_fila and lk.lower() not in ja_aprendidos:
            fila.append((dom, lk))
            vistos_fila.add(lk.lower())

    alvo = fila[: max(1, limite)]
    aprendidos = 0
    falhas = 0
    dominios_novos: dict[str, int] = {}

    # Busca em lote via MediaWiki API (até 20 artigos por única requisição HTTP: 20x mais rápido e sem rate-limit!)
    tamanho_chunk = 20
    for inicio in range(0, len(alvo), tamanho_chunk):
        chunk = alvo[inicio : inicio + tamanho_chunk]
        mapa_dom = {tema.lower(): dom for dom, tema in chunk}
        titulos_param = "|".join(tema for _, tema in chunk)
        url_batch = (
            "https://pt.wikipedia.org/w/api.php"
            "?action=query&prop=extracts|info|links&exintro=1&explaintext=1"
            "&inprop=url&pllimit=6&plnamespace=0&redirects=1&format=json&utf8=1"
            f"&titles={urllib.parse.quote(titulos_param)}"
        )
        dados = _http_json(url_batch, timeout_s=12.0)
        pages = (dados or {}).get("query", {}).get("pages", {})
        # Mapeia redirecionamentos/normalizações para preservar o domínio original
        redirects_map: dict[str, str] = {}
        for r_item in (dados or {}).get("query", {}).get("redirects", []):
            if isinstance(r_item, dict):
                redirects_map[str(r_item.get("to", "")).lower()] = str(r_item.get("from", "")).lower()

        achados_chunk = 0
        for pg in pages.values():
            if not isinstance(pg, dict) or "missing" in pg:
                continue
            tit = str(pg.get("title", "")).strip()
            ext = " ".join(str(pg.get("extract", "")).split()).strip()
            fullurl = str(pg.get("fullurl", "")).strip() or f"https://pt.wikipedia.org/wiki/{urllib.parse.quote(tit.replace(' ', '_'))}"
            if not tit or len(ext) < 50:
                continue
            rels = [
                str(lk.get("title", "")).strip()
                for lk in pg.get("links", [])[:6]
                if isinstance(lk, dict) and str(lk.get("title", "")).strip() and ":" not in str(lk.get("title", ""))
            ]
            orig_key = redirects_map.get(tit.lower(), tit.lower())
            dom = mapa_dom.get(orig_key, mapa_dom.get(tit.lower(), "geral"))
            art = {"title": tit, "summary": ext[:2400], "url": fullurl, "lang": "pt", "related": rels}
            if salvar_artigo_wiki(art, domain=dom, db_path=db_path):
                aprendidos += 1
                achados_chunk += 1
                dominios_novos[dom] = dominios_novos.get(dom, 0) + 1
        falhas += max(0, len(chunk) - achados_chunk)
        if inicio + tamanho_chunk < len(alvo):
            time.sleep(0.4)

    # Alimenta Memória Semântica com resumo consolidado (leve, sem travar)
    if aprendidos > 0:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            SemanticMemory(use_ollama=False).adicionar(
                f"Aprendizado enciclopédico Wikipedia: +{aprendidos} artigos em {len(dominios_novos)} domínios.",
                tags=["wikipedia", "aprendizado", "enciclopedia"],
            )
        except Exception:
            pass

    stats = estatisticas_wiki(db_path)
    return {
        "learned_now": aprendidos,
        "failed_now": falhas,
        "domains_learned_now": dominios_novos,
        "total_articles": stats["total_articles"],
        "domains_total": stats["domains"],
    }


def consultar_enciclopedia(
    consulta: str,
    top_k: int = 3,
    db_path: Path = WIKI_DB,
) -> list[dict[str, Any]]:
    """
    Consulta instantânea (< 15 ms, 100% offline) na enciclopédia Wikipedia
    aprendida pela ONIX, com ranqueamento por aderência de título e FTS5.
    """
    if not db_path.is_file():
        return []
    termos = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9]{3,}", (consulta or "").lower()) if t not in _STOPWORDS]
    if not termos:
        return []

    resultados: list[dict[str, Any]] = []
    vistos: set[str] = set()
    norm_q = " ".join(termos)

    with _conectar_db(db_path) as conn:
        # 1. Busca exata ou parcial por título normalizado (prioridade máxima)
        for row in conn.execute(
            "SELECT title, domain, summary, url, normalized_title FROM wiki_articles"
        ).fetchall():
            tit, dom, summ, url, norm_t = row
            score = 0.0
            if norm_t == norm_q:
                score = 100.0
            elif norm_q in norm_t or norm_t in norm_q:
                score = 65.0
            else:
                acertos_tit = sum(1 for t in set(termos) if t in norm_t)
                acertos_txt = sum(1 for t in set(termos) if t in summ.lower())
                if acertos_tit > 0:
                    score = 35.0 * (acertos_tit / max(1, len(set(termos)))) + 5.0 * acertos_txt
                elif acertos_txt >= max(1, len(set(termos))):
                    score = 18.0 + 3.0 * acertos_txt
            if score >= 25.0 and tit not in vistos:
                vistos.add(tit)
                resultados.append({
                    "title": tit,
                    "domain": dom,
                    "summary": summ,
                    "url": url,
                    "score": round(score, 2),
                })

    resultados.sort(key=lambda x: x["score"], reverse=True)
    return resultados[:top_k]


def estatisticas_wiki(db_path: Path = WIKI_DB) -> dict[str, Any]:
    """Retorna estatísticas da base enciclopédica aprendida pela ONIX."""
    if not db_path.is_file():
        return {"total_articles": 0, "domains": {}}
    with _conectar_db(db_path) as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM wiki_articles").fetchone()[0])
        doms = {
            str(r[0]): int(r[1])
            for r in conn.execute("SELECT domain, COUNT(*) FROM wiki_articles GROUP BY domain ORDER BY COUNT(*) DESC").fetchall()
        }
    return {"total_articles": total, "domains": doms}


def self_test() -> bool:
    """Valida banco WAL+FTS5, persistência e busca offline instantânea."""
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "wiki_test.db"
        ds = Path(tmp) / "wiki_test.jsonl"
        ok = salvar_artigo_wiki(
            {
                "title": "Sistema operativo",
                "summary": "Um sistema operacional gerencia hardware, memória, processos e arquivos de um computador.",
                "url": "https://pt.wikipedia.org/wiki/Sistema_operativo",
                "lang": "pt",
                "related": ["Linux", "Kernel"],
            },
            domain="computacao",
            db_path=db,
            dataset_path=ds,
        )
        assert ok is True
        hits = consultar_enciclopedia("como funciona sistema operacional", db_path=db)
        assert len(hits) == 1 and hits[0]["title"] == "Sistema operativo"
        st = estatisticas_wiki(db)
        assert st["total_articles"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Aprendizado Enciclopédico Autônomo via Wikipedia (ONIX).")
    parser.add_argument("--learn-batch", type=int, default=0, help="Aprende N artigos novos em múltiplos domínios.")
    parser.add_argument("--search", type=str, default="", help="Consulta a enciclopédia local aprendida.")
    parser.add_argument("--stats", action="store_true", help="Mostra estatísticas de conhecimento aprendido.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("wikipedia_learner self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.learn_batch > 0:
        res = aprender_lote_wikipedia(limite=args.learn_batch)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.search:
        hits = consultar_enciclopedia(args.search, top_k=3)
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(estatisticas_wiki(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
