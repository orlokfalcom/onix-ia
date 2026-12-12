#!/usr/bin/env python3
"""
ONIX Skill — Sistema de Tokens, Contexto e Orçamento (token_manager.py)

Fornece contagem e gestão de tokens inspirada em ChatGPT / Claude / OpenRouter,
100% local (Python 3.10+ stdlib + SQLite):
- Estimativa calibrada de tokens (~4 caracteres / palavras + pontuação) e
  suporte a contagens exatas retornadas pelo Ollama (`prompt_eval_count`, `eval_count`);
- Gestão automática da janela de contexto (recorta histórico antigo preservando
  a mensagem de sistema para nunca estourar RAM);
- Persistência em `./memory/tokens_usage.db` com métricas por sessão, total
  acumulado e velocidade (tokens/segundo).

Uso CLI:
  python3 skills/token_manager.py stats
  python3 skills/token_manager.py count "Olá ONIX, explique IA distribuída"
  python3 skills/token_manager.py test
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
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = BASE_DIR / "memory" / "tokens_usage.db"
TOKEN_SPLIT_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)


def estimar_tokens(texto: str) -> int:
    """Estima tokens de forma rápida e calibrada para português/inglês/código."""
    limpo = (texto or "").strip()
    if not limpo:
        return 0
    por_chars = math.ceil(len(limpo) / 3.8)
    por_pecas = math.ceil(len(TOKEN_SPLIT_RE.findall(limpo)) * 1.25)
    return max(1, int((por_chars + por_pecas) / 2))


def ajustar_historico_ao_contexto(
    mensagens: list[dict[str, str]],
    max_tokens_contexto: int = 2048,
    reserva_resposta: int = 512,
) -> tuple[list[dict[str, str]], int]:
    """
    Mantém o histórico dentro do limite de tokens para economizar RAM/CPU,
    preservando sempre a mensagem `system` e as interações mais recentes.
    """
    limite = max(256, max_tokens_contexto - reserva_resposta)
    sistema = [m for m in mensagens if m.get("role") == "system"]
    conversa = [m for m in mensagens if m.get("role") != "system"]

    usados = sum(estimar_tokens(m.get("content", "")) + 4 for m in sistema)
    selecionadas: list[dict[str, str]] = []

    for msg in reversed(conversa):
        custo = estimar_tokens(msg.get("content", "")) + 4
        if usados + custo > limite and selecionadas:
            break
        selecionadas.append(msg)
        usados += custo

    selecionadas.reverse()
    return sistema + selecionadas, usados


class TokenManager:
    """Gerenciador persistente de consumo e velocidade de tokens."""

    def __init__(self, db_path: Path = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> contextlib.AbstractContextManager[sqlite3.Connection]:
        return contextlib.closing(sqlite3.connect(str(self.db_path)))

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS token_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    total_tokens INTEGER NOT NULL,
                    duration_s REAL NOT NULL,
                    tokens_per_sec REAL NOT NULL
                )
                """
            )
            conn.commit()

    def registrar(
        self,
        session_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        duration_s: float,
    ) -> dict[str, Any]:
        """Registra uma interação no livro-razão de tokens."""
        total = max(0, input_tokens) + max(0, output_tokens)
        tps = round(output_tokens / duration_s, 2) if duration_s > 0.01 else 0.0
        agora = dt.datetime.now().isoformat(timespec="seconds")

        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO token_ledger
                    (created_at, session_id, model, input_tokens, output_tokens, total_tokens, duration_s, tokens_per_sec)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (agora, session_id, model, input_tokens, output_tokens, total, round(duration_s, 3), tps),
            )
            conn.commit()

        return {
            "session_id": session_id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total,
            "duration_s": round(duration_s, 2),
            "tokens_per_sec": tps,
        }

    def resumo(self, session_id: str | None = None) -> dict[str, Any]:
        """Retorna estatísticas globais e da sessão atual."""
        with self._conn() as conn:
            row_all = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0), "
                "COALESCE(SUM(total_tokens),0), COALESCE(AVG(tokens_per_sec),0) FROM token_ledger"
            ).fetchone()

            sess = {"messages": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
            if session_id:
                row_s = conn.execute(
                    "SELECT COUNT(*), COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0), "
                    "COALESCE(SUM(total_tokens),0) FROM token_ledger WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if row_s:
                    sess = {
                        "messages": int(row_s[0]),
                        "input_tokens": int(row_s[1]),
                        "output_tokens": int(row_s[2]),
                        "total_tokens": int(row_s[3]),
                    }

        return {
            "lifetime": {
                "messages": int(row_all[0]) if row_all else 0,
                "input_tokens": int(row_all[1]) if row_all else 0,
                "output_tokens": int(row_all[2]) if row_all else 0,
                "total_tokens": int(row_all[3]) if row_all else 0,
                "avg_tokens_per_sec": round(float(row_all[4]), 2) if row_all else 0.0,
            },
            "session": sess,
        }


def self_test() -> bool:
    """Valida contagem, recorte de contexto e persistência de tokens."""
    assert estimar_tokens("Olá ONIX, tudo bem?") >= 4
    msgs = [
        {"role": "system", "content": "Você é a ONIX."},
        {"role": "user", "content": "a " * 300},
        {"role": "assistant", "content": "b " * 300},
        {"role": "user", "content": "Pergunta recente"},
    ]
    recortadas, usados = ajustar_historico_ao_contexto(msgs, max_tokens_contexto=600, reserva_resposta=200)
    assert recortadas[0]["role"] == "system" and recortadas[-1]["content"] == "Pergunta recente"
    assert usados <= 400

    with tempfile.TemporaryDirectory() as tmp:
        tm = TokenManager(Path(tmp) / "tok.db")
        reg = tm.registrar("s1", "qwen2.5:0.5b", 25, 40, 2.0)
        assert reg["total_tokens"] == 65 and reg["tokens_per_sec"] == 20.0
        st = tm.resumo("s1")
        assert st["lifetime"]["total_tokens"] == 65 and st["session"]["messages"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Sistema de tokens da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stats")
    p_cnt = sub.add_parser("count")
    p_cnt.add_argument("text")
    sub.add_parser("test")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("token_manager self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.cmd == "count":
        print(f"Tokens estimados: {estimar_tokens(args.text)}")
        return 0
    if args.cmd == "stats":
        print(json.dumps(TokenManager().resumo(), ensure_ascii=False, indent=2))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
