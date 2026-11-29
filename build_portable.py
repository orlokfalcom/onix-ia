#!/usr/bin/env python3
"""
Empacotador Universal da ONIX (build_portable.py)

Gera um único arquivo executável portátil `onix.pyz` (Python zipapp) que roda
em QUALQUER sistema operacional com Python 3.10+ (Windows, Linux, macOS, BSD,
Alpine, Termux/Android, WSL), sem precisar extrair arquivos manualmente.

Uso:
  python build_portable.py
  python onix.pyz --help
  python onix.pyz --once
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import zipapp
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"
OUTPUT_PYZ = ROOT_DIR / "onix.pyz"


def gerar_pacote_portatil() -> Path:
    """Empacota o código da ONIX em um arquivo único portátil `.pyz`."""
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()

        shutil.copy2(ONIX_DIR / "onix_autonomous.py", stage / "onix_autonomous.py")
        shutil.copytree(
            ONIX_DIR / "skills",
            stage / "skills",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".gitkeep"),
        )
        (stage / "__main__.py").write_text(
            "import runpy, sys\n"
            "from pathlib import Path\n"
            "sys.exit(runpy.run_module('onix_autonomous', run_name='__main__') or 0)\n",
            encoding="utf-8",
        )

        zipapp.create_archive(
            source=stage,
            target=OUTPUT_PYZ,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )
    return OUTPUT_PYZ


if __name__ == "__main__":
    destino = gerar_pacote_portatil()
    print(f"[OK] Pacote universal multi-SO gerado: {destino} ({destino.stat().st_size // 1024} KB)")
    print("     Execute em qualquer SO com: python onix.pyz --help")
