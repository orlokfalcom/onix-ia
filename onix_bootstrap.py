#!/usr/bin/env python3
"""
ONIX — Bootstrap Universal Multi-SO (onix_bootstrap.py)

Funciona em QUALQUER sistema operacional (Windows, Linux, macOS, FreeBSD,
OpenBSD, Alpine, Termux/Android, WSL, containers) apenas com Python 3.10+,
sem depender de Bash, PowerShell ou ferramentas externas.

Uso:
  python onix_bootstrap.py
  python3 onix_bootstrap.py --train
"""

from __future__ import annotations

import argparse
import os
import platform
import py_compile
import stat
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"


def garantir_permissao_execucao(caminho: Path) -> None:
    """Aplica chmod +x em sistemas POSIX; ignorado com segurança no Windows."""
    if os.name == "posix" and caminho.exists():
        try:
            modo = caminho.stat().st_mode
            caminho.chmod(modo | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap universal multi-SO da ONIX.")
    parser.add_argument("--train", action="store_true", help="Executa auto-treinamento inicial após validar.")
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        print(f"[ERRO] Python 3.10+ obrigatório. Detectado: {platform.python_version()}", file=sys.stderr)
        return 1

    print(f"[ONIX] Sistema detectado: {platform.system()} {platform.release()} ({platform.machine()}) | Python {platform.python_version()}")

    for sub in ("skills", "memory", "logs/traces"):
        (ONIX_DIR / sub).mkdir(parents=True, exist_ok=True)

    # Garante permissões de execução em POSIX
    garantir_permissao_execucao(ONIX_DIR / "onix_autonomous.py")
    garantir_permissao_execucao(ONIX_DIR / "run_onix.sh")
    for pyf in (ONIX_DIR / "skills").glob("*.py"):
        garantir_permissao_execucao(pyf)

    # Compila todos os módulos Python
    alvos = [ONIX_DIR / "onix_autonomous.py", *sorted((ONIX_DIR / "skills").glob("*.py"))]
    for alvo in alvos:
        py_compile.compile(str(alvo), doraise=True)
    print(f"[OK]   {len(alvos)} módulos Python compilados sem erros.")

    # Indexa, testa e audita segurança
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    for cmd in (
        [sys.executable, str(ONIX_DIR / "skills" / "skill_registry.py"), "index"],
        [sys.executable, str(ONIX_DIR / "skills" / "skill_registry.py"), "verify"],
        [sys.executable, str(ONIX_DIR / "skills" / "safety_guard.py"), "scan", str(ONIX_DIR / "skills")],
    ):
        proc = subprocess.run(cmd, cwd=str(ONIX_DIR), env=env, check=False)
        if proc.returncode != 0:
            print(f"[ERRO] Falha na verificação: {' '.join(cmd)}", file=sys.stderr)
            return proc.returncode

    if args.train:
        subprocess.run(
            [sys.executable, str(ONIX_DIR / "onix_autonomous.py"), "--train"],
            cwd=str(ONIX_DIR),
            env=env,
            check=False,
        )

    print("\n[OK] ONIX pronta para operar neste sistema operacional!")
    if os.name == "nt":
        print("     Iniciar loop: onix\\run_onix.bat")
        print("     Modo chat:    onix\\run_onix.bat --chat")
    else:
        print("     Iniciar loop: ./onix/run_onix.sh")
        print("     Modo chat:    ./onix/run_onix.sh --chat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
