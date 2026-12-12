#!/usr/bin/env python3
"""
ONIX Skill — Auditor DevSecOps, Qualidade e AppSec OWASP (devsecops_auditor.py)

Aplica regras reais de Engenharia de Software (Clean Code / ISO 25010) e
Segurança Defensiva / Hacking Ético (OWASP Top 10 SAST) em projetos locais,
gerando uma pontuação de 0 a 100 e recomendações em linguagem humana.

100% offline, Python 3.10+ stdlib pura, sem dependências externas.

Uso CLI:
  python3 skills/devsecops_auditor.py audit ./skills
  python3 skills/devsecops_auditor.py test
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

IGNORED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.ExceptHandler, ast.IfExp)

# Regras SAST baseadas no OWASP Top 10 (uso estritamente defensivo)
OWASP_RULES: list[tuple[str, str, str, re.Pattern[str], str]] = [
    (
        "OWASP-A02",
        "HIGH",
        "Segredo/credencial potencialmente hardcoded no código",
        re.compile(r"\b(password|passwd|senha|api_key|secret_key|private_key|token)\s*=\s*['\"][^'\"]{6,}['\"]", re.IGNORECASE),
        "Mova credenciais para variáveis de ambiente ou cofre seguro.",
    ),
    (
        "OWASP-A02",
        "MEDIUM",
        "Verificação TLS desabilitada (verify=False)",
        re.compile(r"verify\s*=\s*False"),
        "Mantenha a validação de certificados TLS ativada para evitar ataques MITM.",
    ),
    (
        "OWASP-A02",
        "MEDIUM",
        "Hash criptográfico fraco (MD5/SHA1)",
        re.compile(r"hashlib\.(md5|sha1)\s*\("),
        "Prefira SHA-256 para integridade e PBKDF2/Argon2/bcrypt para senhas.",
    ),
    (
        "OWASP-A03",
        "HIGH",
        "Execução de shell com shell=True (risco de Command Injection)",
        re.compile(r"subprocess\.\w+\([^)]*shell\s*=\s*True"),
        "Passe lista de argumentos com shell=False.",
    ),
    (
        "OWASP-A03",
        "HIGH",
        "Possível SQL Injection por interpolação direta em query",
        re.compile(r"(execute|query)\s*\(\s*f?['\"][^'\"]*(SELECT|INSERT|UPDATE|DELETE)[^'\"]*(\{|%s|\+)", re.IGNORECASE),
        "Use consultas parametrizadas (prepared statements).",
    ),
    (
        "OWASP-A03",
        "MEDIUM",
        "Uso de innerHTML / document.write (risco de XSS)",
        re.compile(r"\b(innerHTML\s*=|document\.write\s*\()"),
        "Use textContent ou sanitização estrita contra XSS.",
    ),
    (
        "OWASP-A08",
        "HIGH",
        "Desserialização insegura (pickle.loads / yaml.load sem SafeLoader)",
        re.compile(r"\b(pickle\.loads?\s*\(|yaml\.load\s*\([^)]*\))"),
        "Use JSON ou yaml.safe_load() para dados externos.",
    ),
]


def auditar_arquivo_devsecops(caminho: Path) -> list[dict[str, Any]]:
    """Audita um arquivo individual quanto a regras OWASP SAST e qualidade Clean Code."""
    achados: list[dict[str, Any]] = []
    try:
        codigo = caminho.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return achados

    # 1. Varredura SAST (OWASP Top 10)
    for owasp_id, sev, titulo, regex, mitigacao in OWASP_RULES:
        for idx, linha in enumerate(codigo.splitlines(), start=1):
            if regex.search(linha):
                # Ignora yaml.load que já especifica SafeLoader
                if "yaml.load" in linha and "SafeLoader" in linha:
                    continue
                achados.append(
                    {
                        "file": caminho.name,
                        "line": idx,
                        "category": owasp_id,
                        "severity": sev,
                        "issue": titulo,
                        "remediation": mitigacao,
                    }
                )

    # 2. Varredura AST de Qualidade (Clean Code / ISO 25010) para Python
    if caminho.suffix.lower() == ".py":
        try:
            arvore = ast.parse(codigo, filename=str(caminho))
        except SyntaxError as exc:
            achados.append(
                {
                    "file": caminho.name,
                    "line": exc.lineno or 0,
                    "category": "QUALITY-SYNTAX",
                    "severity": "HIGH",
                    "issue": f"Erro de sintaxe Python: {exc.msg}",
                    "remediation": "Corrija a sintaxe antes de publicar ou executar.",
                }
            )
            return achados

        for node in ast.walk(arvore):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                achados.append(
                    {
                        "file": caminho.name,
                        "line": getattr(node, "lineno", 0),
                        "category": "QUALITY-RELIABILITY",
                        "severity": "LOW",
                        "issue": "Cláusula `except:` genérica sem tipo de exceção",
                        "remediation": "Capture exceções específicas (ex.: `except ValueError:`).",
                    }
                )
            elif isinstance(node, ast.FunctionDef):
                comp = 1 + sum(1 for n in ast.walk(node) if isinstance(n, BRANCH_NODES))
                if comp > 15:
                    achados.append(
                        {
                            "file": caminho.name,
                            "line": node.lineno,
                            "category": "QUALITY-COMPLEXITY",
                            "severity": "LOW",
                            "issue": f"Função `{node.name}` com complexidade ciclomática alta ({comp})",
                            "remediation": "Quebre a função em subfunções menores (princípio SRP do SOLID).",
                        }
                    )

    return achados


def auditar_alvo(alvo: Path) -> dict[str, Any]:
    """Audita arquivo ou diretório completo e calcula nota de 0 a 100."""
    arquivos: list[Path] = []
    if alvo.is_file():
        arquivos = [alvo]
    elif alvo.is_dir():
        for p in sorted(alvo.rglob("*")):
            if any(part in IGNORED_DIRS for part in p.parts):
                continue
            if p.is_file() and p.suffix.lower() in {".py", ".js", ".ts", ".php", ".html", ".sql"}:
                if p.name == Path(__file__).name:
                    continue
                arquivos.append(p)

    achados: list[dict[str, Any]] = []
    for arq in arquivos:
        achados.extend(auditar_arquivo_devsecops(arq))

    penalidades = {"HIGH": 12, "MEDIUM": 5, "LOW": 2}
    desconto = sum(penalidades.get(a["severity"], 1) for a in achados)
    score = max(0, 100 - desconto)

    return {
        "target": str(alvo),
        "files_scanned": len(arquivos),
        "score": score,
        "summary": {
            "HIGH": sum(1 for a in achados if a["severity"] == "HIGH"),
            "MEDIUM": sum(1 for a in achados if a["severity"] == "MEDIUM"),
            "LOW": sum(1 for a in achados if a["severity"] == "LOW"),
        },
        "findings": achados,
    }


def formatar_relatorio_humano(rel: dict[str, Any]) -> str:
    """Apresenta o resultado DevSecOps em linguagem humana clara."""
    s = rel["summary"]
    linhas = [
        "=== Auditoria de Engenharia, Qualidade e AppSec (ONIX DevSecOps) ===",
        f"Alvo analisado: {rel['target']} ({rel['files_scanned']} arquivo(s))",
        f"Nota geral de qualidade e segurança: {rel['score']}/100",
        f"Achados: {s['HIGH']} alto(s), {s['MEDIUM']} médio(s), {s['LOW']} baixo(s).",
    ]
    if not rel["findings"]:
        linhas.append("Excelente! Nenhum ponto de vulnerabilidade OWASP ou dívida crítica foi detectado.")
    else:
        linhas.append("\nPrincipais recomendações:")
        for item in rel["findings"][:15]:
            linhas.append(
                f"  - [{item['severity']} | {item['category']}] {item['file']}:{item['line']} — "
                f"{item['issue']}. Como corrigir: {item['remediation']}"
            )
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida detecção de vulnerabilidades OWASP e código limpo."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        (tdp / "limpo.py").write_text('def somar(a: int, b: int) -> int:\n    return a + b\n', encoding="utf-8")
        r_ok = auditar_alvo(tdp / "limpo.py")
        assert r_ok["score"] == 100 and r_ok["summary"]["HIGH"] == 0

        (tdp / "vuln.py").write_text(
            "import subprocess, pickle\n"
            "api_key = 'sk-segredo-muito-exposto'\n"
            "subprocess.run('ls', shell=True)\n"
            "pickle.loads(b'data')\n",
            encoding="utf-8",
        )
        r_bad = auditar_alvo(tdp / "vuln.py")
        assert r_bad["summary"]["HIGH"] >= 3 and r_bad["score"] < 70
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor DevSecOps / OWASP / Qualidade da ONIX.")
    parser.add_argument("--json", action="store_true", help="Saída em JSON.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_aud = sub.add_parser("audit", help="Audita arquivo ou pasta.")
    p_aud.add_argument("target", type=Path)
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("devsecops_auditor self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    rel = auditar_alvo(args.target.resolve())
    print(json.dumps(rel, ensure_ascii=False, indent=2) if args.json else formatar_relatorio_humano(rel))
    return 0


if __name__ == "__main__":
    sys.exit(main())
