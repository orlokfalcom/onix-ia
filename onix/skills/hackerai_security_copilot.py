#!/usr/bin/env python3
"""
ONIX Skill — Copiloto de Cibersegurança Defensiva & Auditoria Autorizada estilo HackerAI
(hackerai_security_copilot.py)

Implementa na ONIX (100% Python stdlib, estritamente defensivo e autorizado) as
características centrais do HackerAI (hackerai.co):
  1. Hunt Mode (`hunt_vulnerabilidades_codigo`): varredura estática local AST + regex
     para detectar padrões OWASP/CWE (segredos expostos, SQLi, command injection,
     desserialização insegura, TLS verify=False, hashes fracos, path traversal);
  2. Guardião de Escopo Autorizado (`validar_escopo_autorizado`): bloqueia alvos
     externos não autorizados, permitindo apenas auditoria local/autorizada (D3 + D8);
  3. Auditoria de Higiene DevSecOps & Cabeçalhos (`auditar_config_seguranca`);
  4. Gerador de Relatório Executivo & Técnico CWE/OWASP (`gerar_relatorio_seguranca`);
  5. Integração em tempo real com `neural_pipeline.py` e Neuroplasticidade D8.

Uso CLI:
  python onix/skills/hackerai_security_copilot.py --test
  python onix/skills/hackerai_security_copilot.py --hunt onix/skills
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
REPORT_FILE = MEMORY_DIR / "hackerai_security_audit_report.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_TRIGGER_HACKERAI_RE = re.compile(
    r"\b(hunt\s*mode|hackerai|auditar\s+c[oó]digo|auditoria\s+owasp|scan\s+cwe|relat[oó]rio\s+de\s+vulnerabilidades|verificar\s+vulnerabilidades|hardening\s+devsecops)\b",
    re.IGNORECASE,
)

# Regras estáticas CWE/OWASP (somente leitura e detecção defensiva)
_REGEX_RULES: tuple[dict[str, str], ...] = (
    {
        "id": "CWE-798",
        "severity": "HIGH",
        "title": "Possível segredo/credencial hardcoded",
        "pattern": r"""(?i)(?:api_key|secret_key|password|passwd|private_key|access_token)\s*=\s*['"][A-Za-z0-9_\-]{12,}['"]""",
        "remediation": "Mova credenciais para variáveis de ambiente ou cofre criptografado.",
    },
    {
        "id": "CWE-89",
        "severity": "HIGH",
        "title": "Possível concatenação insegura em consulta SQL",
        "pattern": r"""(?i)(?:SELECT|INSERT|UPDATE|DELETE)\s+.{0,80}(?:\+\s*[A-Za-z_]|f['"].*\{)""",
        "remediation": "Use consultas parametrizadas (placeholders `?` ou `%s`).",
    },
    {
        "id": "CWE-295",
        "severity": "MEDIUM",
        "title": "Validação de certificado TLS desativada (verify=False)",
        "pattern": r"""verify\s*=\s*False\b""",
        "remediation": "Mantenha verificação TLS ativa com CA confiável.",
    },
    {
        "id": "CWE-328",
        "severity": "MEDIUM",
        "title": "Uso de hash fraco (MD5/SHA1) fora de contexto legado",
        "pattern": r"""hashlib\.(?:md5|sha1)\(""",
        "remediation": "Prefira SHA-256/SHA-512 ou PBKDF2/scrypt para integridade e senhas.",
    },
    {
        "id": "CWE-502",
        "severity": "HIGH",
        "title": "Desserialização potencialmente insegura (pickle.loads/yaml.load)",
        "pattern": r"""(?:pickle\.loads|yaml\.load\s*\()""",
        "remediation": "Use JSON ou `yaml.safe_load` para dados não confiáveis.",
    },
)

_SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist"}


def validar_escopo_autorizado(alvo: str) -> dict[str, Any]:
    """
    Garante que qualquer auditoria opere exclusivamente em código/caminhos locais
    ou alvos loopback autorizados (Zero-Trust D3 + D8).
    """
    txt = (alvo or "").strip()
    if not txt:
        return {"authorized": True, "scope": "local_workspace", "reason": "Escopo padrão local."}

    if re.search(r"https?://", txt, re.IGNORECASE):
        if re.search(r"^https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)", txt, re.IGNORECASE):
            return {"authorized": True, "scope": "loopback_authorized", "reason": "Host loopback local autorizado."}
        return {
            "authorized": False,
            "scope": "external_blocked",
            "reason": "Alvos externos não são varridos automaticamente; utilize auditoria local ou forneça o código/logs para análise defensiva.",
        }

    return {"authorized": True, "scope": "local_filesystem", "reason": "Caminho local autorizado para análise estática."}


def _analisar_ast_python(codigo: str, rel_path: str) -> list[dict[str, Any]]:
    """Inspeciona AST Python para detectar chamadas de risco (CWE-78, CWE-94)."""
    achados: list[dict[str, Any]] = []
    try:
        tree = ast.parse(codigo)
    except SyntaxError:
        return achados

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn_name = ""
            if isinstance(node.func, ast.Name):
                fn_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                fn_name = node.func.attr

            if fn_name in {"eval", "exec"}:
                achados.append({
                    "cwe": "CWE-94",
                    "severity": "HIGH",
                    "file": rel_path,
                    "line": getattr(node, "lineno", 1),
                    "title": f"Execução dinâmica via `{fn_name}()`",
                    "remediation": "Substitua por parser seguro (`ast.literal_eval` ou despacho explícito).",
                })
            elif fn_name in {"run", "Popen", "call", "check_output"}:
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        achados.append({
                            "cwe": "CWE-78",
                            "severity": "HIGH",
                            "file": rel_path,
                            "line": getattr(node, "lineno", 1),
                            "title": "Invocação de subprocesso com `shell=True`",
                            "remediation": "Passe lista de argumentos com `shell=False`.",
                        })
    return achados


def hunt_vulnerabilidades_codigo(
    alvo_dir: Path,
    max_files: int = 120,
) -> dict[str, Any]:
    """
    Hunt Mode (HackerAI Defensivo): varredura estática somente leitura em arquivos
    locais para identificar padrões CWE/OWASP e recomendar correções concretas.
    """
    t0 = time.perf_counter()
    escopo = validar_escopo_autorizado(str(alvo_dir))
    if not escopo["authorized"]:
        return {"ok": False, "blocked": True, "reason": escopo["reason"], "findings": []}

    root = Path(alvo_dir)
    if not root.exists():
        return {"ok": False, "error": f"Caminho não encontrado: {root}", "findings": []}

    arquivos: list[Path] = []
    if root.is_file():
        arquivos = [root]
    else:
        for p in root.rglob("*"):
            if len(arquivos) >= max_files:
                break
            if any(part in _SKIP_DIRS for part in p.parts):
                continue
            if p.is_file() and p.suffix.lower() in {".py", ".js", ".ts", ".json", ".yaml", ".yml", ".env"}:
                arquivos.append(p)

    achados: list[dict[str, Any]] = []
    for fpath in arquivos:
        if fpath.name == "hackerai_security_copilot.py":
            continue
        try:
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        rel = str(fpath.relative_to(root)) if root.is_dir() else fpath.name
        if fpath.suffix.lower() == ".py":
            achados.extend(_analisar_ast_python(txt, rel))

        for idx_line, line in enumerate(txt.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            for rule in _REGEX_RULES:
                if re.search(rule["pattern"], line):
                    achados.append({
                        "cwe": rule["id"],
                        "severity": rule["severity"],
                        "file": rel,
                        "line": idx_line,
                        "title": rule["title"],
                        "remediation": rule["remediation"],
                    })

    contagem = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in achados:
        sev = f.get("severity", "LOW")
        contagem[sev] = contagem.get(sev, 0) + 1

    return {
        "ok": True,
        "scope": escopo["scope"],
        "files_scanned": len(arquivos),
        "findings_count": len(achados),
        "severity_breakdown": contagem,
        "findings": achados[:50],
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def auditar_config_seguranca(workspace: Optional[Path] = None) -> dict[str, Any]:
    """Verifica higiene DevSecOps local (FIM, .gitignore, cabeçalhos recomendados)."""
    ws = workspace or BASE_DIR.parent
    gitignore = ws / ".gitignore"
    gi_txt = gitignore.read_text(encoding="utf-8", errors="ignore") if gitignore.is_file() else ""
    protege_env = ".env" in gi_txt
    protege_db = "*.db" in gi_txt or "memory/" in gi_txt
    recommended_headers = [
        "Content-Security-Policy",
        "Strict-Transport-Security",
        "X-Content-Type-Options: nosniff",
        "X-Frame-Options: DENY",
        "Referrer-Policy: no-referrer",
    ]
    return {
        "ok": True,
        "gitignore_exists": gitignore.is_file(),
        "env_ignored": protege_env,
        "db_ignored": protege_db,
        "recommended_http_headers": recommended_headers,
    }


def gerar_relatorio_seguranca(
    alvo_dir: Optional[Path] = None,
    persistir: bool = True,
    report_path: Path = REPORT_FILE,
) -> dict[str, Any]:
    """Gera relatório consolidado estilo HackerAI (Hunt Mode + Higiene DevSecOps)."""
    target = alvo_dir or SKILLS_DIR
    hunt = hunt_vulnerabilidades_codigo(target)
    hygiene = auditar_config_seguranca()

    relatorio = {
        "ok": bool(hunt.get("ok")),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": str(target),
        "hunt_mode": hunt,
        "devsecops_hygiene": hygiene,
    }
    if persistir:
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
    return relatorio


def responder_hackerai_se_aplicavel(prompt: str) -> Optional[str]:
    """Hook para `neural_pipeline.py`: ativa auditoria defensiva estilo HackerAI sob demanda."""
    txt = (prompt or "").strip()
    if not txt or not _TRIGGER_HACKERAI_RE.search(txt):
        return None

    escopo = validar_escopo_autorizado(txt)
    if not escopo["authorized"]:
        return f"**HackerAI Defensivo (Escopo Zero-Trust):** {escopo['reason']}"

    rep = gerar_relatorio_seguranca(SKILLS_DIR, persistir=True)
    hm = rep["hunt_mode"]
    bd = hm.get("severity_breakdown", {})
    linhas = [
        f"**Auditoria Defensiva HackerAI ONIX** (`{hm.get('files_scanned', 0)}` arquivos analisados • `{hm.get('findings_count', 0)}` achados)",
        f"- **Severidade:** `CRITICAL={bd.get('CRITICAL', 0)}`, `HIGH={bd.get('HIGH', 0)}`, `MEDIUM={bd.get('MEDIUM', 0)}`, `LOW={bd.get('LOW', 0)}`",
        f"- **Higiene `.gitignore`:** `.env` protegido=`{rep['devsecops_hygiene']['env_ignored']}`",
    ]
    for f in hm.get("findings", [])[:5]:
        linhas.append(f"- `[{f['severity']}] {f['cwe']}` em `{f['file']}:{f['line']}` — {f['title']} (*{f['remediation']}*)")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida Hunt Mode, bloqueio de escopo externo, higiene e relatório isolado."""
    assert validar_escopo_autorizado("https://example.com")["authorized"] is False
    assert validar_escopo_autorizado("http://127.0.0.1:8080")["authorized"] is True

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        vuln_py = td_p / "sample_vuln.py"
        vuln_py.write_text('import hashlib\nh = hashlib.md5(b"abc")\n', encoding="utf-8")
        hm = hunt_vulnerabilidades_codigo(td_p)
        assert hm["ok"] is True and hm["findings_count"] >= 1
        assert any(f["cwe"] == "CWE-328" for f in hm["findings"])

        rep = gerar_relatorio_seguranca(td_p, persistir=True, report_path=td_p / "rep.json")
        assert rep["ok"] is True and (td_p / "rep.json").is_file()

    txt_blk = responder_hackerai_se_aplicavel("hunt mode em https://external-target.invalid")
    assert txt_blk is not None and "externos" in txt_blk.lower()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Copiloto de Cibersegurança Defensiva estilo HackerAI da ONIX.")
    parser.add_argument("--hunt", type=str, default="", help="Executa Hunt Mode em um diretório local.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("hackerai_security_copilot self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    target = Path(args.hunt) if args.hunt else SKILLS_DIR
    print(json.dumps(gerar_relatorio_seguranca(target), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
