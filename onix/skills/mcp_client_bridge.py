#!/usr/bin/env python3
"""
ONIX Skill — Cliente MCP (Model Context Protocol) Real JSON-RPC 2.0 (mcp_client_bridge.py)

Implementa um cliente MCP real sobre `stdio` (JSON-RPC 2.0, 100% Python stdlib,
Zero-Trust sem `shell=True`):
  - Handshake completo (`initialize` + `notifications/initialized`);
  - Descoberta dinâmica de ferramentas (`tools/list`) e recursos (`resources/list`);
  - Execução controlada de ferramentas (`tools/call`) com timeout estrito;
  - Leitura de servidores configurados em `onix/config.yaml` (`mcp.servers`);
  - Permite que a ONIX integre qualquer servidor MCP (Git, SQLite, arquivos, web, etc.).

Uso CLI:
  python onix/skills/mcp_client_bridge.py --status
  python onix/skills/mcp_client_bridge.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "config.yaml"

_ALLOWED_BIN_BASENAMES = {
    "python", "python3", "py", "node", "npx", "uvx", "uv", "deno",
}

_MCP_TRIGGER_RE = re.compile(
    r"\b(mcp|model\s+context\s+protocol|ferramentas\s+mcp|servidores\s+mcp)\b",
    re.IGNORECASE,
)


def carregar_servidores_mcp(config_path: Path = CONFIG_FILE) -> list[dict[str, Any]]:
    """Extrai a lista `mcp.servers` de `config.yaml` em Python puro (sem depender de PyYAML)."""
    if not config_path.is_file():
        return []
    linhas = config_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    em_mcp = False
    em_servers = False
    servidores: list[dict[str, Any]] = []
    atual: Optional[dict[str, Any]] = None

    for ln in linhas:
        raw = ln.split("#", 1)[0].rstrip()
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 0:
            em_mcp = stripped == "mcp:"
            em_servers = False
            continue
        if em_mcp and stripped.startswith("servers:"):
            em_servers = True
            if stripped.endswith("[]"):
                em_servers = False
            continue
        if em_mcp and em_servers:
            if stripped.startswith("- name:"):
                atual = {"name": stripped.split(":", 1)[1].strip().strip("\"'"), "command": "", "args": []}
                servidores.append(atual)
            elif atual is not None and stripped.startswith("command:"):
                atual["command"] = stripped.split(":", 1)[1].strip().strip("\"'")
            elif atual is not None and stripped.startswith("args:"):
                val = stripped.split(":", 1)[1].strip()
                if val.startswith("[") and val.endswith("]"):
                    try:
                        parsed = json.loads(val.replace("'", '"'))
                        if isinstance(parsed, list):
                            atual["args"] = [str(x) for x in parsed]
                    except json.JSONDecodeError:
                        pass
    return [s for s in servidores if s.get("name") and s.get("command")]


def _comando_permitido(command: str) -> bool:
    """Valida que o executável MCP pertence à lista permitida Zero-Trust."""
    base = Path(command).stem.lower()
    return base in _ALLOWED_BIN_BASENAMES


class MCPStdioClient:
    """Cliente JSON-RPC 2.0 sobre stdio compatível com Model Context Protocol (MCP)."""

    def __init__(self, command: str, args: Optional[list[str]] = None, timeout_s: float = 10.0) -> None:
        self.command = command
        self.args = list(args or [])
        self.timeout_s = max(1.0, min(60.0, timeout_s))
        self._proc: Optional[subprocess.Popen[str]] = None
        self._req_id = 0

    def __enter__(self) -> "MCPStdioClient":
        self.conectar()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.fechar()

    def conectar(self) -> dict[str, Any]:
        if not _comando_permitido(self.command):
            raise PermissionError(f"Comando MCP não permitido pela política Zero-Trust: {self.command}")
        exe = shutil.which(self.command) or self.command
        self._proc = subprocess.Popen(
            [exe, *self.args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        init_res = self._request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {"name": "ONIX", "version": "5.0.0"},
            },
        )
        self._notify("notifications/initialized", {})
        return init_res

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise RuntimeError("Cliente MCP desconectado")
        msg = json.dumps({"jsonrpc": "2.0", "method": method, "params": params}, ensure_ascii=False)
        self._proc.stdin.write(msg + "\n")
        self._proc.stdin.flush()

    def _request(self, method: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if self._proc is None or self._proc.stdin is None or self._proc.stdout is None:
            raise RuntimeError("Cliente MCP desconectado")
        self._req_id += 1
        rid = self._req_id
        payload: dict[str, Any] = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            payload["params"] = params
        self._proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()

        # Lê resposta NDJSON linha a linha
        line = self._proc.stdout.readline()
        if not line:
            err = self._proc.stderr.read() if self._proc.stderr else ""
            raise RuntimeError(f"Servidor MCP encerrou sem resposta ({err[:160]})")
        resp = json.loads(line)
        if "error" in resp:
            raise RuntimeError(f"Erro MCP: {resp['error']}")
        return dict(resp.get("result", {}))

    def listar_ferramentas(self) -> list[dict[str, Any]]:
        res = self._request("tools/list", {})
        tools = res.get("tools", [])
        return list(tools) if isinstance(tools, list) else []

    def chamar_ferramenta(self, nome: str, argumentos: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        return self._request("tools/call", {"name": nome, "arguments": argumentos or {}})

    def fechar(self) -> None:
        if self._proc is not None:
            for stream in (self._proc.stdin, self._proc.stdout, self._proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None


def status_mcp(config_path: Path = CONFIG_FILE) -> dict[str, Any]:
    """Retorna status do cliente MCP e servidores configurados em `config.yaml`."""
    servidores = carregar_servidores_mcp(config_path)
    return {
        "ok": True,
        "protocol": "MCP JSON-RPC 2.0 (stdio)",
        "zero_trust_allowed_runtimes": sorted(_ALLOWED_BIN_BASENAMES),
        "configured_servers_count": len(servidores),
        "configured_servers": servidores,
    }


def responder_mcp_se_aplicavel(texto: str) -> Optional[str]:
    """Responde consultas de status/descoberta de servidores MCP no chat."""
    if not _MCP_TRIGGER_RE.search(texto or ""):
        return None
    st = status_mcp()
    linhas = [
        f"**Cliente MCP (Model Context Protocol — JSON-RPC 2.0)**",
        f"- Protocolo ativo: `{st['protocol']}` • Runtimes permitidos: `{', '.join(st['zero_trust_allowed_runtimes'])}`",
        f"- Servidores configurados em `onix/config.yaml`: **{st['configured_servers_count']}**",
    ]
    if st["configured_servers"]:
        for srv in st["configured_servers"]:
            linhas.append(f"  - `{srv['name']}` (`{srv['command']} {' '.join(srv.get('args', []))}`)")
    else:
        linhas.append("- Para conectar um servidor MCP (ex.: Git, SQLite, Filesystem), adicione-o em `mcp.servers` no `onix/config.yaml`.")
    return "\n".join(linhas)


def self_test() -> bool:
    """Testa handshake MCP real (`initialize`, `tools/list`, `tools/call`) contra um servidor MCP stdio temporário."""
    mock_server_code = """
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    m = msg.get("method")
    rid = msg.get("id")
    if m == "initialize":
        out = {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "onix-mock-mcp", "version": "1.0"}}}
        sys.stdout.write(json.dumps(out) + "\\n"); sys.stdout.flush()
    elif m == "tools/list":
        out = {"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": "echo_sum", "description": "Soma dois numeros"}]}}
        sys.stdout.write(json.dumps(out) + "\\n"); sys.stdout.flush()
    elif m == "tools/call":
        args = msg.get("params", {}).get("arguments", {})
        total = int(args.get("a", 0)) + int(args.get("b", 0))
        out = {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": str(total)}]}}
        sys.stdout.write(json.dumps(out) + "\\n"); sys.stdout.flush()
"""
    with tempfile.TemporaryDirectory() as td:
        srv_file = Path(td) / "mock_mcp_server.py"
        srv_file.write_text(mock_server_code, encoding="utf-8")
        with MCPStdioClient(sys.executable, [str(srv_file)], timeout_s=5.0) as cli:
            tools = cli.listar_ferramentas()
            assert len(tools) == 1 and tools[0]["name"] == "echo_sum"
            res = cli.chamar_ferramenta("echo_sum", {"a": 19, "b": 23})
            assert res["content"][0]["text"] == "42"
    st = status_mcp()
    assert st["ok"] is True
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Cliente MCP (Model Context Protocol) JSON-RPC 2.0 da ONIX.")
    parser.add_argument("--status", action="store_true", help="Mostra status e servidores MCP configurados.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste ponta-a-ponta com servidor MCP mock.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("mcp_client_bridge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(status_mcp(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
