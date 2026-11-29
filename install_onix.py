#!/usr/bin/env python3
"""
ONIX — Instalador Universal Multi-SO (install_onix.py)

Instala e configura a ONIX em qualquer sistema operacional (Windows, Linux,
macOS, FreeBSD/OpenBSD, Alpine, Termux/Android e WSL) usando apenas a
biblioteca padrão do Python 3.10+.

Recursos:
- Detecta automaticamente SO, arquitetura, RAM e GPU/CPU;
- Copia todo o sistema ONIX preservando `memory/` existente;
- Cria o comando global `onix` (`~/.local/bin/onix` em POSIX ou
  `%LOCALAPPDATA%\\onix\\bin\\onix.cmd` no Windows);
- Opcionalmente instala o Ollama e baixa modelos offline adequados ao hardware
  (`--with-ollama`);
- Valida compilação, autotestes (`skill_registry verify`) e auditoria AST;
- Suporta desinstalação limpa (`--uninstall`).

Uso:
  python install_onix.py
  python install_onix.py --dest ~/onix --yes
  python install_onix.py --with-ollama --yes
  python install_onix.py --uninstall --dest ~/onix
"""

from __future__ import annotations

import argparse
import os
import platform
import py_compile
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Optional

SOURCE_ROOT = Path(__file__).resolve().parent
SOURCE_ONIX = SOURCE_ROOT / "onix"


def configurar_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        rec = getattr(s, "reconfigure", None)
        if callable(rec):
            try:
                rec(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def destino_padrao() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "onix"
    return Path.home() / "onix"


def garantir_chmod_x(caminho: Path) -> None:
    if os.name == "posix" and caminho.exists():
        try:
            caminho.chmod(caminho.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass


def copiar_sistema(origem: Path, destino: Path) -> None:
    """Copia arquivos do sistema ONIX preservando memória/logs já existentes."""
    if not origem.exists():
        raise FileNotFoundError(f"Diretório de origem não encontrado: {origem}")

    destino.mkdir(parents=True, exist_ok=True)
    for sub in ("skills", "memory", "logs/traces", "models"):
        (destino / sub).mkdir(parents=True, exist_ok=True)

    # Arquivos de raiz da ONIX
    arquivos_raiz = [
        "onix_autonomous.py",
        "config.yaml",
        "system_prompt.md",
        "run_onix.bat",
        "run_onix.sh",
        "ONIX.exe",
        "Dockerfile",
        "pyrefly.toml",
    ]
    for nome in arquivos_raiz:
        src = origem / nome
        if not src.exists():
            continue
        dst = destino / nome
        if nome == "config.yaml" and dst.exists():
            # Backup preventivo antes de atualizar config.yaml
            shutil.copy2(dst, destino / "config.yaml.bak")
        shutil.copy2(src, dst)

    # Skills
    src_skills = origem / "skills"
    dst_skills = destino / "skills"
    for arq in sorted(src_skills.glob("*.py")):
        shutil.copy2(arq, dst_skills / arq.name)
        garantir_chmod_x(dst_skills / arq.name)

    # Preserva memory/queue.md e memory/journal.md se já existirem no destino
    for mem_file in ("queue.md", "journal.md"):
        src_m = origem / "memory" / mem_file
        dst_m = destino / "memory" / mem_file
        if src_m.exists() and not dst_m.exists():
            shutil.copy2(src_m, dst_m)

    # Copia pacote portátil onix.pyz se existir
    pyz_src = SOURCE_ROOT / "onix.pyz"
    if pyz_src.exists():
        shutil.copy2(pyz_src, destino / "onix.pyz")

    garantir_chmod_x(destino / "onix_autonomous.py")
    garantir_chmod_x(destino / "run_onix.sh")


def registrar_comando_global(destino: Path) -> Path:
    """Cria o comando global `onix` para o usuário atual (Windows ou POSIX)."""
    if os.name == "nt":
        bin_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "onix" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        cmd_file = bin_dir / "onix.cmd"
        conteudo = (
            "@echo off\r\n"
            "setlocal\r\n"
            f'call "{destino}\\run_onix.bat" %*\r\n'
            "exit /b %ERRORLEVEL%\r\n"
        )
        cmd_file.write_bytes(conteudo.encode("utf-8"))

        # Adiciona bin_dir ao PATH do usuário no Windows via PowerShell (sem exigir admin)
        try:
            ps_script = (
                f"$p = [Environment]::GetEnvironmentVariable('Path', 'User'); "
                f"if ($p -notlike '*{bin_dir}*') {{ "
                f"[Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';{bin_dir}'), 'User') }}"
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True,
                timeout=10,
                check=False,
            )
        except Exception:
            pass
        return cmd_file

    # POSIX (Linux, macOS, BSD, Alpine, Termux, WSL)
    bin_dir = Path.home() / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    sh_file = bin_dir / "onix"
    sh_file.write_text(
        "#!/bin/sh\n"
        f'exec "{destino}/run_onix.sh" "$@"\n',
        encoding="utf-8",
    )
    garantir_chmod_x(sh_file)
    return sh_file


def instalar_ollama_e_modelos(destino: Path) -> None:
    """Instala Ollama (se ausente) e baixa modelos adequados ao hardware detectado."""
    print("\n[ONIX] Verificando motor de IA offline (Ollama)...")
    ollama_bin = shutil.which("ollama")
    if not ollama_bin and os.name == "nt":
        cand = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if cand.exists():
            ollama_bin = str(cand)

    if not ollama_bin:
        sistema = platform.system().lower()
        print(f"[ONIX] Ollama não encontrado. Tentando instalar para {sistema}...")
        if os.name == "nt" and shutil.which("winget"):
            subprocess.run(
                ["winget", "install", "--id", "Ollama.Ollama", "-e", "--silent",
                 "--accept-package-agreements", "--accept-source-agreements"],
                check=False,
            )
            cand = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
            if cand.exists():
                ollama_bin = str(cand)
        elif sistema == "linux" and shutil.which("curl"):
            subprocess.run("curl -fsSL https://ollama.com/install.sh | sh", shell=True, check=False)
            ollama_bin = shutil.which("ollama")
        elif sistema == "darwin" and shutil.which("brew"):
            subprocess.run(["brew", "install", "ollama"], check=False)
            ollama_bin = shutil.which("ollama")

    if not ollama_bin:
        print("[WARN] Não foi possível instalar o Ollama automaticamente. A ONIX operará em modo standalone 100% offline.")
        return

    # Seleciona modelos adequados ao hardware
    sys.path.insert(0, str(destino / "skills"))
    try:
        from hardware_profile import calcular_perfil  # type: ignore[import-not-found]
        perfil = calcular_perfil()
        tier = perfil["compute_tier"]
    except Exception:
        tier = "cpu_minimal"

    modelos = (
        ["qwen2.5-coder:7b", "nomic-embed-text"]
        if tier in {"gpu_high", "gpu_mid"}
        else ["qwen2.5-coder:1.5b", "qwen2.5:0.5b", "nomic-embed-text"]
    )
    env = os.environ.copy()
    env["OLLAMA_MODELS"] = str(destino / "models")

    print(f"[ONIX] Perfil de hardware '{tier}' -> baixando modelos offline: {', '.join(modelos)}")
    for modelo in modelos:
        subprocess.run([ollama_bin, "pull", modelo], env=env, check=False)


def validar_instalacao(destino: Path) -> bool:
    """Compila módulos, gera catálogo, executa autotestes e auditoria AST."""
    print("[ONIX] Validando instalação (compilação, autotestes e segurança AST)...")
    alvos = [destino / "onix_autonomous.py", *sorted((destino / "skills").glob("*.py"))]
    for arq in alvos:
        py_compile.compile(str(arq), doraise=True)

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    for cmd in (
        [sys.executable, str(destino / "skills" / "skill_registry.py"), "index"],
        [sys.executable, str(destino / "skills" / "skill_registry.py"), "verify"],
        [sys.executable, str(destino / "skills" / "safety_guard.py"), "scan", str(destino / "skills")],
    ):
        proc = subprocess.run(cmd, cwd=str(destino), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if proc.returncode != 0:
            print(f"[ERRO] Falha em {' '.join(cmd)}:\n{proc.stdout}\n{proc.stderr}", file=sys.stderr)
            return False
    return True


def desinstalar(destino: Path, manter_memoria: bool = True) -> int:
    """Remove atalhos globais e arquivos da ONIX (preservando memória por padrão)."""
    print(f"[ONIX] Desinstalando ONIX de {destino}...")
    if os.name == "nt":
        cmd_file = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "onix" / "bin" / "onix.cmd"
        if cmd_file.exists():
            cmd_file.unlink()
    else:
        sh_file = Path.home() / ".local" / "bin" / "onix"
        if sh_file.exists():
            sh_file.unlink()

    if destino.exists():
        if manter_memoria:
            for item in destino.iterdir():
                if item.name == "memory":
                    continue
                if item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                else:
                    item.unlink(missing_ok=True)
            print(f"[OK] ONIX removida; sua memória em '{destino / 'memory'}' foi preservada.")
        else:
            shutil.rmtree(destino, ignore_errors=True)
            print(f"[OK] Diretório '{destino}' removido completamente.")
    return 0


def main() -> int:
    configurar_utf8()
    parser = argparse.ArgumentParser(description="Instalador Universal Multi-SO da ONIX.")
    parser.add_argument("--dest", type=Path, default=None, help="Diretório de instalação.")
    parser.add_argument("--local", action="store_true", help="Instala em ./onix no diretório atual.")
    parser.add_argument("--with-ollama", action="store_true", help="Instala Ollama e baixa modelos offline adequados ao hardware.")
    parser.add_argument("--no-path", action="store_true", help="Não registra comando global `onix` no PATH.")
    parser.add_argument("--yes", "-y", action="store_true", help="Modo não interativo (aceita padrões).")
    parser.add_argument("--uninstall", action="store_true", help="Remove a instalação da ONIX.")
    parser.add_argument("--purge", action="store_true", help="Com --uninstall, apaga também a pasta memory/.")
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        print(f"[ERRO] Python 3.10+ obrigatório. Versão atual: {platform.python_version()}", file=sys.stderr)
        return 1

    destino = (
        args.dest.resolve()
        if args.dest is not None
        else (Path.cwd() / "onix" if args.local else destino_padrao())
    )

    if args.uninstall:
        return desinstalar(destino, manter_memoria=not args.purge)

    print("=" * 72)
    print("  ONIX — Instalador Universal Multi-SO")
    print(f"  Sistema: {platform.system()} {platform.release()} ({platform.machine()}) | Python {platform.python_version()}")
    print(f"  Destino: {destino}")
    print("=" * 72)

    if not args.yes:
        resp = input("Deseja prosseguir com a instalação? [S/n]: ").strip().lower()
        if resp in {"n", "nao", "não"}:
            print("Instalação cancelada pelo usuário.")
            return 0

    copiar_sistema(SOURCE_ONIX, destino)
    print(f"[OK] Arquivos da ONIX instalados em: {destino}")

    atalho: Optional[Path] = None
    if not args.no_path:
        atalho = registrar_comando_global(destino)
        print(f"[OK] Comando global criado em: {atalho}")

    if args.with_ollama:
        instalar_ollama_e_modelos(destino)

    if not validar_instalacao(destino):
        return 1

    print("\n" + "=" * 72)
    print("  Instalação da ONIX concluída com sucesso!")
    print("=" * 72)
    print("Como usar agora:")
    if atalho:
        print("  onix                -> Iniciar loop autônomo")
        print("  onix --chat         -> Conversar em linguagem humana no terminal")
        print("  onix --web          -> Abrir painel web (http://127.0.0.1:8765)")
        print("  onix --train        -> Auto-treinar com o material do disco")
    elif os.name == "nt":
        print(f'  "{destino}\\run_onix.bat" --chat')
    else:
        print(f'  "{destino}/run_onix.sh" --chat')
    return 0


if __name__ == "__main__":
    sys.exit(main())
