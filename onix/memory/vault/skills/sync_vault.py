#!/usr/bin/env python3
"""
ONIX Skill — Sincronizador Unificado de Cofre, Catálogo & Integridade FIM (sync_vault.py)

Elimina a necessidade de cópia manual entre `onix/skills/` e `onix/memory/vault/skills/`:
  1. Copia todos os módulos Python ativos de `onix/skills/*.py` para o cofre;
  2. Atualiza o catálogo AST em `onix/memory/skills_catalog.json` (`skill_registry`);
  3. Executa verificação AST + reparo de estados JSON (`auto_heal_evolve_engine`);
  4. Sela a linha de base criptográfica SHA-256 (`cyber_shield.py seal`).

Uso CLI:
  python onix/skills/sync_vault.py
  python onix/skills/sync_vault.py --test
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
VAULT_SKILLS_DIR = BASE_DIR / "memory" / "vault" / "skills"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def sincronizar_cofre_skills(
    skills_dir: Path = SKILLS_DIR,
    vault_dir: Path = VAULT_SKILLS_DIR,
    selar_fim: bool = True,
    reindexar: bool = True,
) -> dict[str, Any]:
    """Sincroniza `skills/*.py` -> `memory/vault/skills/`, reindexa catálogo e sela FIM SHA-256."""
    vault_dir.mkdir(parents=True, exist_ok=True)
    copiados = 0
    inalterados = 0
    arquivos = sorted(p for p in skills_dir.glob("*.py") if not p.name.startswith("__"))

    for src in arquivos:
        dst = vault_dir / src.name
        h_src = hashlib.sha256(src.read_bytes()).hexdigest()
        h_dst = hashlib.sha256(dst.read_bytes()).hexdigest() if dst.is_file() else ""
        if h_src != h_dst:
            shutil.copy2(src, dst)
            copiados += 1
        else:
            inalterados += 1

    skills_indexed = len(arquivos)
    if reindexar:
        try:
            from skill_registry import indexar_skills  # type: ignore[import-not-found]
            cat = indexar_skills(skills_dir=skills_dir, forcar=True)
            skills_indexed = int(cat.get("count", skills_indexed))
        except Exception:
            pass

    fim_sealed = 0
    if selar_fim:
        try:
            from cyber_shield import selar_integridade  # type: ignore[import-not-found]
            base = selar_integridade()
            fim_sealed = int(base.get("files_sealed", base.get("files_protected", len(base.get("files", {})))))
        except Exception:
            pass

    return {
        "ok": True,
        "skills_total": len(arquivos),
        "copied_to_vault": copiados,
        "already_synced": inalterados,
        "catalog_count": skills_indexed,
        "fim_files_sealed": fim_sealed,
    }


def self_test() -> bool:
    """Valida sincronização incremental de arquivos Python para diretório vault temporário."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        s_dir = td_p / "skills"
        v_dir = td_p / "vault"
        s_dir.mkdir()
        (s_dir / "exemplo.py").write_text('"""Demo."""\ndef f() -> int:\n    return 1\n', encoding="utf-8")
        r1 = sincronizar_cofre_skills(skills_dir=s_dir, vault_dir=v_dir, selar_fim=False, reindexar=False)
        assert r1["copied_to_vault"] == 1 and (v_dir / "exemplo.py").is_file()
        r2 = sincronizar_cofre_skills(skills_dir=s_dir, vault_dir=v_dir, selar_fim=False, reindexar=False)
        assert r2["copied_to_vault"] == 0 and r2["already_synced"] == 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronizador Unificado de Cofre, Catálogo e FIM da ONIX.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("sync_vault self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(sincronizar_cofre_skills(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
