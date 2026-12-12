#!/usr/bin/env python3
"""
ONIX Skill — Ponte de Células em Emuladores de Terminal & Sandboxes Web (cloud_cell_bridge.py)

Permite transformar sessões autorizadas pelo usuário em ambientes de emulação
de terminal na nuvem e navegadores (GitHub Codespaces, Google Cloud Shell,
Gitpod, Replit, Google Colab, Kaggle, Play with Docker, WebVM, Termux) em
células de processamento conectadas à Rede Mesh P2P da ONIX via HMAC-SHA256.

100% Python stdlib — sem exploração abusiva ou contorno de termos de serviço:
o próprio usuário inicia sua sessão autorizada no emulador de terminal e cola
o comando bootstrap gerado pela ONIX para acoplar a célula à malha.

Uso CLI:
  python3 skills/cloud_cell_bridge.py list --hub http://SEU_IP:8765
  python3 skills/cloud_cell_bridge.py worker --hub http://SEU_IP:8765
  python3 skills/cloud_cell_bridge.py test
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

TERMINAL_PLATFORMS: list[dict[str, Any]] = [
    {
        "id": "codespaces",
        "name": "GitHub Codespaces",
        "url": "https://github.com/codespaces",
        "tier": "2-4 vCPUs / 8 GB RAM",
        "env_type": "Linux Cloud Terminal",
        "command_template": "ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "cloud_shell",
        "name": "Google Cloud Shell",
        "url": "https://shell.cloud.google.com",
        "tier": "2 vCPUs / 5 GB persistentes",
        "env_type": "Debian Cloud Terminal",
        "command_template": "ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "gitpod",
        "name": "Gitpod / Ona",
        "url": "https://gitpod.io/workspaces",
        "tier": "4 vCPUs / 8 GB RAM",
        "env_type": "Linux Cloud Workspace",
        "command_template": "ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "colab",
        "name": "Google Colab",
        "url": "https://colab.research.google.com",
        "tier": "2 vCPUs + GPU T4 opcional",
        "env_type": "Notebook + Terminal (!)",
        "command_template": "!ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "kaggle",
        "name": "Kaggle Notebooks",
        "url": "https://www.kaggle.com/code",
        "tier": "4 vCPUs + GPU T4/P100 opcional",
        "env_type": "Notebook + Terminal (!)",
        "command_template": "!ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "replit",
        "name": "Replit Shell",
        "url": "https://replit.com",
        "tier": "Container Linux/Nix",
        "env_type": "Web IDE & Terminal",
        "command_template": "ONIX_MESH_TOKEN='{token}' python3 onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
    {
        "id": "play_with_docker",
        "name": "Play with Docker",
        "url": "https://labs.play-with-docker.com",
        "tier": "Instância Docker em navegador",
        "env_type": "Browser Linux Terminal",
        "command_template": "docker run --rm -e ONIX_MESH_TOKEN='{token}' python:3.12-slim python3 -c \"print('Pronto para montar onix.pyz -> {hub}')\"",
    },
    {
        "id": "webvm",
        "name": "WebVM (Linux WebAssembly)",
        "url": "https://webvm.io",
        "tier": "Debian x86 em WebAssembly no navegador",
        "env_type": "Browser Emulator Terminal",
        "command_template": "ONIX_MESH_TOKEN='{token}' python3 onix_terminal_cell.py --hub '{hub}'",
    },
    {
        "id": "termux",
        "name": "Termux (Android)",
        "url": "https://termux.dev",
        "tier": "CPU/RAM do smartphone",
        "env_type": "Mobile Linux Terminal",
        "command_template": "pkg install -y python && ONIX_MESH_TOKEN='{token}' python onix.pyz --web --port 8765 --mesh-peer '{hub}'",
    },
]


def listar_plataformas_terminal(hub_url: str = "http://127.0.0.1:8765", mesh_token: str = "") -> list[dict[str, Any]]:
    """Retorna catálogo de emuladores de terminal com comando bootstrap pronto para cada ambiente."""
    hub_limpo = hub_url.strip().rstrip("/") or "http://127.0.0.1:8765"
    tok = mesh_token or os.environ.get("ONIX_MESH_TOKEN", "onix-p2p-local-key")
    resultado: list[dict[str, Any]] = []
    for plat in TERMINAL_PLATFORMS:
        item = dict(plat)
        item["bootstrap_command"] = str(plat["command_template"]).format(hub=hub_limpo, token=tok)
        resultado.append(item)
    return resultado


def gerar_script_worker_terminal(hub_url: str = "http://127.0.0.1:8765", mesh_token: str = "") -> str:
    """Gera micro-worker Python stdlib para rodar em qualquer emulador de terminal e acoplar à malha ONIX."""
    hub_limpo = hub_url.strip().rstrip("/") or "http://127.0.0.1:8765"
    tok = mesh_token or os.environ.get("ONIX_MESH_TOKEN", "onix-p2p-local-key")
    return f"""#!/usr/bin/env python3
\"\"\"Micro-Célula ONIX para Emuladores de Terminal (100% stdlib).\"\"\"
import hashlib, hmac, json, os, platform, secrets, time, urllib.request

HUB = os.environ.get("ONIX_HUB_URL", "{hub_limpo}").rstrip("/")
TOKEN = os.environ.get("ONIX_MESH_TOKEN", "{tok}")
KEY = hashlib.sha256(TOKEN.encode("utf-8")).digest()

def assinar(payload: dict) -> dict:
    copia = dict(payload)
    copia.setdefault("nonce", secrets.token_hex(8))
    copia.setdefault("ts", round(time.time(), 2))
    canonico = json.dumps(copia, sort_keys=True, ensure_ascii=False).encode("utf-8")
    copia["sig"] = hmac.new(KEY, canonico, hashlib.sha256).hexdigest()
    return copia

def pulsar_celula() -> dict:
    dados = assinar({{
        "cell_type": "terminal_emulator",
        "host": platform.node() or "web-terminal",
        "cores": os.cpu_count() or 1,
        "peers": [],
    }})
    req = urllib.request.Request(
        HUB + "/api/mesh/sync",
        data=json.dumps(dados).encode("utf-8"),
        headers={{"Content-Type": "application/json", "X-Onix-Mesh-Token": TOKEN}},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))

if __name__ == "__main__":
    print("Célula de Terminal ONIX conectando em:", HUB)
    print(json.dumps(pulsar_celula(), ensure_ascii=False, indent=2))
"""


def self_test() -> bool:
    """Valida catálogo de emuladores de terminal e geração do micro-worker P2P."""
    plats = listar_plataformas_terminal("http://192.168.0.10:8765", "chave-teste")
    assert len(plats) >= 9
    assert all("bootstrap_command" in p and "192.168.0.10:8765" in p["bootstrap_command"] for p in plats)
    worker = gerar_script_worker_terminal("http://192.168.0.10:8765", "chave-teste")
    assert "/api/mesh/sync" in worker and "hmac.new" in worker
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponte de Células em Emuladores de Terminal da ONIX.")
    parser.add_argument("action", choices=["list", "worker", "test"])
    parser.add_argument("--hub", default="http://127.0.0.1:8765")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("cloud_cell_bridge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "worker":
        print(gerar_script_worker_terminal(args.hub))
        return 0

    print(json.dumps(listar_plataformas_terminal(args.hub), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
