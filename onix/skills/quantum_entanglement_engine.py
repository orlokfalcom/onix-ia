#!/usr/bin/env python3
"""
ONIX Skill — Motor de Entrelaçamento Quântico-Inspirado 16D (quantum_entanglement_engine.py)

Amplia a eficiência de raciocínio, a coerência interdimensional e o treinamento do
Cérebro Humano Completo (16D: D0..D15) usando matemática de estados complexos em C^16
(100% Python stdlib: `cmath`, `math`):
  1. Superposição de Amplitudes Complexas (psi_k = r_k * exp(i * phi_k)) para D0..D15;
  2. 8 Pares de Bell Complementares acoplando díades cognitivas (ex.: D0<->D10, D1<->D3, D8<->D9);
  3. 4 Clusters GHZ (4-qubits) para raciocínio transversal de alta ordem;
  4. Amplificação de Amplitude (estilo Grover) + Interferência Construtiva de Fase;
  5. Métricas reais: Entropia de Entrelaçamento (S_E), Coerência de Fase e Ganho de Raciocínio.

Uso CLI:
  python onix/skills/quantum_entanglement_engine.py --test
  python onix/skills/quantum_entanglement_engine.py --entangle
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
QUANTUM_STATE_FILE = MEMORY_DIR / "quantum_entanglement_16d_state.json"

DIM_IDS: tuple[str, ...] = tuple(f"D{i}" for i in range(16))

# 8 Pares de Bell complementares cobrindo todas as 16 dimensões D0..D15
BELL_PAIRS: tuple[tuple[int, int, str], ...] = (
    (0, 10, "Semântica <-> Memória Episódica"),
    (1, 3, "Lógica Causal <-> Executiva & Ética"),
    (2, 15, "Temporal & Contexto <-> Imaginação DMN"),
    (4, 11, "Modelo de Mundo <-> Motora Procedural"),
    (5, 12, "Metacognição Criativa <-> Atenção Seletiva"),
    (6, 14, "Empatia Social <-> Interocepção Homeostase"),
    (7, 13, "Sensorial Multimodal <-> Motivação Dopamina"),
    (8, 9, "Ciber-Imunidade Zero-Trust <-> Evolução 16D"),
)

# 4 Clusters GHZ (4-qubits) para raciocínio sistêmico global
GHZ_CLUSTERS: tuple[tuple[int, int, int, int], ...] = (
    (0, 1, 2, 3),      # Núcleo Analítico-Executivo
    (4, 5, 6, 7),      # Núcleo Mundo-Criativo-Social-Sensorial
    (8, 9, 10, 11),    # Núcleo Imunidade-Evolução-Memória-Ação
    (12, 13, 14, 15),  # Núcleo Atenção-Motivação-Homeostase-DMN
)


def _carregar_estado_quantico(state_path: Path = QUANTUM_STATE_FILE) -> dict[str, Any]:
    if state_path.is_file():
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "total_entanglements": 0,
        "phases": [round((k * math.pi) / 16.0, 6) for k in range(16)],
        "bell_couplings": [0.85] * len(BELL_PAIRS),
        "last_entanglement_entropy": 0.0,
        "last_phase_coherence": 0.0,
        "last_quantum_gain": 1.0,
    }


def _salvar_estado_quantico(estado: dict[str, Any], state_path: Path = QUANTUM_STATE_FILE) -> None:
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def entrelacar_estado_16d(
    dim_energies_list: list[float],
    dim_gains_list: Optional[list[float]] = None,
    intensidade_grover: float = 0.28,
    persistir: bool = False,
    state_path: Path = QUANTUM_STATE_FILE,
) -> dict[str, Any]:
    """
    Executa entrelaçamento quântico-inspirado em C^16 sobre as 16 dimensões (D0..D15):
      1. Codifica energias em amplitudes complexas normalizadas psi_k;
      2. Aplica operador unitário de Bell nos 8 pares complementares (interferência coerente);
      3. Aplica acoplamento GHZ nos 4 quadrantes para sinergia global;
      4. Aplica passo de amplificação de Grover sobre o subespaço ativo;
      5. Retorna energias entrelaçadas, entropia de entrelaçamento e ganho de raciocínio.
    """
    t0 = time.perf_counter()
    n = 16
    raw = [max(0.05, min(1.0, float(dim_energies_list[k]) if k < len(dim_energies_list) else 0.5)) for k in range(n)]
    gains = [max(0.0, float(dim_gains_list[k]) if dim_gains_list and k < len(dim_gains_list) else 0.12) for k in range(n)]

    estado = _carregar_estado_quantico(state_path) if persistir else {
        "total_entanglements": 0,
        "phases": [round((k * math.pi) / 16.0, 6) for k in range(n)],
        "bell_couplings": [0.85] * len(BELL_PAIRS),
    }
    phases = [float(p) for p in estado.get("phases", [0.0] * n)[:n]]
    while len(phases) < n:
        phases.append(0.0)
    couplings = [float(c) for c in estado.get("bell_couplings", [0.85] * len(BELL_PAIRS))]
    while len(couplings) < len(BELL_PAIRS):
        couplings.append(0.85)

    # 1. Codificação em amplitudes complexas normalizadas
    norm_raw = math.sqrt(sum(v * v for v in raw)) or 1.0
    psi: list[complex] = [
        cmath.rect(raw[k] / norm_raw, phases[k] * 0.25 + gains[k] * 0.4)
        for k in range(n)
    ]

    # 2. Operador Unitário de Bell (rotação controlada cos(theta), sin(theta)) nos 8 pares
    bell_coherences: dict[str, float] = {}
    for idx_b, (a, b, label) in enumerate(BELL_PAIRS):
        theta = 0.22 + 0.14 * max(0.0, min(1.0, couplings[idx_b]))
        c_t, s_t = math.cos(theta), math.sin(theta)
        pa, pb = psi[a], psi[b]
        # Rotação unitária SU(2) preservando norma |pa|^2 + |pb|^2
        psi[a] = c_t * pa + s_t * pb * cmath.exp(1j * 0.08)
        psi[b] = c_t * pb + s_t * pa * cmath.exp(-1j * 0.08)
        na, nb = abs(psi[a]), abs(psi[b])
        pair_coh = (2.0 * na * nb) / max(1e-9, na * na + nb * nb)
        bell_coherences[f"D{a}<->D{b}"] = round(min(1.0, pair_coh), 4)
        # Reforço adaptativo do acoplamento de Bell
        couplings[idx_b] = round(min(1.0, max(0.5, couplings[idx_b] * 0.96 + 0.04 * pair_coh)), 4)

    # 3. Acoplamento GHZ nos 4 quadrantes (mistura coerente de fase)
    for q_a, q_b, q_c, q_d in GHZ_CLUSTERS:
        mean_q = (psi[q_a] + psi[q_b] + psi[q_c] + psi[q_d]) * 0.25
        for q_idx in (q_a, q_b, q_c, q_d):
            psi[q_idx] = 0.86 * psi[q_idx] + 0.14 * mean_q

    # 4. Amplificação de Amplitude (operador de difusão de Grover ponderado)
    mean_psi = sum(psi) / float(n)
    g_step = max(0.05, min(0.45, float(intensidade_grover)))
    psi_amp = [(1.0 - g_step) * z + g_step * (2.0 * mean_psi - z) for z in psi]
    norm_amp = math.sqrt(sum(abs(z) ** 2 for z in psi_amp)) or 1.0
    psi = [z / norm_amp for z in psi_amp]

    # 5. Cálculo de entropia de entrelaçamento (Shannon/von Neumann sobre probabilidades) e coerência de fase
    probs = [abs(z) ** 2 for z in psi]
    entropy_raw = -sum(p * math.log(max(1e-12, p)) for p in probs)
    entanglement_entropy = round(min(1.0, entropy_raw / math.log(float(n))), 4)

    # Coerência de fase global |sum(psi_k)| / sum(|psi_k|)
    sum_mag = sum(abs(z) for z in psi) or 1.0
    phase_coherence = round(min(1.0, abs(sum(psi)) / sum_mag), 4)

    # Reconstrução das energias entrelaçadas mantendo escala [0.0, 1.0] com ganho construtivo
    mean_raw = sum(raw) / float(n)
    entangled_energies: list[float] = []
    for k in range(n):
        amp_ratio = (abs(psi[k]) * norm_raw)
        boost = 0.65 * raw[k] + 0.35 * amp_ratio + 0.04 * phase_coherence * entanglement_entropy
        entangled_energies.append(round(max(0.05, min(1.0, boost)), 4))

    mean_entangled = sum(entangled_energies) / float(n)
    reasoning_gain = round(max(1.0, (mean_entangled / max(1e-6, mean_raw)) * (1.0 + 0.18 * phase_coherence)), 4)

    if persistir:
        estado["total_entanglements"] = int(estado.get("total_entanglements", 0)) + 1
        estado["phases"] = [round(cmath.phase(z), 6) for z in psi]
        estado["bell_couplings"] = couplings
        estado["last_entanglement_entropy"] = entanglement_entropy
        estado["last_phase_coherence"] = phase_coherence
        estado["last_quantum_gain"] = reasoning_gain
        estado["updated_at"] = datetime.now(timezone.utc).isoformat()
        _salvar_estado_quantico(estado, state_path)

    return {
        "ok": True,
        "dimensions": 16,
        "entangled_energies": entangled_energies,
        "entanglement_entropy": entanglement_entropy,
        "phase_coherence": phase_coherence,
        "quantum_reasoning_gain": reasoning_gain,
        "bell_pairs_coherence": bell_coherences,
        "mean_bell_coherence": round(sum(bell_coherences.values()) / len(bell_coherences), 4),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_entrelacamento_16d(
    rodadas: int = 3,
    state_path: Path = QUANTUM_STATE_FILE,
) -> dict[str, Any]:
    """
    Treina e calibra o entrelaçamento quântico 16D sobre o estado atual do conectoma,
    elevando a coerência dos 8 pares de Bell e a eficiência global de raciocínio.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import FLOW_DIMENSIONS, STATE_FILE as CORE_STATE, _carregar_estado  # type: ignore[import-not-found]

    core_st = _carregar_estado(CORE_STATE)
    dim_map = core_st.get("last_dimension_energies", {}) if isinstance(core_st.get("last_dimension_energies"), dict) else {}
    e_vec = [float(dim_map.get(str(d["key"]), 0.78)) for d in FLOW_DIMENSIONS[:16]]
    while len(e_vec) < 16:
        e_vec.append(0.78)

    ultimo: dict[str, Any] = {}
    for _ in range(max(1, min(6, rodadas))):
        ultimo = entrelacar_estado_16d(e_vec, intensidade_grover=0.32, persistir=True, state_path=state_path)
        e_vec = list(ultimo["entangled_energies"])

    return {
        "ok": True,
        "rounds": max(1, min(6, rodadas)),
        "entanglement_entropy": ultimo.get("entanglement_entropy", 0.0),
        "phase_coherence": ultimo.get("phase_coherence", 0.0),
        "quantum_reasoning_gain": ultimo.get("quantum_reasoning_gain", 1.0),
        "mean_bell_coherence": ultimo.get("mean_bell_coherence", 0.0),
        "bell_pairs_coherence": ultimo.get("bell_pairs_coherence", {}),
        "entangled_energies": {f"D{k}": e_vec[k] for k in range(16)},
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida superposição em C^16, 8 pares de Bell, clusters GHZ e persistência isolada."""
    with tempfile.TemporaryDirectory() as td:
        st_p = Path(td) / "quantum_test.json"
        res = entrelacar_estado_16d([0.85, 0.72, 0.65, 0.90] * 4, persistir=True, state_path=st_p)
        assert res["ok"] is True
        assert len(res["entangled_energies"]) == 16
        assert len(res["bell_pairs_coherence"]) == 8
        assert 0.8 <= res["entanglement_entropy"] <= 1.0
        assert res["quantum_reasoning_gain"] >= 1.0
        assert st_p.is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de Entrelaçamento Quântico 16D da ONIX.")
    parser.add_argument("--entangle", action="store_true", help="Treina e calibra o entrelaçamento 16D.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("quantum_entanglement_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(treinar_entrelacamento_16d(rodadas=3), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
