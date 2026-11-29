#!/usr/bin/env python3
"""
ONIX Skill — Memória Semântica e Episódica Híbrida (semantic_memory.py)

Implementa memória de longo prazo local-first inspirada em RAG / MemGPT:
- Armazena memórias em SQLite (`./memory/semantic_memory.db`);
- Usa embeddings locais do Ollama (`nomic-embed-text`) quando disponível;
- Faz fallback automático para vetorização TF-IDF + similaridade de cosseno
  em Python puro (zero dependências externas).

Uso CLI:
  python3 skills/semantic_memory.py add "Lição aprendida" --tags coding,fix
  python3 skills/semantic_memory.py search "como corrigir timeout" --top-k 3
  python3 skills/semantic_memory.py test
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import math
import re
import sqlite3
import sys
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "memory" / "semantic_memory.db"
OLLAMA_EMBED_URL = "http://127.0.0.1:11434/api/embeddings"
DEFAULT_EMBED_MODEL = "nomic-embed-text"

TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{2,}")


def tokenizar(texto: str) -> list[str]:
    """Extrai tokens normalizados em minúsculas para busca lexical/TF-IDF."""
    return [t.lower() for t in TOKEN_RE.findall(texto)]


def similaridade_cosseno_densa(v1: list[float], v2: list[float]) -> float:
    """Calcula similaridade de cosseno entre dois vetores densos."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return dot / (n1 * n2)


def similaridade_cosseno_esparsa(c1: dict[str, float], c2: dict[str, float]) -> float:
    """Calcula similaridade de cosseno entre dois vetores esparsos (TF-IDF)."""
    if not c1 or not c2:
        return 0.0
    chaves = set(c1).intersection(c2)
    dot = sum(c1[k] * c2[k] for k in chaves)
    n1 = math.sqrt(sum(v * v for v in c1.values()))
    n2 = math.sqrt(sum(v * v for v in c2.values()))
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return dot / (n1 * n2)


def gerar_embedding_ollama(
    texto: str,
    modelo: str = DEFAULT_EMBED_MODEL,
    url: str = OLLAMA_EMBED_URL,
    timeout_s: float = 3.0,
) -> Optional[list[float]]:
    """Tenta obter embedding denso via Ollama local; retorna None se indisponível."""
    payload = json.dumps({"model": modelo, "prompt": texto[:4000]}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            emb = dados.get("embedding")
            if isinstance(emb, list) and emb:
                return [float(x) for x in emb]
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None
    return None


class SemanticMemory:
    """Banco de memória semântica persistente em SQLite."""

    def __init__(
        self,
        db_path: Path = DEFAULT_DB_PATH,
        use_ollama: bool = True,
        embed_model: str = DEFAULT_EMBED_MODEL,
    ) -> None:
        self.db_path = Path(db_path)
        self.use_ollama = use_ollama
        self.embed_model = embed_model
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conectar(self) -> contextlib.AbstractContextManager[sqlite3.Connection]:
        return contextlib.closing(sqlite3.connect(str(self.db_path)))

    def _init_db(self) -> None:
        with self._conectar() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    source TEXT NOT NULL,
                    tags TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding_json TEXT
                )
                """
            )
            conn.commit()

    def adicionar(
        self,
        conteudo: str,
        origem: str = "journal",
        tags: Optional[list[str]] = None,
    ) -> int:
        """Armazena uma nova memória e gera embedding se o Ollama estiver ativo."""
        texto = conteudo.strip()
        if not texto:
            raise ValueError("Conteúdo da memória não pode ser vazio.")

        emb = (
            gerar_embedding_ollama(texto, modelo=self.embed_model)
            if self.use_ollama
            else None
        )
        emb_json = json.dumps(emb) if emb is not None else None
        tags_str = ",".join(sorted({t.strip().lower() for t in (tags or []) if t.strip()}))
        agora = dt.datetime.now().isoformat(timespec="seconds")

        with self._conectar() as conn:
            cur = conn.execute(
                """
                INSERT INTO memories (created_at, source, tags, content, embedding_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (agora, origem, tags_str, texto, emb_json),
            )
            conn.commit()
            return cur.lastrowid if cur.lastrowid is not None else 0

    def buscar(self, consulta: str, top_k: int = 3) -> list[dict[str, Any]]:
        """
        Retorna as `top_k` memórias mais relevantes combinando:
        - Similaridade vetorial densa (Ollama embeddings), quando presente;
        - Similaridade TF-IDF (cosseno esparso) como fallback/híbrido.
        """
        with self._conectar() as conn:
            linhas = conn.execute(
                "SELECT id, created_at, source, tags, content, embedding_json FROM memories"
            ).fetchall()

        if not linhas:
            return []

        emb_consulta = (
            gerar_embedding_ollama(consulta, modelo=self.embed_model)
            if self.use_ollama
            else None
        )

        # Calcula IDF no corpus local para fallback TF-IDF híbrido
        docs_tokens = [tokenizar(f"{r[3]} {r[4]}") for r in linhas]
        n_docs = len(docs_tokens)
        df: Counter[str] = Counter()
        for toks in docs_tokens:
            for termo in set(toks):
                df[termo] += 1

        def vetor_tfidf(toks: list[str]) -> dict[str, float]:
            tf = Counter(toks)
            total = max(len(toks), 1)
            return {
                t: (cnt / total) * (math.log((n_docs + 1) / (df[t] + 1)) + 1.0)
                for t, cnt in tf.items()
            }

        vec_q = vetor_tfidf(tokenizar(consulta))
        resultados: list[dict[str, Any]] = []

        for (mem_id, created_at, source, tags, content, emb_json), toks in zip(
            linhas, docs_tokens
        ):
            score_tfidf = similaridade_cosseno_esparsa(vec_q, vetor_tfidf(toks))
            score_denso = 0.0
            if emb_consulta is not None and emb_json:
                try:
                    emb_doc = json.loads(emb_json)
                    score_denso = similaridade_cosseno_densa(emb_consulta, emb_doc)
                except ValueError:
                    score_denso = 0.0

            score_final = (
                (0.7 * score_denso + 0.3 * score_tfidf)
                if score_denso > 0.0
                else score_tfidf
            )
            if score_final > 0.0:
                resultados.append(
                    {
                        "id": mem_id,
                        "created_at": created_at,
                        "source": source,
                        "tags": [t for t in tags.split(",") if t],
                        "content": content,
                        "score": round(score_final, 4),
                    }
                )

        resultados.sort(key=lambda r: r["score"], reverse=True)
        return resultados[: max(1, top_k)]

    def contar(self) -> int:
        """Retorna o total de memórias armazenadas."""
        with self._conectar() as conn:
            row = conn.execute("SELECT COUNT(*) FROM memories").fetchone()
            return int(row[0]) if row else 0


def self_test() -> bool:
    """Valida armazenamento e recuperação semântica em banco temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        mem = SemanticMemory(db_path=Path(tmp) / "test.db", use_ollama=False)
        mem.adicionar(
            "Timeout no subprocesso do OpenJarvis resolvido aumentando limite para 3600s.",
            origem="teste",
            tags=["timeout", "subprocess"],
        )
        mem.adicionar(
            "Criada skill de análise de logs em JSON com testes unitários.",
            origem="teste",
            tags=["logs", "json"],
        )
        assert mem.contar() == 2
        achados = mem.buscar("como resolver erro de timeout subprocesso", top_k=1)
        assert len(achados) == 1
        assert "Timeout" in achados[0]["content"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Memória semântica local da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Adiciona uma memória.")
    p_add.add_argument("content", help="Texto da memória.")
    p_add.add_argument("--source", default="cli")
    p_add.add_argument("--tags", default="")

    p_search = sub.add_parser("search", help="Busca memórias relevantes.")
    p_search.add_argument("query", help="Consulta semântica.")
    p_search.add_argument("--top-k", type=int, default=3)

    sub.add_parser("test", help="Executa autoteste da skill.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("semantic_memory self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    mem = SemanticMemory()
    if args.cmd == "add":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        mem_id = mem.adicionar(args.content, origem=args.source, tags=tags)
        print(f"Memória #{mem_id} gravada (total={mem.contar()}).")
        return 0

    if args.cmd == "search":
        res = mem.buscar(args.query, top_k=args.top_k)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
