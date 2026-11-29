#!/usr/bin/env python3
"""
ONIX Skill — Modo Eco & Rede Mesh de Células de Processamento (mesh_cluster.py)

1. Modo Eco (Uso Mínimo de Recursos):
   - Reduz automaticamente a prioridade de CPU do processo da ONIX no SO
     (`BELOW_NORMAL_PRIORITY_CLASS` no Windows; `os.nice(10)` em POSIX) para
     nunca travar ou deixar lento o computador/celular hospedeiro;
   - Limita threads de inferência para metade dos núcleos disponíveis.

2. Rede Mesh P2P de Células ONIX (100% Python stdlib `socket` + `urllib`):
   - Cada máquina com a ONIX instalada funciona como uma **célula de processamento**;
   - Auto-descoberta na rede local via beacon UDP (porta 8766) + registro manual
     de células remotas (`peers`);
   - Cada célula informa seu score computacional (GPU, RAM, núcleos, carga ativa);
   - Roteia automaticamente tarefas pesadas para a célula mais livre e potente da
     rede via `POST /api/mesh/execute`, com fallback transparente para execução local.

Uso CLI:
  python3 skills/mesh_cluster.py status
  python3 skills/mesh_cluster.py test
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import hmac
import json
import os
import platform
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from hardware_profile import calcular_perfil
except Exception:
    calcular_perfil = None  # type: ignore[assignment]

MESH_UDP_PORT = int(os.environ.get("ONIX_MESH_UDP_PORT", "8766"))
PEER_TTL_SECONDS = 45.0


def _chave_p2p() -> bytes:
    """Chave compartilhada P2P (HMAC-SHA256) para autenticar células na rede."""
    segredo = os.environ.get("ONIX_MESH_TOKEN", "onix-p2p-local-key")
    return hashlib.sha256(segredo.encode("utf-8")).digest()


def assinar_pacote_p2p(payload: dict[str, Any]) -> dict[str, Any]:
    """Assina um pacote P2P com nonce + timestamp + HMAC-SHA256 anti-forjamento."""
    copia = {k: v for k, v in payload.items() if k != "sig"}
    copia.setdefault("nonce", secrets.token_hex(8))
    copia.setdefault("ts", round(time.time(), 2))
    canonico = json.dumps(copia, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    copia["sig"] = hmac.new(_chave_p2p(), canonico, hashlib.sha256).hexdigest()
    return copia


def verificar_pacote_p2p(payload: dict[str, Any], max_age_s: float = 120.0) -> bool:
    """Valida assinatura HMAC-SHA256 e janela temporal contra ataques de replay."""
    if not isinstance(payload, dict):
        return False
    sig = str(payload.get("sig", ""))
    try:
        ts = float(payload.get("ts", 0.0))
    except (TypeError, ValueError):
        return False
    if not sig or abs(time.time() - ts) > max_age_s:
        return False
    sem_sig = {k: v for k, v in payload.items() if k != "sig"}
    chave = _chave_p2p()
    canonico_compacto = json.dumps(sem_sig, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    esperado_compacto = hmac.new(chave, canonico_compacto, hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig, esperado_compacto):
        return True
    # Compatibilidade retroativa com nós antigos que assinavam com separadores padrão
    canonico_legado = json.dumps(sem_sig, sort_keys=True, ensure_ascii=False).encode("utf-8")
    esperado_legado = hmac.new(chave, canonico_legado, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, esperado_legado)


def ativar_modo_eco() -> dict[str, Any]:
    """
    Aplica baixa prioridade de CPU no sistema operacional para a ONIX consumir
    o mínimo de desempenho do equipamento hospedeiro.
    """
    aplicado = False
    detalhe = "padrão"
    if os.name == "nt":
        try:
            BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
            handle = ctypes.windll.kernel32.GetCurrentProcess()  # type: ignore[attr-defined]
            if ctypes.windll.kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS):  # type: ignore[attr-defined]
                aplicado = True
                detalhe = "Windows BELOW_NORMAL_PRIORITY_CLASS"
        except Exception:
            pass
    elif hasattr(os, "nice"):
        try:
            os.nice(10)
            aplicado = True
            detalhe = "POSIX nice(+10)"
        except OSError:
            pass

    cores = os.cpu_count() or 1
    eco_threads = max(1, cores // 2)
    os.environ.setdefault("ONIX_ECO_THREADS", str(eco_threads))
    return {"eco_mode": True, "priority_applied": aplicado, "detail": detalhe, "max_threads": eco_threads}


def calcular_score_celula(perfil_hw: Optional[dict[str, Any]] = None) -> float:
    """Calcula pontuação de capacidade da célula (maior = mais potente)."""
    hw = perfil_hw if perfil_hw is not None else (calcular_perfil() if calcular_perfil else {})
    cores = float(hw.get("cpu_cores", os.cpu_count() or 1))
    ram = float(hw.get("ram_gb", 4.0))
    gpu = hw.get("gpu") or {}
    bonus_gpu = 50.0 + float(gpu.get("vram_gb", 0.0)) * 5.0 if gpu.get("available") else 0.0
    return round(cores * 2.0 + ram * 1.5 + bonus_gpu, 2)


def obter_ip_local() -> str:
    """Descobre o IP LAN da célula sem depender de pacotes externos."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return str(s.getsockname()[0])
    except OSError:
        return "127.0.0.1"


class MeshCellNode:
    """Representa esta instalação da ONIX como uma célula de processamento na rede."""

    def __init__(self, http_port: int = 8765, enable_udp: bool = True) -> None:
        self.http_port = http_port
        self.enable_udp = enable_udp
        self.hostname = socket.gethostname()
        self.ip = obter_ip_local()
        self.cell_id = hashlib.sha256(f"{self.hostname}:{self.ip}:{http_port}".encode("utf-8")).hexdigest()[:12]
        self.hw = calcular_perfil() if calcular_perfil else {"compute_tier": "cpu_minimal", "cpu_cores": 1, "ram_gb": 4.0}
        self.score = calcular_score_celula(self.hw)
        self.active_tasks = 0
        self.peers: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def payload_anuncio(self) -> dict[str, Any]:
        base = {
            "onix_mesh": True,
            "cell_id": self.cell_id,
            "hostname": self.hostname,
            "url": f"http://{self.ip}:{self.http_port}",
            "os": platform.system(),
            "compute_tier": self.hw.get("compute_tier", "cpu_minimal"),
            "score": self.score,
            "active_tasks": self.active_tasks,
            "peers_known": [p["url"] for p in self.listar_peers_ativos()[:5]],
            "ts": round(time.time(), 2),
        }
        return assinar_pacote_p2p(base)

    def iniciar(self) -> None:
        """Inicia threads leves (baixo consumo) de descoberta UDP na LAN."""
        if not self.enable_udp or self._threads:
            return
        t_rx = threading.Thread(target=self._loop_escuta_udp, name="onix-mesh-rx", daemon=True)
        t_tx = threading.Thread(target=self._loop_anuncio_udp, name="onix-mesh-tx", daemon=True)
        t_rx.start()
        t_tx.start()
        self._threads = [t_rx, t_tx]

    def parar(self) -> None:
        self._stop.set()

    def _loop_anuncio_udp(self) -> None:
        while not self._stop.is_set():
            try:
                dados = json.dumps(self.payload_anuncio()).encode("utf-8")
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    sock.sendto(dados, ("255.255.255.255", MESH_UDP_PORT))
            except OSError:
                pass
            self._stop.wait(15.0)

    def _loop_escuta_udp(self) -> None:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("", MESH_UDP_PORT))
            sock.settimeout(2.0)
        except OSError:
            return

        with sock:
            while not self._stop.is_set():
                try:
                    raw, _addr = sock.recvfrom(4096)
                    msg = json.loads(raw.decode("utf-8", errors="ignore"))
                    if (
                        msg.get("onix_mesh")
                        and msg.get("cell_id") != self.cell_id
                        and verificar_pacote_p2p(msg)
                    ):
                        self.registrar_peer(
                            url=str(msg.get("url", "")),
                            cell_id=str(msg.get("cell_id", "")),
                            hostname=str(msg.get("hostname", "peer")),
                            score=float(msg.get("score", 10.0)),
                            compute_tier=str(msg.get("compute_tier", "unknown")),
                            active_tasks=int(msg.get("active_tasks", 0)),
                        )
                        # Protocolo Gossip P2P: aprende células descobertas por vizinhos
                        for peer_url in msg.get("peers_known", [])[:5]:
                            if isinstance(peer_url, str) and peer_url.startswith("http") and peer_url != f"http://{self.ip}:{self.http_port}":
                                self.registrar_peer(url=peer_url, hostname="gossip-peer", score=12.0)
                except (TimeoutError, OSError, ValueError):
                    continue

    def registrar_peer(
        self,
        url: str,
        cell_id: Optional[str] = None,
        hostname: str = "remoto",
        score: float = 15.0,
        compute_tier: str = "remote",
        active_tasks: int = 0,
    ) -> dict[str, Any]:
        """Registra manualmente ou via descoberta uma célula ONIX parceira."""
        limpa = url.strip().rstrip("/")
        cid = cell_id or hashlib.sha256(limpa.encode("utf-8")).hexdigest()[:12]
        registro = {
            "cell_id": cid,
            "hostname": hostname,
            "url": limpa,
            "score": score,
            "compute_tier": compute_tier,
            "active_tasks": active_tasks,
            "last_seen": time.time(),
        }
        with self._lock:
            self.peers[cid] = registro
        return registro

    def listar_peers_ativos(self) -> list[dict[str, Any]]:
        agora = time.time()
        with self._lock:
            ativos = [
                p for p in self.peers.values()
                if (agora - float(p.get("last_seen", 0))) <= PEER_TTL_SECONDS * 4
            ]
        ativos.sort(key=lambda p: float(p["score"]) / (1.0 + int(p["active_tasks"])), reverse=True)
        return ativos

    def escolher_melhor_celula(self) -> Optional[dict[str, Any]]:
        """Retorna célula remota apenas se for significativamente mais forte/livre que a local."""
        score_efetivo_local = self.score / (1.0 + self.active_tasks)
        for peer in self.listar_peers_ativos():
            score_peer = float(peer["score"]) / (1.0 + int(peer["active_tasks"]))
            if score_peer > score_efetivo_local * 1.15:
                return peer
        return None

    def delegar_para_peer(self, peer: dict[str, Any], texto: str, timeout_s: float = 45.0) -> Optional[dict[str, Any]]:
        """Envia uma solicitação assinada com HMAC-SHA256 para outra célula ONIX processar remotamente."""
        url = f"{peer['url']}/api/mesh/execute"
        pacote = assinar_pacote_p2p({"text": texto, "from_cell": self.cell_id})
        payload = json.dumps(pacote, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        token = os.environ.get("ONIX_MESH_TOKEN")
        if token:
            headers["X-Onix-Mesh-Token"] = token
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return None

    def sincronizar_com_celulas(self, dataset_path: Optional[Path] = None) -> dict[str, Any]:
        """Sincroniza lista de células (Gossip) e exemplos de aprendizado via P2P assinado."""
        ds = dataset_path or (BASE_DIR / "memory" / "training_dataset.jsonl")
        novos_exemplos = 0
        celulas_sincronizadas = 0

        for peer in self.listar_peers_ativos():
            try:
                pacote = assinar_pacote_p2p({"from_cell": self.cell_id, "peers": [p["url"] for p in self.listar_peers_ativos()[:5]]})
                req = urllib.request.Request(
                    f"{peer['url']}/api/mesh/sync",
                    data=json.dumps(pacote).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    dados = json.loads(resp.read().decode("utf-8", errors="replace"))
                    if not verificar_pacote_p2p(dados):
                        continue
                    celulas_sincronizadas += 1
                    for ex in dados.get("recent_examples", [])[:10]:
                        if isinstance(ex, dict) and ex.get("instruction") and ex.get("output"):
                            ds.parent.mkdir(parents=True, exist_ok=True)
                            with ds.open("a", encoding="utf-8") as fh:
                                fh.write(json.dumps(ex, ensure_ascii=False) + "\n")
                            novos_exemplos += 1
            except Exception:
                continue

        return {
            "peers_checked": len(self.listar_peers_ativos()),
            "peers_synced": celulas_sincronizadas,
            "new_examples_synced": novos_exemplos,
        }

    def status(self) -> dict[str, Any]:
        return {
            "self_cell": self.payload_anuncio(),
            "p2p_hmac_enabled": True,
            "peers_count": len(self.listar_peers_ativos()),
            "peers": self.listar_peers_ativos(),
        }


def self_test() -> bool:
    """Valida Modo Eco, assinatura P2P HMAC-SHA256 e seleção da melhor célula Mesh."""
    eco = ativar_modo_eco()
    assert eco["eco_mode"] is True and eco["max_threads"] >= 1

    pacote = assinar_pacote_p2p({"onix_mesh": True, "cell_id": "abc"})
    assert verificar_pacote_p2p(pacote) is True
    pacote["cell_id"] = "adulterado"
    assert verificar_pacote_p2p(pacote) is False

    node = MeshCellNode(http_port=8765, enable_udp=False)
    node.score = 12.0
    node.registrar_peer("http://192.168.1.50:8765", hostname="workstation-gpu", score=95.0, compute_tier="gpu_high")
    melhor = node.escolher_melhor_celula()
    assert melhor is not None and melhor["hostname"] == "workstation-gpu"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Modo Eco e Rede Mesh de Células ONIX.")
    parser.add_argument("action", choices=["status", "test"])
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("mesh_cluster self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    eco = ativar_modo_eco()
    node = MeshCellNode(enable_udp=False)
    print(json.dumps({"eco": eco, "mesh": node.status()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
