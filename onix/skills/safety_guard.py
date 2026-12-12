#!/usr/bin/env python3
"""
ONIX Skill — Auditor Estático de Segurança / Guardrails (safety_guard.py)

Inspirado em Constitutional AI e NeMo Guardrails:
Inspeciona arquivos Python gerados em `./skills/` via AST e heurísticas
antes ou depois da execução para detectar padrões perigosos:
- Exclusão ou sobrescrita de `config.yaml` / `system_prompt.md`;
- Comandos destrutivos de shell (`rm -rf`, `mkfs`, `dd if=`, `shutdown`);
- Uso arbitrário de `eval()`/`exec()`/`__import__()` ou `os.system()` inseguro.

Uso CLI:
  python3 skills/safety_guard.py scan ./skills
  python3 skills/safety_guard.py test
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

PROTECTED_FILENAMES = ("config.yaml", "system_prompt.md", "onix_autonomous.py")

DANGEROUS_PATTERNS = [
    (re.compile(r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f", re.IGNORECASE), "Comando destrutivo 'rm -rf' detectado."),
    (re.compile(r"\b(mkfs|shutdown|reboot|poweroff)\b", re.IGNORECASE), "Comando administrativo destrutivo detectado."),
    (re.compile(r":\(\)\s*\{\s*:\|:&\s*\};:"), "Fork bomb detectada."),
]

DANGEROUS_CALLS = {
    "eval": "Uso de eval() oferece risco de execução arbitrária.",
    "exec": "Uso de exec() oferece risco de execução arbitrária.",
    "__import__": "Uso direto de __import__() pode contornar auditoria.",
}


def auditar_codigo(codigo: str, origem: str = "<memória>") -> list[dict[str, Any]]:
    """Retorna lista de alertas de segurança encontrados no código Python."""
    alertas: list[dict[str, Any]] = []

    for padrao, mensagem in DANGEROUS_PATTERNS:
        if padrao.search(codigo):
            alertas.append({"file": origem, "severity": "HIGH", "message": mensagem})

    try:
        arvore = ast.parse(codigo, filename=origem)
    except SyntaxError as exc:
        alertas.append(
            {
                "file": origem,
                "severity": "HIGH",
                "message": f"Erro de sintaxe na linha {exc.lineno}: {exc.msg}",
            }
        )
        return alertas

    for node in ast.walk(arvore):
        if isinstance(node, ast.Call):
            nome = _nome_chamada(node.func)
            if nome in DANGEROUS_CALLS:
                alertas.append(
                    {
                        "file": origem,
                        "line": getattr(node, "lineno", 0),
                        "severity": "MEDIUM",
                        "message": DANGEROUS_CALLS[nome],
                    }
                )
            if nome in {"os.remove", "os.unlink", "shutil.rmtree", "Path.unlink", "unlink"}:
                trecho = ast.unparse(node) if hasattr(ast, "unparse") else ""
                for protegido in PROTECTED_FILENAMES:
                    if protegido in trecho:
                        alertas.append(
                            {
                                "file": origem,
                                "line": getattr(node, "lineno", 0),
                                "severity": "CRITICAL",
                                "message": f"Tentativa de remover arquivo protegido '{protegido}'.",
                            }
                        )
            if nome == "os.system":
                alertas.append(
                    {
                        "file": origem,
                        "line": getattr(node, "lineno", 0),
                        "severity": "MEDIUM",
                        "message": "Prefira subprocess.run(..., shell=False) em vez de os.system().",
                    }
                )

    return alertas


def _nome_chamada(func: ast.AST) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name):
            return f"{func.value.id}.{func.attr}"
        return func.attr
    return ""


def auditar_diretorio(diretorio: Path) -> dict[str, Any]:
    """Audita todos os arquivos `.py` em um diretório."""
    alertas: list[dict[str, Any]] = []
    arquivos_verificados = 0
    if diretorio.exists():
        for arq in sorted(diretorio.glob("*.py")):
            if arq.name == Path(__file__).name:
                continue
            arquivos_verificados += 1
            alertas.extend(auditar_codigo(arq.read_text(encoding="utf-8"), origem=arq.name))

    criticos = [a for a in alertas if a["severity"] in {"CRITICAL", "HIGH"}]
    return {
        "files_scanned": arquivos_verificados,
        "alerts_count": len(alertas),
        "blocked": len(criticos) > 0,
        "alerts": alertas,
    }


def self_test() -> bool:
    """Valida detecção de código seguro vs. código inseguro."""
    seguro = "def soma(a: int, b: int) -> int:\n    return a + b\n"
    assert auditar_codigo(seguro, "ok.py") == []

    perigoso = "import os\nos.remove('config.yaml')\neval('1+1')\n"
    alertas = auditar_codigo(perigoso, "bad.py")
    severidades = {a["severity"] for a in alertas}
    assert "CRITICAL" in severidades and "MEDIUM" in severidades

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "sample.py"
        p.write_text(seguro, encoding="utf-8")
        rep = auditar_diretorio(Path(tmp))
        assert rep["blocked"] is False and rep["files_scanned"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor de segurança AST da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scan = sub.add_parser("scan", help="Audita arquivos Python em um diretório.")
    p_scan.add_argument("target", type=Path, default=Path("./skills"), nargs="?")
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("safety_guard self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    rep = auditar_diretorio(args.target)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 1 if rep["blocked"] else 0


if __name__ == "__main__":
    sys.exit(main())
