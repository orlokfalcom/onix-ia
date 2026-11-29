#!/usr/bin/env python3
"""
ONIX Skill — Camada de Portabilidade Universal (platform_compat.py)

Garante que a ONIX execute sem erros em qualquer sistema operacional
(Windows, Linux, macOS, FreeBSD/OpenBSD/NetBSD, Solaris, WSL, Termux/Android,
Alpine e containers Docker) usando apenas a biblioteca padrão do Python 3.10+.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import signal
import sys
from pathlib import Path
from typing import Any, Callable


def configurar_console_utf8() -> None:
    """Força UTF-8 com substituição segura em stdout/stderr em qualquer SO/terminal."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def registrar_sinais_encerramento(handler: Callable[[int, object], None]) -> list[str]:
    """Registra sinais de encerramento disponíveis no SO atual de forma segura."""
    registrados: list[str] = []
    for nome in ("SIGINT", "SIGTERM", "SIGBREAK", "SIGHUP"):
        sig = getattr(signal, nome, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, handler)
            registrados.append(nome)
        except (OSError, ValueError, RuntimeError):
            continue
    return registrados


def detectar_ambiente() -> dict[str, Any]:
    """Identifica SO, arquitetura, container/WSL/Termux e recursos básicos de forma rápida."""
    sistema = "Windows" if os.name == "nt" else (platform.system() or os.name)
    maquina = os.environ.get("PROCESSOR_ARCHITECTURE") or platform.machine() or "unknown"
    release = "" if os.name == "nt" else platform.release()

    eh_wsl = "microsoft" in release.lower() or "WSL_DISTRO_NAME" in os.environ
    eh_termux = "TERMUX_VERSION" in os.environ or "/com.termux/" in os.environ.get("PREFIX", "")
    eh_container = Path("/.dockerenv").exists() or Path("/run/.containerenv").exists()

    return {
        "os_family": sistema,
        "os_name": os.name,
        "release": release,
        "architecture": maquina,
        "python_version": platform.python_version(),
        "is_windows": os.name == "nt",
        "is_posix": os.name == "posix",
        "is_wsl": eh_wsl,
        "is_termux": eh_termux,
        "is_container": eh_container,
        "shell": os.environ.get("SHELL") or os.environ.get("COMSPEC") or "unknown",
        "cpu_count": os.cpu_count() or 1,
    }


def espaco_disco_seguro(caminho: Path) -> dict[str, float]:
    """Consulta espaço em disco com fallback seguro para sistemas de arquivos virtuais."""
    try:
        uso = shutil.disk_usage(caminho)
        return {
            "total_gb": round(uso.total / (1024 ** 3), 2),
            "used_gb": round(uso.used / (1024 ** 3), 2),
            "free_gb": round(uso.free / (1024 ** 3), 2),
        }
    except OSError:
        return {"total_gb": 0.0, "used_gb": 0.0, "free_gb": 0.0}


def fsync_seguro(fd: int) -> None:
    """Executa os.fsync ignorando sistemas de arquivos que não suportam sync."""
    try:
        os.fsync(fd)
    except OSError:
        pass


def self_test() -> bool:
    """Valida detecção de ambiente e utilitários portáveis."""
    configurar_console_utf8()
    amb = detectar_ambiente()
    assert amb["python_version"]
    assert amb["cpu_count"] >= 1
    disco = espaco_disco_seguro(Path(__file__).resolve().parent)
    assert "free_gb" in disco
    return True


def main() -> int:
    configurar_console_utf8()
    print(json.dumps(detectar_ambiente(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
