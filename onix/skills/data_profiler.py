#!/usr/bin/env python3
"""
ONIX Skill — Perfilador Estatístico de CSV/JSON (data_profiler.py)

Calcula esquema, contagem de nulos e estatísticas numéricas localmente sem API.
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
import tempfile
from pathlib import Path
from typing import Any


def perfilar_csv(caminho: Path) -> dict[str, Any]:
    """Gera estatísticas básicas de todas as colunas de um arquivo CSV."""
    with caminho.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
        leitor = list(csv.DictReader(fh))
    if not leitor:
        return {"file": caminho.name, "rows": 0, "columns": {}}

    colunas: dict[str, Any] = {}
    for col in leitor[0].keys():
        valores = [r.get(col, "") for r in leitor]
        nao_vazios = [v for v in valores if v not in ("", None)]
        nums: list[float] = []
        for v in nao_vazios:
            try:
                nums.append(float(v))
            except ValueError:
                pass
        info: dict[str, Any] = {"non_null": len(nao_vazios), "nulls": len(valores) - len(nao_vazios)}
        if nums and len(nums) == len(nao_vazios):
            info.update({"min": min(nums), "max": max(nums), "mean": round(statistics.mean(nums), 4)})
        colunas[col] = info
    return {"file": caminho.name, "rows": len(leitor), "columns": colunas}


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "dados.csv"
        p.write_text("item,valor\na,10\nb,20\n", encoding="utf-8")
        rep = perfilar_csv(p)
        assert rep["rows"] == 2 and rep["columns"]["valor"]["mean"] == 15.0
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print("Uso: python3 data_profiler.py <arquivo.csv>")
        return 1
    print(json.dumps(perfilar_csv(Path(sys.argv[1])), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
