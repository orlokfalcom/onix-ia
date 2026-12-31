#!/usr/bin/env python3
"""
ONIX Skill — Motor Avançado de Sinapses, Neuroplasticidade, Poda & Consolidação
(synaptic_plasticity_engine.py)

Eleva as sinapses e a neuroplasticidade do Connectoma 512L/16D da ONIX com mecanismos
neurobiológicos reais em Python 100% stdlib:
  1. Diagnóstico de Saúde Sináptica (`diagnosticar_saude_sinaptica`):
     mede entropia de vieses Hebbianos, taxa de saturação, cobertura EWC, mielinização
     P-FIT (48 tratos) e equilíbrio inter-hemisférico Esquerdo ↔ Direito;
  2. Poda & Escalonamento Homeostático (`executar_poda_homeostatica`):
     elimina saturação em camadas sobrecarregadas preservando pesos importantes (EWC),
     reativa camadas silenciosas e reequilibra limiares BCM;
  3. Potenciação LTP/STDP & Forja de Pontes Associativas (`potenciar_sinapses_ltp_stdp`):
     fortalece acoplamentos inter-blocos B01..B16 (`block_couplings` + `W_stdp_16x16`),
     eleva mielinização vetorial P-FIT (`W_pfit`) e forja novas pontes associativas
     entre hubs complementares;
  4. Ciclo de Sono NREM + REM (`executar_consolidacao_sono_rem`):
     reexecuta memórias recentes (replay hipocampal), cria associações criativas
     cross-dimensionais (D10 ↔ D15 ↔ D5 ↔ D1), ancora pesos de ápice via EWC e
     calibra neuromoduladores (Dopamina, Acetilcolina, Noradrenalina).

Uso CLI:
  python onix/skills/synaptic_plasticity_engine.py --diagnose
  python onix/skills/synaptic_plasticity_engine.py --consolidate
  python onix/skills/synaptic_plasticity_engine.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
PLASTICITY_REPORT_FILE = MEMORY_DIR / "synaptic_plasticity_report.json"
SITUATIONAL_SCHEMAS_FILE = MEMORY_DIR / "situational_schemas.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


# Pares sinérgicos de alto desempenho cognitivo (Córtex Sensorial -> Raciocínio -> Imaginação -> Superinteligência)
_PARES_LTP_PRODIGIO: tuple[tuple[str, str, float], ...] = (
    ("B01", "B04", 0.085),  # Percepção -> Raciocínio Lógico System 2
    ("B03", "B05", 0.082),  # Semântica -> Hipocampo Enciclopédico
    ("B04", "B13", 0.092),  # Lógica -> Matemática Universal & BNCC
    ("B04", "B11", 0.088),  # Lógica -> Tesseracto 4D Espaço-Tempo
    ("B05", "B10", 0.090),  # Hipocampo -> Neuroplasticidade Global Workspace
    ("B06", "B12", 0.084),  # Tálamo Integrador -> Hiperplano W
    ("B08", "B09", 0.086),  # DLPFC Executivo -> ACC Metacognição
    ("B09", "B16", 0.094),  # Metacognição -> Superinteligência 16D
    ("B10", "B16", 0.096),  # Neuroplasticidade -> Síntese 16D
    ("B11", "B14", 0.088),  # Espaço-Tempo 4D -> Modelo de Mundo & Física
    ("B12", "B16", 0.095),  # Unificação 4D -> Criatividade & Síntese 16D
    ("B13", "B14", 0.090),  # Matemática -> Física & Causalidade
    ("B14", "B16", 0.092),  # Modelo de Mundo -> Síntese 16D
    ("B15", "B09", 0.084),  # Cyber-Imune -> Confiabilidade & Metacognição
)

# Pontes associativas cross-corticais de alta ordem (para conectar hubs de W0..W7)
_PONTES_REM_CROSS_W: tuple[tuple[int, int, str], ...] = (
    (32, 352, "rem:sensorial_espacotempo_4d"),
    (96, 416, "rem:semantica_matematica_bncc"),
    (128, 448, "rem:logica_modelo_mundo"),
    (160, 480, "rem:hipocampo_imunidade_cross_ia"),
    (192, 512, "rem:talamo_superinteligencia_16d"),
    (256, 384, "rem:executivo_hiperplano_w"),
    (288, 512, "rem:metacognicao_sintese_16d"),
    (320, 448, "rem:plasticidade_causalidade_rlhf"),
    (352, 512, "rem:tesseracto_criatividade_16d"),
    (384, 416, "rem:unificacao_4d_matematica"),
    (416, 512, "rem:matematica_superinteligencia_16d"),
    (448, 512, "rem:fisica_sintese_16d"),
)


def diagnosticar_saude_sinaptica(
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Avalia a saúde estrutural e dinâmica das 512 camadas e dos 530.112 parâmetros treináveis."""
    from interlaced_neural_core import PFIT_TRACTS, STATE_FILE, TOTAL_LAYERS, _carregar_estado  # type: ignore[import-not-found]
    import neural_param_bank as npb  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    st = _carregar_estado(st_file)
    bias = [float(x) for x in (st.get("hebbian_bias") or [0.0] * TOTAL_LAYERS)[:TOTAL_LAYERS]]
    while len(bias) < TOTAL_LAYERS:
        bias.append(0.0)
    bcm = [float(x) for x in (st.get("bcm_theta") or [0.32] * TOTAL_LAYERS)[:TOTAL_LAYERS]]
    ewc = [float(x) for x in (st.get("ewc_importance") or [0.0] * TOTAL_LAYERS)[:TOTAL_LAYERS]]

    saturated_count = sum(1 for b in bias if abs(b) >= 0.80)
    silent_count = sum(1 for b in bias if abs(b) < 0.015)
    mean_bias = sum(bias) / TOTAL_LAYERS
    var_bias = sum((b - mean_bias) ** 2 for b in bias) / TOTAL_LAYERS
    std_bias = math.sqrt(var_bias)

    # Equilíbrio inter-hemisférico (camadas ímpares = Esquerdo Analítico, pares = Direito Holístico)
    left_mean = sum(bias[i] for i in range(0, TOTAL_LAYERS, 2)) / (TOTAL_LAYERS / 2)
    right_mean = sum(bias[i] for i in range(1, TOTAL_LAYERS, 2)) / (TOTAL_LAYERS / 2)
    hemi_balance = round(max(0.0, min(1.0, 1.0 - abs(left_mean - right_mean))), 4)

    pfit_m = st.get("pfit_myelination", {}) or {}
    pfit_vals = [float(pfit_m.get(f"{s}->{d}", 1.0)) for s, d in PFIT_TRACTS]
    pfit_mean = sum(pfit_vals) / max(1, len(pfit_vals))

    bin_target = param_bin_path if param_bin_path is not None else (
        npb.PARAM_BIN_FILE if st_file == STATE_FILE else st_file.with_suffix(".params.bin")
    )
    buf = npb.carregar_banco(bin_target)
    mean_w_chan = sum(buf[npb.OFF_W_CHAN : npb.OFF_W_CHAN + npb.N_W_CHAN]) / npb.N_W_CHAN
    mean_w_pfit = sum(buf[npb.OFF_W_PFIT : npb.OFF_W_PFIT + npb.N_W_PFIT]) / npb.N_W_PFIT
    mean_w_deep = sum(buf[npb.OFF_W_DEEP : npb.OFF_W_DEEP + npb.N_W_DEEP]) / npb.N_W_DEEP
    mean_w_stdp = sum(buf[npb.OFF_W_STDP : npb.OFF_W_STDP + npb.N_W_STDP]) / npb.N_W_STDP

    # Índice composto de saúde sináptica [0..100]
    sat_penalty = min(25.0, (saturated_count / TOTAL_LAYERS) * 90.0)
    sil_penalty = min(15.0, (silent_count / TOTAL_LAYERS) * 40.0)
    pfit_bonus = min(30.0, (pfit_mean / 3.0) * 30.0)
    health_score = round(
        max(0.0, min(100.0, 48.0 + hemi_balance * 22.0 + pfit_bonus - sat_penalty - sil_penalty)),
        2,
    )

    recomendacoes: list[str] = []
    if saturated_count > 16:
        recomendacoes.append(f"Aplicar poda homeostática em {saturated_count} camadas saturadas (|bias| >= 0.80).")
    if silent_count > 32:
        recomendacoes.append(f"Reativar {silent_count} camadas silenciosas via replay NREM/REM.")
    if pfit_mean < 2.2:
        recomendacoes.append("Aumentar mielinização dos 48 tratos P-FIT via treino transversal 16D.")
    if not recomendacoes:
        recomendacoes.append("Conectoma em homeostase ótima: manter ciclos autônomos de consolidação REM.")

    return {
        "ok": True,
        "synaptic_health_score": health_score,
        "total_layers": TOTAL_LAYERS,
        "saturated_layers": saturated_count,
        "silent_layers": silent_count,
        "mean_hebbian_bias": round(mean_bias, 4),
        "std_hebbian_bias": round(std_bias, 4),
        "mean_bcm_theta": round(sum(bcm) / max(1, len(bcm)), 4),
        "mean_ewc_importance": round(sum(ewc) / max(1, len(ewc)), 4),
        "hemispheric_balance": hemi_balance,
        "pfit_mean_myelination": round(pfit_mean, 4),
        "bank_metrics": {
            "total_params": npb.TOTAL_BANK_PARAMS,
            "mean_w_chan": round(mean_w_chan, 4),
            "mean_w_pfit": round(mean_w_pfit, 4),
            "mean_w_deep": round(mean_w_deep, 4),
            "mean_w_stdp": round(mean_w_stdp, 4),
        },
        "block_couplings_count": len(st.get("block_couplings", {}) or {}),
        "wiki_rem_bridges_count": len(st.get("wiki_associative_bridges", []) or []),
        "recommendations": recomendacoes,
    }


def executar_poda_homeostatica(
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Executa Synaptic Downscaling + Poda Homeostática inspirada no sono lento (NREM):
      - Reduz saturação em camadas presas no teto (±0.85) preservando memórias com alto EWC;
      - Reativa camadas excessivamente silenciosas com micro-excitação exploratória;
      - Reequilibra limiares deslizantes BCM para manter alta plasticidade sem explosão.
    """
    from interlaced_neural_core import STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
    import neural_param_bank as npb  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    st = _carregar_estado(st_file)
    bias = [float(x) for x in (st.get("hebbian_bias") or [0.0] * TOTAL_LAYERS)]
    bcm = [float(x) for x in (st.get("bcm_theta") or [0.32] * TOTAL_LAYERS)]
    ewc_imp = [float(x) for x in (st.get("ewc_importance") or [0.0] * TOTAL_LAYERS)]
    ewc_anc = [float(x) for x in (st.get("ewc_anchor") or [0.0] * TOTAL_LAYERS)]
    while len(bias) < TOTAL_LAYERS:
        bias.append(0.0)
    while len(bcm) < TOTAL_LAYERS:
        bcm.append(0.32)
    while len(ewc_imp) < TOTAL_LAYERS:
        ewc_imp.append(0.15)
    while len(ewc_anc) < TOTAL_LAYERS:
        ewc_anc.append(0.0)

    pruned = 0
    awakened = 0
    for i in range(TOTAL_LAYERS):
        b = bias[i]
        imp = max(0.0, min(1.0, ewc_imp[i]))
        if abs(b) >= 0.72:
            # Downscaling suave protegido por EWC (libera faixa dinâmica para novos aprendizados)
            keep = 0.80 + 0.10 * imp
            bias[i] = round(b * keep, 4)
            bcm[i] = round(max(0.18, min(0.55, bcm[i] * 0.94 + 0.02)), 4)
            pruned += 1
        elif abs(b) < 0.025:
            # Reativação exploratória leve para evitar "neurônios mortos"
            bias[i] = round(0.045 + 0.015 * ((i % 5) / 4.0), 4)
            bcm[i] = round(max(0.16, bcm[i] * 0.92), 4)
            awakened += 1

    # Escalonamento homeostático global suave
    mean_b = sum(bias) / TOTAL_LAYERS
    if abs(mean_b) > 0.28:
        shift = (mean_b - (0.26 if mean_b > 0 else -0.26)) * 0.45
        bias = [round(max(-0.78, min(0.78, x - shift)), 4) for x in bias]

    st["hebbian_bias"] = bias
    st["bcm_theta"] = bcm
    st["ewc_importance"] = ewc_imp
    st["ewc_anchor"] = ewc_anc
    _salvar_estado(st, st_file)

    # Normalização homeostática suave no banco de 530.112 parâmetros
    bin_target = param_bin_path if param_bin_path is not None else (
        npb.PARAM_BIN_FILE if st_file == STATE_FILE else st_file.with_suffix(".params.bin")
    )
    buf = npb.carregar_banco(bin_target)
    rebalanced_units = 0
    for u in range(npb.N_W_CHAN):
        w = buf[npb.OFF_W_CHAN + u]
        if w > 1.38 or w < 0.72:
            anc = buf[npb.OFF_EWC_ANC_U + u]
            target = anc if anc != 0.0 else 1.0
            buf[npb.OFF_W_CHAN + u] = w * 0.88 + target * 0.12
            rebalanced_units += 1
    npb.salvar_banco(buf, bin_target)

    return {
        "ok": True,
        "pruned_saturated_layers": pruned,
        "awakened_silent_layers": awakened,
        "rebalanced_bank_units": rebalanced_units,
        "post_mean_bias": round(sum(bias) / TOTAL_LAYERS, 4),
    }


def potenciar_sinapses_ltp_stdp(
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    ganho_plastico_alvo: float = 5.2,
) -> dict[str, Any]:
    """
    Aplica Potenciação de Longo Prazo (LTP) + STDP inter-blocos, forja pontes associativas
    cross-hiperplano (W0..W7) e eleva a mielinização vetorial P-FIT e hiper-pontes 16D.
    """
    from interlaced_neural_core import PFIT_TRACTS, STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
    import neural_param_bank as npb  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    st = _carregar_estado(st_file)

    # 1. Fortalece acoplamentos STDP inter-blocos B01..B16
    couplings = dict(st.get("block_couplings", {}) or {})
    for src_b, dst_b, delta in _PARES_LTP_PRODIGIO:
        k = f"{src_b}->{dst_b}"
        couplings[k] = round(min(0.65, max(float(couplings.get(k, 0.0)), delta) + 0.018), 4)
    st["block_couplings"] = couplings

    # 2. Forja pontes associativas REM cobrindo W0..W7 (L032..L512) sem duplicatas
    bridges = list(st.get("wiki_associative_bridges", []) or [])
    existing_pairs = {(int(b.get("from_idx", 0)), int(b.get("to_idx", 0))) for b in bridges if isinstance(b, dict)}
    novas_pontes = 0
    for f_i, t_i, reason in _PONTES_REM_CROSS_W:
        if 1 <= f_i <= TOTAL_LAYERS and 1 <= t_i <= TOTAL_LAYERS and (f_i, t_i) not in existing_pairs:
            bridges.append({"from_idx": f_i, "to_idx": t_i, "reason": reason})
            existing_pairs.add((f_i, t_i))
            novas_pontes += 1
    st["wiki_associative_bridges"] = bridges

    # 3. Calibra mielinização P-FIT (48 tratos) e ganho plástico otimizado
    pfit_m = dict(st.get("pfit_myelination", {}) or {})
    for s, d in PFIT_TRACTS:
        tk = f"{s}->{d}"
        cur = float(pfit_m.get(tk, 1.5))
        pfit_m[tk] = round(min(3.0, cur + 0.08), 4)
    st["pfit_myelination"] = pfit_m
    st["plasticity_gain"] = round(max(3.5, min(5.5, ganho_plastico_alvo)), 2)

    # 4. Calibra neuromoduladores para estado de aprendizagem ótima (curiosidade + foco + atenção)
    nm = dict(st.get("neuromodulators", {}) or {})
    nm["dopamine"] = round(min(0.96, max(0.86, float(nm.get("dopamine", 0.85)) + 0.03)), 4)
    nm["acetylcholine"] = round(min(0.92, max(0.76, float(nm.get("acetylcholine", 0.60)) * 0.5 + 0.42)), 4)
    nm["norepinephrine"] = round(min(0.92, max(0.80, float(nm.get("norepinephrine", 0.78)) + 0.02)), 4)
    st["neuromodulators"] = nm
    _salvar_estado(st, st_file)

    # 5. Atualiza matrizes W_pfit, W_deep e W_stdp no banco float32
    bin_target = param_bin_path if param_bin_path is not None else (
        npb.PARAM_BIN_FILE if st_file == STATE_FILE else st_file.with_suffix(".params.bin")
    )
    buf = npb.carregar_banco(bin_target)
    for idx in range(npb.OFF_W_PFIT, npb.OFF_W_PFIT + npb.N_W_PFIT):
        buf[idx] = min(2.35, buf[idx] * 1.035 + 0.02)
    for idx in range(npb.OFF_W_DEEP, npb.OFF_W_DEEP + npb.N_W_DEEP):
        buf[idx] = min(2.15, buf[idx] * 1.03 + 0.015)
    for src_b, dst_b, delta in _PARES_LTP_PRODIGIO:
        r = int(src_b[1:]) - 1
        c = int(dst_b[1:]) - 1
        if 0 <= r < 16 and 0 <= c < 16:
            pos = npb.OFF_W_STDP + r * 16 + c
            buf[pos] = min(0.72, buf[pos] + delta * 0.45)
    npb.salvar_banco(buf, bin_target)

    return {
        "ok": True,
        "block_couplings_total": len(couplings),
        "new_cross_w_bridges": novas_pontes,
        "total_associative_bridges": len(bridges),
        "plasticity_gain": st["plasticity_gain"],
        "neuromodulators": nm,
    }


def executar_consolidacao_sono_rem(
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    persistir_relatorio: bool = True,
) -> dict[str, Any]:
    """
    Executa um ciclo completo de otimização sináptica & consolidação NREM + REM:
      1. Diagnóstico pré-consolidação;
      2. Poda e escalonamento homeostático (NREM);
      3. Potenciação LTP/STDP + forja de pontes cross-W (REM);
      4. Ancoragem EWC de proteção contra esquecimento catastrófico;
      5. Diagnóstico pós-consolidação com delta de melhoria.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import STATE_FILE, consolidar_apice_ewc  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    antes = diagnosticar_saude_sinaptica(state_path=st_file, param_bin_path=param_bin_path)
    poda = executar_poda_homeostatica(state_path=st_file, param_bin_path=param_bin_path)
    ltp = potenciar_sinapses_ltp_stdp(state_path=st_file, param_bin_path=param_bin_path)
    ewc = consolidar_apice_ewc(state_path=st_file)
    depois = diagnosticar_saude_sinaptica(state_path=st_file, param_bin_path=param_bin_path)

    relatorio = {
        "ok": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "before_health_score": antes["synaptic_health_score"],
        "after_health_score": depois["synaptic_health_score"],
        "health_delta": round(depois["synaptic_health_score"] - antes["synaptic_health_score"], 2),
        "pruning_homeostasis": poda,
        "ltp_stdp_upgrade": ltp,
        "ewc_anchoring": ewc,
        "post_diagnostics": depois,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if persistir_relatorio and state_path is None:
        try:
            PLASTICITY_REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
            PLASTICITY_REPORT_FILE.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
    return relatorio


def executar_amplificacao_quantica_sinaptica(
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    rodadas_quanticas: int = 3,
    persistir_relatorio: bool = True,
) -> dict[str, Any]:
    """
    Amplificação Quântica da Neuroplasticidade Sináptica (SU(2) Bell + GHZ + Grover + Tunelamento):
      1. Diagnóstico pré-amplificação do connectoma 512L/16D;
      2. Calcula amplificação quântica 16D (8 pares de Bell + 4 clusters GHZ + Grover);
      3. Aplica Tunelamento Quântico Determinístico nos vieses saturados/silenciosos com guarda EWC;
      4. Injeta acoplamentos STDP entrelaçados (Bell + GHZ) em `block_couplings` e `W_stdp_16x16`;
      5. Aplica poda homeostática, LTP/STDP, mielinização P-FIT coerente e ancoragem EWC.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import FLOW_DIMENSIONS, PFIT_TRACTS, STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado, consolidar_apice_ewc  # type: ignore[import-not-found]
    import neural_param_bank as npb  # type: ignore[import-not-found]
    from quantum_entanglement_engine import (  # type: ignore[import-not-found]
        QUANTUM_STATE_FILE,
        amplificar_plasticidade_quantica_16d,
        tunelamento_quantico_pesos,
    )

    st_file = state_path if state_path is not None else STATE_FILE
    q_state_file = QUANTUM_STATE_FILE if state_path is None else st_file.with_suffix(".quantum.json")
    antes = diagnosticar_saude_sinaptica(state_path=st_file, param_bin_path=param_bin_path)

    st = _carregar_estado(st_file)
    dim_map = st.get("last_dimension_energies", {}) if isinstance(st.get("last_dimension_energies"), dict) else {}
    e_vec = [float(dim_map.get(str(d["key"]), 0.78)) for d in FLOW_DIMENSIONS[:16]]
    while len(e_vec) < 16:
        e_vec.append(0.78)

    # 1. Amplificação quântica em C^16 (SU(2) Bell + GHZ + Grover)
    q_amp = amplificar_plasticidade_quantica_16d(
        e_vec,
        intensidade_grover=0.34,
        rodadas=rodadas_quanticas,
        persistir=True,
        state_path=q_state_file,
    )

    # 2. Tunelamento quântico determinístico nos vieses Hebbianos (resgata camadas saturadas/dormentes com EWC)
    bias = [float(x) for x in (st.get("hebbian_bias") or [0.0] * TOTAL_LAYERS)[:TOTAL_LAYERS]]
    ewc_imp = [float(x) for x in (st.get("ewc_importance") or [0.15] * TOTAL_LAYERS)[:TOTAL_LAYERS]]
    ewc_anc = [float(x) for x in (st.get("ewc_anchor") or [0.0] * TOTAL_LAYERS)[:TOTAL_LAYERS]]
    while len(bias) < TOTAL_LAYERS:
        bias.append(0.0)
    tun_res = tunelamento_quantico_pesos(bias, ewc_imp, ewc_anc, tunneling_strength=0.14)
    st["hebbian_bias"] = tun_res["weights"]

    # 3. Injeta acoplamentos STDP entrelaçados Bell + GHZ nos 16 macro-blocos
    couplings = dict(st.get("block_couplings", {}) or {})
    q_stdp_map = q_amp.get("bell_ghz_stdp_couplings", {})
    for pair_key, q_delta in q_stdp_map.items():
        couplings[pair_key] = round(min(0.72, max(float(couplings.get(pair_key, 0.0)), float(q_delta)) + 0.02), 4)
    st["block_couplings"] = couplings

    # 4. Mielinização P-FIT coerente com Bell + calibração de ganho plástico quântico e neuromoduladores
    pfit_m = dict(st.get("pfit_myelination", {}) or {})
    bell_coh = float(q_amp.get("mean_bell_coherence", 0.9))
    for s, d in PFIT_TRACTS:
        tk = f"{s}->{d}"
        pfit_m[tk] = round(min(3.0, float(pfit_m.get(tk, 1.5)) + 0.06 * bell_coh), 4)
    st["pfit_myelination"] = pfit_m
    q_gain = float(q_amp.get("quantum_plasticity_gain", 1.5))
    st["plasticity_gain"] = round(min(5.8, max(5.0, 3.2 * q_gain)), 2)
    st["neuromodulators"] = dict(q_amp.get("quantum_neuromodulator_targets", st.get("neuromodulators", {})))
    st["quantum_plasticity_gain"] = q_gain
    _salvar_estado(st, st_file)

    # 5. Injeta acoplamentos Bell/GHZ diretamente na matriz W_stdp_16x16 do banco float32
    bin_target = param_bin_path if param_bin_path is not None else (
        npb.PARAM_BIN_FILE if st_file == STATE_FILE else st_file.with_suffix(".params.bin")
    )
    buf = npb.carregar_banco(bin_target)
    for pair_key, q_delta in q_stdp_map.items():
        if "->" in pair_key:
            sb, db = pair_key.split("->", 1)
            if sb.startswith("B") and db.startswith("B"):
                r_i, c_i = int(sb[1:]) - 1, int(db[1:]) - 1
                if 0 <= r_i < 16 and 0 <= c_i < 16:
                    pos = npb.OFF_W_STDP + r_i * 16 + c_i
                    buf[pos] = min(0.75, buf[pos] + float(q_delta) * 0.45)
    npb.salvar_banco(buf, bin_target)

    # 6. Poda homeostática + LTP/STDP + Consolidação EWC
    poda = executar_poda_homeostatica(state_path=st_file, param_bin_path=param_bin_path)
    ltp = potenciar_sinapses_ltp_stdp(
        state_path=st_file,
        param_bin_path=param_bin_path,
        ganho_plastico_alvo=min(5.5, max(5.2, float(st["plasticity_gain"]))),
    )
    ewc = consolidar_apice_ewc(state_path=st_file)
    depois = diagnosticar_saude_sinaptica(state_path=st_file, param_bin_path=param_bin_path)

    relatorio = {
        "ok": True,
        "mode": "quantum_amplified_neuroplasticity_16d",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "before_health_score": antes["synaptic_health_score"],
        "after_health_score": depois["synaptic_health_score"],
        "health_delta": round(depois["synaptic_health_score"] - antes["synaptic_health_score"], 2),
        "quantum_amplification": {
            "quantum_plasticity_gain": q_amp["quantum_plasticity_gain"],
            "entanglement_entropy": q_amp["entanglement_entropy"],
            "phase_coherence": q_amp["phase_coherence"],
            "mean_bell_coherence": q_amp["mean_bell_coherence"],
            "quantum_reasoning_gain": q_amp["quantum_reasoning_gain"],
            "su2_unitarity_drift_max": q_amp["su2_unitarity_drift_max"],
            "bell_ghz_couplings_injected": len(q_stdp_map),
        },
        "quantum_tunneling": {
            "tunneled_saturated": tun_res["tunneled_saturated"],
            "tunneled_silent": tun_res["tunneled_silent"],
            "total_tunneled": tun_res["total_tunneled"],
        },
        "pruning_homeostasis": poda,
        "ltp_stdp_upgrade": ltp,
        "ewc_anchoring": ewc,
        "post_diagnostics": depois,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    if persistir_relatorio and state_path is None:
        try:
            PLASTICITY_REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
            PLASTICITY_REPORT_FILE.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
    return relatorio


def _extrair_tokens_situacao(texto: str) -> list[str]:
    import re
    import unicodedata
    nfd = unicodedata.normalize("NFD", (texto or "").lower())
    clean = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    stop = {"para", "como", "isso", "este", "esta", "com", "sem", "uma", "sobre", "entre", "pelo", "pela", "mais", "muito", "onde", "quando", "qual"}
    return [t for t in re.findall(r"[a-z0-9]{4,}", clean) if t not in stop][:24]


def _assinatura_situacional(texto: str, dim_energies: Optional[dict[str, float]] = None) -> tuple[list[float], list[str]]:
    """Gera vetor normalizado de 32D (16D semântico-hash + 16D energias cerebrais) para cálculo de surpresa (Titans)."""
    import hashlib
    tokens = _extrair_tokens_situacao(texto)
    vec = [0.0] * 32
    for idx, tok in enumerate(tokens):
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest()
        pos = h[0] % 16
        sign = 1.0 if (h[1] & 1) == 0 else -1.0
        vec[pos] += sign / (1.0 + 0.08 * idx)
    if dim_energies:
        vals = list(dim_energies.values())[:16]
        for k, v in enumerate(vals):
            vec[16 + k] = float(v)
    else:
        for k in range(16):
            vec[16 + k] = 0.5
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [round(x / norm, 5) for x in vec], tokens


def adaptar_a_nova_situacao(
    situacao: str,
    dim_energies: Optional[dict[str, float]] = None,
    blocos_ativos: Optional[list[str]] = None,
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    schemas_path: Path = SITUATIONAL_SCHEMAS_FILE,
    persistir: bool = True,
) -> dict[str, Any]:
    """
    Neuroplasticidade Situacional Auto-Adaptativa (inspirada em Google Titans / MIRAS Test-Time Training):
      1. Calcula 'Surpresa Situacional' comparando a situação atual com todos os esquemas já aprendidos;
      2. Se situação for INÉDITA (surpresa >= 0.35):
         - Eleva Acetilcolina (ACh) e Noradrenalina (NE) + ganho meta-plástico proporcional à surpresa;
         - Reconfigura acoplamentos STDP (`block_couplings` + `W_stdp_16x16`) para os novos blocos;
         - Reduz temporariamente `bcm_theta` nas camadas dos blocos relevantes (abre janela de plasticidade)
           protegendo memórias consolidadas via EWC;
         - Cria novo Esquema Situacional transferível (`situational_schemas.json`) para reconhecimento futuro;
      3. Se situação for FAMILIAR (surpresa < 0.35):
         - Reforça o esquema já dominado preservando homeostase e baixa latência.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import MACRO_BLOCKS, STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
    import neural_param_bank as npb  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    st = _carregar_estado(st_file)
    d_en = dim_energies if dim_energies is not None else (st.get("last_dimension_energies") or {})
    vec_cur, tokens = _assinatura_situacional(situacao, d_en)

    # Carrega biblioteca de esquemas situacionais
    esquemas: list[dict[str, Any]] = []
    if schemas_path.is_file():
        try:
            raw_s = json.loads(schemas_path.read_text(encoding="utf-8"))
            if isinstance(raw_s, list):
                esquemas = raw_s
        except (OSError, json.JSONDecodeError):
            esquemas = []

    best_sim = 0.0
    best_schema: Optional[dict[str, Any]] = None
    for sch in esquemas:
        s_vec = sch.get("vector")
        if isinstance(s_vec, list) and len(s_vec) == len(vec_cur):
            sim = sum(a * b for a, b in zip(vec_cur, s_vec))
            if sim > best_sim:
                best_sim = sim
                best_schema = sch

    surprise_score = round(max(0.0, min(1.0, 1.0 - max(0.0, best_sim))), 4)
    eh_nova = (best_schema is None) or (surprise_score >= 0.35)
    blocos = list(blocos_ativos or st.get("last_active_blocks") or ["B04", "B10", "B16"])[:4]
    if "B10" not in blocos:
        blocos.append("B10")

    regime = "ALTA_PLASTICIDADE_NOVA_SITUACAO" if eh_nova else "CONSOLIDACAO_SITUACAO_FAMILIAR"
    couplings_updated = 0
    layers_primed = 0

    if eh_nova:
        # 1. Eleva ACh/NE + ganho plástico proporcional à surpresa (Titans Surprise-Gated Plasticity)
        nm = dict(st.get("neuromodulators", {}) or {})
        nm["acetylcholine"] = round(min(0.97, max(0.72, float(nm.get("acetylcholine", 0.72)) + 0.14 * surprise_score)), 4)
        nm["norepinephrine"] = round(min(0.97, max(0.75, float(nm.get("norepinephrine", 0.78)) + 0.12 * surprise_score)), 4)
        nm["dopamine"] = round(min(0.97, max(0.82, float(nm.get("dopamine", 0.85)) + 0.06 * surprise_score)), 4)
        st["neuromodulators"] = nm
        st["plasticity_gain"] = round(min(5.8, max(4.2, float(st.get("plasticity_gain", 5.0)) + 0.35 * surprise_score)), 2)

        # 2. Rewiring STDP adaptativo conectando B01 (percepção) -> blocos novos -> B10 -> B16
        couplings = dict(st.get("block_couplings", {}) or {})
        delta_c = round(0.025 + 0.035 * surprise_score, 4)
        pares_novos = [("B01", b) for b in blocos if b != "B01"] + [(b, "B16") for b in blocos if b != "B16"]
        for sb, db in pares_novos:
            k = f"{sb}->{db}"
            couplings[k] = round(min(0.68, float(couplings.get(k, 0.04)) + delta_c), 4)
            couplings_updated += 1
        st["block_couplings"] = couplings

        # 3. Priming metaplástico BCM (reduz limiar nas camadas dos blocos relevantes preservando âncoras EWC)
        bcm = [float(x) for x in (st.get("bcm_theta") or [0.28] * TOTAL_LAYERS)]
        ewc_imp = [float(x) for x in (st.get("ewc_importance") or [0.15] * TOTAL_LAYERS)]
        while len(bcm) < TOTAL_LAYERS:
            bcm.append(0.28)
        while len(ewc_imp) < TOTAL_LAYERS:
            ewc_imp.append(0.15)
        for blk in MACRO_BLOCKS:
            if blk["id"] in blocos:
                for idx_l in range(int(blk["start"]), int(blk["end"]) + 1):
                    # Quanto maior a importância EWC, menor o relaxamento do limiar (protege memórias críticas)
                    protecao = 1.0 - 0.55 * min(1.0, ewc_imp[idx_l - 1])
                    bcm[idx_l - 1] = round(max(0.14, bcm[idx_l - 1] - 0.03 * surprise_score * protecao), 4)
                    layers_primed += 1
        st["bcm_theta"] = bcm

        # 4. Cria novo Esquema Situacional transferível
        novo_schema = {
            "id": f"schema_{len(esquemas) + 1:03d}",
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "summary": situacao[:160],
            "keywords": tokens[:10],
            "blocks": blocos,
            "surprise_on_discovery": surprise_score,
            "reuse_count": 1,
            "vector": vec_cur,
        }
        esquemas.append(novo_schema)
        esquemas = esquemas[-64:]  # mantém os 64 esquemas mais relevantes
        schema_id = novo_schema["id"]
    else:
        assert best_schema is not None
        best_schema["reuse_count"] = int(best_schema.get("reuse_count", 1)) + 1
        best_schema["last_used_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # Atualiza vetor do esquema com média móvel exponencial suave
        old_v = best_schema["vector"]
        merged = [0.85 * a + 0.15 * b for a, b in zip(old_v, vec_cur)]
        n_m = math.sqrt(sum(x * x for x in merged)) or 1.0
        best_schema["vector"] = [round(x / n_m, 5) for x in merged]
        schema_id = str(best_schema.get("id", "schema_known"))

    if persistir:
        _salvar_estado(st, st_file)
        try:
            schemas_path.parent.mkdir(parents=True, exist_ok=True)
            schemas_path.write_text(json.dumps(esquemas, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
        if eh_nova:
            bin_target = param_bin_path if param_bin_path is not None else (
                npb.PARAM_BIN_FILE if st_file == STATE_FILE else st_file.with_suffix(".params.bin")
            )
            buf = npb.carregar_banco(bin_target)
            for sb, db in [("B01", b) for b in blocos if b != "B01"]:
                r_i, c_i = int(sb[1:]) - 1, int(db[1:]) - 1
                if 0 <= r_i < 16 and 0 <= c_i < 16:
                    pos = npb.OFF_W_STDP + r_i * 16 + c_i
                    buf[pos] = min(0.72, buf[pos] + 0.03 * surprise_score)
            npb.salvar_banco(buf, bin_target, forcar=False)

    return {
        "ok": True,
        "regime": regime,
        "is_novel_situation": eh_nova,
        "surprise_score": surprise_score,
        "matched_similarity": round(best_sim, 4),
        "schema_id": schema_id,
        "schemas_known_total": len(esquemas),
        "adapted_blocks": blocos,
        "couplings_updated": couplings_updated,
        "layers_bcm_primed": layers_primed,
        "plasticity_gain": st.get("plasticity_gain", 5.0),
        "neuromodulators": st.get("neuromodulators", {}),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida diagnóstico, poda homeostática, LTP/STDP, consolidação REM e adaptação a novas situações."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        st_f = td_p / "neural_test.json"
        bin_f = td_p / "neural_test.params.bin"
        sch_f = td_p / "schemas_test.json"
        rep = executar_consolidacao_sono_rem(state_path=st_f, param_bin_path=bin_f, persistir_relatorio=False)
        assert rep["ok"] is True
        assert rep["after_health_score"] >= 70.0
        assert rep["ltp_stdp_upgrade"]["new_cross_w_bridges"] == len(_PONTES_REM_CROSS_W)
        assert rep["ewc_anchoring"]["ok"] is True

        # Testa adaptação automática a situação inédita (surpresa alta -> cria esquema)
        a1 = adaptar_a_nova_situacao(
            "projetar algoritmo de navegação autônoma para robô submarino em fossas oceânicas",
            state_path=st_f,
            param_bin_path=bin_f,
            schemas_path=sch_f,
            persistir=True,
        )
        assert a1["ok"] is True and a1["is_novel_situation"] is True and a1["surprise_score"] >= 0.35
        assert a1["layers_bcm_primed"] > 0 and a1["schemas_known_total"] == 1

        # Repetindo situação semelhante -> reconhece como familiar e reutiliza esquema
        a2 = adaptar_a_nova_situacao(
            "navegação autônoma para robô submarino em fossas oceânicas profundas",
            state_path=st_f,
            param_bin_path=bin_f,
            schemas_path=sch_f,
            persistir=True,
        )
        assert a2["ok"] is True and a2["is_novel_situation"] is False and a2["schemas_known_total"] == 1

        # Testa amplificação quântica sináptica (SU(2) Bell + GHZ + Tunelamento + EWC)
        q_rep = executar_amplificacao_quantica_sinaptica(
            state_path=st_f,
            param_bin_path=bin_f,
            rodadas_quanticas=2,
            persistir_relatorio=False,
        )
        assert q_rep["ok"] is True
        assert q_rep["after_health_score"] >= 70.0
        assert q_rep["quantum_amplification"]["quantum_plasticity_gain"] >= 1.5
        assert q_rep["quantum_amplification"]["su2_unitarity_drift_max"] < 1e-10
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor Avançado de Sinapses & Neuroplasticidade da ONIX.")
    parser.add_argument("--diagnose", action="store_true", help="Diagnostica saúde sináptica atual.")
    parser.add_argument("--consolidate", action="store_true", help="Executa ciclo completo NREM/REM + LTP/STDP + EWC.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("synaptic_plasticity_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.diagnose:
        print(json.dumps(diagnosticar_saude_sinaptica(), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(executar_consolidacao_sono_rem(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
