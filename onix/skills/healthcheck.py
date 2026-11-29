#!/usr/bin/env python3
"""
ONIX Skill — Verificação de Saúde do Ambiente (healthcheck.py)

Verifica versão do Python, espaço em disco, integridade de `config.yaml`,
diretórios essenciais da ONIX e disponibilidade opcional do Ollama.
Funciona 100% offline usando apenas a biblioteca padrão do Python 3.10+.
"""

from __future__ import annotations

import json
import platform
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent


def verificar_ollama(url: str = "http://127.0.0.1:11434/api/tags", modelo: str = "qwen2.5-coder:1.5b") -> dict[str, Any]:
    """Verifica se o serviço Ollama e o modelo padrão estão acessíveis."""
    try:
        with urllib.request.urlopen(url, timeout=1.5) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            modelos = [m.get("name", "") for m in dados.get("models", [])]
            return {
                "running": True,
                "default_model_available": any(m == modelo or m.startswith(f"{modelo}:") for m in modelos),
                "models_count": len(modelos),
            }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {"running": False, "default_model_available": False, "models_count": 0}


def executar_healthcheck(base_dir: Path = BASE_DIR) -> dict[str, Any]:
    """Coleta diagnóstico completo do ambiente ONIX."""
    uso_disco = shutil.disk_usage(base_dir)
    py_ok = sys.version_info >= (3, 10)
    config_ok = (base_dir / "config.yaml").exists()
    dirs_ok = all((base_dir / d).exists() for d in ("skills", "memory", "logs"))

    return {
        "status": "OK" if (py_ok and config_ok and dirs_ok) else "DEGRADED",
        "os": f"{platform.system()} {platform.release()}",
        "python": {
            "version": platform.python_version(),
            "supported": py_ok,
        },
        "workspace": {
            "path": str(base_dir),
            "config_yaml_exists": config_ok,
            "directories_ok": dirs_ok,
        },
        "disk": {
            "free_gb": round(uso_disco.free / (1024 ** 3), 2),
            "total_gb": round(uso_disco.total / (1024 ** 3), 2),
        },
        "ollama": verificar_ollama(),
    }


def self_test() -> bool:
    """Valida que o diagnóstico retorna estrutura consistente."""
    relatorio = executar_healthcheck()
    assert "status" in relatorio
    assert relatorio["python"]["supported"] is True
    assert relatorio["disk"]["total_gb"] > 0
    return True


def main() -> int:
    relatorio = executar_healthcheck()
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0 if relatorio["status"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
