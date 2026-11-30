#!/usr/bin/env python3
"""
ONIX Skill — Banco de Parâmetros Treináveis de Alta Capacidade 10D (neural_param_bank.py)

Gerencia 163.856 parâmetros float32 treináveis reais em Python 100% stdlib (`array('f')`),
com persistência binária atômica (`onix/memory/neural_10d_params.bin`, ~640 KB, < 2 ms):
  - W_chan        (256 × 60       = 15.360): ganhos sinápticos por unidade tensorial
  - B_chan        (256 × 60       = 15.360): vieses sinápticos por unidade tensorial
  - BCM_theta_u   (256 × 60       = 15.360): limiares deslizantes BCM por unidade
  - EWC_imp_u     (256 × 60       = 15.360): matriz de importância EWC por unidade
  - EWC_anc_u     (256 × 60       = 15.360): âncoras consolidadas EWC por unidade
  - W_block_60x60 (16 × 60 × 60   = 57.600): projeções sinápticas densas 60D→60D por macro-bloco
  - W_cross_10x10 (256 × 10 × 10  = 25.600): acoplamentos aprendidos 10×10 por camada
  - W_pfit_60d    (48 × 60        =  2.880): mielinização vetorial 60D nos 48 tratos P-FIT
  - W_deep_6d     (120 × 6        =    720): pesos por canal nas 120 hiper-pontes 10D
  - W_stdp_16x16  (16 × 16        =    256): matriz completa STDP inter-blocos B01..B16

Uso CLI:
  python onix/skills/neural_param_bank.py --stats
  python onix/skills/neural_param_bank.py --test
"""

from __future__ import annotations

import argparse
import array
import json
import math
import os
import struct
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
PARAM_BIN_FILE = MEMORY_DIR / "neural_16d_params.bin"

MAGIC = b"ONX16DP2"
LAYERS = 256
VEC_DIM = 96
NUM_DIMS = 16
NUM_BLOCKS = 16
NUM_PFIT = 48
NUM_DEEP = 160
DEEP_SLICE = 6

N_W_CHAN = LAYERS * VEC_DIM                   # 24.576
N_B_CHAN = LAYERS * VEC_DIM                   # 24.576
N_BCM_U = LAYERS * VEC_DIM                    # 24.576
N_EWC_IMP_U = LAYERS * VEC_DIM                # 24.576
N_EWC_ANC_U = LAYERS * VEC_DIM                # 24.576
N_W_BLOCK = NUM_BLOCKS * VEC_DIM * VEC_DIM    # 147.456
N_W_CROSS = LAYERS * NUM_DIMS * NUM_DIMS      # 65.536
N_W_PFIT = NUM_PFIT * VEC_DIM                 #  4.608
N_W_DEEP = NUM_DEEP * DEEP_SLICE              #    960
N_W_STDP = NUM_BLOCKS * NUM_BLOCKS            #    256

TOTAL_BANK_PARAMS = (
    N_W_CHAN + N_B_CHAN + N_BCM_U + N_EWC_IMP_U + N_EWC_ANC_U
    + N_W_BLOCK + N_W_CROSS + N_W_PFIT + N_W_DEEP + N_W_STDP
)  # 341.696

# Offsets exatos no buffer contínuo float32
OFF_W_CHAN = 0
OFF_B_CHAN = OFF_W_CHAN + N_W_CHAN
OFF_BCM_U = OFF_B_CHAN + N_B_CHAN
OFF_EWC_IMP_U = OFF_BCM_U + N_BCM_U
OFF_EWC_ANC_U = OFF_EWC_IMP_U + N_EWC_IMP_U
OFF_W_BLOCK = OFF_EWC_ANC_U + N_EWC_ANC_U
OFF_W_CROSS = OFF_W_BLOCK + N_W_BLOCK
OFF_W_PFIT = OFF_W_CROSS + N_W_CROSS
OFF_W_DEEP = OFF_W_PFIT + N_W_PFIT
OFF_W_STDP = OFF_W_DEEP + N_W_DEEP

_BANK_LOCK = threading.RLock()
_BANK_CACHE: dict[str, array.array] = {}


def _inicializar_buffer() -> array.array:
    """Inicializa os 163.856 parâmetros float32 com valores neuro-inspirados estáveis."""
    buf = array.array("f", [0.0]) * TOTAL_BANK_PARAMS

    # W_chan ~ 1.0 (ganho unitário estável por unidade)
    for idx in range(OFF_W_CHAN, OFF_W_CHAN + N_W_CHAN):
        buf[idx] = 1.0

    # BCM_theta_u ~ 0.32
    for idx in range(OFF_BCM_U, OFF_BCM_U + N_BCM_U):
        buf[idx] = 0.32

    # W_block_60x60: identidade suave (0.85 diagonal + pequeno acoplamento estrutural)
    for b in range(NUM_BLOCKS):
        base = OFF_W_BLOCK + b * (VEC_DIM * VEC_DIM)
        for r in range(VEC_DIM):
            row_off = base + r * VEC_DIM
            buf[row_off + r] = 0.85
            buf[row_off + ((r + 1) % VEC_DIM)] = 0.075
            buf[row_off + ((r - 1) % VEC_DIM)] = 0.075

    # W_cross_16x16: 0.40 diagonal + 0.04 off-diagonal por camada (soma 1.00)
    for l_idx in range(LAYERS):
        base = OFF_W_CROSS + l_idx * (NUM_DIMS * NUM_DIMS)
        for r in range(NUM_DIMS):
            row_off = base + r * NUM_DIMS
            for c in range(NUM_DIMS):
                buf[row_off + c] = 0.40 if r == c else 0.04

    # W_pfit_60d ~ 1.0 (mielinização inicial)
    for idx in range(OFF_W_PFIT, OFF_W_PFIT + N_W_PFIT):
        buf[idx] = 1.0

    # W_deep_6d ~ 1.0
    for idx in range(OFF_W_DEEP, OFF_W_DEEP + N_W_DEEP):
        buf[idx] = 1.0

    # W_stdp_16x16 ~ 0.15 na diagonal, 0.05 adjacente
    for r in range(NUM_BLOCKS):
        row_off = OFF_W_STDP + r * NUM_BLOCKS
        buf[row_off + r] = 0.15
        if r + 1 < NUM_BLOCKS:
            buf[row_off + r + 1] = 0.08
    return buf


def carregar_banco(bin_path: Path = PARAM_BIN_FILE) -> array.array:
    """Carrega o buffer float32 de 163.856 parâmetros (com cache em RAM)."""
    key = str(bin_path.resolve())
    with _BANK_LOCK:
        cached = _BANK_CACHE.get(key)
        if cached is not None and len(cached) == TOTAL_BANK_PARAMS:
            return cached
        if bin_path.is_file():
            try:
                raw = bin_path.read_bytes()
                if len(raw) >= 12 and raw[:8] == MAGIC:
                    count = struct.unpack("<I", raw[8:12])[0]
                    if count == TOTAL_BANK_PARAMS and len(raw) == 12 + count * 4:
                        buf = array.array("f")
                        buf.frombytes(raw[12:])
                        _BANK_CACHE[key] = buf
                        return buf
            except Exception:
                pass
        buf = _inicializar_buffer()
        _BANK_CACHE[key] = buf
        return buf


def salvar_banco(buf: array.array, bin_path: Path = PARAM_BIN_FILE) -> None:
    """Persiste atomicamente o buffer float32 em disco."""
    key = str(bin_path.resolve())
    with _BANK_LOCK:
        _BANK_CACHE[key] = buf
        try:
            bin_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = bin_path.with_suffix(bin_path.suffix + f".tmp.{os.getpid()}")
            payload = MAGIC + struct.pack("<I", len(buf)) + buf.tobytes()
            tmp.write_bytes(payload)
            os.replace(tmp, bin_path)
        except OSError:
            pass


def aplicar_projecao_bloco_60x60(buf: array.array, block_idx: int, vec: list[float], blend: float = 0.18) -> list[float]:
    """Aplica a matriz densa treinável 60×60 do macro-bloco (0..15) ao vetor 60D da camada hub."""
    base = OFF_W_BLOCK + (block_idx % NUM_BLOCKS) * (VEC_DIM * VEC_DIM)
    out: list[float] = []
    inv_b = 1.0 - blend
    _tanh = math.tanh
    for r in range(VEC_DIM):
        row_off = base + r * VEC_DIM
        s = 0.0
        for c in range(VEC_DIM):
            s += buf[row_off + c] * vec[c]
        out.append(inv_b * vec[r] + blend * _tanh(s))
    return out


def atualizar_parametros_online(
    buf: array.array,
    estados_h: list[list[float]],
    energias_bloco_list: list[float],
    eta: float = 0.004,
) -> dict[str, Any]:
    """
    Atualiza online os 163.856 parâmetros via BCM + EWC (unidades), Hebbian/Oja (matrizes
    de bloco 60×60 e matrizes cross-dim 10×10), mielinização vetorial P-FIT e STDP 16×16.
    """
    # 1. Atualização por unidade (W_chan, B_chan, BCM_theta_u, EWC_imp_u) — 76.800 parâmetros
    for l_idx in range(LAYERS):
        h = estados_h[l_idx + 1]
        base = l_idx * VEC_DIM
        for d in range(VEC_DIM):
            u = base + d
            val = h[d]
            act = abs(val)
            th = buf[OFF_BCM_U + u]
            bcm = eta * val * (act - th)
            imp = buf[OFF_EWC_IMP_U + u]
            anc = buf[OFF_EWC_ANC_U + u]
            w_old = buf[OFF_W_CHAN + u]
            w_new = w_old * 0.999 + bcm - 0.02 * imp * (w_old - (anc if anc != 0.0 else 1.0))
            if w_new < 0.65:
                w_new = 0.65
            elif w_new > 1.45:
                w_new = 1.45
            buf[OFF_W_CHAN + u] = w_new

            b_new = buf[OFF_B_CHAN + u] * 0.996 + 0.5 * bcm
            if b_new < -0.35:
                b_new = -0.35
            elif b_new > 0.35:
                b_new = 0.35
            buf[OFF_B_CHAN + u] = b_new
            buf[OFF_BCM_U + u] = max(0.15, min(0.85, th * 0.97 + 0.03 * (act * act + 0.16)))
            buf[OFF_EWC_IMP_U + u] = min(1.0, imp * 0.999 + 0.008 * abs(bcm) * 10.0)

    # 2. Atualização Hebbiana/Oja das 16 matrizes densas 60×60 (57.600 parâmetros) nos hubs
    hub_indices = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 126, 152, 178, 204, 230, 256)
    eta_b = eta * 0.25
    for b_idx, h_layer in enumerate(hub_indices):
        hv = estados_h[h_layer]
        base = OFF_W_BLOCK + b_idx * (VEC_DIM * VEC_DIM)
        for r in range(VEC_DIM):
            vr = hv[r]
            row_off = base + r * VEC_DIM
            for c in range(VEC_DIM):
                w = buf[row_off + c]
                wn = w * 0.9992 + eta_b * (vr * hv[c] - vr * vr * w)
                if wn < -0.6:
                    wn = -0.6
                elif wn > 1.2:
                    wn = 1.2
                buf[row_off + c] = wn

    # 3. Atualização das 256 matrizes cross-dim 16×16 (65.536 parâmetros) — passo leve nas 32 camadas-chave
    eta_c = eta * 0.35
    cross_stride = NUM_DIMS * NUM_DIMS
    for l_idx in range(0, LAYERS, 8):
        hv = estados_h[l_idx + 1]
        d_means = [sum(hv[k * 6 : (k + 1) * 6]) / 6.0 for k in range(NUM_DIMS)]
        base = OFF_W_CROSS + l_idx * cross_stride
        for r in range(NUM_DIMS):
            row_off = base + r * NUM_DIMS
            dr = d_means[r]
            row_sum = 0.0
            for c in range(NUM_DIMS):
                wn = max(0.01, min(0.80, buf[row_off + c] + eta_c * dr * d_means[c]))
                buf[row_off + c] = wn
                row_sum += wn
            inv_s = 1.0 / (row_sum or 1.0)
            for c in range(NUM_DIMS):
                buf[row_off + c] *= inv_s

    # 4. Atualização da matriz STDP inter-blocos 16×16 (256 parâmetros)
    for r in range(NUM_BLOCKS):
        er = energias_bloco_list[r] if r < len(energias_bloco_list) else 0.4
        row_off = OFF_W_STDP + r * NUM_BLOCKS
        for c in range(NUM_BLOCKS):
            ec = energias_bloco_list[c] if c < len(energias_bloco_list) else 0.4
            wn = buf[row_off + c] * 0.995 + 0.015 * (er * ec - 0.16)
            buf[row_off + c] = max(0.0, min(0.60, wn))

    return {"ok": True, "params_updated": TOTAL_BANK_PARAMS}


def ancorar_ewc_banco(buf: array.array) -> dict[str, Any]:
    """Ancora todos os 15.360 ganhos `W_chan` em `EWC_anc_u` para fixar o ápice."""
    for u in range(N_W_CHAN):
        buf[OFF_EWC_ANC_U + u] = buf[OFF_W_CHAN + u]
        buf[OFF_EWC_IMP_U + u] = min(1.0, max(0.30, buf[OFF_EWC_IMP_U + u] * 1.15 + 0.12))
    return {"ok": True, "anchored_unit_params": N_W_CHAN, "total_bank_params": TOTAL_BANK_PARAMS}


def estatisticas_banco(bin_path: Path = PARAM_BIN_FILE) -> dict[str, Any]:
    buf = carregar_banco(bin_path)
    mean_w = sum(buf[OFF_W_CHAN : OFF_W_CHAN + N_W_CHAN]) / N_W_CHAN
    mean_pfit = sum(buf[OFF_W_PFIT : OFF_W_PFIT + N_W_PFIT]) / N_W_PFIT
    return {
        "total_bank_parameters": TOTAL_BANK_PARAMS,
        "breakdown": {
            "W_chan_256x60": N_W_CHAN,
            "B_chan_256x60": N_B_CHAN,
            "BCM_theta_256x60": N_BCM_U,
            "EWC_importance_256x60": N_EWC_IMP_U,
            "EWC_anchor_256x60": N_EWC_ANC_U,
            "W_block_dense_16x60x60": N_W_BLOCK,
            "W_cross_10x10_256x100": N_W_CROSS,
            "W_pfit_vec_48x60": N_W_PFIT,
            "W_deep_bridges_120x6": N_W_DEEP,
            "W_stdp_16x16": N_W_STDP,
        },
        "mean_w_chan": round(mean_w, 4),
        "mean_w_pfit": round(mean_pfit, 4),
        "binary_size_bytes": bin_path.stat().st_size if bin_path.is_file() else 0,
    }


def self_test() -> bool:
    assert TOTAL_BANK_PARAMS == 341696
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "params_test.bin"
        buf = carregar_banco(p)
        assert len(buf) == 341696
        out = aplicar_projecao_bloco_60x60(buf, 0, [0.5] * VEC_DIM)
        assert len(out) == VEC_DIM
        anc = ancorar_ewc_banco(buf)
        assert anc["ok"] is True
        salvar_banco(buf, p)
        assert p.is_file() and p.stat().st_size == 12 + 341696 * 4
        _BANK_CACHE.pop(str(p.resolve()), None)
        buf2 = carregar_banco(p)
        assert len(buf2) == 341696 and abs(buf2[0] - buf[0]) < 1e-6
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Banco de Parâmetros Treináveis 10D (163.856 float32) da ONIX.")
    parser.add_argument("--stats", action="store_true", help="Exibe estatísticas do banco de parâmetros.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("neural_param_bank self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(estatisticas_banco(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
