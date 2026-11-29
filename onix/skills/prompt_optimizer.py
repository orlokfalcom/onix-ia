#!/usr/bin/env python3
"""
ONIX Skill — Auto-Otimizador de Skills e Prompts (prompt_optimizer.py)

Inspirado em DSPy, TextGrad e OpenAI Evals:
Avalia continuamente todas as skills da ONIX combinando métricas de qualidade
(`code_quality_audit`), segurança (`devsecops_auditor`) e telemetria SRE
(`log_analyzer`), identificando exatamente o que otimizar a seguir e
gerando um plano priorizado de auto-evolução em linguagem humana.

Uso CLI:
  python3 skills/prompt_optimizer.py
  python3 skills/prompt_optimizer.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from code_quality_audit import auditar_pasta
except Exception:
    auditar_pasta = None  # type: ignore[assignment]

try:
    from devsecops_auditor import auditar_alvo
except Exception:
    auditar_alvo = None  # type: ignore[assignment]

try:
    from log_analyzer import analisar_operacao
except Exception:
    analisar_operacao = None  # type: ignore[assignment]


def avaliar_e_propor_otimizacoes(skills_dir: Path = SKILLS_DIR) -> dict[str, Any]:
    """Cruza qualidade, segurança e telemetria para gerar plano de auto-otimização."""
    qualidade = auditar_pasta(skills_dir) if auditar_pasta is not None else {"files_analyzed": 0, "avg_docstring_coverage_pct": 0.0, "reports": []}
    seguranca = auditar_alvo(skills_dir) if auditar_alvo is not None else {"score": 100, "findings": []}
    operacao = analisar_operacao() if analisar_operacao is not None else {"success_rate_pct": 100.0, "tasks_total": 0}

    prioridades: list[dict[str, Any]] = []

    for rep in qualidade.get("reports", []):
        if rep.get("max_complexity", 0) > 15:
            prioridades.append(
                {
                    "priority": "MEDIUM",
                    "target": rep["file"],
                    "reason": f"Complexidade ciclomática elevada ({rep['max_complexity']}).",
                    "action": f"Refatorar funções longas em `{rep['file']}` aplicando SRP (SOLID).",
                }
            )
        if rep.get("docstring_coverage_pct", 100.0) < 80.0:
            prioridades.append(
                {
                    "priority": "LOW",
                    "target": rep["file"],
                    "reason": f"Cobertura de docstrings em {rep['docstring_coverage_pct']}%.",
                    "action": f"Documentar funções públicas em `{rep['file']}` para melhorar RAG e catálogo.",
                }
            )

    for achado in seguranca.get("findings", []):
        if achado.get("severity") in {"HIGH", "MEDIUM"}:
            prioridades.append(
                {
                    "priority": achado["severity"],
                    "target": achado["file"],
                    "reason": achado["issue"],
                    "action": achado["remediation"],
                }
            )

    return {
        "skills_count": qualidade.get("files_analyzed", 0),
        "avg_docstring_coverage_pct": qualidade.get("avg_docstring_coverage_pct", 0.0),
        "devsecops_score": seguranca.get("score", 100),
        "ops_success_rate_pct": operacao.get("success_rate_pct", 100.0),
        "optimizations": prioridades[:10],
    }


def formatar_otimizacao_humana(res: dict[str, Any]) -> str:
    """Apresenta o plano de auto-otimização em linguagem humana."""
    linhas = [
        "=== Auto-Avaliação e Otimização Contínua da ONIX (DSPy / Evals) ===",
        f"- Skills avaliadas: {res['skills_count']}",
        f"- Cobertura média de documentação: {res['avg_docstring_coverage_pct']}%",
        f"- Nota DevSecOps / OWASP: {res['devsecops_score']}/100",
        f"- Taxa de sucesso operacional: {res['ops_success_rate_pct']}%",
    ]
    if not res["optimizations"]:
        linhas.append("Todas as skills estão dentro dos padrões ideais de qualidade e segurança!")
    else:
        linhas.append("\nOportunidades de evolução priorizadas:")
        for idx, opt in enumerate(res["optimizations"], start=1):
            linhas.append(f"  {idx}. [{opt['priority']}] {opt['target']}: {opt['reason']} -> {opt['action']}")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida geração do relatório de auto-otimização."""
    res = avaliar_e_propor_otimizacoes()
    assert res["skills_count"] >= 1
    assert 0 <= res["devsecops_score"] <= 100
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-otimizador de skills e prompts da ONIX.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("prompt_optimizer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    res = avaliar_e_propor_otimizacoes()
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar_otimizacao_humana(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
