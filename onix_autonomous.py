#!/usr/bin/env python3
"""Atalho raiz da ONIX — delega execução diretamente para ./onix/onix_autonomous.py."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
TARGET = ROOT_DIR / "onix" / "onix_autonomous.py"

if __name__ == "__main__":
    if not TARGET.is_file():
        print(f"[ERRO] Arquivo principal da ONIX não encontrado: {TARGET}", file=sys.stderr)
        sys.exit(1)
    sys.path.insert(0, str(TARGET.parent))
    runpy.run_path(str(TARGET), run_name="__main__")
