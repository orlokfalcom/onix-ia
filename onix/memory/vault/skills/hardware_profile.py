#!/usr/bin/env python3
"""
ONIX Skill — Perfilador Adaptativo de Hardware GPU/CPU (hardware_profile.py)

Detecta automaticamente os recursos computacionais disponíveis (GPU NVIDIA,
AMD ROCm, Apple Metal, apenas CPU ou hardware mínimo/embarcado) usando apenas
a biblioteca padrão do Python 3.10+, e calcula parâmetros ideais de inferência
(`num_gpu`, `num_thread`, `num_ctx`, porte máximo de modelo) para que a ONIX
funcione de forma estável independentemente de existir GPU ou CPU potente.

Uso CLI:
  python3 skills/hardware_profile.py
  python3 skills/hardware_profile.py --test
"""

from __future__ import annotations

import argparse
import ctypes
import functools
import json
import os
import platform
import shutil
import socket
import string
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any


@functools.lru_cache(maxsize=1)
def detectar_ram_gb() -> float:
    """Detecta memória RAM total em GB de forma portável (Windows, Linux, macOS, BSD)."""
    sistema = platform.system().lower()

    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                return round(stat.ullTotalPhys / (1024 ** 3), 2)
        except Exception:
            pass

    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            for linha in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if linha.startswith("MemTotal:"):
                    kb = int(linha.split()[1])
                    return round(kb / (1024 ** 2), 2)
        except Exception:
            pass

    if sistema in {"darwin", "freebsd", "openbsd", "netbsd"} and shutil.which("sysctl"):
        for chave in ("hw.memsize", "hw.physmem"):
            try:
                out = subprocess.check_output(
                    ["sysctl", "-n", chave],
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=2,
                    stderr=subprocess.DEVNULL,
                ).strip()
                if out.isdigit():
                    return round(int(out) / (1024 ** 3), 2)
            except Exception:
                continue

    return 4.0  # Fallback conservador caso o SO oculte memória


@functools.lru_cache(maxsize=1)
def detectar_gpu() -> dict[str, Any]:
    """Detecta GPU local (NVIDIA CUDA, AMD ROCm, Apple Silicon Metal) sem exigir drivers."""
    # 1. NVIDIA (nvidia-smi)
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi:
        try:
            out = subprocess.check_output(
                [nvidia_smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=3,
                stderr=subprocess.DEVNULL,
            ).strip()
            if out:
                primeira = out.splitlines()[0]
                partes = [p.strip() for p in primeira.split(",")]
                nome = partes[0] if partes else "NVIDIA GPU"
                vram_gb = round(float(partes[1]) / 1024.0, 2) if len(partes) > 1 and partes[1].replace(".", "", 1).isdigit() else 0.0
                return {"available": True, "vendor": "nvidia", "name": nome, "vram_gb": vram_gb}
        except Exception:
            pass

    # 2. Apple Silicon (Metal / memória unificada)
    if platform.system() == "Darwin" and platform.machine().lower() in {"arm64", "aarch64"}:
        ram = detectar_ram_gb()
        return {
            "available": True,
            "vendor": "apple_metal",
            "name": "Apple Silicon GPU (Unified Memory)",
            "vram_gb": round(ram * 0.7, 2),
        }

    # 3. AMD ROCm
    if shutil.which("rocm-smi") or Path("/sys/class/kfd").exists():
        return {"available": True, "vendor": "amd_rocm", "name": "AMD ROCm GPU", "vram_gb": 8.0}

    return {"available": False, "vendor": "none", "name": "CPU-only / Sem GPU dedicada", "vram_gb": 0.0}


def calcular_perfil(
    ram_gb: float | None = None,
    cpu_cores: int | None = None,
    gpu: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Calcula perfil computacional e parâmetros seguros de execução para qualquer hardware."""
    ram = ram_gb if ram_gb is not None else detectar_ram_gb()
    cores = max(1, cpu_cores if cpu_cores is not None else (os.cpu_count() or 1))
    gpu_info: dict[str, Any] = gpu if gpu is not None else detectar_gpu()

    # Permite override manual por variável de ambiente (ex.: ONIX_FORCE_CPU=1)
    if os.environ.get("ONIX_FORCE_CPU") == "1":
        gpu_info = {"available": False, "vendor": "forced_cpu", "name": "Modo CPU forçado", "vram_gb": 0.0}

    gpu_available = bool(gpu_info.get("available", False))
    vram_gb = float(gpu_info.get("vram_gb", 0.0))
    threads = max(1, cores - 1) if cores > 2 else cores

    if gpu_available and vram_gb >= 12.0:
        tier = "gpu_high"
        recommended_models = ["qwen2.5-coder:14b", "qwen2.5-coder:7b", "deepseek-r1:14b"]
        ollama_options = {"num_gpu": -1, "num_ctx": 32768, "num_thread": threads}
    elif gpu_available and vram_gb >= 6.0:
        tier = "gpu_mid"
        recommended_models = ["qwen2.5-coder:7b", "deepseek-r1:8b", "qwen2.5-coder:3b"]
        ollama_options = {"num_gpu": -1, "num_ctx": 16384, "num_thread": threads}
    elif gpu_available:
        tier = "gpu_low"
        recommended_models = ["qwen2.5-coder:3b", "qwen2.5-coder:1.5b", "qwen2.5-coder:7b"]
        ollama_options = {"num_gpu": 16, "num_ctx": 8192, "num_thread": threads}
    elif ram >= 8.0:
        tier = "cpu_standard"
        recommended_models = ["qwen2.5-coder:3b", "qwen2.5-coder:1.5b", "qwen2.5-coder:7b"]
        ollama_options = {"num_gpu": 0, "num_ctx": 8192, "num_thread": threads}
    else:
        tier = "cpu_minimal"
        recommended_models = ["qwen2.5-coder:1.5b", "qwen2.5:0.5b", "tinyllama"]
        ollama_options = {"num_gpu": 0, "num_ctx": 4096, "num_thread": threads}

    return {
        "compute_tier": tier,
        "cpu_cores": cores,
        "ram_gb": ram,
        "gpu": gpu_info,
        "recommended_models": recommended_models,
        "ollama_options": ollama_options,
        "standalone_ready": True,
    }


@functools.lru_cache(maxsize=1)
def _detectar_cpu_detalhes() -> dict[str, Any]:
    nome = platform.processor() or "CPU desconhecida"
    mhz = 0
    if os.name == "nt":
        try:
            import winreg  # type: ignore[import-not-found]
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                nome = str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
                try:
                    mhz = int(winreg.QueryValueEx(k, "~MHz")[0])
                except OSError:
                    pass
        except Exception:
            pass
    else:
        cpuinfo = Path("/proc/cpuinfo")
        if cpuinfo.exists():
            for ln in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ln.lower().startswith("model name") and ":" in ln:
                    nome = ln.split(":", 1)[1].strip()
                    break
    return {
        "name": nome,
        "cores_logical": os.cpu_count() or 1,
        "mhz": mhz,
        "architecture": platform.machine(),
    }


def _detectar_memoria_detalhes() -> dict[str, Any]:
    total = detectar_ram_gb()
    avail = total
    load_pct = 0
    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):  # type: ignore[attr-defined]
                total = round(st.ullTotalPhys / (1024 ** 3), 2)
                avail = round(st.ullAvailPhys / (1024 ** 3), 2)
                load_pct = int(st.dwMemoryLoad)
        except Exception:
            pass
    return {"total_gb": total, "available_gb": avail, "used_pct": load_pct}


@functools.lru_cache(maxsize=1)
def _detectar_todas_gpus() -> list[dict[str, Any]]:
    gpus: list[dict[str, Any]] = []
    if os.name == "nt":
        try:
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress",
                ],
                capture_output=True,
                timeout=3.0,
                check=False,
            )
            txt = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
            if txt:
                data = json.loads(txt)
                itens = data if isinstance(data, list) else [data]
                for it in itens:
                    if isinstance(it, dict) and it.get("Name"):
                        ram_b = int(it.get("AdapterRAM") or 0)
                        gpus.append({"name": str(it["Name"]).strip(), "vram_gb": round(ram_b / (1024 ** 3), 2)})
        except Exception:
            pass
    if not gpus:
        g = detectar_gpu()
        gpus.append({"name": str(g.get("name", "GPU padrão")), "vram_gb": float(g.get("vram_gb", 0.0))})
    return gpus


def _detectar_discos() -> list[dict[str, Any]]:
    discos: list[dict[str, Any]] = []
    if os.name == "nt":
        try:
            mask = int(ctypes.windll.kernel32.GetLogicalDrives())  # type: ignore[attr-defined]
            for idx, letra in enumerate(string.ascii_uppercase):
                if mask & (1 << idx):
                    raiz = f"{letra}:\\"
                    try:
                        u = shutil.disk_usage(raiz)
                        discos.append({
                            "mount": raiz,
                            "total_gb": round(u.total / (1024 ** 3), 1),
                            "free_gb": round(u.free / (1024 ** 3), 1),
                        })
                    except OSError:
                        pass
        except Exception:
            pass
    else:
        try:
            u = shutil.disk_usage("/")
            discos.append({"mount": "/", "total_gb": round(u.total / (1024 ** 3), 1), "free_gb": round(u.free / (1024 ** 3), 1)})
        except OSError:
            pass
    return discos


def _detectar_placa_e_energia() -> tuple[dict[str, str], dict[str, Any]]:
    bios: dict[str, str] = {"manufacturer": "Desconhecido", "product": platform.node(), "bios_version": "-"}
    energia: dict[str, Any] = {"ac_online": True, "battery_pct": None}
    if os.name == "nt":
        try:
            import winreg  # type: ignore[import-not-found]
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as k:
                for reg_k, out_k in (
                    ("SystemManufacturer", "manufacturer"),
                    ("SystemProductName", "product"),
                    ("BaseBoardProduct", "board"),
                    ("BIOSVersion", "bios_version"),
                ):
                    try:
                        bios[out_k] = str(winreg.QueryValueEx(k, reg_k)[0]).strip()
                    except OSError:
                        pass
        except Exception:
            pass
        try:
            class SYSTEM_POWER_STATUS(ctypes.Structure):
                _fields_ = [
                    ("ACLineStatus", ctypes.c_ubyte),
                    ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte),
                    ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong),
                    ("BatteryFullLifeTime", ctypes.c_ulong),
                ]
            ps = SYSTEM_POWER_STATUS()
            if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(ps)):  # type: ignore[attr-defined]
                energia["ac_online"] = ps.ACLineStatus == 1
                if ps.BatteryLifePercent <= 100:
                    energia["battery_pct"] = int(ps.BatteryLifePercent)
        except Exception:
            pass
    return bios, energia


def _detectar_rede() -> dict[str, str]:
    ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = str(s.getsockname()[0])
    except OSError:
        pass
    mac_int = uuid.getnode()
    mac = ":".join(f"{(mac_int >> ele) & 0xFF:02X}" for ele in range(40, -8, -8))
    return {"hostname": platform.node(), "local_ip": ip, "mac": mac}


def inventario_completo_hardware() -> dict[str, Any]:
    """Reconhece todo o hardware da máquina (CPU, RAM, GPUs, Discos, Placa-mãe, Rede e Energia)."""
    perfil = calcular_perfil()
    bios, energia = _detectar_placa_e_energia()
    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()[:40]})",
        "compute_tier": perfil["compute_tier"],
        "cpu": _detectar_cpu_detalhes(),
        "memory": _detectar_memoria_detalhes(),
        "gpus": _detectar_todas_gpus(),
        "disks": _detectar_discos(),
        "system_board": bios,
        "network": _detectar_rede(),
        "power": energia,
    }


def formatar_hardware_humano(inv: dict[str, Any]) -> str:
    """Formata o inventário completo de hardware em texto limpo."""
    cpu = inv.get("cpu", {})
    mem = inv.get("memory", {})
    net = inv.get("network", {})
    brd = inv.get("system_board", {})
    pwr = inv.get("power", {})

    linhas = [
        f"SO: {inv.get('os', '-')}",
        f"Perfil IA: {inv.get('compute_tier', '-')}",
        "",
        "[PROCESSADOR]",
        f"  Modelo: {cpu.get('name', '-')}",
        f"  Núcleos: {cpu.get('cores_logical', 1)} ({cpu.get('architecture', '-')})" + (f" • {cpu['mhz']} MHz" if cpu.get("mhz") else ""),
        "",
        "[MEMÓRIA RAM]",
        f"  Total: {mem.get('total_gb', 0)} GB | Livre: {mem.get('available_gb', 0)} GB ({mem.get('used_pct', 0)}% em uso)",
        "",
        "[PLACAS DE VÍDEO / GPU]",
    ]
    for g in inv.get("gpus", []):
        vram = f" ({g['vram_gb']} GB VRAM)" if g.get("vram_gb") else ""
        linhas.append(f"  - {g.get('name', 'GPU')}{vram}")

    linhas.append("")
    linhas.append("[DISCOS & ARMAZENAMENTO]")
    for d in inv.get("disks", []):
        linhas.append(f"  - {d['mount']}  {d['free_gb']} GB livres / {d['total_gb']} GB")

    linhas.extend([
        "",
        "[PLACA / SISTEMA]",
        f"  Fabricante: {brd.get('manufacturer', '-')}",
        f"  Modelo: {brd.get('product', '-')}" + (f" | Placa: {brd['board']}" if brd.get("board") else ""),
        "",
        "[REDE & ENERGIA]",
        f"  Host: {net.get('hostname', '-')} | IP: {net.get('local_ip', '-')}",
        f"  MAC: {net.get('mac', '-')}",
        f"  Energia: {'Tomada (AC)' if pwr.get('ac_online') else 'Bateria'}"
        + (f" ({pwr['battery_pct']}%)" if pwr.get("battery_pct") is not None else " (Desktop)"),
    ])
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida classificação de perfis GPU high, CPU standard e CPU minimal."""
    p_gpu = calcular_perfil(
        ram_gb=32.0,
        cpu_cores=8,
        gpu={"available": True, "vendor": "nvidia", "name": "RTX", "vram_gb": 16.0},
    )
    assert p_gpu["compute_tier"] == "gpu_high" and p_gpu["ollama_options"]["num_gpu"] == -1

    p_cpu = calcular_perfil(
        ram_gb=16.0,
        cpu_cores=4,
        gpu={"available": False, "vendor": "none", "name": "none", "vram_gb": 0.0},
    )
    assert p_cpu["compute_tier"] == "cpu_standard" and p_cpu["ollama_options"]["num_gpu"] == 0

    p_min = calcular_perfil(
        ram_gb=2.0,
        cpu_cores=1,
        gpu={"available": False, "vendor": "none", "name": "none", "vram_gb": 0.0},
    )
    assert p_min["compute_tier"] == "cpu_minimal" and p_min["ollama_options"]["num_ctx"] == 4096
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Perfilador adaptativo GPU/CPU da ONIX.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("hardware_profile self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(calcular_perfil(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
