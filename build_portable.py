#!/usr/bin/env python3
"""
ONIX v6.0 — Empacotador Universal Multi-SO (build_portable.py)

Gera um único arquivo executável portátil `onix.pyz` (Python zipapp) compatível
com Windows, Linux e macOS (Python 3.10+, zero dependências externas), contendo
`onix_autonomous.py`, `run_production.py`, `config.yaml`, `system_prompt.md` e
todos os skills da ONIX v6.0.

Ao ser executado, se já houver uma pasta `./onix` ao lado do `.pyz`, usa esse
workspace diretamente; caso contrário, extrai automaticamente o runtime para
`~/.onix_v6_runtime/<hash>/` com persistência em disco real para SQLite e logs.

Uso:
  py -3 build_portable.py
  py -3 onix.pyz --help
  py -3 onix.pyz --production --check-only
  py -3 onix.pyz --auto-train --history
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import zipapp
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"
OUTPUT_PYZ = ROOT_DIR / "onix.pyz"

PORTABLE_MAIN = r'''import hashlib, os, runpy, sys, zipfile
from pathlib import Path

def _resolve_runtime_dir() -> Path:
    archive = Path(__file__).resolve().parent
    # Se existe ./onix ao lado do onix.pyz, usa diretamente (zero cópia)
    sibling = archive.parent / "onix"
    if sibling.is_dir() and (sibling / "run_production.py").is_file():
        return sibling
    # Caso contrario (executavel standalone movido para outro host), extrai para cache gravavel
    if archive.is_file():
        tag = hashlib.sha256(archive.read_bytes()).hexdigest()[:12]
        target = Path.home() / ".onix_v6_runtime" / tag
        marker = target / ".extracted_ok"
        if not marker.is_file():
            target.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(archive, "r") as zf:
                for info in zf.infolist():
                    if info.filename in ("__main__.py",) or ".." in info.filename:
                        continue
                    zf.extract(info, target)
            (target / "memory").mkdir(parents=True, exist_ok=True)
            (target / "logs").mkdir(parents=True, exist_ok=True)
            marker.write_text("ok", encoding="utf-8")
        return target
    return archive

rt = _resolve_runtime_dir()
for p in (str(rt / "skills"), str(rt)):
    if p not in sys.path:
        sys.path.insert(0, p)

if "--version" in sys.argv:
    print("ONIX Portable v6.0 (6.0.0)")
    sys.exit(0)
if "--production" in sys.argv:
    sys.argv.remove("--production")
    sys.exit(runpy.run_path(str(rt / "run_production.py"), run_name="__main__") or 0)
if "--auto-train" in sys.argv:
    sys.argv.remove("--auto-train")
    sys.exit(runpy.run_path(str(rt / "skills" / "auto_training_orchestrator_v6.py"), run_name="__main__") or 0)
if "--research" in sys.argv or "--topics" in sys.argv:
    sys.exit(runpy.run_path(str(rt / "skills" / "online_autonomous_research_engine.py"), run_name="__main__") or 0)
sys.exit(runpy.run_path(str(rt / "onix_autonomous.py"), run_name="__main__") or 0)
'''


def gerar_pacote_portatil() -> Path:
    """Empacota a ONIX v6.0 em um arquivo executável portátil `.pyz`."""
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()

        for fname in ("onix_autonomous.py", "run_production.py", "config.yaml", "system_prompt.md"):
            src = ONIX_DIR / fname
            if src.is_file():
                shutil.copy2(src, stage / fname)

        shutil.copytree(
            ONIX_DIR / "skills",
            stage / "skills",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".gitkeep"),
        )
        if (ONIX_DIR / "assets").is_dir():
            shutil.copytree(ONIX_DIR / "assets", stage / "assets")
        if (ONIX_DIR / "dev_engine").is_dir():
            shutil.copytree(
                ONIX_DIR / "dev_engine",
                stage / "dev_engine",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        if (ONIX_DIR / "ute").is_dir():
            shutil.copytree(
                ONIX_DIR / "ute",
                stage / "ute",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        if (ONIX_DIR / "educa").is_dir():
            shutil.copytree(
                ONIX_DIR / "educa",
                stage / "educa",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        if (ONIX_DIR / "creative").is_dir():
            shutil.copytree(
                ONIX_DIR / "creative",
                stage / "creative",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        (stage / "__main__.py").write_text(PORTABLE_MAIN, encoding="utf-8")

        zipapp.create_archive(
            source=stage,
            target=OUTPUT_PYZ,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )
    return OUTPUT_PYZ


if __name__ == "__main__":
    destino = gerar_pacote_portatil()
    sha = hashlib.sha256(destino.read_bytes()).hexdigest()
    print(f"[OK] Executável portátil ONIX v6.0 gerado: {destino} ({destino.stat().st_size / 1024:.1f} KB | SHA-256: {sha[:16]}...)")
    print("     Uso: py -3 onix.pyz --help | --production --check-only | --auto-train --run")
