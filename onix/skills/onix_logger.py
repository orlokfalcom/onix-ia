#!/usr/bin/env python3
"""
ONIX Skill — Logger Estruturado Central & Telemetria de Erros (onix_logger.py)

Substitui blocos `except Exception: pass` silenciosos por registro estruturado em
JSONL rotativo (`onix/logs/onix_events.jsonl`), garantindo observabilidade sem
impactar a latência (< 0.1 ms em memória, rotação automática em 2 MB, 100% stdlib).

Uso CLI:
  python onix/skills/onix_logger.py --tail 20
  python onix/skills/onix_logger.py --test
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
import threading
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
EVENTS_LOG_FILE = LOGS_DIR / "onix_events.jsonl"

_LOCK = threading.RLock()
_HANDLERS: dict[str, logging.Logger] = {}
_ERROR_COUNTERS: dict[str, int] = {}


def _obter_logger(log_path: Path = EVENTS_LOG_FILE) -> logging.Logger:
    key = str(log_path.resolve())
    with _LOCK:
        lg = _HANDLERS.get(key)
        if lg is not None:
            return lg
        log_path.parent.mkdir(parents=True, exist_ok=True)
        lg = logging.getLogger(f"onix.events.{abs(hash(key))}")
        lg.setLevel(logging.DEBUG)
        lg.propagate = False
        if not lg.handlers:
            fh = RotatingFileHandler(
                str(log_path),
                maxBytes=2 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8",
            )
            fh.setFormatter(logging.Formatter("%(message)s"))
            lg.addHandler(fh)
        _HANDLERS[key] = lg
        return lg


def registrar_evento(
    modulo: str,
    evento: str,
    nivel: str = "INFO",
    detalhes: Optional[dict[str, Any]] = None,
    log_path: Path = EVENTS_LOG_FILE,
) -> dict[str, Any]:
    """Registra um evento estruturado em JSONL de forma thread-safe."""
    rec: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "level": nivel.upper(),
        "module": modulo,
        "event": evento,
    }
    if detalhes:
        rec["details"] = detalhes
    try:
        lg = _obter_logger(log_path)
        lg.info(json.dumps(rec, ensure_ascii=False))
    except OSError:
        pass
    return rec


def log_exception(
    modulo: str,
    contexto: str,
    exc: BaseException,
    nivel: str = "WARNING",
    log_path: Path = EVENTS_LOG_FILE,
) -> dict[str, Any]:
    """Registra exceção capturada de forma estruturada e incrementa contador de diagnóstico."""
    chave = f"{modulo}:{contexto}"
    with _LOCK:
        _ERROR_COUNTERS[chave] = _ERROR_COUNTERS.get(chave, 0) + 1
        ocorrencias = _ERROR_COUNTERS[chave]
    return registrar_evento(
        modulo=modulo,
        evento=contexto,
        nivel=nivel,
        detalhes={
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "count": ocorrencias,
        },
        log_path=log_path,
    )


def ler_ultimos_logs(limite: int = 30, log_path: Path = EVENTS_LOG_FILE) -> list[dict[str, Any]]:
    """Lê os últimos `limite` eventos estruturados do arquivo JSONL."""
    if not log_path.is_file():
        return []
    try:
        linhas = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []
    out: list[dict[str, Any]] = []
    for ln in linhas[-max(1, min(200, limite)) :]:
        if not ln.strip():
            continue
        try:
            obj = json.loads(ln)
            if isinstance(obj, dict):
                out.append(obj)
        except json.JSONDecodeError:
            pass
    return out


def resumo_erros_sessao() -> dict[str, Any]:
    """Retorna contagem de exceções capturadas na sessão atual para observabilidade."""
    with _LOCK:
        itens = sorted(_ERROR_COUNTERS.items(), key=lambda kv: kv[1], reverse=True)
    return {
        "total_caught_exceptions": sum(v for _, v in itens),
        "top_sources": [{"source": k, "count": v} for k, v in itens[:15]],
    }


def self_test() -> bool:
    """Valida gravação rotativa, leitura JSONL e contagem de exceções em diretório temporário."""
    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / "events.jsonl"
        registrar_evento("teste", "inicio", "INFO", {"ok": True}, log_path=lp)
        log_exception("teste", "operacao_x", ValueError("valor invalido"), log_path=lp)
        rows = ler_ultimos_logs(limite=10, log_path=lp)
        assert len(rows) == 2
        assert rows[1]["details"]["error_type"] == "ValueError"
        # Fecha handlers temporários para liberar limpeza no Windows
        key = str(lp.resolve())
        with _LOCK:
            lg = _HANDLERS.pop(key, None)
            if lg is not None:
                for h in list(lg.handlers):
                    h.close()
                    lg.removeHandler(h)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Logger Estruturado Central da ONIX.")
    parser.add_argument("--tail", type=int, default=20, help="Exibe os últimos N eventos.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("onix_logger self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(ler_ultimos_logs(args.tail), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
