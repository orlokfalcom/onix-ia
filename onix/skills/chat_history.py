#!/usr/bin/env python3
"""
ONIX Skill — Histórico Persistente de Conversas por Usuário (chat_history.py)

Armazena conversas individuais por usuário em SQLite (`memory/chat_history.db`),
permitindo retomar sessões anteriores, pesquisar respostas passadas e exportar
conversas limpas em Markdown (`.md`) ou texto puro (`.txt`).

100% Python stdlib, sem dependências externas.

Uso CLI:
  python3 skills/chat_history.py list --owner orlokfalcom
  python3 skills/chat_history.py test
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
HISTORY_DB = MEMORY_DIR / "chat_history.db"


class ChatHistoryStore:
    """Persistência de sessões e mensagens de chat isoladas por usuário."""

    def __init__(self, db_path: Path = HISTORY_DB) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> contextlib.closing[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        try:
            conn.execute("PRAGMA busy_timeout = 30000")
            conn.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError:
            pass
        return contextlib.closing(conn)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    backend TEXT NOT NULL DEFAULT 'local',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_owner_sess ON chat_messages (owner, session_id, id)"
            )
            conn.commit()

    def registrar_mensagem(
        self,
        owner: str,
        session_id: str,
        role: str,
        content: str,
        backend: str = "local",
    ) -> int:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO chat_messages (owner, session_id, role, content, backend, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (owner.strip().lower() or "orlokfalcom", session_id.strip() or "default", role.strip(), content.strip(), backend, agora),
            )
            conn.commit()
            return cur.lastrowid or 0

    def listar_sessoes(self, owner: str, limit: int = 30) -> list[dict[str, Any]]:
        u = owner.strip().lower()
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT
                    session_id,
                    COUNT(*) as total,
                    MIN(created_at),
                    MAX(created_at),
                    (
                        SELECT content FROM chat_messages c2
                        WHERE c2.owner = chat_messages.owner
                          AND c2.session_id = chat_messages.session_id
                          AND c2.role = 'user'
                        ORDER BY c2.id ASC
                        LIMIT 1
                    ) as first_user_msg
                FROM chat_messages
                WHERE owner = ?
                GROUP BY session_id
                ORDER BY MAX(id) DESC
                LIMIT ?
                """,
                (u, max(1, limit)),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            raw_title = " ".join(str(r[4] or "").split())
            titulo = (raw_title[:56] + "…") if len(raw_title) > 56 else (raw_title or str(r[0]))
            out.append(
                {
                    "session_id": r[0],
                    "title": titulo,
                    "messages_count": int(r[1]),
                    "started_at": r[2],
                    "updated_at": r[3],
                }
            )
        return out

    def excluir_sessao(self, owner: str, session_id: str) -> int:
        """Exclui todas as mensagens de uma sessão específica do usuário."""
        u = owner.strip().lower()
        sid = session_id.strip()
        if not u or not sid:
            return 0
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM chat_messages WHERE owner = ? AND session_id = ?",
                (u, sid),
            )
            conn.commit()
            return cur.rowcount or 0

    def obter_mensagens(self, owner: str, session_id: str, limit: int = 100) -> list[dict[str, Any]]:
        u = owner.strip().lower()
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT role, content, backend, created_at
                FROM chat_messages
                WHERE owner = ? AND session_id = ?
                ORDER BY id ASC
                LIMIT ?
                """,
                (u, session_id.strip(), max(1, limit)),
            ).fetchall()
        return [{"role": r[0], "content": r[1], "backend": r[2], "created_at": r[3]} for r in rows]

    def buscar(self, owner: str, termo: str, limit: int = 10) -> list[dict[str, Any]]:
        u = owner.strip().lower()
        padrao = f"%{termo.strip()}%"
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT session_id, role, content, created_at
                FROM chat_messages
                WHERE owner = ? AND content LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (u, padrao, max(1, limit)),
            ).fetchall()
        return [{"session_id": r[0], "role": r[1], "content": r[2], "created_at": r[3]} for r in rows]

    def exportar_markdown_texto(self, owner: str, session_id: str) -> str:
        msgs = self.obter_mensagens(owner, session_id, limit=500)
        linhas = [f"# Histórico ONIX — {owner} ({session_id})", ""]
        for m in msgs:
            rotulo = "Você" if m["role"] == "user" else "ONIX"
            linhas.append(f"### {rotulo} ({m['created_at']})")
            linhas.append(m["content"])
            linhas.append("")
        return "\n".join(linhas)

    def exportar_markdown(self, owner: str, session_id: str, destino: Path) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(self.exportar_markdown_texto(owner, session_id), encoding="utf-8")
        return destino


def self_test() -> bool:
    """Valida gravação, listagem, busca e exportação Markdown de histórico por usuário."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        store = ChatHistoryStore(tdp / "hist.db")
        store.registrar_mensagem("orlokfalcom", "s1", "user", "Como otimizar SQL?")
        store.registrar_mensagem("orlokfalcom", "s1", "assistant", "Use índices e evite consultas N+1.", backend="onix-dev")
        store.registrar_mensagem("ana", "s2", "user", "Oi ONIX")

        sess = store.listar_sessoes("orlokfalcom")
        assert len(sess) == 1 and sess[0]["messages_count"] == 2
        msgs = store.obter_mensagens("orlokfalcom", "s1")
        assert len(msgs) == 2 and msgs[1]["backend"] == "onix-dev"
        hits = store.buscar("orlokfalcom", "índices")
        assert len(hits) == 1

        md = store.exportar_markdown("orlokfalcom", "s1", tdp / "export.md")
        assert md.exists() and "otimizar SQL" in md.read_text(encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Histórico persistente de conversas da ONIX.")
    parser.add_argument("action", choices=["list", "test"])
    parser.add_argument("--owner", default="orlokfalcom")
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("chat_history self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(ChatHistoryStore().listar_sessoes(args.owner), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
