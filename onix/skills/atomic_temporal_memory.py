#!/usr/bin/env python3
"""
ONIX Skill — Memória Atômica (Mem0) + Grafo Temporal Multi-Hop (HippoRAG/Graphiti) +
Paginação Hierárquica (Letta) (atomic_temporal_memory.py)

Eleva a memória de longo prazo da ONIX em 100% Python stdlib + SQLite:
  1. Memória Atômica com Resolução de Conflitos (estilo Mem0):
     operações explícitas `ADD`, `UPDATE` (encerra versão anterior com `valid_to`,
     mantendo histórico completo) e `DEDUP`;
  2. Grafo Temporal Multi-Hop (estilo HippoRAG / Zep Graphiti):
     travessia de 1 a 3 saltos sobre relações `(sujeito, predicado, objeto)` com
     validade temporal (`valid_from` / `valid_to`);
  3. Paginação Hierárquica de Memória de Trabalho (estilo Letta/MemGPT):
     seleciona os fatos mais salientes e recentes para o contexto ativo, mantendo
     o restante paginado em armazenamento arquival SQLite.

Uso CLI:
  python onix/skills/atomic_temporal_memory.py --working
  python onix/skills/atomic_temporal_memory.py --test
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import sqlite3
import sys
import tempfile
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
ATOMIC_DB_FILE = MEMORY_DIR / "atomic_temporal_memory.db"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AtomicTemporalMemory:
    """Camada unificada Mem0 + HippoRAG/Graphiti + Letta em SQLite (100% stdlib)."""

    def __init__(self, db_path: Path = ATOMIC_DB_FILE) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> contextlib.AbstractContextManager[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
        except sqlite3.OperationalError:
            pass
        return contextlib.closing(conn)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS atomic_facts (
                    fact_id TEXT PRIMARY KEY,
                    scope TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    predicate TEXT NOT NULL,
                    object TEXT NOT NULL,
                    confidence REAL NOT NULL DEFAULT 0.9,
                    valid_from TEXT NOT NULL,
                    valid_to TEXT,
                    access_count INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_af_subj ON atomic_facts (lower(subject), valid_to)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_af_scope ON atomic_facts (scope, valid_to)")
            conn.commit()

    def registrar_fato_atomico(
        self,
        sujeito: str,
        predicado: str,
        objeto: str,
        scope: str = "global",
        confidence: float = 0.92,
    ) -> dict[str, Any]:
        """
        Registra fato atômico com resolução de conflitos estilo Mem0 (`ADD`, `UPDATE`, `DEDUP`)
        e versionamento temporal estilo Graphiti (`valid_from` / `valid_to`).
        """
        s = sujeito.strip()
        p = predicado.strip().lower()
        o = objeto.strip()
        sc = (scope or "global").strip().lower()
        now = _now_iso()
        conf = max(0.1, min(1.0, float(confidence)))

        with self._conn() as conn:
            ativos = conn.execute(
                """
                SELECT fact_id, object, access_count FROM atomic_facts
                WHERE scope = ? AND lower(subject) = lower(?) AND lower(predicate) = lower(?) AND valid_to IS NULL
                """,
                (sc, s, p),
            ).fetchall()

            for fid, obj_atual, acc in ativos:
                if obj_atual.strip().lower() == o.lower():
                    conn.execute(
                        "UPDATE atomic_facts SET access_count = ?, confidence = MAX(confidence, ?), updated_at = ? WHERE fact_id = ?",
                        (int(acc) + 1, conf, now, fid),
                    )
                    conn.commit()
                    return {"op": "DEDUP", "fact_id": fid, "subject": s, "predicate": p, "object": o}

            # Se havia valor anterior diferente, encerra validade temporal (UPDATE não-destrutivo)
            op = "UPDATE" if ativos else "ADD"
            if ativos:
                conn.execute(
                    """
                    UPDATE atomic_facts SET valid_to = ?, updated_at = ?
                    WHERE scope = ? AND lower(subject) = lower(?) AND lower(predicate) = lower(?) AND valid_to IS NULL
                    """,
                    (now, now, sc, s, p),
                )

            fid = hashlib.blake2b(f"{sc}|{s.lower()}|{p}|{o.lower()}|{now}".encode("utf-8"), digest_size=10).hexdigest()
            conn.execute(
                """
                INSERT INTO atomic_facts (fact_id, scope, subject, predicate, object, confidence, valid_from, valid_to, access_count, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 1, ?)
                """,
                (fid, sc, s, p, o, conf, now, now),
            )
            conn.commit()
            return {"op": op, "fact_id": fid, "subject": s, "predicate": p, "object": o, "valid_from": now}

    def consultar_grafo_temporal(
        self,
        entidade: str,
        max_hops: int = 2,
        incluir_historico: bool = False,
        scope: str = "global",
    ) -> dict[str, Any]:
        """Travessia multi-hop (HippoRAG/Graphiti) a partir de uma entidade, respeitando validade temporal."""
        alvo = (entidade or "").strip()
        if not alvo:
            return {"entity": alvo, "hops": 0, "facts": [], "paths": []}

        max_h = max(1, min(3, max_hops))
        visitados: set[str] = {alvo.lower()}
        fila: deque[tuple[str, int]] = deque([(alvo, 0)])
        fatos_encontrados: list[dict[str, Any]] = []
        vistos_ids: set[str] = set()

        with self._conn() as conn:
            while fila:
                cur_ent, depth = fila.popleft()
                if depth >= max_h:
                    continue
                sql = (
                    "SELECT fact_id, subject, predicate, object, confidence, valid_from, valid_to, access_count "
                    "FROM atomic_facts WHERE scope = ? AND (lower(subject) = lower(?) OR lower(object) = lower(?))"
                )
                if not incluir_historico:
                    sql += " AND valid_to IS NULL"
                rows = conn.execute(sql, (scope.lower(), cur_ent, cur_ent)).fetchall()
                for fid, s, p, o, conf, vf, vt, acc in rows:
                    if fid not in vistos_ids:
                        vistos_ids.add(fid)
                        fatos_encontrados.append({
                            "fact_id": fid,
                            "hop": depth + 1,
                            "subject": s,
                            "predicate": p,
                            "object": o,
                            "confidence": round(float(conf), 3),
                            "valid_from": vf,
                            "valid_to": vt,
                            "active": vt is None,
                            "access_count": int(acc),
                        })
                    viz = o if s.lower() == cur_ent.lower() else s
                    if viz.lower() not in visitados:
                        visitados.add(viz.lower())
                        fila.append((viz, depth + 1))

        return {
            "entity": alvo,
            "max_hops": max_h,
            "facts_count": len(fatos_encontrados),
            "facts": fatos_encontrados,
        }

    def obter_memoria_trabalho(self, scope: str = "global", max_items: int = 12) -> dict[str, Any]:
        """
        Paginação hierárquica estilo Letta/MemGPT: promove os fatos ativos de maior
        saliência para a memória de trabalho (core context) e contabiliza os arquivados.
        """
        with self._conn() as conn:
            ativos = conn.execute(
                """
                SELECT fact_id, subject, predicate, object, confidence, valid_from, access_count
                FROM atomic_facts WHERE scope = ? AND valid_to IS NULL
                """,
                (scope.lower(),),
            ).fetchall()
            arquivados = int(
                conn.execute(
                    "SELECT COUNT(*) FROM atomic_facts WHERE scope = ? AND valid_to IS NOT NULL",
                    (scope.lower(),),
                ).fetchone()[0]
            )

        scored: list[tuple[float, dict[str, Any]]] = []
        for fid, s, p, o, conf, vf, acc in ativos:
            salience = float(conf) * (1.0 + math.log1p(int(acc)))
            scored.append((
                salience,
                {
                    "fact_id": fid,
                    "triple": f"{s} --[{p}]--> {o}",
                    "salience": round(salience, 3),
                    "valid_from": vf,
                    "access_count": int(acc),
                },
            ))
        scored.sort(key=lambda x: x[0], reverse=True)
        core = [item for _, item in scored[: max(1, max_items)]]
        paged_out = max(0, len(ativos) - len(core))
        return {
            "scope": scope,
            "working_memory_count": len(core),
            "paged_archival_active_count": paged_out,
            "historical_superseded_count": arquivados,
            "working_memory": core,
        }


def self_test() -> bool:
    """Valida Mem0 (ADD/DEDUP/UPDATE), HippoRAG multi-hop temporal e paginação Letta."""
    with tempfile.TemporaryDirectory() as td:
        mem = AtomicTemporalMemory(Path(td) / "atomic_test.db")
        r1 = mem.registrar_fato_atomico("ONIX", "versao", "4.0")
        assert r1["op"] == "ADD"
        r2 = mem.registrar_fato_atomico("ONIX", "versao", "4.0")
        assert r2["op"] == "DEDUP"
        r3 = mem.registrar_fato_atomico("ONIX", "versao", "5.0")
        assert r3["op"] == "UPDATE"
        mem.registrar_fato_atomico("ONIX", "usa_arquitetura", "Hiper-Tesseracto 4D")
        mem.registrar_fato_atomico("Hiper-Tesseracto 4D", "possui_camadas", "512")

        # Consulta multi-hop (2 saltos: ONIX -> Hiper-Tesseracto 4D -> 512)
        g = mem.consultar_grafo_temporal("ONIX", max_hops=2, incluir_historico=False)
        assert any(f["object"] == "512" and f["hop"] == 2 for f in g["facts"])
        assert not any(f["object"] == "4.0" for f in g["facts"])

        # Com histórico deve mostrar a versão antiga 4.0 encerrada com valid_to
        g_hist = mem.consultar_grafo_temporal("ONIX", max_hops=1, incluir_historico=True)
        assert any(f["object"] == "4.0" and not f["active"] for f in g_hist["facts"])

        wm = mem.obter_memoria_trabalho(max_items=5)
        assert wm["working_memory_count"] == 3 and wm["historical_superseded_count"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Memória Atômica Temporal Multi-Hop (Mem0/HippoRAG/Letta) da ONIX.")
    parser.add_argument("--working", action="store_true", help="Exibe memória de trabalho atual.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("atomic_temporal_memory self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(AtomicTemporalMemory().obter_memoria_trabalho(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
