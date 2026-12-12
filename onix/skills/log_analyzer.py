#!/usr/bin/env python3
"""
ONIX Skill — Analisador de Logs, Telemetria e Anomalias SRE (log_analyzer.py)

Inspirado em AIOps / SRE Copilots:
Analisa `logs/onix_loop.log` e `logs/telemetry.jsonl`, calcula taxa de sucesso,
latência média, alertas de segurança e resume a saúde operacional em linguagem humana.

Uso CLI:
  python3 skills/log_analyzer.py
  python3 skills/log_analyzer.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
LEVEL_RE = re.compile(r"\[(DEBUG|INFO|WARNING|ERROR|CRITICAL)\]")


def analisar_operacao(logs_dir: Path = LOGS_DIR) -> dict[str, Any]:
    """Consolida métricas de logs textuais e telemetria JSONL."""
    log_file = logs_dir / "onix_loop.log"
    tel_file = logs_dir / "telemetry.jsonl"

    niveis: Counter[str] = Counter()
    erros_recentes: list[str] = []
    if log_file.exists():
        for ln in log_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = LEVEL_RE.search(ln)
            if m:
                lvl = m.group(1)
                niveis[lvl] += 1
                if lvl in {"ERROR", "CRITICAL"}:
                    erros_recentes.append(ln[:200])

    eventos: list[dict[str, Any]] = []
    if tel_file.exists():
        for ln in tel_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not ln.strip():
                continue
            try:
                eventos.append(json.loads(ln))
            except ValueError:
                continue

    sucessos = sum(1 for e in eventos if e.get("status") == "CONCLUÍDA")
    duracoes = [float(e["duration_s"]) for e in eventos if isinstance(e.get("duration_s"), (int, float))]
    alertas_seg = sum(int(e.get("security_alerts", 0)) for e in eventos)

    return {
        "log_levels": dict(niveis),
        "recent_errors": erros_recentes[-5:],
        "tasks_total": len(eventos),
        "tasks_succeeded": sucessos,
        "success_rate_pct": round((sucessos / len(eventos)) * 100, 1) if eventos else 100.0,
        "avg_duration_s": round(statistics.mean(duracoes), 2) if duracoes else 0.0,
        "total_security_alerts": alertas_seg,
    }


def formatar_sre_humano(rep: dict[str, Any]) -> str:
    """Traduz métricas SRE/AIOps para linguagem humana clara."""
    linhas = [
        "=== Relatório de Saúde Operacional (ONIX SRE / AIOps) ===",
        f"- Tarefas registradas na telemetria: {rep['tasks_total']} ({rep['success_rate_pct']}% de sucesso).",
        f"- Tempo médio de execução por tarefa: {rep['avg_duration_s']}s.",
        f"- Alertas de segurança acumulados: {rep['total_security_alerts']}.",
        f"- Contagem nos logs: {rep['log_levels'] or 'sem entradas ainda'}.",
    ]
    if rep["recent_errors"]:
        linhas.append("Erros recentes detectados:")
        for err in rep["recent_errors"]:
            linhas.append(f"  - {err}")
    else:
        linhas.append("Nenhum erro crítico ou falha operacional encontrada nos logs.")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida análise de log e telemetria em diretório temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        (tdp / "onix_loop.log").write_text("2026 [INFO] ok\n2026 [WARNING] aviso\n", encoding="utf-8")
        (tdp / "telemetry.jsonl").write_text(
            json.dumps({"status": "CONCLUÍDA", "duration_s": 2.5, "security_alerts": 0}) + "\n",
            encoding="utf-8",
        )
        rep = analisar_operacao(tdp)
        assert rep["tasks_total"] == 1 and rep["success_rate_pct"] == 100.0
        assert rep["log_levels"]["INFO"] == 1 and rep["log_levels"]["WARNING"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Analisador SRE de logs e telemetria da ONIX.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("log_analyzer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    rep = analisar_operacao()
    print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else formatar_sre_humano(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
