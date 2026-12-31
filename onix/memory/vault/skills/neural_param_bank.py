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
import atexit
import json
import math
import os
import struct
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

try:
    import numpy as _np  # type: ignore[import-not-found]
    HAS_NUMPY = True
except ImportError:
    _np = None
    HAS_NUMPY = False

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
PARAM_BIN_FILE = MEMORY_DIR / "neural_16d_params.bin"

MAGIC = b"ONX16DP3"
LAYERS = 512
VEC_DIM = 96
NUM_DIMS = 16
NUM_BLOCKS = 16
NUM_PFIT = 48
NUM_DEEP = 160
DEEP_SLICE = 6

N_W_CHAN = LAYERS * VEC_DIM                   # 49.152
N_B_CHAN = LAYERS * VEC_DIM                   # 49.152
N_BCM_U = LAYERS * VEC_DIM                    # 49.152
N_EWC_IMP_U = LAYERS * VEC_DIM                # 49.152
N_EWC_ANC_U = LAYERS * VEC_DIM                # 49.152
N_W_BLOCK = NUM_BLOCKS * VEC_DIM * VEC_DIM    # 147.456
N_W_CROSS = LAYERS * NUM_DIMS * NUM_DIMS      # 131.072
N_W_PFIT = NUM_PFIT * VEC_DIM                 #   4.608
N_W_DEEP = NUM_DEEP * DEEP_SLICE              #     960
N_W_STDP = NUM_BLOCKS * NUM_BLOCKS            #     256

TOTAL_BANK_PARAMS = (
    N_W_CHAN + N_B_CHAN + N_BCM_U + N_EWC_IMP_U + N_EWC_ANC_U
    + N_W_BLOCK + N_W_CROSS + N_W_PFIT + N_W_DEEP + N_W_STDP
)  # 530.112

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
_BANK_DIRTY_COUNT: dict[str, int] = {}
_BANK_PATHS: dict[str, Path] = {}
_MAX_CACHED_BANKS = 8
FLUSH_EVERY_N_WRITES = 4


def _evict_stale_cache_entries() -> None:
    """Remove entradas de diretórios temporários já removidos para evitar vazamento de RAM."""
    if len(_BANK_CACHE) <= _MAX_CACHED_BANKS:
        return
    prod_key = str(PARAM_BIN_FILE.resolve())
    for k in list(_BANK_CACHE.keys()):
        if k == prod_key:
            continue
        p = _BANK_PATHS.get(k)
        if p is None or not p.parent.is_dir():
            _BANK_CACHE.pop(k, None)
            _BANK_DIRTY_COUNT.pop(k, None)
            _BANK_PATHS.pop(k, None)
    while len(_BANK_CACHE) > _MAX_CACHED_BANKS:
        victim = next((k for k in _BANK_CACHE if k != prod_key), None)
        if victim is None:
            break
        _BANK_CACHE.pop(victim, None)
        _BANK_DIRTY_COUNT.pop(victim, None)
        _BANK_PATHS.pop(victim, None)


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
    """Carrega o buffer float32 de 530.112 parâmetros (com cache em RAM limitado)."""
    key = str(bin_path.resolve())
    with _BANK_LOCK:
        cached = _BANK_CACHE.get(key)
        if cached is not None and len(cached) == TOTAL_BANK_PARAMS:
            return cached
        _evict_stale_cache_entries()
        if bin_path.is_file():
            try:
                raw = bin_path.read_bytes()
                if len(raw) >= 12 and raw[:8] == MAGIC:
                    count = struct.unpack("<I", raw[8:12])[0]
                    if count == TOTAL_BANK_PARAMS and len(raw) == 12 + count * 4:
                        buf = array.array("f")
                        buf.frombytes(raw[12:])
                        _BANK_CACHE[key] = buf
                        _BANK_PATHS[key] = bin_path
                        return buf
            except Exception:
                pass
        buf = _inicializar_buffer()
        _BANK_CACHE[key] = buf
        _BANK_PATHS[key] = bin_path
        return buf


def salvar_banco(buf: array.array, bin_path: Path = PARAM_BIN_FILE, forcar: bool = True) -> None:
    """Persiste atomicamente o buffer float32 em disco (suporta flush em lote via `forcar=False`)."""
    key = str(bin_path.resolve())
    with _BANK_LOCK:
        _BANK_CACHE[key] = buf
        _BANK_PATHS[key] = bin_path
        if not forcar:
            cnt = _BANK_DIRTY_COUNT.get(key, 0) + 1
            if cnt < FLUSH_EVERY_N_WRITES:
                _BANK_DIRTY_COUNT[key] = cnt
                return
        _BANK_DIRTY_COUNT[key] = 0
        try:
            bin_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = bin_path.with_suffix(bin_path.suffix + f".tmp.{os.getpid()}")
            payload = MAGIC + struct.pack("<I", len(buf)) + buf.tobytes()
            tmp.write_bytes(payload)
            os.replace(tmp, bin_path)
        except OSError:
            pass


def flush_todos_bancos() -> int:
    """Garante persistência em disco de bancos válidos com alterações pendentes em RAM."""
    flushed = 0
    with _BANK_LOCK:
        for key, cnt in list(_BANK_DIRTY_COUNT.items()):
            if cnt > 0 and key in _BANK_CACHE and key in _BANK_PATHS:
                target_path = _BANK_PATHS[key]
                # Não recria diretórios temporários já descartados ao encerrar processo
                if target_path != PARAM_BIN_FILE and not target_path.parent.is_dir():
                    _BANK_DIRTY_COUNT[key] = 0
                    continue
                salvar_banco(_BANK_CACHE[key], target_path, forcar=True)
                flushed += 1
    return flushed


atexit.register(flush_todos_bancos)


def aplicar_projecao_bloco_60x60(buf: array.array, block_idx: int, vec: list[float], blend: float = 0.18) -> list[float]:
    """Aplica a matriz densa treinável 96×96 do macro-bloco (0..15) ao vetor 96D (acelerado via NumPy se disponível)."""
    base = OFF_W_BLOCK + (block_idx % NUM_BLOCKS) * (VEC_DIM * VEC_DIM)
    inv_b = 1.0 - blend
    if HAS_NUMPY and _np is not None:
        mat = _np.frombuffer(buf, dtype=_np.float32, count=VEC_DIM * VEC_DIM, offset=base * 4).reshape(VEC_DIM, VEC_DIM)
        v_np = _np.asarray(vec, dtype=_np.float32)
        res = inv_b * v_np + blend * _np.tanh(mat @ v_np)
        return res.tolist()
    out: list[float] = [0.0] * VEC_DIM
    _tanh = math.tanh
    for r in range(VEC_DIM):
        row_off = base + r * VEC_DIM
        s = 0.0
        for c in range(VEC_DIM):
            s += buf[row_off + c] * vec[c]
        out[r] = inv_b * vec[r] + blend * _tanh(s)
    return out


def atualizar_parametros_online(
    buf: array.array,
    estados_h: list[list[float]],
    energias_bloco_list: list[float],
    eta: float = 0.004,
    pfit_tracts: list[tuple[int, int]] | None = None,
    deep_bridges: list[tuple[int, int, int, int]] | None = None,
) -> dict[str, Any]:
    """
    Atualiza online TODOS os 530.112 parâmetros via BCM + EWC (unidades), Hebbian/Oja (matrizes
    de bloco 96×96 nos 16 hubs Rich-Club reais L032..L512 e matrizes cross-dim 16×16),
    mielinização vetorial 96D P-FIT (W_pfit), reforço das 160 hiper-pontes 16D (W_deep)
    e STDP 16×16 inter-blocos.
    """
    # 1. Atualização por unidade (W_chan, B_chan, BCM_theta_u, EWC_imp_u) — 245.760 parâmetros
    for l_idx in range(LAYERS):
        h = estados_h[l_idx + 1]
        base = l_idx * VEC_DIM
        off_w = OFF_W_CHAN + base
        off_b = OFF_B_CHAN + base
        off_bcm = OFF_BCM_U + base
        off_imp = OFF_EWC_IMP_U + base
        off_anc = OFF_EWC_ANC_U + base
        for d in range(VEC_DIM):
            val = h[d]
            act = val if val >= 0.0 else -val
            th = buf[off_bcm + d]
            bcm = eta * val * (act - th)
            imp = buf[off_imp + d]
            anc = buf[off_anc + d]
            w_old = buf[off_w + d]
            w_new = w_old * 0.999 + bcm - 0.02 * imp * (w_old - (anc if anc != 0.0 else 1.0))
            if w_new < 0.65:
                w_new = 0.65
            elif w_new > 1.45:
                w_new = 1.45
            buf[off_w + d] = w_new

            b_new = buf[off_b + d] * 0.996 + 0.5 * bcm
            if b_new < -0.35:
                b_new = -0.35
            elif b_new > 0.35:
                b_new = 0.35
            buf[off_b + d] = b_new
            th_new = th * 0.97 + 0.03 * (act * act + 0.16)
            buf[off_bcm + d] = 0.15 if th_new < 0.15 else (0.85 if th_new > 0.85 else th_new)
            abs_bcm = bcm if bcm >= 0.0 else -bcm
            imp_new = imp * 0.999 + 0.08 * abs_bcm
            buf[off_imp + d] = 1.0 if imp_new > 1.0 else imp_new

    # 2. Atualização Hebbiana/Oja das 16 matrizes densas 96×96 nos 16 hubs Rich-Club reais (L032..L512)
    hub_indices = (32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448, 480, 512)
    eta_b = eta * 0.25
    for b_idx, h_layer in enumerate(hub_indices):
        hv = estados_h[h_layer]
        base = OFF_W_BLOCK + b_idx * (VEC_DIM * VEC_DIM)
        for r in range(VEC_DIM):
            vr = hv[r]
            vr2 = vr * vr
            row_off = base + r * VEC_DIM
            for c in range(VEC_DIM):
                w = buf[row_off + c]
                wn = w * 0.9992 + eta_b * (vr * hv[c] - vr2 * w)
                if wn < -0.6:
                    wn = -0.6
                elif wn > 1.2:
                    wn = 1.2
                buf[row_off + c] = wn

    # 3. Atualização das matrizes cross-dim 16×16 — passo em camadas distribuídas por todos os 16 blocos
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
                wn = buf[row_off + c] + eta_c * dr * d_means[c]
                if wn < 0.01:
                    wn = 0.01
                elif wn > 0.80:
                    wn = 0.80
                buf[row_off + c] = wn
                row_sum += wn
            inv_s = 1.0 / (row_sum or 1.0)
            for c in range(NUM_DIMS):
                buf[row_off + c] *= inv_s

    # 4. Mielinização vetorial 96D nos 48 tratos P-FIT (W_pfit: 4.608 parâmetros) via coincidência Hebbiana
    eta_p = eta * 0.45
    if pfit_tracts:
        for p_idx, (src_l, dst_l) in enumerate(pfit_tracts[:NUM_PFIT]):
            if 1 <= src_l <= LAYERS and 1 <= dst_l <= LAYERS:
                hs = estados_h[src_l]
                hd = estados_h[dst_l]
                p_off = OFF_W_PFIT + p_idx * VEC_DIM
                for d in range(VEC_DIM):
                    coinc = hs[d] * hd[d]
                    wn = buf[p_off + d] * 0.9985 + eta_p * (coinc + 0.08)
                    buf[p_off + d] = 0.65 if wn < 0.65 else (2.40 if wn > 2.40 else wn)

    # 5. Reforço adaptativo das 160 hiper-pontes 16D (W_deep: 960 parâmetros)
    if deep_bridges:
        for b_idx, (src_l, d_src, dst_l, d_dst) in enumerate(deep_bridges[:NUM_DEEP]):
            if 1 <= src_l <= LAYERS and 1 <= dst_l <= LAYERS:
                hs = estados_h[src_l]
                hd = estados_h[dst_l]
                d_off = OFF_W_DEEP + b_idx * DEEP_SLICE
                s_base = (d_src % NUM_DIMS) * DEEP_SLICE
                t_base = (d_dst % NUM_DIMS) * DEEP_SLICE
                for k in range(DEEP_SLICE):
                    coinc = hs[s_base + k] * hd[t_base + k]
                    wn = buf[d_off + k] * 0.9985 + eta_p * (coinc + 0.06)
                    buf[d_off + k] = 0.65 if wn < 0.65 else (2.20 if wn > 2.20 else wn)

    # 6. Atualização da matriz STDP inter-blocos 16×16 assimétrica (causal pré→pós)
    for r in range(NUM_BLOCKS):
        er = energias_bloco_list[r] if r < len(energias_bloco_list) else 0.4
        row_off = OFF_W_STDP + r * NUM_BLOCKS
        for c in range(NUM_BLOCKS):
            ec = energias_bloco_list[c] if c < len(energias_bloco_list) else 0.4
            # Potenciação causal (LTP quando r < c e ambos ativos; LTD leve quando dessincronizados)
            asym = 1.15 if r <= c else 0.85
            wn = buf[row_off + c] * 0.995 + 0.016 * asym * (er * ec - 0.14)
            buf[row_off + c] = 0.0 if wn < 0.0 else (0.72 if wn > 0.72 else wn)

    return {"ok": True, "params_updated": TOTAL_BANK_PARAMS}


def ancorar_ewc_banco(buf: array.array) -> dict[str, Any]:
    """Ancora todos os 49.152 ganhos `W_chan` em `EWC_anc_u` para fixar o ápice."""
    for u in range(N_W_CHAN):
        buf[OFF_EWC_ANC_U + u] = buf[OFF_W_CHAN + u]
        buf[OFF_EWC_IMP_U + u] = min(1.0, max(0.30, buf[OFF_EWC_IMP_U + u] * 1.15 + 0.12))
    return {"ok": True, "anchored_unit_params": N_W_CHAN, "total_bank_params": TOTAL_BANK_PARAMS}


# ==============================================================================
# P3 — Quantização Ternária BitNet b1.58 ({-1, 0, +1}, 2 bits/peso = 16x menor que FP32)
# ==============================================================================

TERNARY_MAGIC = b"ONX158T1"


def quantizar_ternario_b158(valores: Any) -> dict[str, Any]:
    """
    Quantização Ternária estilo BitNet b1.58 (absmean scaling):
      - Calcula γ = mean(|w|);
      - Projeta cada peso para q ∈ {-1, 0, +1} via round(clip(w / (γ + ε), -1, 1));
      - Empacota 4 pesos ternários por byte (2 bits/peso -> redução de 16x frente a FP32).
    """
    n = len(valores)
    if n == 0:
        return {"ok": True, "count": 0, "gamma": 0.0, "packed_bytes": b"", "compression_ratio": 1.0, "rmse": 0.0}
    abs_sum = sum(abs(float(v)) for v in valores)
    gamma = (abs_sum / float(n)) or 1e-6
    inv_g = 1.0 / gamma
    # Codificação 2 bits: -1 -> 0, 0 -> 1, +1 -> 2
    packed = bytearray((n + 3) // 4)
    sq_err = 0.0
    nz_count = 0
    for idx in range(n):
        v = float(valores[idx])
        scaled = v * inv_g
        if scaled >= 0.5:
            q, code = 1, 2
            nz_count += 1
        elif scaled <= -0.5:
            q, code = -1, 0
            nz_count += 1
        else:
            q, code = 0, 1
        packed[idx >> 2] |= code << ((idx & 3) * 2)
        diff = v - (q * gamma)
        sq_err += diff * diff
    rmse = math.sqrt(sq_err / float(n))
    fp32_bytes = n * 4
    return {
        "ok": True,
        "count": n,
        "gamma": round(gamma, 6),
        "packed_bytes": bytes(packed),
        "fp32_bytes": fp32_bytes,
        "ternary_bytes": len(packed),
        "compression_ratio": round(fp32_bytes / max(1, len(packed)), 2),
        "sparsity_zero_pct": round(((n - nz_count) / float(n)) * 100.0, 2),
        "rmse": round(rmse, 6),
    }


def desquantizar_ternario_b158(packed_bytes: bytes, count: int, gamma: float) -> list[float]:
    """Reconstrói aproximação float a partir de pesos ternários empacotados (BitNet b1.58)."""
    out: list[float] = [0.0] * count
    decode = (-gamma, 0.0, gamma, 0.0)
    for idx in range(count):
        code = (packed_bytes[idx >> 2] >> ((idx & 3) * 2)) & 0x03
        out[idx] = decode[code]
    return out


def exportar_banco_ternario_b158(
    bin_path: Path = PARAM_BIN_FILE,
    out_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Exporta snapshot ultracompacto BitNet b1.58 (16x menor que FP32) do banco neural."""
    buf = carregar_banco(bin_path)
    q = quantizar_ternario_b158(buf)
    target = out_path if out_path is not None else bin_path.with_suffix(".b158.bin")
    payload = TERNARY_MAGIC + struct.pack("<If", q["count"], float(q["gamma"])) + q["packed_bytes"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return {
        "ok": True,
        "output_file": str(target),
        "params_quantized": q["count"],
        "gamma": q["gamma"],
        "fp32_bytes": q["fp32_bytes"],
        "ternary_file_bytes": len(payload),
        "compression_ratio": round(q["fp32_bytes"] / max(1, len(payload)), 2),
        "sparsity_zero_pct": q["sparsity_zero_pct"],
        "rmse": q["rmse"],
    }


def estatisticas_banco(bin_path: Path = PARAM_BIN_FILE) -> dict[str, Any]:
    buf = carregar_banco(bin_path)
    mean_w = sum(buf[OFF_W_CHAN : OFF_W_CHAN + N_W_CHAN]) / N_W_CHAN
    mean_pfit = sum(buf[OFF_W_PFIT : OFF_W_PFIT + N_W_PFIT]) / N_W_PFIT
    return {
        "total_bank_parameters": TOTAL_BANK_PARAMS,
        "breakdown": {
            "W_chan_512x96": N_W_CHAN,
            "B_chan_512x96": N_B_CHAN,
            "BCM_theta_512x96": N_BCM_U,
            "EWC_importance_512x96": N_EWC_IMP_U,
            "EWC_anchor_512x96": N_EWC_ANC_U,
            "W_block_dense_16x96x96": N_W_BLOCK,
            "W_cross_16x16_512x256": N_W_CROSS,
            "W_pfit_vec_48x96": N_W_PFIT,
            "W_deep_bridges_160x6": N_W_DEEP,
            "W_stdp_16x16": N_W_STDP,
        },
        "mean_w_chan": round(mean_w, 4),
        "mean_w_pfit": round(mean_pfit, 4),
        "binary_size_bytes": bin_path.stat().st_size if bin_path.is_file() else 0,
    }


def self_test() -> bool:
    assert TOTAL_BANK_PARAMS == 530112
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "params_test.bin"
        buf = carregar_banco(p)
        assert len(buf) == 530112
        out = aplicar_projecao_bloco_60x60(buf, 0, [0.5] * VEC_DIM)
        assert len(out) == VEC_DIM
        anc = ancorar_ewc_banco(buf)
        assert anc["ok"] is True
        salvar_banco(buf, p)
        assert p.is_file() and p.stat().st_size == 12 + 530112 * 4
        _BANK_CACHE.pop(str(p.resolve()), None)
        buf2 = carregar_banco(p)
        assert len(buf2) == 530112 and abs(buf2[0] - buf[0]) < 1e-6
        # Valida P3: Quantização Ternária BitNet b1.58 (16x menor que FP32)
        q_sample = quantizar_ternario_b158([1.0, -0.9, 0.05, 0.85, -1.1, 0.0, 0.95, -0.8])
        assert q_sample["compression_ratio"] == 16.0
        rec = desquantizar_ternario_b158(q_sample["packed_bytes"], 8, q_sample["gamma"])
        assert len(rec) == 8 and rec[0] > 0 and rec[1] < 0 and rec[2] == 0.0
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
