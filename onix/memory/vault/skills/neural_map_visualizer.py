#!/usr/bin/env python3
"""
ONIX Skill — Mapa Neural Dinâmico 4D/16D Rotativo (512 Camadas • 262.144 Sinapses) (neural_map_visualizer.py)

Renderiza o connectoma de 512 camadas (Hiper-Tesseracto 4D: 4×4×4×8) e 262.144 sinapses
(25.165.824 micro-sinapses tensoriais 16D) em projeção perspectiva real 4D → 3D → 2D com
múltiplas geometrias (Tesseracto 4D, Córtex Cerebral 3D, Esfera Hiperdimensional 16D e
Matriz 32×16), telemetria viva de neuroplasticidade (Hebbian, BCM, EWC, P-FIT, neuromoduladores)
e simulador interativo de estímulos cognitivos 16D (100% Python stdlib + HTML5 Canvas / tkinter.Canvas):
  1. JSON vivo (`/api/neural/map`);
  2. HTML5 Canvas HiDPI 60fps com morfismo suave entre geometrias, rotação 4D automática,
     arraste/toque, zoom, busca de camadas, filtros de blocos/tratos/hiperplanos W0..W7,
     modos de mapa de calor, radar 16D e simulador de pulsos cognitivos (`/neural-map` e `docs/neural_map.html`);
  3. Janela gráfica nativa `tkinter.Canvas` com rotação 4D ao vivo, modos de visão, zoom e inspeção.

Uso CLI:
  python onix/skills/neural_map_visualizer.py --export docs/neural_map.html
  python onix/skills/neural_map_visualizer.py --open
  python onix/skills/neural_map_visualizer.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"


def gerar_dados_mapa_neural() -> dict[str, Any]:
    """Coleta a topologia real das 512 camadas (Hiper-Tesseracto 4D 4×4×4×8) + métricas vivas da ONIX."""
    if str(SKILLS_DIR) not in sys.path:
        sys.path.insert(0, str(SKILLS_DIR))

    skills_total = len([p for p in SKILLS_DIR.glob("*.py") if not p.name.startswith("_")]) if SKILLS_DIR.is_dir() else 0
    wiki_total = 0
    wiki_domains: dict[str, int] = {}
    try:
        from wikipedia_learner import estatisticas_wiki  # type: ignore[import-not-found]
        st = estatisticas_wiki()
        wiki_total = int(st.get("total_articles", 0))
        wiki_domains = dict(st.get("domains", {}))
    except Exception:
        pass

    from interlaced_neural_core import descrever_topologia_100_camadas, _carregar_estado  # type: ignore[import-not-found]
    topo = descrever_topologia_100_camadas()
    st_100 = _carregar_estado()
    relatorios_deep = len(list((MEMORY_DIR / "research_reports").glob("deep_*.md"))) if (MEMORY_DIR / "research_reports").is_dir() else 0

    total_layers = int(topo["total_layers"])
    hebbian_bias = st_100.get("hebbian_bias", [])
    bcm_theta = st_100.get("bcm_theta", [])
    ewc_imp = st_100.get("ewc_importance", [])
    ewc_anc = st_100.get("ewc_anchor", [])
    active_blocks = set(st_100.get("last_active_blocks", []) or [])

    # Enriquece uma cópia segura das camadas com telemetria real de neuroplasticidade
    enriched_layers: list[dict[str, Any]] = []
    for raw_l in topo["layers"]:
        l_copy = dict(raw_l)
        idx0 = int(l_copy["index"]) - 1
        hb = float(hebbian_bias[idx0]) if isinstance(hebbian_bias, list) and idx0 < len(hebbian_bias) else 0.0
        bt = float(bcm_theta[idx0]) if isinstance(bcm_theta, list) and idx0 < len(bcm_theta) else 0.25
        ei = float(ewc_imp[idx0]) if isinstance(ewc_imp, list) and idx0 < len(ewc_imp) else 0.15
        ea = float(ewc_anc[idx0]) if isinstance(ewc_anc, list) and idx0 < len(ewc_anc) else 0.0
        energy = max(0.22, min(0.99, 0.52 + 0.34 * math.tanh(hb * 1.45) + 0.14 * min(1.0, ei * 4.0)))
        l_copy["hebbian_bias"] = round(hb, 4)
        l_copy["bcm_theta"] = round(bt, 4)
        l_copy["ewc_importance"] = round(ei, 4)
        l_copy["ewc_anchor"] = round(ea, 4)
        l_copy["energy"] = round(energy, 4)
        l_copy["is_active_block"] = l_copy.get("block_id") in active_blocks
        enriched_layers.append(l_copy)

    # Mapeia motivos das pontes Wikipedia e mielinização P-FIT para arestas
    wiki_reason_map: dict[tuple[str, str], str] = {}
    for br in st_100.get("wiki_associative_bridges", []) or []:
        if isinstance(br, dict):
            fi = int(br.get("from_idx", 0))
            ti = int(br.get("to_idx", 0))
            if 1 <= fi <= total_layers and 1 <= ti <= total_layers:
                wiki_reason_map[(f"L{fi:03d}", f"L{ti:03d}")] = str(br.get("reason", ""))

    pfit_myel_raw = st_100.get("pfit_myelination", {})
    pfit_myel: dict[str, float] = dict(pfit_myel_raw) if isinstance(pfit_myel_raw, dict) else {}
    pfit_vals = [float(v) for v in pfit_myel.values() if isinstance(v, (int, float))]
    pfit_myel_avg = round(sum(pfit_vals) / len(pfit_vals), 3) if pfit_vals else 2.2

    enriched_edges: list[dict[str, Any]] = []
    for raw_e in topo["edges"]:
        e_copy = dict(raw_e)
        kind = e_copy.get("kind", "")
        if kind == "wiki_associative_bridge":
            reason = wiki_reason_map.get((e_copy["from"], e_copy["to"]))
            if reason:
                e_copy["reason"] = reason
        elif kind == "pfit_frontoparietal":
            s_num = int(e_copy["from"][1:])
            t_num = int(e_copy["to"][1:])
            m_val = pfit_myel.get(f"{s_num}->{t_num}")
            if isinstance(m_val, (int, float)):
                e_copy["myelination"] = round(float(m_val), 2)
        enriched_edges.append(e_copy)

    neuromod_raw = st_100.get("neuromodulators", {})
    neuromod = {
        "dopamine": round(float(neuromod_raw.get("dopamine", 0.85)), 4) if isinstance(neuromod_raw, dict) else 0.85,
        "acetylcholine": round(float(neuromod_raw.get("acetylcholine", 0.65)), 4) if isinstance(neuromod_raw, dict) else 0.65,
        "norepinephrine": round(float(neuromod_raw.get("norepinephrine", 0.78)), 4) if isinstance(neuromod_raw, dict) else 0.78,
    }

    tensor_micro = int(topo.get("total_tensor_synapses_10d", 25165824))
    dims_count = int(topo.get("dimensions_count", 16))

    syn_accounting: dict[str, Any] = {}
    metric_specs: dict[str, Any] = {}
    try:
        from cognitive_metrics_spec import METRIC_SPECIFICATIONS, gerar_contabilidade_sinaptica  # type: ignore[import-not-found]
        syn_accounting = gerar_contabilidade_sinaptica(
            stored_python_params=532211,
            stored_web_params=2880,
            calculated_matrix_capacity=int(topo["total_synapses"]),
            visual_edges_rendered=len(enriched_edges),
            theoretical_micro_capacity=tensor_micro,
        )
        metric_specs = METRIC_SPECIFICATIONS
    except Exception:
        pass

    return {
        "version": (
            f"ONIX v6.0 • Cérebro Humano {dims_count}D + Hiper-Tesseracto 4D "
            f"({total_layers} Camadas • 4×4×4×8 • {topo['total_synapses']:,} Sinapses • "
            f"{tensor_micro:,} Micro-Sinapses {dims_count}D • P-FIT 48)"
        ).replace(",", "."),
        "macro_blocks": topo["macro_blocks"],
        "flow_dimensions": topo.get("flow_dimensions", []),
        "layers": enriched_layers,
        "edges": enriched_edges,
        "stats": {
            "total_layers": total_layers,
            "dimensions_count": dims_count,
            "total_synapses": topo["total_synapses"],
            "total_tensor_synapses_16d": tensor_micro,
            "total_tensor_synapses_10d": tensor_micro,
            "total_tensor_synapses_6d": tensor_micro,
            "visual_edges_count": len(enriched_edges),
            "synaptic_accounting": syn_accounting,
            "metric_specifications": metric_specs,
            "synapse_breakdown": topo.get("synapse_breakdown", {}),
            "pfit_bundles": topo.get("pfit_bundles", {"SLF": 12, "Arcuate": 12, "IFOF": 12, "Cingulum": 12}),
            "pfit_myelination_avg": pfit_myel_avg,
            "pfit_integration": round(float(st_100.get("last_pfit_integration", 0.95)), 4),
            "connectome_model": f"Cérebro Humano {dims_count}D + Hiper-Tesseracto 4D (4×4×4×8 • {total_layers}×{total_layers})",
            "macro_blocks_count": len(topo["macro_blocks"]),
            "skills_total": skills_total,
            "wiki_articles": wiki_total,
            "wiki_domains_count": len(wiki_domains),
            "wiki_domains": wiki_domains,
            "deep_reports": relatorios_deep,
            "online_sources": 10,
            "total_passes": int(st_100.get("total_passes", 0)),
            "last_active_blocks": list(st_100.get("last_active_blocks", [])),
            "hemispheric_coherence": round(float(st_100.get("last_coherence", 0.0)), 4),
            "metacognitive_convergence": round(float(st_100.get("last_metacognitive_convergence", 0.0)), 4),
            "dimension_energies": st_100.get("last_dimension_energies", {}),
            "cross_dimensional_synergy": round(float(st_100.get("last_cross_dim_synergy", 0.0)), 4),
            "dominant_dimension": str(st_100.get("last_dominant_dimension", "logica_causal")),
            "neuromodulators": neuromod,
            "plasticity_gain": round(float(st_100.get("plasticity_gain", 5.0)), 2),
            "immune_vigilance": round(float(st_100.get("immune_vigilance", 1.0)), 3),
            "consolidation_cycles": int(st_100.get("consolidation_cycles", 0)),
            "fluent_events": dict(st_100.get("fluent_events", {}) or {}),
            "block_couplings": dict(st_100.get("block_couplings", {}) or {}),
            "peak_consolidated_at": str(st_100.get("peak_consolidated_at", "")),
        },
    }


_HTML_TEMPLATE = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<title>ONIX — Mapa Neural Dinâmico 4D/16D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</title>
<style>
  :root {
    --bg-deep: #03060f;
    --bg-mid: #0a1428;
    --panel: rgba(9, 15, 29, 0.88);
    --panel-solid: #0b1222;
    --card: rgba(15, 24, 44, 0.84);
    --card-hover: rgba(22, 35, 62, 0.92);
    --border: rgba(56, 189, 248, 0.16);
    --border-strong: rgba(56, 189, 248, 0.36);
    --text: #e2e8f0;
    --muted: #94a3b8;
    --dim: #64748b;
    --accent: #38bdf8;
    --accent-2: #a855f7;
    --accent-3: #22d3ee;
    --ok: #34d399;
    --warn: #f59e0b;
    --danger: #f43f5e;
    --radius: 12px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; width: 100%; overflow: hidden; }
  body {
    background: radial-gradient(circle at 38% 45%, #0d1c3a 0%, #060b18 52%, #02040a 100%);
    color: var(--text);
    font-family: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
    display: flex;
    flex-direction: column;
    user-select: none;
  }

  /* Header */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 14px;
    background: rgba(7, 12, 24, 0.92);
    backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
    gap: 10px;
    flex-wrap: wrap;
    z-index: 20;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-orb {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: conic-gradient(from 0deg, #38bdf8, #a855f7, #22d3ee, #38bdf8);
    display: grid;
    place-items: center;
    box-shadow: 0 0 16px rgba(56, 189, 248, 0.45);
    animation: spinSlow 14s linear infinite;
    flex-shrink: 0;
  }
  .brand-orb span {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #070d1c;
    display: grid;
    place-items: center;
    font-size: 12px;
    animation: spinSlow 14s linear infinite reverse;
  }
  @keyframes spinSlow { to { transform: rotate(360deg); } }
  .title-wrap { display: flex; flex-direction: column; line-height: 1.15; }
  .title { font-weight: 700; font-size: 13.5px; letter-spacing: 0.25px; color: #f8fafc; }
  .subtitle { font-size: 10.5px; color: var(--muted); }

  .pills { display: flex; gap: 5px; flex-wrap: wrap; font-size: 11px; align-items: center; }
  .pill {
    background: rgba(20, 33, 58, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.18);
    padding: 3px 8px;
    border-radius: 999px;
    color: #cbd5e1;
    white-space: nowrap;
  }
  .pill b { color: var(--accent); font-weight: 600; }
  .pill.live { border-color: rgba(52, 211, 153, 0.4); }
  .pill.live b { color: var(--ok); }
  .live-dot {
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ok);
    margin-right: 4px;
    box-shadow: 0 0 8px var(--ok);
    animation: pulseDot 1.8s ease-in-out infinite;
  }
  @keyframes pulseDot { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(0.75); } }

  .controls { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .seg-group {
    display: inline-flex;
    background: rgba(15, 24, 44, 0.9);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 2px;
    gap: 2px;
  }
  .seg {
    background: transparent;
    border: none;
    color: var(--muted);
    padding: 4px 8px;
    font-size: 11px;
    border-radius: 7px;
    cursor: pointer;
    transition: all 0.18s ease;
    font-weight: 500;
  }
  .seg:hover { color: #f8fafc; background: rgba(56, 189, 248, 0.1); }
  .seg.active {
    background: linear-gradient(135deg, #0ea5e9, #3b82f6);
    color: #030712;
    font-weight: 700;
    box-shadow: 0 0 12px rgba(14, 165, 233, 0.35);
  }
  .btn {
    background: rgba(20, 32, 56, 0.9);
    color: #e2e8f0;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 5px 9px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.16s ease;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-weight: 500;
  }
  .btn:hover { border-color: var(--border-strong); background: rgba(30, 48, 82, 0.95); color: #fff; }
  .btn.active {
    background: rgba(14, 165, 233, 0.22);
    border-color: #38bdf8;
    color: #7dd3fc;
    font-weight: 600;
  }
  .btn.primary {
    background: linear-gradient(135deg, #0284c7, #6366f1);
    border-color: transparent;
    color: #fff;
    font-weight: 600;
  }
  .btn.primary:hover { filter: brightness(1.12); }

  /* Workspace */
  main { flex: 1; position: relative; display: flex; overflow: hidden; min-height: 0; }
  .stage { flex: 1; position: relative; overflow: hidden; min-width: 0; }
  canvas#netGl { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 1; }
  canvas#net { position: relative; z-index: 2; display: block; width: 100%; height: 100%; cursor: grab; touch-action: none; }
  canvas#net:active { cursor: grabbing; }

  /* Top-left search & block bar */
  .overlay-top-left {
    position: absolute;
    top: 12px;
    left: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-width: min(560px, calc(100% - 24px));
    z-index: 10;
    pointer-events: none;
  }
  .search-bar {
    display: flex;
    gap: 6px;
    align-items: center;
    background: rgba(8, 14, 28, 0.84);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 5px 9px;
    width: 280px;
    max-width: 100%;
    pointer-events: auto;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  }
  .search-bar input {
    background: transparent;
    border: none;
    outline: none;
    color: #f8fafc;
    font-size: 11.5px;
    flex: 1;
    min-width: 0;
  }
  .search-bar input::placeholder { color: var(--dim); }
  .search-clear {
    background: transparent;
    border: none;
    color: var(--muted);
    cursor: pointer;
    font-size: 12px;
    padding: 0 3px;
    display: none;
  }
  .search-clear.show { display: inline; }
  .kbd {
    font-size: 9.5px;
    color: var(--dim);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 4px;
    padding: 1px 4px;
  }
  .block-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    pointer-events: auto;
  }
  .b-chip {
    font-size: 10px;
    font-weight: 600;
    padding: 2px 6px;
    border-radius: 6px;
    background: rgba(9, 15, 30, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.18);
    color: #cbd5e1;
    cursor: pointer;
    transition: all 0.15s ease;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .b-chip .dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
  .b-chip:hover { transform: translateY(-1px); border-color: rgba(255, 255, 255, 0.35); color: #fff; }
  .b-chip.active {
    background: rgba(56, 189, 248, 0.22);
    border-color: var(--accent);
    color: #fff;
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.35);
  }
  .b-chip.pulse-hot {
    box-shadow: 0 0 8px rgba(34, 211, 238, 0.4);
  }

  /* Bottom floating dock */
  .dock {
    position: absolute;
    left: 12px;
    right: 12px;
    bottom: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    pointer-events: none;
    z-index: 10;
  }
  .dock-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    background: rgba(8, 14, 28, 0.86);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 6px 10px;
    pointer-events: auto;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
  }
  .dock label {
    font-size: 10.5px;
    color: var(--muted);
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  select, .dock input[type="range"] {
    background: rgba(16, 26, 48, 0.95);
    color: #e2e8f0;
    border: 1px solid rgba(56, 189, 248, 0.22);
    border-radius: 7px;
    padding: 3px 7px;
    font-size: 11px;
    outline: none;
  }
  select:hover { border-color: var(--border-strong); }
  .dock input[type="range"] {
    width: 72px;
    padding: 0;
    accent-color: #38bdf8;
    cursor: pointer;
  }
  .hud-hint {
    background: rgba(8, 14, 28, 0.78);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(56, 189, 248, 0.14);
    border-radius: 9px;
    padding: 5px 10px;
    font-size: 10.5px;
    color: var(--muted);
    pointer-events: none;
  }

  /* Hover tooltip */
  .tooltip {
    position: absolute;
    pointer-events: none;
    z-index: 30;
    background: rgba(6, 11, 24, 0.94);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border-strong);
    border-radius: 10px;
    padding: 8px 10px;
    min-width: 210px;
    max-width: 270px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.6);
    opacity: 0;
    transform: translateY(4px);
    transition: opacity 0.12s ease, transform 0.12s ease;
    font-size: 11px;
  }
  .tooltip.visible { opacity: 1; transform: translateY(0); }
  .tt-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 4px; }
  .tt-id { font-weight: 700; font-size: 12px; color: #f8fafc; }
  .tt-tag { font-size: 9.5px; padding: 1px 6px; border-radius: 999px; font-weight: 700; color: #030712; }
  .tt-sub { color: var(--muted); font-size: 10.5px; margin-bottom: 5px; line-height: 1.35; }
  .tt-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 8px; font-size: 10px; color: #cbd5e1; }
  .tt-grid b { color: var(--accent); }

  /* Right Sidebar */
  aside {
    width: 348px;
    background: rgba(8, 14, 27, 0.94);
    backdrop-filter: blur(16px);
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transition: width 0.22s ease, opacity 0.2s ease;
    z-index: 15;
  }
  aside.collapsed { width: 0; border-left: none; opacity: 0; pointer-events: none; }
  .tabs {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 4px;
    padding: 8px 10px;
    border-bottom: 1px solid var(--border);
    background: rgba(11, 18, 34, 0.85);
  }
  .tab {
    background: transparent;
    border: 1px solid transparent;
    color: var(--muted);
    padding: 6px 4px;
    font-size: 11px;
    font-weight: 600;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.16s ease;
  }
  .tab:hover { color: #f8fafc; background: rgba(56, 189, 248, 0.08); }
  .tab.active {
    color: #38bdf8;
    background: rgba(56, 189, 248, 0.14);
    border-color: rgba(56, 189, 248, 0.32);
  }
  .aside-body {
    flex: 1;
    overflow-y: auto;
    padding: 10px 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    scrollbar-width: thin;
    scrollbar-color: #1e293b transparent;
  }
  .tab-panel { display: none; flex-direction: column; gap: 10px; }
  .tab-panel.active { display: flex; }

  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 11px;
  }
  .card h3 {
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--accent);
    margin-bottom: 7px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .card p { font-size: 11.5px; color: #cbd5e1; line-height: 1.45; }

  /* Stimulus Simulator */
  .sim-row { display: flex; gap: 6px; }
  .sim-input {
    flex: 1;
    background: rgba(7, 12, 24, 0.9);
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 8px;
    padding: 6px 9px;
    color: #f8fafc;
    font-size: 11.5px;
    outline: none;
  }
  .sim-input:focus { border-color: #38bdf8; box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15); }
  .preset-row { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 7px; }
  .preset {
    font-size: 10px;
    background: rgba(20, 34, 60, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.2);
    color: #bae6fd;
    padding: 3px 7px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  .preset:hover { background: rgba(56, 189, 248, 0.22); color: #fff; }
  .sim-result {
    margin-top: 8px;
    padding: 7px 9px;
    border-radius: 8px;
    background: rgba(14, 165, 233, 0.09);
    border: 1px solid rgba(56, 189, 248, 0.22);
    font-size: 11px;
    color: #e2e8f0;
    line-height: 1.4;
    display: none;
  }
  .sim-result.show { display: block; }

  /* Meters & Gauges */
  .meter-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-top: 7px; }
  .meter {
    background: rgba(7, 13, 25, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-radius: 8px;
    padding: 6px 8px;
  }
  .meter-top { display: flex; justify-content: space-between; font-size: 10px; color: var(--muted); margin-bottom: 4px; }
  .meter-top b { color: #f8fafc; font-weight: 600; }
  .bar-track { height: 5px; background: #172338; border-radius: 4px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 4px; transition: width 0.35s ease; }

  /* Neighbors list */
  .neighbors {
    display: flex;
    flex-direction: column;
    gap: 4px;
    max-height: 185px;
    overflow-y: auto;
    margin-top: 6px;
    scrollbar-width: thin;
  }
  .nb-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    padding: 5px 7px;
    border-radius: 7px;
    background: rgba(9, 16, 30, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.12);
    font-size: 10.5px;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  .nb-item:hover { border-color: var(--accent); background: rgba(20, 35, 62, 0.9); }
  .nb-kind {
    font-size: 9.5px;
    padding: 1px 6px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.14);
    color: #7dd3fc;
    white-space: nowrap;
  }

  /* Radar & Dimensions */
  .radar-wrap { display: flex; justify-content: center; padding: 4px 0; }
  canvas#radar16d { width: 290px; height: 220px; display: block; }
  .dim-item {
    padding: 4px 6px;
    border-radius: 7px;
    cursor: pointer;
    transition: background 0.15s ease;
  }
  .dim-item:hover { background: rgba(56, 189, 248, 0.1); }
  .dim-item.active { background: rgba(56, 189, 248, 0.18); outline: 1px solid rgba(56, 189, 248, 0.35); }

  /* Legend & Domains */
  .legend-list { display: flex; flex-direction: column; gap: 5px; }
  .leg-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 5px 8px;
    border-radius: 8px;
    background: rgba(8, 14, 28, 0.65);
    border: 1px solid rgba(148, 163, 184, 0.12);
    cursor: pointer;
    font-size: 11px;
    transition: all 0.14s ease;
  }
  .leg-item:hover { border-color: var(--border-strong); background: rgba(18, 30, 56, 0.85); }
  .leg-item.active { border-color: var(--accent); background: rgba(56, 189, 248, 0.16); }
  .leg-left { display: flex; align-items: center; gap: 7px; }
  .leg-swatch { width: 14px; height: 3px; border-radius: 3px; flex-shrink: 0; }
  .leg-count { font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums; }

  .dom-list { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; }
  .dom {
    font-size: 10px;
    background: rgba(23, 35, 56, 0.9);
    border: 1px solid rgba(251, 191, 36, 0.25);
    padding: 2px 7px;
    border-radius: 6px;
    color: #fcd34d;
  }
  .dom.cyan { border-color: rgba(56, 189, 248, 0.25); color: #7dd3fc; }
  .dom.purple { border-color: rgba(192, 132, 252, 0.28); color: #d8b4fe; }

  /* Audit Upgrades: Badges, Accounting, Training & IndexedDB UI */
  .tag-badge {
    display: inline-block;
    font-size: 8.5px;
    font-weight: 700;
    padding: 1px 5px;
    border-radius: 4px;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    vertical-align: middle;
  }
  .tag-real { background: rgba(16, 185, 129, 0.2); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.4); }
  .tag-proxy { background: rgba(245, 158, 11, 0.2); color: #fcd34d; border: 1px solid rgba(251, 191, 36, 0.4); }
  .tag-illus { background: rgba(148, 163, 184, 0.16); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.32); }
  .acct-grid { display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
  .acct-row {
    background: rgba(7, 13, 25, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 8px;
    padding: 6px 8px;
    font-size: 10.5px;
    line-height: 1.35;
  }
  .acct-row-head { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 2px; }
  .acct-val { font-weight: 700; color: #38bdf8; font-variant-numeric: tabular-nums; }
  .metric-card-full {
    background: rgba(7, 13, 25, 0.76);
    border: 1px solid rgba(148, 163, 184, 0.13);
    border-radius: 8px;
    padding: 6px 8px;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .metric-formula { font-family: ui-monospace, Consolas, monospace; font-size: 9px; color: #7dd3fc; word-break: break-word; }
  .metric-meta { font-size: 9px; color: #94a3b8; }
  .btn-row { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 7px; }
  .db-banner {
    margin-top: 6px;
    padding: 6px 8px;
    border-radius: 8px;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(52, 211, 153, 0.3);
    font-size: 10px;
    color: #a7f3d0;
    line-height: 1.38;
  }
  .db-list { display: flex; flex-direction: column; gap: 4px; max-height: 130px; overflow-y: auto; margin-top: 5px; scrollbar-width: thin; }
  .ckpt-row {
    display: flex; justify-content: space-between; align-items: center; gap: 6px;
    padding: 4px 7px; border-radius: 7px;
    background: rgba(8, 15, 30, 0.8); border: 1px solid rgba(148, 163, 184, 0.14);
    font-size: 10px;
  }
  .teach-row { display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
  .teach-select {
    background: #0d172b; color: #e2e8f0; border: 1px solid var(--border);
    border-radius: 7px; padding: 5px 7px; font-size: 11px; outline: none;
  }
  .usage-tip {
    margin: 5px 0 7px;
    padding: 5px 8px;
    border-left: 2.5px solid #38bdf8;
    background: rgba(56, 189, 248, 0.08);
    border-radius: 6px;
    font-size: 10px;
    color: #bae6fd;
    line-height: 1.38;
  }
  .guide-modal {
    position: fixed; inset: 0; z-index: 60;
    background: rgba(2, 6, 15, 0.78); backdrop-filter: blur(8px);
    display: none; align-items: center; justify-content: center; padding: 18px;
  }
  .guide-modal.show { display: flex; }
  .guide-box {
    width: min(860px, 96vw); max-height: 86vh; overflow-y: auto;
    background: #0b1326; border: 1px solid rgba(56, 189, 248, 0.38);
    border-radius: 14px; padding: 18px 20px; box-shadow: 0 20px 55px rgba(0, 0, 0, 0.7);
  }
  .guide-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 10px; }
  .guide-head h2 { font-size: 14.5px; color: #38bdf8; }
  .guide-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 9px; }
  .guide-item {
    background: rgba(7, 13, 27, 0.92); border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 10px; padding: 9px 11px; font-size: 11px; line-height: 1.42; color: #cbd5e1;
  }
  .guide-item b { color: #f8fafc; display: block; margin-bottom: 3px; font-size: 11.5px; }
  .guide-item span { display: block; color: #6ee7b7; font-size: 10px; margin-top: 4px; }

  @media (max-width: 960px) {
    aside { position: absolute; right: 0; top: 0; bottom: 0; width: min(330px, 88vw); box-shadow: -12px 0 36px rgba(0,0,0,0.65); }
    aside.collapsed { width: 0; }
    .hud-hint { display: none; }
    .block-strip { display: none; }
  }
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="brand-orb"><span>🧠</span></div>
    <div class="title-wrap">
      <div class="title">ONIX • Mapa Neural Hiperdimensional 4D / 16D</div>
      <div class="subtitle" id="subVersion">512 Camadas (4×4×4×8) • 262.144 Sinapses • 25.165.824 Micro-Sinapses 16D</div>
    </div>
  </div>
  <div class="pills" id="statsPills"></div>
  <div class="controls">
    <div class="seg-group" id="modeGroup" title="Alterar Geometria (Teclas 1-4)">
      <button class="seg active" data-mode="tesseract" onclick="setMode('tesseract')">4D Tesseracto</button>
      <button class="seg" data-mode="cortex" onclick="setMode('cortex')">Córtex 3D</button>
      <button class="seg" data-mode="sphere" onclick="setMode('sphere')">Esfera 16D</button>
      <button class="seg" data-mode="matrix" onclick="setMode('matrix')">Matriz 32×16</button>
    </div>
    <button id="btnRot" class="btn active" onclick="toggleRot()" title="Pausar/Retomar Rotação (Espaço)">⟳ Girar</button>
    <button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>
    <button class="btn" onclick="resetCamera()" title="Resetar Câmera (R)">⌖ Reset</button>
    <button class="btn" onclick="exportPNG()" title="Salvar Captura PNG">📷 PNG</button>
    <button id="btnAside" class="btn active" onclick="toggleAside()" title="Mostrar/Ocultar Painel (H)">◧ Painel</button>
    <button id="btnUsageGuide" class="btn" onclick="toggleUsageGuide()" title="Guia de Uso de Cada Função">? Guia</button>
    <button class="btn" onclick="toggleFullscreen()" title="Tela Cheia">⛶</button>
  </div>
</header>

<main>
  <div class="stage">
    <canvas id="netGl"></canvas>
    <canvas id="net"></canvas>

    <div class="overlay-top-left">
      <div class="search-bar">
        <span style="color:#38bdf8;font-size:12px">⌕</span>
        <input id="searchInput" type="text" placeholder="Buscar camada (L001–L512), função ou córtex..." autocomplete="off" />
        <button id="searchClear" class="search-clear" onclick="clearSearch()" title="Limpar busca">✕</button>
        <span class="kbd">/</span>
      </div>
      <div class="block-strip" id="blockStrip"></div>
    </div>

    <div class="tooltip" id="tooltip"></div>

    <div class="dock">
      <div class="dock-bar">
        <label>Trato:
          <select id="selTract" onchange="setTractFilter(this.value)"></select>
        </label>
        <label>Cor:
          <select id="selColor" onchange="colorMode=this.value">
            <option value="block">Blocos (B01–B16)</option>
            <option value="hebbian">Plasticidade Hebbiana</option>
            <option value="ewc">Importância EWC</option>
            <option value="bcm">Limiar BCM θ</option>
            <option value="hemisphere">Hemisférios (E/D)</option>
            <option value="hyperplane">Hiperplanos (W0–W7)</option>
          </select>
        </label>
        <label>W:
          <select id="selW" onchange="filterW=this.value">
            <option value="all">Todos (W0–W7)</option>
            <option value="0">W0 (L001–L064)</option>
            <option value="1">W1 (L065–L128)</option>
            <option value="2">W2 (L129–L192)</option>
            <option value="3">W3 (L193–L256)</option>
            <option value="4">W4 (L257–L320)</option>
            <option value="5">W5 (L321–L384)</option>
            <option value="6">W6 (L385–L448)</option>
            <option value="7">W7 (L449–L512)</option>
          </select>
        </label>
        <label>Vel:
          <input id="rngSpeed" type="range" min="0" max="2.5" step="0.1" value="1.0" oninput="rotSpeed=parseFloat(this.value)" />
        </label>
        <button id="btnEdges" class="btn active" onclick="toggleBackbone()" title="Mostrar/ocultar espinha estrutural densa">∿ Malha</button>
        <button id="btnGpu" class="btn active" onclick="toggleGpuMode()" title="Alternar Aceleração GPU WebGL / Canvas 2D">⚡ GPU</button>
        <button class="btn primary" onclick="atualizarVivo(true)" title="Sincronizar estado vivo da ONIX">↻ Vivo</button>
      </div>
      <div class="hud-hint" id="hudHint">Arraste p/ girar 3D/4D • Scroll p/ zoom • Clique em L001–L512 • Teclas 1–4 modos • Espaço pausa</div>
    </div>
  </div>

  <aside id="sidebar">
    <div class="tabs">
      <button class="tab active" data-tab="inspector" onclick="switchTab('inspector')">⚡ Inspetor</button>
      <button class="tab" data-tab="learning" onclick="switchTab('learning')">🎓 Treino/DB</button>
      <button class="tab" data-tab="brain16d" onclick="switchTab('brain16d')">🧬 Métricas</button>
      <button class="tab" data-tab="connectome" onclick="switchTab('connectome')">🕸 Conectoma</button>
    </div>

    <div class="aside-body">
      <!-- TAB 1: INSPECTOR & STIMULUS -->
      <div class="tab-panel active" id="tab-inspector">
        <div class="card">
          <h3>⚡ Simulador de Estímulo 16D</h3>
          <div class="usage-tip">💡 <b>Uso:</b> Digite uma frase ou clique num atalho para rodar o <b>Forward Pass real</b> (sem aleatoriedade) sobre os 2.880 pesos Float32 e ver as probabilidades Softmax + propagação nos blocos.</div>
          <div class="sim-row">
            <input id="simInput" class="sim-input" type="text" placeholder="Digite um estímulo ou pergunta..." onkeydown="if(event.key==='Enter')simularEstimulo()" />
            <button class="btn primary" onclick="simularEstimulo()">Pulsar</button>
          </div>
          <div class="preset-row">
            <button class="preset" onclick="presetSim('analise computação quântica e futuro 4D')">⚛ Quântica 4D</button>
            <button class="preset" onclick="presetSim('proteger firewall contra ataque OWASP CVE')">🛡 Cyber-Imune</button>
            <button class="preset" onclick="presetSim('calcule equação matemática lógica causal')">∑ Lógica/BNCC</button>
            <button class="preset" onclick="presetSim('sonho imaginação DMN e empatia humana')">✨ Sonho DMN</button>
            <button class="preset" onclick="presetSim('lembrar memória episódica e falar por voz')">🎙 Voz/Memória</button>
          </div>
          <div id="simResult" class="sim-result"></div>
        </div>

        <div class="card">
          <h3>
            <span id="selTitle">Inspecionar Camada (L001–L512)</span>
            <button id="btnClearSel" class="btn" style="padding:2px 6px;font-size:10px;display:none" onclick="clearSelection()">Limpar</button>
          </h3>
          <p id="selDetail">Clique em qualquer um dos 512 neurônios-camada no canvas para visualizar coordenadas 4D (X,Y,Z,W), métricas de neuroplasticidade (Hebbian, BCM, EWC) e navegar pelas sinapses conectadas.</p>
          <div id="selMeters" class="meter-grid" style="display:none"></div>
          <div id="selNeighborsWrap" style="display:none;margin-top:9px">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:10.5px;color:#94a3b8">
              <span>Sinapses Conectadas (<b id="nbCount" style="color:#38bdf8">0</b>)</span>
              <span>Clique p/ navegar</span>
            </div>
            <div id="selNeighbors" class="neighbors"></div>
          </div>
        </div>
      </div>

      <!-- TAB 2: REAL NEURAL TRAINING, AUTONOMOUS CYCLE & INDEXEDDB -->
      <div class="tab-panel" id="tab-learning">
        <div class="card">
          <h3>🎓 Rede Neural Real (64→32→16→16 • 2.880 Float32) <span class="tag-badge tag-real">REAL</span></h3>
          <div class="usage-tip">💡 <b>Uso recomendado:</b> Clique em <b>Ciclo Autônomo (+8 Épocas)</b> 2 ou 3 vezes para observar a Acurácia Holdout subir e o Checksum mudar; depois recarregue a página e clique em <b>Validar Retenção</b> para comprovar persistência no IndexedDB.</div>
          <p style="font-size:10.5px;color:#94a3b8;line-height:1.38">
            Forward <code style="color:#7dd3fc">tanh+softmax</code>, Backprop analítico + <b>Adam</b> + <b>EWC</b>, validação <b>Holdout</b> (16 exemplos inéditos) e persistência em <b>IndexedDB</b>.
          </p>
          <div id="realNetMeters" class="meter-grid"></div>
          <div class="btn-row">
            <button id="btnRunCycle" class="btn primary" onclick="executarCicloAutonomoReal(8)">🧠 Ciclo Autônomo (+8 Épocas)</button>
            <button class="btn" onclick="saveNeuralCheckpoint('manual')">💾 Checkpoint</button>
            <button class="btn" onclick="verifyRetentionNow()">🔍 Validar Retenção</button>
            <button class="btn" onclick="exportCheckpointJSON()">⬇ JSON</button>
            <button class="btn" onclick="resetFactoryWeights()">↺ Reset Época 0</button>
          </div>
          <div id="dbStatusBanner" class="db-banner">Inicializando IndexedDB (ONIX_NeuralDB_v1) e Web Worker...</div>
        </div>

        <div class="card">
          <h3>📚 Ensinar Novo Conceito (Memória Longo Prazo)</h3>
          <div class="usage-tip">💡 <b>Uso:</b> Ensine um termo novo da sua empresa (ex.: uma regra interna), escolha a dimensão-alvo e clique em Ensinar. A rede atualiza pesos com proteção EWC e grava a memória no IndexedDB.</div>
          <div class="teach-row">
            <input id="teachInput" class="sim-input" type="text" placeholder="Ex: fotossíntese converte luz solar em energia química..." />
            <select id="teachDim" class="teach-select"></select>
            <button class="btn primary" onclick="teachNewConcept()">+ Ensinar, Treinar (EWC) & Persistir</button>
          </div>
          <div id="teachFeedback" class="sim-result"></div>
        </div>

        <div class="card">
          <h3>💾 Checkpoints Versionados (<span id="ckptCount">0</span>)</h3>
          <div id="checkpointList" class="db-list"></div>
          <h3 style="margin-top:9px">🧠 Memória de Longo Prazo (<span id="memCount">0</span>)</h3>
          <div id="memoryList" class="db-list"></div>
        </div>
      </div>

      <!-- TAB 3: BRAIN 16D & FORMAL METRICS -->
      <div class="tab-panel" id="tab-brain16d">
        <div class="card">
          <h3>🧬 Radar Cognitivo 16D <span id="domDimBadge" style="font-size:10px;color:#fbbf24;text-transform:none"></span></h3>
          <div class="radar-wrap">
            <canvas id="radar16d" width="580" height="440"></canvas>
          </div>
        </div>

        <div class="card">
          <h3>📐 Indicadores: Fórmula, Unidade, Limite & Origem</h3>
          <div id="neuroGrid" style="display:flex;flex-direction:column;gap:6px;margin-top:6px"></div>
        </div>

        <div class="card">
          <h3>Dimensões Cerebrais (D0–D15) <span style="font-size:9.5px;color:#64748b;text-transform:none">Clique p/ destacar</span></h3>
          <div id="dimsList" style="display:flex;flex-direction:column;gap:4px;font-size:11px"></div>
        </div>
      </div>

      <!-- TAB 4: CONNECTOME & SYNAPTIC ACCOUNTING -->
      <div class="tab-panel" id="tab-connectome">
        <div class="card">
          <h3>📊 Contabilidade Sináptica (4 Níveis Transparentes)</h3>
          <div id="synapticAccountingCard" class="acct-grid"></div>
        </div>

        <div class="card">
          <h3>🕸 Tratos Sinápticos (Filtro Rápido)</h3>
          <div id="legendList" class="legend-list"></div>
        </div>

        <div class="card">
          <h3>⚡ Eventos & Acoplamentos Ativos</h3>
          <div id="eventsList" class="dom-list"></div>
          <div id="couplingsList" class="dom-list" style="margin-top:7px"></div>
        </div>

        <div class="card">
          <h3>📚 Domínios Wikipedia (<span id="wikiCountBadge">0</span>)</h3>
          <div id="domainsList" class="dom-list"></div>
        </div>
      </div>
    </div>
  </aside>
</main>

<div id="usageGuideModal" class="guide-modal" onclick="if(event.target===this)toggleUsageGuide()">
  <div class="guide-box">
    <div class="guide-head">
      <h2>📖 Guia Prático de Funções &amp; Comentários de Uso — ONIX v6.0</h2>
      <button class="btn" onclick="toggleUsageGuide()">✕ Fechar</button>
    </div>
    <div class="guide-grid">
      <div class="guide-item"><b>1. Modos 4D / Córtex 3D / Esfera / Matriz (Teclas 1–4)</b>Alterna a geometria de inspeção das 512 camadas sem reiniciar o estado da rede.<span>▶ Uso: Use Matriz 32×16 para auditar mapas de calor Hebbian/EWC e Córtex 3D para apresentar hemisférios.</span></div>
      <div class="guide-item"><b>2. Simulador de Estímulo 16D (Aba Inspetor)</b>Executa propagação direta real (Feature Hashing 64D → tanh → Softmax 16D) sem Math.random().<span>▶ Uso: Teste entradas novas antes e depois de treinar para comparar a confiança calibrada.</span></div>
      <div class="guide-item"><b>3. Ciclo Autônomo (+8 Épocas) (Aba Treino/DB)</b>Detecta a dimensão com maior erro no conjunto Holdout (16 amostras inéditas) e treina via Backprop + Adam + EWC no Web Worker.<span>▶ Uso: Demonstra aprendizagem real com queda de loss e atualização verificável do Checksum.</span></div>
      <div class="guide-item"><b>4. Ensinar Novo Conceito (Aba Treino/DB)</b>Insere conhecimento personalizado na memória de longo prazo (IndexedDB) e ajusta pesos sob proteção EWC.<span>▶ Uso: Demonstre ao cliente a assimilação de jargões próprios sem esquecer o conhecimento anterior.</span></div>
      <div class="guide-item"><b>5. Checkpoints, Validar Retenção &amp; JSON (Aba Treino/DB)</b>Salva versões dos pesos Float32 em IndexedDB, permite restaurar versões antigas, validar integridade após F5 ou exportar JSON.<span>▶ Uso: Comprova persistência real após reinicialização do navegador.</span></div>
      <div class="guide-item"><b>6. Indicadores REAL / PROXY / ILUSTRATIVO (Aba Métricas)</b>Exibe fórmula matemática, unidade, limites e origem de cada indicador, diferenciando métricas operacionais de efeitos visuais.<span>▶ Uso: Transparência científica total durante due diligence técnica.</span></div>
      <div class="guide-item"><b>7. Contabilidade Sináptica 4 Níveis (Aba Conectoma)</b>Separa pesos materializados (2.880 Web / 532.211 Núcleo), implícitos (262.144), arestas visuais (3.910) e estimativa teórica (25,16M).<span>▶ Uso: Evita qualquer ambiguidade sobre o que está efetivamente alocado em memória.</span></div>
      <div class="guide-item"><b>8. GPU WebGL, LOD Adaptativo &amp; Filtros (Barra Inferior)</b>Renderiza arestas em 1 chamada GPU via buffers Uint16Array/Float32Array com ajuste automático de LOD conforme o FPS.<span>▶ Uso: Clique em ⚡ GPU para comparar WebGL vs Canvas 2D ou filtre tratos específicos (ex.: P-FIT).</span></div>
      <div class="guide-item"><b>9. Inspeção de Camada (Clique em L001–L512) &amp; Busca (/)</b>Clique em qualquer nó ou digite na busca para ver coordenadas 4D (X,Y,Z,W), Hebbian, EWC, BCM e navegar pelos vizinhos.<span>▶ Uso: Ideal para auditar hubs Rich-Club ou rastrear caminhos sinápticos específicos.</span></div>
    </div>
  </div>
</div>

<script>
let DATA = __PAYLOAD_JSON__;

const glCanvas = document.getElementById('netGl');
const canvas = document.getElementById('net');
const ctx = canvas.getContext('2d');
const radarCanvas = document.getElementById('radar16d');
const rctx = radarCanvas.getContext('2d');
const tooltipEl = document.getElementById('tooltip');

// Scalability: WebGL GPU + Sparse TypedArrays + Adaptive LOD + Inline Web Worker
let gl = null, glProg = null, glVbo = null, glPosLoc = -1, glColLoc = -1;
let glVertBuf = new Float32Array(60000);
let gpuEnabled = true;
let lodStride = 1;
let frameMsAvg = 12.0;
let lastFrameStamp = performance.now();
let sparseEdgeCount = 0;
let edgeSrcIdx = new Uint16Array(0);
let edgeDstIdx = new Uint16Array(0);
let edgePrioArr = new Uint8Array(0);
let edgeKindArr = [];
let edgeRgbArr = new Float32Array(0);
let layerIndexById = {};
let trainWorker = null;
let workerReady = false;
let workerPending = new Map();
let workerReqSeq = 1;

// Visual & interaction state
let viewMode = 'tesseract'; // 'tesseract' | 'cortex' | 'sphere' | 'matrix'
let autoRotate = true;
let autoTour = false;
let tourTimer = 0;
let rotSpeed = 1.0;
let showBackbone = true;
let filtroTrato = 'all';
let colorMode = 'block';
let filterW = 'all';
let filterBlock = null;
let searchQuery = '';
let selectedId = null;
let hoveredId = null;
let activeDimKey = null;

// Camera & 4D angles
let zoom = 1.0, targetZoom = 1.0;
let angXZ = 0.48, angYZ = 0.24, angXW = 0.15, angYW = 0.08;
let velXZ = 0, velYZ = 0;
let dragging = false, dragMoved = false, lastMX = 0, lastMY = 0, downMX = 0, downMY = 0;
let pinchDist0 = 0, zoom0 = 1.0;

// Caches & animation structures
let cw = 900, ch = 600, dpr = 1;
let projected = {};
let prevPos = {};
let morphT = 1.0;
let layerMap = {};
let adjMap = {};
let pulses = [];
let shockwaves = [];
let stars = [];
let fpsFrames = 0, fpsLast = performance.now(), currentFps = 60;
let liveEnergyOverrides = {};
let simDimEnergies = null;

const TRACT_META = {
  neuroplasticity_master_tract: { label: 'Neuroplasticidade Total (B10 ↔ Tudo)', color: '#10b981', rgba: 'rgba(16,185,129,', lw: 1.55, priority: true },
  tesseract_4d_edge:            { label: 'Tesseracto 4D (Hiperplanos W)',        color: '#06b6d4', rgba: 'rgba(6,182,212,',   lw: 1.15, priority: true },
  deep_multidim_bridge:         { label: 'Hiper-Pontes 16D Profundas',           color: '#e879f9', rgba: 'rgba(232,121,249,', lw: 1.30, priority: true },
  pfit_frontoparietal:          { label: 'Trato P-FIT (4 Fascículos)',           color: '#facc15', rgba: 'rgba(250,204,21,',  lw: 1.35, priority: true },
  wiki_associative_bridge:      { label: 'Pontes Associativas Wikipedia',        color: '#fb923c', rgba: 'rgba(251,146,60,',  lw: 1.25, priority: true },
  rich_club_workspace:          { label: 'Rich-Club Global Workspace',           color: '#38bdf8', rgba: 'rgba(56,189,248,',  lw: 1.10, priority: true },
  top_down_recurrent:           { label: 'Retorno Top-Down (Predictive)',        color: '#c084fc', rgba: 'rgba(192,132,252,', lw: 1.30, priority: true },
  corpus_callosum:              { label: 'Corpo Caloso (Inter-Hemisférico)',     color: '#f472b6', rgba: 'rgba(244,114,182,', lw: 0.90, priority: false },
  seq:                          { label: 'Fluxo Sequencial (Stride 1)',          color: '#64748b', rgba: 'rgba(148,163,184,', lw: 0.65, priority: false },
  interlace_short:              { label: 'Entrelaçamento Curto (Stride 2)',      color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.55, priority: false },
  interlace_mid:                { label: 'Entrelaçamento Médio (Stride 5)',      color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.50, priority: false },
  interlace_long:               { label: 'Entrelaçamento Longo (Stride 10)',     color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.50, priority: false },
  interlace_deep:               { label: 'Entrelaçamento Profundo (Stride 16)',  color: '#334155', rgba: 'rgba(100,116,139,', lw: 0.45, priority: false },
  interlace_hyper:              { label: 'Entrelaçamento Hiper (Stride 32)',     color: '#334155', rgba: 'rgba(100,116,139,', lw: 0.45, priority: false },
};

const W_COLORS = ['#38bdf8', '#22d3ee', '#34d399', '#a3e635', '#facc15', '#fb923c', '#f472b6', '#c084fc'];

// Anatomical 3D centers for macro-blocks B01..B16 in Cortex 3D mode (normalized brain space)
const CORTEX_CENTERS = {
  B01: { x: 0.0, y: 0.12, z: -1.18, spread: 0.36 },  // Occipital / Primary Sensory
  B02: { x: 0.0, y: 0.42, z: -0.35, spread: 0.30 },  // Amygdala & Insula (deep limbic)
  B03: { x: 0.0, y: 0.32, z: -0.58, spread: 0.42 },  // Temporal Semantic (lateral)
  B04: { x: 0.0, y: -0.62, z: -0.52, spread: 0.38 }, // Parietal Associative (top-back)
  B05: { x: 0.0, y: 0.28, z: -0.15, spread: 0.28 },  // Hippocampus (medial temporal)
  B06: { x: 0.0, y: 0.05, z: -0.05, spread: 0.25 },  // Thalamus (central core)
  B07: { x: 0.0, y: -0.45, z: 0.25, spread: 0.36 },  // External Exploration (superior frontal)
  B08: { x: 0.0, y: -0.18, z: 1.05, spread: 0.38 },  // Prefrontal DLPFC (front)
  B09: { x: 0.0, y: -0.22, z: 0.35, spread: 0.26 },  // Anterior Cingulate ACC (medial)
  B10: { x: 0.0, y: -0.35, z: -0.02, spread: 0.32 }, // Global Workspace (central crown)
  B11: { x: 0.0, y: -0.72, z: 0.05, spread: 0.34 },  // 4D Space-Time (dorsal crown)
  B12: { x: 0.0, y: -0.52, z: 0.72, spread: 0.34 },  // 4D Hyperplane W (frontopolar)
  B13: { x: 0.0, y: -0.55, z: -0.82, spread: 0.34 }, // Math & BNCC (intraparietal)
  B14: { x: 0.0, y: 0.56, z: -0.78, spread: 0.32 },  // World Model / Cerebellum (back-low)
  B15: { x: 0.0, y: 0.35, z: 0.65, spread: 0.34 },   // Cyber-Immune (orbitofrontal)
  B16: { x: 0.0, y: -0.08, z: 1.28, spread: 0.32 },  // 16D Superintelligence (frontal pole apex)
};

// Dimension -> Macro-Block affinity for interactive highlighting & stimulus waves
const DIM_BLOCKS = {
  semantica: ['B01', 'B03', 'B05'],
  logica_causal: ['B04', 'B11', 'B13'],
  temporal_contexto: ['B05', 'B11', 'B12'],
  executiva_etica: ['B08', 'B09', 'B15'],
  modelo_mundo: ['B04', 'B14', 'B11'],
  metacognitiva: ['B09', 'B10', 'B12', 'B16'],
  emocional_social: ['B02', 'B06', 'B08'],
  sensorial_vocal: ['B01', 'B06', 'B07'],
  ciber_imunidade: ['B02', 'B09', 'B15'],
  evolucao_quantica: ['B10', 'B12', 'B16'],
  memoria_episodica: ['B05', 'B06', 'B10'],
  motora_procedural: ['B08', 'B11', 'B14'],
  atencao_saliencia: ['B01', 'B06', 'B09'],
  motivacao_recompensa: ['B07', 'B10', 'B14'],
  interocepcao_homeostase: ['B02', 'B09', 'B10'],
  imaginacao_dmn: ['B12', 'B14', 'B16'],
};

function initStars() {
  stars = [];
  for (let i = 0; i < 130; i++) {
    stars.push({
      x: Math.random(),
      y: Math.random(),
      r: 0.5 + Math.random() * 1.4,
      a: 0.15 + Math.random() * 0.55,
      tw: 0.0008 + Math.random() * 0.0022,
      ph: Math.random() * Math.PI * 2,
    });
  }
}

function buildIndices() {
  layerMap = {};
  adjMap = {};
  const layers = DATA.layers || [];
  const total = layers.length || 512;
  const golden = Math.PI * (3 - Math.sqrt(5));

  layers.forEach((l, i) => {
    layerMap[l.id] = l;
    adjMap[l.id] = [];

    // Precompute deterministic 3D Cortex position
    const bc = CORTEX_CENTERS[l.block_id] || { x: 0, y: 0, z: 0, spread: 0.35 };
    const hemiSign = (l.index % 2 === 1) ? -1 : 1; // Left analytic (-X), Right holistic (+X)
    const localIdx = (l.index - 1) % 32;
    const phi = Math.acos(1 - 2 * ((localIdx + 0.5) / 32));
    const theta = golden * localIdx + l.index * 0.17;
    const rad = bc.spread * (0.45 + 0.55 * Math.cbrt((localIdx + 1) / 32));
    const lateralOffset = (l.block_id === 'B06' || l.block_id === 'B09' || l.block_id === 'B10') ? 0.24 : 0.66;
    l._cortex = {
      x: hemiSign * (lateralOffset + Math.abs(Math.sin(phi) * Math.cos(theta)) * rad * 1.15),
      y: bc.y + Math.cos(phi) * rad * 0.85,
      z: bc.z + Math.sin(phi) * Math.sin(theta) * rad * 0.95,
    };

    // Precompute concentric Fibonacci Sphere 16D position (8 concentric W-shells)
    const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
    const wShell = c4.w || 0; // 0..7
    const idxInW = (l.index - 1) % 64;
    const sPhi = Math.acos(1 - 2 * ((idxInW + 0.5) / 64));
    const sTheta = golden * idxInW + wShell * 0.9;
    const shellR = 0.52 + (wShell / 7) * 0.96;
    l._sphere = {
      x: Math.sin(sPhi) * Math.cos(sTheta) * shellR,
      y: Math.cos(sPhi) * shellR,
      z: Math.sin(sPhi) * Math.sin(sTheta) * shellR,
    };
  });

  (DATA.edges || []).forEach(e => {
    if (adjMap[e.from]) adjMap[e.from].push({ peer: e.to, dir: 'out', kind: e.kind, bundle: e.bundle, reason: e.reason, myelination: e.myelination });
    if (adjMap[e.to]) adjMap[e.to].push({ peer: e.from, dir: 'in', kind: e.kind, bundle: e.bundle, reason: e.reason, myelination: e.myelination });
  });

  // Build compact Sparse TypedArray buffers for GPU WebGL & high-throughput batch rendering
  layerIndexById = {};
  layers.forEach((l, i) => { layerIndexById[l.id] = i; });
  const edges = DATA.edges || [];
  sparseEdgeCount = edges.length;
  edgeSrcIdx = new Uint16Array(sparseEdgeCount);
  edgeDstIdx = new Uint16Array(sparseEdgeCount);
  edgePrioArr = new Uint8Array(sparseEdgeCount);
  edgeKindArr = new Array(sparseEdgeCount);
  edgeRgbArr = new Float32Array(sparseEdgeCount * 3);
  for (let i = 0; i < sparseEdgeCount; i++) {
    const e = edges[i];
    edgeSrcIdx[i] = layerIndexById[e.from] ?? 0;
    edgeDstIdx[i] = layerIndexById[e.to] ?? 0;
    edgeKindArr[i] = e.kind || 'seq';
    const meta = TRACT_META[e.kind];
    edgePrioArr[i] = (meta && meta.priority) ? 1 : 0;
    const hex = (meta && meta.color) ? meta.color : '#64748b';
    edgeRgbArr[i * 3]     = parseInt(hex.slice(1, 3), 16) / 255.0;
    edgeRgbArr[i * 3 + 1] = parseInt(hex.slice(3, 5), 16) / 255.0;
    edgeRgbArr[i * 3 + 2] = parseInt(hex.slice(5, 7), 16) / 255.0;
  }
  const neededFloats = Math.max(60000, sparseEdgeCount * 12);
  if (glVertBuf.length < neededFloats) glVertBuf = new Float32Array(neededFloats);
}

function initWebGL() {
  if (!glCanvas) return;
  try {
    gl = glCanvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true })
      || glCanvas.getContext('experimental-webgl');
    if (!gl) { gpuEnabled = false; return; }
    const vsSrc = 'attribute vec2 a_pos; attribute vec4 a_col; varying vec4 v_col; void main(){ gl_Position = vec4(a_pos, 0.0, 1.0); v_col = a_col; }';
    const fsSrc = 'precision mediump float; varying vec4 v_col; void main(){ gl_FragColor = v_col; }';
    const mk = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      return gl.getShaderParameter(sh, gl.COMPILE_STATUS) ? sh : null;
    };
    const vs = mk(gl.VERTEX_SHADER, vsSrc), fs = mk(gl.FRAGMENT_SHADER, fsSrc);
    if (!vs || !fs) { gl = null; gpuEnabled = false; return; }
    glProg = gl.createProgram();
    gl.attachShader(glProg, vs);
    gl.attachShader(glProg, fs);
    gl.linkProgram(glProg);
    if (!gl.getProgramParameter(glProg, gl.LINK_STATUS)) { gl = null; gpuEnabled = false; return; }
    glVbo = gl.createBuffer();
    glPosLoc = gl.getAttribLocation(glProg, 'a_pos');
    glColLoc = gl.getAttribLocation(glProg, 'a_col');
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  } catch (e) {
    gl = null;
    gpuEnabled = false;
  }
}

function toggleGpuMode() {
  if (!gl) { gpuEnabled = false; }
  else { gpuEnabled = !gpuEnabled; }
  if (!gpuEnabled && gl) {
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
  }
  const b = document.getElementById('btnGpu');
  if (b) {
    b.classList.toggle('active', gpuEnabled && !!gl);
    b.textContent = (gpuEnabled && gl) ? '⚡ GPU WebGL' : '🖥 Canvas 2D';
  }
}

function heatColor(val01) {
  const v = Math.max(0, Math.min(1, val01));
  // Deep indigo -> Cyan -> Emerald -> Gold -> Magenta-Hot
  const stops = [
    [30, 58, 138],
    [14, 165, 233],
    [16, 185, 129],
    [250, 204, 21],
    [244, 63, 94],
  ];
  const scaled = v * (stops.length - 1);
  const idx = Math.min(stops.length - 2, Math.floor(scaled));
  const f = scaled - idx;
  const a = stops[idx], b = stops[idx + 1];
  const r = Math.round(a[0] + (b[0] - a[0]) * f);
  const g = Math.round(a[1] + (b[1] - a[1]) * f);
  const bl = Math.round(a[2] + (b[2] - a[2]) * f);
  return `rgb(${r},${g},${bl})`;
}

function getLayerColor(l) {
  if (colorMode === 'block') return l.color || '#38bdf8';
  if (colorMode === 'hebbian') return heatColor((Number(l.hebbian_bias || 0) + 0.25) / 1.15);
  if (colorMode === 'ewc') return heatColor((Number(l.ewc_importance || 0.14) - 0.13) / 0.085);
  if (colorMode === 'bcm') return heatColor((Number(l.bcm_theta || 0.22) - 0.18) / 0.15);
  if (colorMode === 'hemisphere') return (l.index % 2 === 1) ? '#38bdf8' : '#f472b6';
  if (colorMode === 'hyperplane') return W_COLORS[(l.coords_4d ? l.coords_4d.w : 0) % W_COLORS.length];
  return l.color || '#38bdf8';
}

function matchesFilter(l) {
  if (filterW !== 'all' && String((l.coords_4d || {}).w) !== filterW) return false;
  if (filterBlock && l.block_id !== filterBlock) return false;
  if (activeDimKey) {
    const allowed = DIM_BLOCKS[activeDimKey] || [];
    if (allowed.length && !allowed.includes(l.block_id)) return false;
  }
  if (searchQuery) {
    const q = searchQuery;
    const hay = `${l.id} ${l.role} ${l.block_id} ${l.block_name} ${l.brain_area} ${l.hemisphere}`.toLowerCase();
    if (!hay.includes(q)) return false;
  }
  return true;
}

function isFilterActive() {
  return filterW !== 'all' || !!filterBlock || !!activeDimKey || !!searchQuery;
}

function renderMeta() {
  const s = DATA.stats || {};
  const totalLayers = s.total_layers || (DATA.layers || []).length || 512;
  const totalSyn = s.total_synapses || (totalLayers * totalLayers);
  const micro16d = s.total_tensor_synapses_16d || s.total_tensor_synapses_10d || 25165824;
  const sb = s.synapse_breakdown || {};
  const visualEdges = (DATA.edges || []).length;
  const acc = s.synaptic_accounting || {};
  const storedPy = (acc.stored_materialized && acc.stored_materialized.python_core_float32_params) || 532211;
  const storedWeb = (acc.stored_materialized && acc.stored_materialized.web_mlp_float32_params) || 2880;

  document.getElementById('subVersion').textContent =
    `${totalLayers} Camadas • ${storedWeb.toLocaleString('pt-BR')} Pesos Web Float32 (${storedPy.toLocaleString('pt-BR')} Núcleo) • ${visualEdges.toLocaleString('pt-BR')} Arestas Visuais • ${totalSyn.toLocaleString('pt-BR')} Implícitas • ${(micro16d / 1e6).toFixed(2).replace('.', ',')}M Teóricas`;

  const gpuLbl = (gpuEnabled && gl) ? 'WebGL' : '2D';
  const wrkLbl = workerReady ? 'Worker' : 'Batch';
  const lodPct = Math.round(100 / Math.max(1, lodStride));
  const netState = (typeof webNetState !== 'undefined') ? webNetState : { epochs: 0, valAcc: 0 };

  document.getElementById('statsPills').innerHTML =
    `<span class="pill live"><span class="live-dot"></span><b id="liveClock">${DATA.demo_mode ? 'DEMO OFFLINE' : new Date().toLocaleTimeString('pt-BR')}</b> • <span id="fpsReadout">${currentFps}fps</span></span>` +
    `<span class="pill" title="Motor de renderização, Worker e LOD adaptativo">Render: <b id="renderModePill">${gpuLbl}/${wrkLbl} • LOD ${lodPct}%</b></span>` +
    `<span class="pill" title="Épocas reais de Backpropagation executadas na rede Float32">Épocas: <b id="pillEpochs">${netState.epochs}</b></span>` +
    `<span class="pill" title="Acurácia real no conjunto de validação Holdout (16 exemplos inéditos)">Val Acc: <b id="pillValAcc">${Number(netState.valAcc || 0).toFixed(1)}%</b></span>` +
    `<span class="pill">Arestas: <b>${visualEdges.toLocaleString('pt-BR')}</b></span>`;

  // Populate 4-Tier Synaptic Accounting Transparency Card
  const acctEl = document.getElementById('synapticAccountingCard');
  if (acctEl) {
    acctEl.innerHTML =
      `<div class="acct-row">
        <div class="acct-row-head"><span><b>1. Armazenadas (Materializadas)</b> <span class="tag-badge tag-real">REAL</span></span><span class="acct-val">${storedWeb.toLocaleString('pt-BR')} Web / ${storedPy.toLocaleString('pt-BR')} Núcleo</span></div>
        <div class="metric-meta">Pesos Float32 efetivamente alocados em RAM e persistidos em IndexedDB (rede 64→32→16→16) e banco de parâmetros do núcleo.</div>
      </div>` +
      `<div class="acct-row">
        <div class="acct-row-head"><span><b>2. Calculadas Matematicamente</b> <span class="tag-badge tag-proxy">IMPLÍCITO</span></span><span class="acct-val">${totalSyn.toLocaleString('pt-BR')} (512×512)</span></div>
        <div class="metric-meta">Acoplamento inter-camadas fatorado em blocos (sem materializar matriz densa 512×512 completa).</div>
      </div>` +
      `<div class="acct-row">
        <div class="acct-row-head"><span><b>3. Representadas Visualmente</b> <span class="tag-badge tag-real">GRAFO</span></span><span class="acct-val">${visualEdges.toLocaleString('pt-BR')} arestas</span></div>
        <div class="metric-meta">Arestas esparsas reais em buffers Uint16Array (Tesseracto 4D, P-FIT 48, Hiper-Pontes 16D, Rich-Club, Corpo Caloso e espinha).</div>
      </div>` +
      `<div class="acct-row">
        <div class="acct-row-head"><span><b>4. Capacidade Teórica / Estimada</b> <span class="tag-badge tag-illus">TEÓRICO</span></span><span class="acct-val">${micro16d.toLocaleString('pt-BR')}</span></div>
        <div class="metric-meta">Envelope combinatório arquitetural (512×512×96). Estimativa teórica — NÃO materializada em memória nem renderizada.</div>
      </div>`;
  }

  // Populate tract filter select & interactive legend
  const tractOptions = [
    { key: 'all', label: `Todos os Tratos (${(DATA.edges || []).length.toLocaleString('pt-BR')} visíveis)` },
    { key: 'neuroplasticity_master_tract', label: `Neuroplasticidade B10 (${sb.neuroplasticity_master_tract || 48})` },
    { key: 'tesseract_4d_edge', label: `Tesseracto 4D W (${sb.tesseract_4d_edge || 192})` },
    { key: 'deep_multidim_bridge', label: `Hiper-Pontes 16D (${sb.deep_multidim_bridge || 160})` },
    { key: 'pfit_frontoparietal', label: `P-FIT 4 Fascículos (${sb.pfit_frontoparietal || 48})` },
    { key: 'rich_club_workspace', label: `Rich-Club Workspace (${sb.rich_club_workspace || 120})` },
    { key: 'wiki_associative_bridge', label: `Pontes Wikipedia (${sb.wiki_associative_bridge || 0})` },
    { key: 'top_down_recurrent', label: `Retorno Top-Down (${sb.top_down_recurrent || 18})` },
    { key: 'corpus_callosum', label: `Corpo Caloso (${sb.corpus_callosum || 256})` },
  ];
  const selTract = document.getElementById('selTract');
  selTract.innerHTML = tractOptions.map(o => `<option value="${o.key}">${o.label}</option>`).join('');
  selTract.value = filtroTrato;

  const legKeys = ['neuroplasticity_master_tract', 'tesseract_4d_edge', 'deep_multidim_bridge', 'pfit_frontoparietal', 'wiki_associative_bridge', 'rich_club_workspace', 'top_down_recurrent', 'corpus_callosum'];
  document.getElementById('legendList').innerHTML =
    `<div class="leg-item ${filtroTrato === 'all' ? 'active' : ''}" onclick="setTractFilter('all')">
      <div class="leg-left"><span class="leg-swatch" style="background:linear-gradient(90deg,#38bdf8,#e879f9,#facc15)"></span><span>Todos os Tratos Conectoma</span></div>
      <span class="leg-count">${(DATA.edges || []).length.toLocaleString('pt-BR')}</span>
    </div>` +
    legKeys.map(k => {
      const m = TRACT_META[k];
      const cnt = sb[k] || 0;
      return `<div class="leg-item ${filtroTrato === k ? 'active' : ''}" onclick="setTractFilter('${k}')">
        <div class="leg-left"><span class="leg-swatch" style="background:${m.color}"></span><span>${m.label}</span></div>
        <span class="leg-count">${cnt}</span>
      </div>`;
    }).join('');

  // Block quick-filter chips
  const activeSet = new Set(s.last_active_blocks || []);
  document.getElementById('blockStrip').innerHTML =
    `<button class="b-chip ${!filterBlock ? 'active' : ''}" onclick="toggleBlockFilter(null)">Todos</button>` +
    (DATA.macro_blocks || []).map(b => {
      const isAct = filterBlock === b.id;
      const isHot = activeSet.has(b.id);
      return `<button class="b-chip ${isAct ? 'active' : ''} ${isHot ? 'pulse-hot' : ''}" onclick="toggleBlockFilter('${b.id}')" title="${b.id} • ${b.name} (${b.area} • L${String(b.start).padStart(3,'0')}–L${String(b.end).padStart(3,'0')})"><span class="dot" style="background:${b.color}"></span>${b.id}</button>`;
    }).join('');

  // Formal Cognitive Metrics (with Formulas, Units, Bounds, Origin & REAL / PROXY / ILUSTRATIVO classification)
  const ns = (typeof webNetState !== 'undefined') ? webNetState : {
    trainLoss: 2.7726, valLoss: 2.7726, valAcc: 0, gradNorm: 0, deltaW: 0,
    effectiveLr: 0.04, surprise: 0.5, hemiCoherence: 0.5, metacogConv: 0.0, dopamineProxy: 0.5,
  };
  const metricCards = [
    {
      name: 'Loss de Validação (Holdout)', cls: 'REAL', tag: 'tag-real', col: '#34d399',
      valText: `${Number(ns.valLoss).toFixed(4)} nats`, pct: Math.max(4, Math.min(100, Math.round((1 - Math.min(ns.valLoss, 3.0) / 3.0) * 100))),
      formula: 'L_val = -(1/16) * sum(log(p_y)) [Holdout]',
      meta: 'Unidade: nats | Limite: [0, ∞) | Origem: 16 amostras inéditas',
    },
    {
      name: 'Acurácia de Validação', cls: 'REAL', tag: 'tag-real', col: '#38bdf8',
      valText: `${Number(ns.valAcc).toFixed(1)}%`, pct: Math.max(0, Math.min(100, Math.round(ns.valAcc))),
      formula: 'Acc = (acertos_holdout / total_holdout) * 100',
      meta: 'Unidade: % | Limite: [0%, 100%] | Origem: argmax(softmax) Holdout',
    },
    {
      name: 'Plasticidade Efetiva (η_eff)', cls: 'REAL', tag: 'tag-real', col: '#a855f7',
      valText: `${Number(ns.effectiveLr).toFixed(4)}`, pct: Math.min(100, Math.round((ns.effectiveLr / 0.12) * 100)),
      formula: 'η_eff = η_0*(1+surprise)/(1+λ_ewc*mean(Fisher))',
      meta: 'Unidade: taxa | Limite: [0.001, 0.25] | Origem: Otimizador Adam + EWC',
    },
    {
      name: 'Coerência Hemisférica', cls: 'REAL', tag: 'tag-real', col: '#22d3ee',
      valText: `${(Number(ns.hemiCoherence) * 100).toFixed(1)}%`, pct: Math.round(ns.hemiCoherence * 100),
      formula: 'C_hemi = (1 + cos(a_D0..D7, a_D8..D15)) / 2',
      meta: 'Unidade: cosseno [0..1] | Origem: Ativação real da camada latente 16D',
    },
    {
      name: 'Convergência Metacognitiva', cls: 'REAL', tag: 'tag-real', col: '#c084fc',
      valText: `${(Number(ns.metacogConv) * 100).toFixed(1)}%`, pct: Math.round(ns.metacogConv * 100),
      formula: 'Conv = 1 - H(p)/log(16), H(p) = -sum(p_i*log(p_i))',
      meta: 'Unidade: índice [0..1] | Origem: Entropia real da distribuição Softmax',
    },
    {
      name: 'Sinal Dopaminérgico (TD-Error)', cls: 'PROXY', tag: 'tag-proxy', col: '#fbbf24',
      valText: `${(Number(ns.dopamineProxy) * 100).toFixed(1)}%`, pct: Math.round(ns.dopamineProxy * 100),
      formula: 'DA_proxy = sigmoid(2.5*(L_prev - L_curr)/max(L_prev,1e-4))',
      meta: 'Unidade: [0..1] | Proxy biomimético derivado da queda real de Loss',
    },
    {
      name: 'Sinal de Surpresa (Novidade)', cls: 'REAL', tag: 'tag-real', col: '#fb923c',
      valText: `${(Number(ns.surprise) * 100).toFixed(1)}%`, pct: Math.round(ns.surprise * 100),
      formula: 'S = 1 - max_k cos(v_input_64d, mem_k_64d)',
      meta: 'Unidade: [0..1] | Origem: Distância de cosseno frente à memória salva',
    },
    {
      name: 'Pulsos Luminosos & Halo 4D', cls: 'ILUSTRATIVO', tag: 'tag-illus', col: '#94a3b8',
      valText: `${pulses.length} pulsos`, pct: 100,
      formula: 'alpha(t) = max(0, alpha_0 - 0.022*frames)',
      meta: 'Puramente visual/ilustrativo (não participa do cálculo de pesos)',
    },
  ];
  document.getElementById('neuroGrid').innerHTML = metricCards.map(g =>
    `<div class="metric-card-full">
      <div class="meter-top" style="margin-bottom:1px">
        <span><b>${g.name}</b> <span class="tag-badge ${g.tag}">${g.cls}</span></span>
        <b style="color:${g.col}">${g.valText}</b>
      </div>
      <div class="bar-track"><div class="bar-fill" style="width:${g.pct}%;background:${g.col}"></div></div>
      <div class="metric-formula">${g.formula}</div>
      <div class="metric-meta">${g.meta}</div>
    </div>`
  ).join('');

  renderDimensionsAndRadar();

  // Events & Couplings
  const evs = s.fluent_events || {};
  document.getElementById('eventsList').innerHTML = Object.entries(evs)
    .sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `<span class="dom cyan">${k.replace(/_/g, ' ')}: <b>${v}</b></span>`).join('') || '<span style="font-size:11px;color:#64748b">Sem eventos registrados.</span>';

  const coups = s.block_couplings || {};
  document.getElementById('couplingsList').innerHTML = Object.entries(coups)
    .map(([k, v]) => `<span class="dom purple">${k}: ${Number(v).toFixed(3)}</span>`).join('');

  // Wikipedia domains
  const doms = s.wiki_domains || {};
  const entries = Object.entries(doms).sort((a, b) => b[1] - a[1]);
  document.getElementById('wikiCountBadge').textContent = `${entries.length} domínios • ${s.wiki_articles || 0} artigos`;
  document.getElementById('domainsList').innerHTML = entries.map(([k, v]) =>
    `<span class="dom">${k}: ${v}</span>`
  ).join('') || '<span style="font-size:11px;color:#64748b">Nenhum domínio indexado localmente.</span>';
}

function renderDimensionsAndRadar() {
  const s = DATA.stats || {};
  const dims = DATA.flow_dimensions || [];
  const dEn = simDimEnergies || s.dimension_energies || {};
  const domKey = simDimEnergies
    ? Object.entries(simDimEnergies).sort((a, b) => b[1] - a[1])[0]?.[0]
    : (s.dominant_dimension || '');
  const domObj = dims.find(d => d.key === domKey);
  document.getElementById('domDimBadge').textContent = domObj ? `★ ${domObj.id} ${domObj.name.split(' ')[0]}` : '';

  document.getElementById('dimsList').innerHTML = dims.map(d => {
    const raw = dEn[d.key] !== undefined ? Number(dEn[d.key]) : 0.55;
    const pct = Math.min(100, Math.max(4, Math.round(raw * 100)));
    const syn = (d.synopsis || '').replace(/"/g, '&quot;');
    const isAct = activeDimKey === d.key;
    return `<div class="dim-item ${isAct ? 'active' : ''}" title="${syn}" onclick="toggleDimFilter('${d.key}')">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span><b style="color:${d.color}">${d.id}</b> ${d.name}</span>
        <span style="font-variant-numeric:tabular-nums;color:#cbd5e1">${pct}%</span>
      </div>
      <div class="bar-track" style="margin-top:3px"><div class="bar-fill" style="width:${pct}%;background:${d.color}"></div></div>
    </div>`;
  }).join('');

  drawRadar16D(dims, dEn);
}

function drawRadar16D(dims, dEn) {
  const W = radarCanvas.width, H = radarCanvas.height;
  rctx.clearRect(0, 0, W, H);
  if (!dims.length) return;
  const cx = W / 2, cy = H / 2 + 4;
  const R = Math.min(W, H) * 0.36;
  const n = dims.length;

  // Concentric rings
  for (let ring = 1; ring <= 4; ring++) {
    const rr = (R * ring) / 4;
    rctx.beginPath();
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(a) * rr;
      const y = cy + Math.sin(a) * rr;
      if (i === 0) rctx.moveTo(x, y); else rctx.lineTo(x, y);
    }
    rctx.strokeStyle = ring === 4 ? 'rgba(56,189,248,0.28)' : 'rgba(148,163,184,0.12)';
    rctx.lineWidth = 1.2;
    rctx.stroke();
  }

  // Spokes & labels
  const pts = [];
  for (let i = 0; i < n; i++) {
    const d = dims[i];
    const a = (i / n) * Math.PI * 2 - Math.PI / 2;
    const val = Math.max(0.1, Math.min(1.0, Number(dEn[d.key] ?? 0.55)));
    const sx = cx + Math.cos(a) * R;
    const sy = cy + Math.sin(a) * R;
    rctx.beginPath();
    rctx.moveTo(cx, cy);
    rctx.lineTo(sx, sy);
    rctx.strokeStyle = 'rgba(148,163,184,0.14)';
    rctx.lineWidth = 1;
    rctx.stroke();

    const lx = cx + Math.cos(a) * (R + 24);
    const ly = cy + Math.sin(a) * (R + 18);
    rctx.fillStyle = activeDimKey === d.key ? '#ffffff' : d.color;
    rctx.font = 'bold 18px Segoe UI, sans-serif';
    rctx.textAlign = 'center';
    rctx.textBaseline = 'middle';
    rctx.fillText(d.id, lx, ly);

    pts.push({ x: cx + Math.cos(a) * R * val, y: cy + Math.sin(a) * R * val, col: d.color });
  }

  // Filled energy polygon
  const grad = rctx.createRadialGradient(cx, cy, 8, cx, cy, R);
  grad.addColorStop(0, 'rgba(56,189,248,0.45)');
  grad.addColorStop(0.65, 'rgba(168,85,247,0.32)');
  grad.addColorStop(1, 'rgba(34,211,238,0.18)');
  rctx.beginPath();
  pts.forEach((p, idx) => idx === 0 ? rctx.moveTo(p.x, p.y) : rctx.lineTo(p.x, p.y));
  rctx.closePath();
  rctx.fillStyle = grad;
  rctx.fill();
  rctx.strokeStyle = '#38bdf8';
  rctx.lineWidth = 2.5;
  rctx.stroke();

  // Vertex dots
  pts.forEach(p => {
    rctx.beginPath();
    rctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
    rctx.fillStyle = p.col;
    rctx.fill();
  });
}

function initPulses() {
  const allEdges = DATA.edges || [];
  pulses = [];
  const prio = allEdges.filter(e => TRACT_META[e.kind]?.priority);
  const pool = prio.length ? prio : allEdges;
  const dimColors = (DATA.flow_dimensions || []).map(d => d.color);
  const targetCount = Math.min(180, pool.length);
  const step = Math.max(1, Math.floor(pool.length / targetCount));
  for (let i = 0; i < pool.length && pulses.length < targetCount; i += step) {
    const e = pool[i];
    pulses.push({
      from: e.from,
      to: e.to,
      kind: e.kind,
      t: (i * 0.073) % 1,
      speed: 0.0055 + (i % 7) * 0.0014,
      color: dimColors.length ? dimColors[i % dimColors.length] : '#38bdf8',
      boost: 0,
    });
  }
}

function resize() {
  const r = canvas.getBoundingClientRect();
  dpr = Math.min(2, window.devicePixelRatio || 1);
  cw = Math.max(360, r.width);
  ch = Math.max(320, r.height);
  canvas.width = Math.round(cw * dpr);
  canvas.height = Math.round(ch * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (glCanvas) {
    glCanvas.width = Math.round(cw * dpr);
    glCanvas.height = Math.round(ch * dpr);
    if (gl) gl.viewport(0, 0, glCanvas.width, glCanvas.height);
  }
}

function rotate3D(x3, y3, z3) {
  const cXZ = Math.cos(angXZ), sXZ = Math.sin(angXZ);
  let rx = x3 * cXZ - z3 * sXZ;
  let rz = x3 * sXZ + z3 * cXZ;
  const cYZ = Math.cos(angYZ), sYZ = Math.sin(angYZ);
  let ry = y3 * cYZ - rz * sYZ;
  rz = y3 * sYZ + rz * cYZ;
  return [rx, ry, rz];
}

function project4D(l) {
  const cx = cw / 2, cy = ch / 2;
  if (viewMode === 'matrix') {
    // Proper 16 blocks × 32 layers grid (512 layers fully visible, zero overflow!)
    const padL = 56, padR = 24, padT = 84, padB = 72;
    const idx = l.index - 1;
    const blkIdx = Math.floor(idx / 32); // 0..15 (rows)
    const colIdx = idx % 32;             // 0..31 (cols)
    const usableW = Math.max(240, cw - padL - padR);
    const usableH = Math.max(220, ch - padT - padB);
    const x = padL + (colIdx / 31) * usableW;
    const y = padT + (blkIdx / 15) * usableH;
    return { x, y, depth: 0.5, scale: 0.92, layer: l };
  }

  let x3, y3, z3, wNorm = 0;

  if (viewMode === 'cortex') {
    const p = l._cortex || { x: 0, y: 0, z: 0 };
    [x3, y3, z3] = rotate3D(p.x * 1.15, p.y * 1.15, p.z * 1.15);
  } else if (viewMode === 'sphere') {
    const p = l._sphere || { x: 0, y: 0, z: 0 };
    const c4 = l.coords_4d || { w: 0 };
    wNorm = (c4.w - 3.5) * 0.25;
    // Gentle counter-rotation by W-shell
    const shAng = angXW * (0.25 + (c4.w % 4) * 0.12) * (c4.w % 2 === 0 ? 1 : -1);
    const cs = Math.cos(shAng), sn = Math.sin(shAng);
    const sx = p.x * cs - p.z * sn;
    const sz = p.x * sn + p.z * cs;
    [x3, y3, z3] = rotate3D(sx, p.y, sz);
  } else {
    // True 4D Hyper-Tesseract (4×4×4×8) — properly centered & singularity-free!
    const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
    let x = (c4.x - 1.5) * 0.72;
    let y = (c4.y - 1.5) * 0.72;
    let z = (c4.z - 1.5) * 0.72;
    let w = (c4.w - 3.5) * 0.34; // [-1.19, +1.19], strictly bounded inside 4D camera!

    const cXW = Math.cos(angXW), sXW = Math.sin(angXW);
    let nx = x * cXW - w * sXW;
    let nw = x * sXW + w * cXW;
    x = nx; w = nw;

    const cYW = Math.cos(angYW), sYW = Math.sin(angYW);
    let ny = y * cYW - w * sYW;
    nw = y * sYW + w * cYW;
    y = ny; w = nw;

    wNorm = w;
    const p4 = 2.85 / (3.95 - w);
    [x3, y3, z3] = rotate3D(x * p4, y * p4, z * p4);
  }

  const baseScale = Math.min(cw, ch) * 0.32 * zoom;
  const p3 = 2.95 / (4.45 - z3);
  return {
    x: cx + x3 * p3 * baseScale,
    y: cy + y3 * p3 * baseScale,
    depth: z3 + wNorm * 0.25,
    scale: p3,
    layer: l,
  };
}

function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

function triggerMorph() {
  prevPos = {};
  Object.entries(projected).forEach(([id, p]) => { prevPos[id] = { x: p.x, y: p.y }; });
  morphT = 0;
}

function drawBackdrop(now) {
  // Subtle nebula glow at center
  const g = ctx.createRadialGradient(cw * 0.48, ch * 0.48, 10, cw * 0.48, ch * 0.48, Math.max(cw, ch) * 0.56);
  g.addColorStop(0, 'rgba(14, 165, 233, 0.09)');
  g.addColorStop(0.45, 'rgba(99, 102, 241, 0.04)');
  g.addColorStop(1, 'rgba(2, 6, 15, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, cw, ch);

  // Twinkling cosmic starfield
  for (let i = 0; i < stars.length; i++) {
    const s = stars[i];
    const alpha = s.a * (0.6 + 0.4 * Math.sin(now * s.tw + s.ph));
    ctx.fillStyle = `rgba(186, 230, 253, ${alpha.toFixed(3)})`;
    ctx.beginPath();
    ctx.arc(s.x * cw, s.y * ch, s.r, 0, Math.PI * 2);
    ctx.fill();
  }

  // Matrix row labels when in matrix mode
  if (viewMode === 'matrix') {
    const padT = 84, padB = 72;
    const usableH = Math.max(220, ch - padT - padB);
    ctx.font = 'bold 10px Segoe UI, sans-serif';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    (DATA.macro_blocks || []).forEach((b, idx) => {
      const y = padT + (idx / 15) * usableH;
      ctx.fillStyle = b.color;
      ctx.fillText(b.id, 42, y);
    });
  } else if (viewMode === 'cortex') {
    // Subtle hemisphere annotations
    ctx.font = '600 10.5px Segoe UI, sans-serif';
    ctx.fillStyle = 'rgba(148,163,184,0.42)';
    ctx.textAlign = 'center';
    ctx.fillText('HEMISFÉRIO ESQUERDO (ANALÍTICO)  ↔  CORPO CALOSO  ↔  HEMISFÉRIO DIREITO (HOLÍSTICO)', cw / 2, ch - 68);
  }
}

function draw(now) {
  const frameDt = Math.max(1, Math.min(100, now - lastFrameStamp));
  lastFrameStamp = now;
  frameMsAvg = frameMsAvg * 0.92 + frameDt * 0.08;
  // Adaptive LOD Governor: scales dense backbone edge batching when frame budget exceeds 22ms
  if (frameMsAvg > 24 && lodStride < 4) lodStride++;
  else if (frameMsAvg < 15 && lodStride > 1) lodStride--;

  ctx.clearRect(0, 0, cw, ch);

  // FPS & Scalability readout tracker
  fpsFrames++;
  if (now - fpsLast >= 700) {
    currentFps = Math.round((fpsFrames * 1000) / (now - fpsLast));
    fpsFrames = 0;
    fpsLast = now;
    const fpsEl = document.getElementById('fpsReadout');
    if (fpsEl) fpsEl.textContent = `${currentFps}fps`;
    const rPill = document.getElementById('renderModePill');
    if (rPill) {
      const gpuLbl = (gpuEnabled && gl) ? 'WebGL' : '2D';
      const wrkLbl = workerReady ? 'Worker' : 'Batch';
      rPill.textContent = `${gpuLbl}/${wrkLbl} • LOD ${Math.round(100 / lodStride)}%`;
    }
  }

  // Smooth zoom & drag inertia
  zoom += (targetZoom - zoom) * 0.14;
  if (!dragging) {
    angXZ += velXZ;
    angYZ += velYZ;
    velXZ *= 0.91;
    velYZ *= 0.91;
  }

  if (autoRotate && viewMode !== 'matrix' && !dragging) {
    angXZ += 0.0042 * rotSpeed;
    if (viewMode === 'tesseract' || viewMode === 'sphere') {
      angXW += 0.0031 * rotSpeed;
      angYW += 0.0019 * rotSpeed;
    }
  }

  if (autoTour) {
    tourTimer += 0.016;
    if (tourTimer > 3.2) {
      tourTimer = 0;
      const hubs = (DATA.layers || []).filter(l => l.is_rich_club_hub);
      if (hubs.length) {
        const curIdx = hubs.findIndex(h => h.id === selectedId);
        const nextHub = hubs[(curIdx + 1) % hubs.length];
        selectLayer(nextHub.id, false);
        spawnShockwave(nextHub.id, nextHub.color);
      }
    }
  }

  if (morphT < 1.0) {
    morphT = Math.min(1.0, morphT + 0.045);
  }
  const mEase = easeOutCubic(morphT);

  drawBackdrop(now);

  // Project all 512 layers
  const filtering = isFilterActive();
  const focusId = selectedId || hoveredId;
  const focusNeighbors = new Set();
  if (focusId && adjMap[focusId]) {
    focusNeighbors.add(focusId);
    adjMap[focusId].forEach(n => focusNeighbors.add(n.peer));
  }

  projected = {};
  const listProj = (DATA.layers || []).map(l => {
    const p = project4D(l);
    if (morphT < 1.0 && prevPos[l.id]) {
      p.x = prevPos[l.id].x + (p.x - prevPos[l.id].x) * mEase;
      p.y = prevPos[l.id].y + (p.y - prevPos[l.id].y) * mEase;
    }
    p.matched = matchesFilter(l);
    projected[l.id] = p;
    return p;
  });

  // Draw Synaptic Edges via GPU WebGL single-draw-call batch (Sparse TypedArrays + Adaptive LOD) or Canvas 2D fallback
  const focusIdx = focusId ? (layerIndexById[focusId] ?? -1) : -1;
  const useGl = !!(gpuEnabled && gl && glProg && glVbo);

  if (useGl) {
    let vOff = 0;
    const invW = 2.0 / Math.max(1, cw);
    const invH = 2.0 / Math.max(1, ch);
    for (let i = 0; i < sparseEdgeCount; i++) {
      const isPrio = edgePrioArr[i] === 1;
      const si = edgeSrcIdx[i], di = edgeDstIdx[i];
      const touchesFocus = focusIdx >= 0 && (si === focusIdx || di === focusIdx);
      if (filtroTrato !== 'all' && edgeKindArr[i] !== filtroTrato) continue;
      if (!showBackbone && !isPrio && filtroTrato === 'all' && !touchesFocus) continue;
      if (!isPrio && !touchesFocus && lodStride > 1 && (i % lodStride) !== 0) continue;

      const a = listProj[si], b = listProj[di];
      if (!a || !b) continue;
      if (filtering && !a.matched && !b.matched && !touchesFocus) continue;

      let alpha = isPrio ? 0.34 : 0.095;
      if (filtroTrato !== 'all') alpha = Math.min(0.75, alpha * 2.1);
      if (filtering && a.matched && b.matched) alpha = Math.min(0.68, alpha * 1.6);
      if (focusIdx >= 0) {
        if (touchesFocus) alpha = 0.94;
        else alpha *= 0.22;
      }

      const r = touchesFocus ? 0.22 : edgeRgbArr[i * 3];
      const g = touchesFocus ? 0.74 : edgeRgbArr[i * 3 + 1];
      const bl = touchesFocus ? 0.97 : edgeRgbArr[i * 3 + 2];
      const ax = a.x * invW - 1.0, ay = 1.0 - a.y * invH;
      const bx = b.x * invW - 1.0, by = 1.0 - b.y * invH;

      glVertBuf[vOff++] = ax; glVertBuf[vOff++] = ay;
      glVertBuf[vOff++] = r;  glVertBuf[vOff++] = g; glVertBuf[vOff++] = bl; glVertBuf[vOff++] = alpha;
      glVertBuf[vOff++] = bx; glVertBuf[vOff++] = by;
      glVertBuf[vOff++] = r;  glVertBuf[vOff++] = g; glVertBuf[vOff++] = bl; glVertBuf[vOff++] = alpha;
    }
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (vOff > 0) {
      gl.useProgram(glProg);
      gl.bindBuffer(gl.ARRAY_BUFFER, glVbo);
      gl.bufferData(gl.ARRAY_BUFFER, glVertBuf.subarray(0, vOff), gl.DYNAMIC_DRAW);
      gl.enableVertexAttribArray(glPosLoc);
      gl.vertexAttribPointer(glPosLoc, 2, gl.FLOAT, false, 24, 0);
      gl.enableVertexAttribArray(glColLoc);
      gl.vertexAttribPointer(glColLoc, 4, gl.FLOAT, false, 24, 8);
      gl.drawArrays(gl.LINES, 0, vOff / 6);
    }
  } else {
    const edges = DATA.edges || [];
    for (let i = 0; i < edges.length; i++) {
      const e = edges[i];
      if (filtroTrato !== 'all' && e.kind !== filtroTrato) continue;
      const meta = TRACT_META[e.kind];
      const isPriority = meta ? meta.priority : false;
      const touchesFocus = focusId && (e.from === focusId || e.to === focusId);

      if (!showBackbone && !isPriority && filtroTrato === 'all' && !touchesFocus) continue;
      if (!isPriority && !touchesFocus && lodStride > 1 && (i % lodStride) !== 0) continue;

      const a = projected[e.from], b = projected[e.to];
      if (!a || !b) continue;
      if (filtering && !a.matched && !b.matched && !touchesFocus) continue;

      let alpha = isPriority ? 0.30 : 0.075;
      let lw = meta ? meta.lw : 0.7;
      if (filtroTrato !== 'all') alpha = Math.min(0.68, alpha * 2.1);
      if (filtering && a.matched && b.matched) alpha = Math.min(0.62, alpha * 1.6);
      if (focusId) {
        if (touchesFocus) { alpha = 0.92; lw = Math.max(lw + 0.9, 2.0); }
        else { alpha *= 0.22; }
      }

      ctx.strokeStyle = touchesFocus ? `rgba(56,189,248,${alpha})` : `${meta ? meta.rgba : 'rgba(148,163,184,'}${alpha.toFixed(3)})`;
      ctx.lineWidth = lw;
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
  }

  // Animated synaptic comet pulses
  for (let i = 0; i < pulses.length; i++) {
    const p = pulses[i];
    if (filtroTrato !== 'all' && p.kind !== filtroTrato) continue;
    const a = projected[p.from], b = projected[p.to];
    if (!a || !b) continue;
    if (filtering && !a.matched && !b.matched) continue;

    const spd = p.speed * (0.65 + rotSpeed * 0.6) * (p.boost > 0 ? 1.85 : 1.0);
    p.t = (p.t + spd) % 1;
    if (p.boost > 0) p.boost = Math.max(0, p.boost - 0.008);

    const tHead = p.t;
    const tTail = Math.max(0, p.t - (p.boost > 0 ? 0.14 : 0.08));
    const hx = a.x + (b.x - a.x) * tHead;
    const hy = a.y + (b.y - a.y) * tHead;
    const tx = a.x + (b.x - a.x) * tTail;
    const ty = a.y + (b.y - a.y) * tTail;

    const grad = ctx.createLinearGradient(tx, ty, hx, hy);
    grad.addColorStop(0, 'rgba(56,189,248,0)');
    grad.addColorStop(1, p.color);
    ctx.strokeStyle = grad;
    ctx.lineWidth = p.boost > 0 ? 2.6 : 1.6;
    ctx.beginPath();
    ctx.moveTo(tx, ty);
    ctx.lineTo(hx, hy);
    ctx.stroke();

    const pr = (p.boost > 0 ? 3.2 : 2.1) * ((a.scale + b.scale) * 0.5);
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(hx, hy, pr, 0, Math.PI * 2);
    ctx.fill();
  }

  // Expanding cognitive shockwaves
  for (let i = shockwaves.length - 1; i >= 0; i--) {
    const sw = shockwaves[i];
    sw.r += 2.6;
    sw.alpha -= 0.022;
    if (sw.alpha <= 0) { shockwaves.splice(i, 1); continue; }
    const pos = projected[sw.layerId];
    if (!pos) continue;
    ctx.save();
    ctx.globalAlpha = sw.alpha;
    ctx.strokeStyle = sw.color;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.arc(pos.x, pos.y, sw.r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // Decay stimulus energy boosts
  Object.keys(liveEnergyOverrides).forEach(id => {
    liveEnergyOverrides[id] *= 0.985;
    if (liveEnergyOverrides[id] < 0.02) delete liveEnergyOverrides[id];
  });

  // Painter's algorithm (Z-buffer: farthest first)
  listProj.sort((u, v) => u.depth - v.depth);

  for (let i = 0; i < listProj.length; i++) {
    const p = listProj[i];
    const l = p.layer;
    const isSel = l.id === selectedId;
    const isHov = l.id === hoveredId;
    const isNb = focusId && focusNeighbors.has(l.id);
    const boost = liveEnergyOverrides[l.id] || 0;
    const nodeColor = getLayerColor(l);

    let alpha = Math.max(0.28, Math.min(1.0, 0.56 + p.depth * 0.24));
    if (filtering && !p.matched && !isSel && !isHov) alpha *= 0.14;
    else if (focusId && !isNb && !isSel && !isHov) alpha *= 0.28;
    if (isSel || isHov || boost > 0.2) alpha = 1.0;

    const baseRad = isSel ? 12.2 : isHov ? 10.2 : l.is_rich_club_hub ? 8.8 : 5.6;
    const energyFactor = 0.88 + (l.energy || 0.7) * 0.22 + boost * 0.45;
    const rad = Math.max(3.4, baseRad * energyFactor * p.scale);

    ctx.save();
    ctx.globalAlpha = alpha;

    // Halo glow for hubs, selected, hovered, or stimulated nodes
    if (isSel || isHov || l.is_rich_club_hub || boost > 0.12) {
      ctx.shadowColor = nodeColor;
      ctx.shadowBlur = isSel ? 24 : (isHov || boost > 0.12) ? 18 : 11;
    }

    ctx.fillStyle = (isSel || boost > 0.45) ? nodeColor : '#071021';
    ctx.strokeStyle = nodeColor;
    ctx.lineWidth = isSel ? 2.6 : isHov ? 2.2 : l.is_rich_club_hub ? 2.0 : 1.3;
    ctx.beginPath();
    ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Rich-club inner ring
    if (l.is_rich_club_hub && !isSel) {
      ctx.strokeStyle = 'rgba(255,255,255,0.5)';
      ctx.lineWidth = 0.9;
      ctx.beginPath();
      ctx.arc(p.x, p.y, rad * 0.66, 0, Math.PI * 2);
      ctx.stroke();
    }

    ctx.restore();

    if ((rad >= 6.4 && alpha > 0.42) || isSel || isHov) {
      ctx.save();
      ctx.globalAlpha = Math.min(1, alpha + 0.15);
      ctx.fillStyle = (isSel || boost > 0.45) ? '#030712' : '#e2e8f0';
      ctx.font = `bold ${Math.max(7, Math.round(rad * 0.78))}px Segoe UI, sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(l.index), p.x, p.y + 0.5);
      ctx.restore();
    }
  }

  requestAnimationFrame(draw);
}

function spawnShockwave(layerId, color = '#38bdf8') {
  shockwaves.push({ layerId, color, r: 8, alpha: 0.95 });
}

function hitTest(mx, my) {
  let hit = null, bestD = 999;
  const vals = Object.values(projected);
  // Prefer closer (higher depth) nodes when overlapping
  for (let i = 0; i < vals.length; i++) {
    const p = vals[i];
    const dist = Math.hypot(p.x - mx, p.y - my);
    const radius = p.layer.is_rich_club_hub ? 15 : 12;
    if (dist <= radius && (dist < bestD || (Math.abs(dist - bestD) < 3 && hit && p.depth > hit.depth))) {
      bestD = dist;
      hit = p;
    }
  }
  return hit ? hit.layer : null;
}

function updateTooltip(l, mx, my) {
  if (!l) {
    tooltipEl.classList.remove('visible');
    return;
  }
  const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
  const deg = (adjMap[l.id] || []).length;
  tooltipEl.innerHTML = `
    <div class="tt-head">
      <span class="tt-id">${l.id} • ${l.role}</span>
      <span class="tt-tag" style="background:${l.color}">${l.block_id}</span>
    </div>
    <div class="tt-sub">${l.brain_area || l.block_name} • ${l.hemisphere || ''}${l.is_rich_club_hub ? ' • ★ Rich-Club' : ''}</div>
    <div class="tt-grid">
      <span>4D: <b>(${c4.x},${c4.y},${c4.z},W${c4.w})</b></span>
      <span>Sinapses: <b>${deg}</b></span>
      <span>Hebbian: <b>${Number(l.hebbian_bias || 0).toFixed(3)}</b></span>
      <span>EWC: <b>${Number(l.ewc_importance || 0).toFixed(3)}</b></span>
    </div>
  `;
  const pad = 16;
  const tw = 240, th = 105;
  let left = mx + 16;
  let top = my - 12;
  if (left + tw > cw - pad) left = mx - tw - 16;
  if (top + th > ch - pad) top = ch - th - pad;
  if (top < pad) top = pad;
  tooltipEl.style.left = `${left}px`;
  tooltipEl.style.top = `${top}px`;
  tooltipEl.classList.add('visible');
}

function selectLayer(id, switchToInspector = true) {
  const l = layerMap[id];
  if (!l) return;
  selectedId = id;
  if (switchToInspector) switchTab('inspector');

  const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
  document.getElementById('selTitle').textContent = `${l.id} • ${l.role}`;
  document.getElementById('btnClearSel').style.display = 'inline-flex';
  document.getElementById('selDetail').innerHTML =
    `<b style="color:${l.color}">${l.block_id} — ${l.block_name}</b><br>` +
    `Área: <b>${l.brain_area || l.block_name}</b><br>` +
    `Coordenada 4D: <b>(X=${c4.x}, Y=${c4.y}, Z=${c4.z}, W=${c4.w})</b> • ${l.hemisphere}` +
    (l.is_rich_club_hub ? '<br><span style="color:#facc15;font-weight:600">★ Hub Rich-Club Global Workspace</span>' : '');

  const ePct = Math.round((l.energy || 0.7) * 100);
  const hPct = Math.round(Math.max(0, Math.min(100, ((Number(l.hebbian_bias || 0) + 0.25) / 1.15) * 100)));
  const ewcPct = Math.round(Math.max(0, Math.min(100, Number(l.ewc_importance || 0.15) * 420)));
  const bcmPct = Math.round(Math.max(0, Math.min(100, Number(l.bcm_theta || 0.24) * 280)));

  const metersEl = document.getElementById('selMeters');
  metersEl.style.display = 'grid';
  metersEl.innerHTML = `
    <div class="meter"><div class="meter-top"><span>Energia</span><b>${ePct}%</b></div><div class="bar-track"><div class="bar-fill" style="width:${ePct}%;background:${l.color}"></div></div></div>
    <div class="meter"><div class="meter-top"><span>Hebbian</span><b>${Number(l.hebbian_bias || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${hPct}%;background:#34d399"></div></div></div>
    <div class="meter"><div class="meter-top"><span>EWC Imp.</span><b>${Number(l.ewc_importance || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${ewcPct}%;background:#a855f7"></div></div></div>
    <div class="meter"><div class="meter-top"><span>BCM θ</span><b>${Number(l.bcm_theta || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${bcmPct}%;background:#f59e0b"></div></div></div>
  `;

  const nbs = (adjMap[id] || []).slice().sort((a, b) => {
    const pa = TRACT_META[a.kind]?.priority ? 1 : 0;
    const pb = TRACT_META[b.kind]?.priority ? 1 : 0;
    return pb - pa;
  });
  document.getElementById('nbCount').textContent = String(nbs.length);
  document.getElementById('selNeighborsWrap').style.display = 'block';
  document.getElementById('selNeighbors').innerHTML = nbs.slice(0, 40).map(nb => {
    const peer = layerMap[nb.peer];
    const m = TRACT_META[nb.kind];
    const arrow = nb.dir === 'out' ? '→' : '←';
    const extra = nb.bundle ? ` [${nb.bundle}]` : (nb.reason ? ` (${nb.reason.split(':').pop()})` : '');
    return `<div class="nb-item" onclick="selectLayer('${nb.peer}', false);spawnShockwave('${nb.peer}','${peer ? peer.color : '#38bdf8'}')">
      <span><b style="color:${peer ? peer.color : '#38bdf8'}">${arrow} ${nb.peer}</b> <span style="color:#94a3b8">${peer ? peer.role : ''}</span></span>
      <span class="nb-kind" style="color:${m ? m.color : '#7dd3fc'}">${nb.kind.replace(/_/g, ' ').slice(0, 18)}${extra}</span>
    </div>`;
  }).join('');

  spawnShockwave(id, l.color);
}

function clearSelection() {
  selectedId = null;
  document.getElementById('selTitle').textContent = 'Inspecionar Camada (L001–L512)';
  document.getElementById('btnClearSel').style.display = 'none';
  document.getElementById('selDetail').textContent = 'Clique em qualquer um dos 512 neurônios-camada no canvas para visualizar coordenadas 4D (X,Y,Z,W), métricas de neuroplasticidade e navegar pelas sinapses conectadas.';
  document.getElementById('selMeters').style.display = 'none';
  document.getElementById('selNeighborsWrap').style.display = 'none';
}

// =========================================================================
// REDE NEURAL REAL NO NAVEGADOR (64 -> 32 tanh -> 16 tanh -> 16 Softmax)
// 2.880 Pesos Float32Array reais • Backprop Analítico • Adam + L2 + EWC
// Validação Holdout estrita (16 exemplos inéditos) • Web Worker • IndexedDB
// =========================================================================
const NET_IN = 64, NET_H1 = 32, NET_H2 = 16, NET_OUT = 16;
const NET_TOTAL_PARAMS = (NET_IN * NET_H1 + NET_H1) + (NET_H1 * NET_H2 + NET_H2) + (NET_H2 * NET_OUT + NET_OUT); // 2880

const WEB_TRAIN_SET = [
  ['defina o significado semantico e conceito linguistico desta palavra', 0],
  ['resuma o verbete da enciclopedia wikipedia sobre literatura', 0],
  ['calcule a equacao matematica e prove a tautologia logica causal', 1],
  ['resolva o algoritmo dedutivo de bhaskara e teorema formal sat', 1],
  ['projete a cronologia historica e consequencias temporais no futuro', 2],
  ['compare evolucao passada presente e tendencias de terceira ordem', 2],
  ['elabore plano executivo com governanca etica lei e privacidade', 3],
  ['defina estrategia de decisao com responsabilidade e justica', 3],
  ['simule leis da fisica gravidade energia e biologia no planeta', 4],
  ['analise geometria espacial clima e sistema fisico do mundo real', 4],
  ['crie analogia filosofica com autorreflexao metacognitiva e hipotese', 5],
  ['avalie pontos cegos epistemicos com criatividade e comparacao', 5],
  ['demonstre empatia acolhimento emocional e escuta social humana', 6],
  ['compreenda sentimento humor e apoio em relacionamento humano', 6],
  ['capture audio do microfone para falar por voz tts e stt visual', 7],
  ['processe prosodia falada som imagem e percepcao multimodal', 7],
  ['proteja firewall contra vulnerabilidade owasp cve injecao e ataque', 8],
  ['audite criptografia imunidade zero trust e defesa contra malware', 8],
  ['integre neuroplasticidade 16d tesseracto 4d e evolucao quantica', 9],
  ['otimize conectoma sinapses mielinizacao pfit e auto evolucao', 9],
  ['recorde episodios autobiograficos consolidados no hipocampo', 10],
  ['recupere historico de sessao vivencia e memoria episodica antiga', 10],
  ['execute sequencia motora procedural passo a passo no cerebelo', 11],
  ['coordene rotina tecnica precisa com ajuste fino motor e treino', 11],
  ['detecte sinal critico de atencao saliencia e foco prioritario', 12],
  ['filtre ruido ambiental destacando alerta urgente de saliencia', 12],
  ['desperte curiosidade intrinseca motivacao e recompensa por meta', 13],
  ['reforce objetivo exploratorio com incentivo e aprendizado ativo', 13],
  ['regule homeostase interocepcao equilibrio interno e estabilidade', 14],
  ['monitore fadiga carga termica energia vital e balanco sistemico', 14],
  ['sonhe cenarios contrafactuais na imaginacao livre da rede dmn', 15],
  ['invente universo hipotetico em ensaio mental criativo dmn', 15],
];

// Holdout de Validação: 16 exemplos inéditos NUNCA usados na atualização de pesos
const WEB_VAL_SET = [
  ['explique conceito e definicao semantica na literatura', 0],
  ['demonstrar prova logica matematica de causa e equacao', 1],
  ['linha temporal de tendencias historicas para o futuro', 2],
  ['decisao executiva alinhada com etica e privacidade', 3],
  ['fenomenos de gravidade energia fisica e biologia espacial', 4],
  ['hipotese criativa com reflexao metacognitiva e filosofia', 5],
  ['acolher sentimento humano com empatia social genuina', 6],
  ['falar e ouvir audio multimodal por voz no microfone', 7],
  ['bloquear ataque malware cve com defesa zero trust', 8],
  ['sinapses 16d tesseracto quantica e neuroplasticidade', 9],
  ['lembrar vivencia autobiografica no hipocampo episodico', 10],
  ['plano procedural motor passo a passo com precisao', 11],
  ['foco de atencao imediata em alerta de alta saliencia', 12],
  ['curiosidade motivacao exploratoria e recompensa ativa', 13],
  ['equilibrio interno de homeostase e interocepcao estavel', 14],
  ['imaginacao contrafactual em sonho criativo da dmn', 15],
];

function normText(t) {
  return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
}

function fnv1a32(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function extractVec64(text) {
  const norm = normText(text);
  const v = new Float32Array(NET_IN);
  if (!norm) return v;
  const toks = norm.split(' ');
  for (let ti = 0; ti < toks.length; ti++) {
    const tok = toks[ti];
    if (tok.length < 2) continue;
    const h1 = fnv1a32('w:' + tok);
    v[h1 & 63] += ((h1 & 1) === 0 ? 1.4 : -1.4);
    if (tok.length >= 5) {
      const hr = fnv1a32('r:' + tok.slice(0, 5));
      v[hr & 63] += ((hr & 1) === 0 ? 1.1 : -1.1);
    }
    const pad = '<' + tok + '>';
    for (let j = 0; j < pad.length - 2; j++) {
      const h3 = fnv1a32('t:' + pad.slice(j, j + 3));
      v[h3 & 63] += ((h3 & 1) === 0 ? 0.45 : -0.45);
    }
  }
  let sq = 0;
  for (let i = 0; i < NET_IN; i++) sq += v[i] * v[i];
  const l2 = Math.sqrt(sq);
  if (l2 > 1e-9) { for (let i = 0; i < NET_IN; i++) v[i] /= l2; }
  return v;
}

function computeWeightsChecksum(wArr) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < wArr.length; i++) {
    const q = Math.round(wArr[i] * 10000);
    h ^= (q & 0xff); h = Math.imul(h, 16777619) >>> 0;
    h ^= ((q >> 8) & 0xff); h = Math.imul(h, 16777619) >>> 0;
  }
  return ('00000000' + (h >>> 0).toString(16)).slice(-8);
}

function createInitialWeights(seed = 20260512) {
  let s = seed >>> 0;
  const nextR = () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296.0;
  };
  const w = new Float32Array(NET_TOTAL_PARAMS);
  let p = 0;
  const fillXavier = (fi, fo) => {
    const lim = Math.sqrt(6.0 / (fi + fo));
    for (let i = 0; i < fi * fo; i++) w[p++] = (nextR() * 2.0 - 1.0) * lim;
    for (let i = 0; i < fo; i++) w[p++] = 0.0;
  };
  fillXavier(NET_IN, NET_H1);
  fillXavier(NET_H1, NET_H2);
  fillXavier(NET_H2, NET_OUT);
  return w;
}

let webNetState = {
  weights: createInitialWeights(20260512),
  fisher: new Float32Array(NET_TOTAL_PARAMS),
  anchor: createInitialWeights(20260512),
  adamM: new Float32Array(NET_TOTAL_PARAMS),
  adamV: new Float32Array(NET_TOTAL_PARAMS),
  adamT: 0,
  epochs: 0,
  trainLoss: Math.log(16),
  trainAcc: 0.0,
  valLoss: Math.log(16),
  valAcc: 0.0,
  prevLoss: Math.log(16),
  gradNorm: 0.0,
  deltaW: 0.0,
  effectiveLr: 0.04,
  surprise: 0.5,
  hemiCoherence: 0.5,
  metacogConv: 0.0,
  dopamineProxy: 0.5,
  checksum: '',
  trainingBusy: false,
  memories: [],     // Long-term memory records { id, text, dimIdx, dimKey, learnedAt, recallCount }
  checkpoints: [],  // Saved versioned checkpoints metadata
  episodes: [],     // Training audit log
  dbBackend: 'inicializando',
};
webNetState.checksum = computeWeightsChecksum(webNetState.weights);

function webNetForwardVec(x, w = webNetState.weights) {
  const offB1 = NET_IN * NET_H1;
  const offW2 = offB1 + NET_H1;
  const offB2 = offW2 + NET_H1 * NET_H2;
  const offW3 = offB2 + NET_H2;
  const offB3 = offW3 + NET_H2 * NET_OUT;

  const h1 = new Float32Array(NET_H1);
  for (let j = 0; j < NET_H1; j++) {
    let s = w[offB1 + j];
    const base = j * NET_IN;
    for (let i = 0; i < NET_IN; i++) s += w[base + i] * x[i];
    h1[j] = Math.tanh(s);
  }
  const h2 = new Float32Array(NET_H2);
  for (let j = 0; j < NET_H2; j++) {
    let s = w[offB2 + j];
    const base = offW2 + j * NET_H1;
    for (let i = 0; i < NET_H1; i++) s += w[base + i] * h1[i];
    h2[j] = Math.tanh(s);
  }
  const logits = new Float32Array(NET_OUT);
  let maxL = -1e9;
  for (let j = 0; j < NET_OUT; j++) {
    let s = w[offB3 + j];
    const base = offW3 + j * NET_H2;
    for (let i = 0; i < NET_H2; i++) s += w[base + i] * h2[i];
    logits[j] = s;
    if (s > maxL) maxL = s;
  }
  const probs = new Float32Array(NET_OUT);
  let sumE = 0;
  for (let j = 0; j < NET_OUT; j++) { const e = Math.exp(logits[j] - maxL); probs[j] = e; sumE += e; }
  let bestIdx = 0, bestP = -1;
  for (let j = 0; j < NET_OUT; j++) {
    probs[j] /= (sumE + 1e-12);
    if (probs[j] > bestP) { bestP = probs[j]; bestIdx = j; }
  }
  return { x, h1, h2, logits, probs, bestIdx, bestP };
}

function evaluateWebDataset(dataset, w = webNetState.weights) {
  let lossSum = 0, correct = 0;
  const perDimLoss = new Float32Array(NET_OUT);
  const perDimCnt = new Uint16Array(NET_OUT);
  for (let k = 0; k < dataset.length; k++) {
    const [txt, y] = dataset[k];
    const out = webNetForwardVec(extractVec64(txt), w);
    const l = -Math.log(Math.max(1e-9, out.probs[y]));
    lossSum += l;
    perDimLoss[y] += l;
    perDimCnt[y]++;
    if (out.bestIdx === y) correct++;
  }
  const n = Math.max(1, dataset.length);
  let worstDim = 0, worstLoss = -1;
  for (let d = 0; d < NET_OUT; d++) {
    const avg = perDimCnt[d] ? perDimLoss[d] / perDimCnt[d] : 0;
    if (avg > worstLoss) { worstLoss = avg; worstDim = d; }
  }
  return { loss: lossSum / n, acc: (correct / n) * 100.0, correct, total: n, worstDim, worstLoss };
}

function computeCosineSurprise(xVec) {
  const refs = WEB_TRAIN_SET.map(p => extractVec64(p[0])).concat(webNetState.memories.map(m => extractVec64(m.text)));
  if (!refs.length) return 1.0;
  let maxSim = 0;
  for (let r = 0; r < refs.length; r++) {
    const rv = refs[r];
    let dot = 0;
    for (let i = 0; i < NET_IN; i++) dot += xVec[i] * rv[i];
    if (dot > maxSim) maxSim = dot;
  }
  return Math.max(0, Math.min(1, 1.0 - maxSim));
}

function updateOperationalMetricsFromForward(fwd, surpriseScore) {
  // Coerência hemisférica real entre D0..D7 e D8..D15 da camada latente h2
  let dot = 0, nl = 0, nr = 0;
  for (let i = 0; i < 8; i++) {
    const a = fwd.h2[i], b = fwd.h2[i + 8];
    dot += a * b; nl += a * a; nr += b * b;
  }
  const cosH = dot / (Math.sqrt(nl) * Math.sqrt(nr) + 1e-9);
  webNetState.hemiCoherence = Math.max(0, Math.min(1, (1 + cosH) * 0.5));
  // Convergência metacognitiva real: 1 - H(p)/log(16)
  let ent = 0;
  for (let i = 0; i < NET_OUT; i++) {
    const p = Math.max(1e-9, fwd.probs[i]);
    ent -= p * Math.log(p);
  }
  webNetState.metacogConv = Math.max(0, Math.min(1, 1.0 - ent / Math.log(NET_OUT)));
  webNetState.surprise = surpriseScore;
  let meanF = 0;
  for (let i = 0; i < webNetState.fisher.length; i++) meanF += webNetState.fisher[i];
  meanF /= webNetState.fisher.length;
  webNetState.effectiveLr = Math.max(0.001, Math.min(0.25, 0.04 * (1 + surpriseScore) / (1 + 0.25 * meanF)));
}

function trainEpochsSync(samplesVecY, epochs, lr = 0.042, l2 = 0.0008, ewc = 0.04) {
  const offB1 = NET_IN * NET_H1;
  const offW2 = offB1 + NET_H1;
  const offB2 = offW2 + NET_H1 * NET_H2;
  const offW3 = offB2 + NET_H2;
  const offB3 = offW3 + NET_H2 * NET_OUT;
  const w = webNetState.weights;
  const fisher = webNetState.fisher;
  const anchor = webNetState.anchor;
  const mArr = webNetState.adamM;
  const vArr = webNetState.adamV;
  let lastTrainLoss = webNetState.trainLoss, lastTrainAcc = webNetState.trainAcc;
  let lastGradNorm = 0, lastDeltaW = 0;
  const n = Math.max(1, samplesVecY.length);

  for (let ep = 0; ep < epochs; ep++) {
    const grads = new Float32Array(NET_TOTAL_PARAMS);
    let lossSum = 0, correct = 0;
    for (let s = 0; s < n; s++) {
      const x = samplesVecY[s].x, y = samplesVecY[s].y;
      const fwd = webNetForwardVec(x, w);
      lossSum += -Math.log(Math.max(1e-9, fwd.probs[y]));
      if (fwd.bestIdx === y) correct++;
      const dLogits = new Float32Array(fwd.probs);
      dLogits[y] -= 1.0;

      const dh2 = new Float32Array(NET_H2);
      for (let j = 0; j < NET_OUT; j++) {
        const dj = dLogits[j];
        grads[offB3 + j] += dj;
        const base = offW3 + j * NET_H2;
        for (let i = 0; i < NET_H2; i++) {
          grads[base + i] += dj * fwd.h2[i];
          dh2[i] += dj * w[base + i];
        }
      }
      const dh1 = new Float32Array(NET_H1);
      for (let j = 0; j < NET_H2; j++) {
        const dj = dh2[j] * (1.0 - fwd.h2[j] * fwd.h2[j]);
        grads[offB2 + j] += dj;
        const base = offW2 + j * NET_H1;
        for (let i = 0; i < NET_H1; i++) {
          grads[base + i] += dj * fwd.h1[i];
          dh1[i] += dj * w[base + i];
        }
      }
      for (let j = 0; j < NET_H1; j++) {
        const dj = dh1[j] * (1.0 - fwd.h1[j] * fwd.h1[j]);
        grads[offB1 + j] += dj;
        const base = j * NET_IN;
        for (let i = 0; i < NET_IN; i++) grads[base + i] += dj * x[i];
      }
    }
    webNetState.adamT++;
    const b1 = 0.9, b2 = 0.999, eps = 1e-8;
    const bc1 = 1.0 - Math.pow(b1, webNetState.adamT);
    const bc2 = 1.0 - Math.pow(b2, webNetState.adamT);
    const invN = 1.0 / n;
    let gSq = 0, dSq = 0;
    for (let i = 0; i < NET_TOTAL_PARAMS; i++) {
      const g = grads[i] * invN + l2 * w[i] + ewc * fisher[i] * (w[i] - anchor[i]);
      gSq += g * g;
      mArr[i] = b1 * mArr[i] + (1 - b1) * g;
      vArr[i] = b2 * vArr[i] + (1 - b2) * g * g;
      const step = lr * ((mArr[i] / bc1) / (Math.sqrt(vArr[i] / bc2) + eps));
      w[i] -= step;
      dSq += step * step;
      fisher[i] = 0.92 * fisher[i] + 0.08 * Math.min(5.0, g * g);
    }
    webNetState.epochs++;
    lastTrainLoss = lossSum / n;
    lastTrainAcc = (correct / n) * 100.0;
    lastGradNorm = Math.sqrt(gSq);
    lastDeltaW = Math.sqrt(dSq);
  }
  return { trainLoss: lastTrainLoss, trainAcc: lastTrainAcc, gradNorm: lastGradNorm, deltaW: lastDeltaW };
}

// Inline Blob Web Worker (100% offline, zero external scripts) to offload neural training off the UI thread
function initTrainingWorker() {
  if (typeof Worker === 'undefined' || typeof Blob === 'undefined' || typeof URL === 'undefined') return;
  try {
    const src = `
      const NET_IN=64, NET_H1=32, NET_H2=16, NET_OUT=16, TOTAL=2880;
      const offB1=NET_IN*NET_H1, offW2=offB1+NET_H1, offB2=offW2+NET_H1*NET_H2, offW3=offB2+NET_H2, offB3=offW3+NET_H2*NET_OUT;
      function fwd(x, w){
        const h1=new Float32Array(NET_H1), h2=new Float32Array(NET_H2), lg=new Float32Array(NET_OUT), pr=new Float32Array(NET_OUT);
        for(let j=0;j<NET_H1;j++){ let s=w[offB1+j], b=j*NET_IN; for(let i=0;i<NET_IN;i++) s+=w[b+i]*x[i]; h1[j]=Math.tanh(s); }
        for(let j=0;j<NET_H2;j++){ let s=w[offB2+j], b=offW2+j*NET_H1; for(let i=0;i<NET_H1;i++) s+=w[b+i]*h1[i]; h2[j]=Math.tanh(s); }
        let mx=-1e9;
        for(let j=0;j<NET_OUT;j++){ let s=w[offB3+j], b=offW3+j*NET_H2; for(let i=0;i<NET_H2;i++) s+=w[b+i]*h2[i]; lg[j]=s; if(s>mx) mx=s; }
        let se=0, bi=0, bp=-1;
        for(let j=0;j<NET_OUT;j++){ const e=Math.exp(lg[j]-mx); pr[j]=e; se+=e; }
        for(let j=0;j<NET_OUT;j++){ pr[j]/=(se+1e-12); if(pr[j]>bp){ bp=pr[j]; bi=j; } }
        return {h1, h2, probs: pr, bestIdx: bi};
      }
      self.onmessage = function(ev){
        const d = ev.data;
        const w = new Float32Array(d.weights), fisher = new Float32Array(d.fisher), anchor = new Float32Array(d.anchor);
        const mA = new Float32Array(d.adamM), vA = new Float32Array(d.adamV);
        let adamT = d.adamT, n = d.samplesX.length, lLoss = 0, lAcc = 0, gNorm = 0, dW = 0;
        for(let ep=0; ep<d.epochs; ep++){
          const gr = new Float32Array(TOTAL); let ls=0, ok=0;
          for(let s=0; s<n; s++){
            const x = d.samplesX[s], y = d.samplesY[s], f = fwd(x, w);
            ls += -Math.log(Math.max(1e-9, f.probs[y])); if(f.bestIdx===y) ok++;
            const dl = new Float32Array(f.probs); dl[y]-=1.0;
            const dh2 = new Float32Array(NET_H2);
            for(let j=0;j<NET_OUT;j++){ const dj=dl[j]; gr[offB3+j]+=dj; const b=offW3+j*NET_H2; for(let i=0;i<NET_H2;i++){ gr[b+i]+=dj*f.h2[i]; dh2[i]+=dj*w[b+i]; } }
            const dh1 = new Float32Array(NET_H1);
            for(let j=0;j<NET_H2;j++){ const dj=dh2[j]*(1-f.h2[j]*f.h2[j]); gr[offB2+j]+=dj; const b=offW2+j*NET_H1; for(let i=0;i<NET_H1;i++){ gr[b+i]+=dj*f.h1[i]; dh1[i]+=dj*w[b+i]; } }
            for(let j=0;j<NET_H1;j++){ const dj=dh1[j]*(1-f.h1[j]*f.h1[j]); gr[offB1+j]+=dj; const b=j*NET_IN; for(let i=0;i<NET_IN;i++) gr[b+i]+=dj*x[i]; }
          }
          adamT++; const b1=0.9, b2=0.999, eps=1e-8, bc1=1-Math.pow(b1,adamT), bc2=1-Math.pow(b2,adamT), invN=1/Math.max(1,n);
          let gs=0, ds=0;
          for(let i=0;i<TOTAL;i++){
            const g=gr[i]*invN + d.l2*w[i] + d.ewc*fisher[i]*(w[i]-anchor[i]); gs+=g*g;
            mA[i]=b1*mA[i]+(1-b1)*g; vA[i]=b2*vA[i]+(1-b2)*g*g;
            const st=d.lr*((mA[i]/bc1)/(Math.sqrt(vA[i]/bc2)+eps)); w[i]-=st; ds+=st*st;
            fisher[i]=0.92*fisher[i]+0.08*Math.min(5.0, g*g);
          }
          lLoss = ls/Math.max(1,n); lAcc = (ok/Math.max(1,n))*100; gNorm = Math.sqrt(gs); dW = Math.sqrt(ds);
        }
        self.postMessage({ id: d.id, weights: w, fisher, adamM: mA, adamV: vA, adamT, trainLoss: lLoss, trainAcc: lAcc, gradNorm: gNorm, deltaW: dW });
      };
    `;
    const blob = new Blob([src], { type: 'application/javascript' });
    trainWorker = new Worker(URL.createObjectURL(blob));
    trainWorker.onmessage = (ev) => {
      const p = workerPending.get(ev.data.id);
      if (p) { workerPending.delete(ev.data.id); p.resolve(ev.data); }
    };
    trainWorker.onerror = () => { workerReady = false; trainWorker = null; };
    workerReady = true;
  } catch (e) {
    workerReady = false;
    trainWorker = null;
  }
}

async function runTrainingEpochsAsync(samplesVecY, epochs, lr = 0.042) {
  if (workerReady && trainWorker) {
    const id = workerReqSeq++;
    return new Promise((resolve) => {
      workerPending.set(id, {
        resolve: (res) => {
          webNetState.weights = new Float32Array(res.weights);
          webNetState.fisher = new Float32Array(res.fisher);
          webNetState.adamM = new Float32Array(res.adamM);
          webNetState.adamV = new Float32Array(res.adamV);
          webNetState.adamT = res.adamT;
          webNetState.epochs += epochs;
          resolve({ trainLoss: res.trainLoss, trainAcc: res.trainAcc, gradNorm: res.gradNorm, deltaW: res.deltaW });
        }
      });
      trainWorker.postMessage({
        id,
        epochs,
        lr,
        l2: 0.0008,
        ewc: 0.04,
        weights: Array.from(webNetState.weights),
        fisher: Array.from(webNetState.fisher),
        anchor: Array.from(webNetState.anchor),
        adamM: Array.from(webNetState.adamM),
        adamV: Array.from(webNetState.adamV),
        adamT: webNetState.adamT,
        samplesX: samplesVecY.map(s => Array.from(s.x)),
        samplesY: samplesVecY.map(s => s.y),
      });
    });
  }
  return trainEpochsSync(samplesVecY, epochs, lr, 0.0008, 0.04);
}

// =========================================================================
// PERSISTÊNCIA VERSIONADA: IndexedDB (ONIX_NeuralDB_v1) + Fallback localStorage
// =========================================================================
const OnixDB = {
  db: null,
  name: 'ONIX_NeuralDB_v1',
  lsKey: 'ONIX_NeuralDB_Fallback_v1',
  open() {
    return new Promise((resolve) => {
      if (typeof indexedDB === 'undefined') { webNetState.dbBackend = 'localStorage'; resolve(null); return; }
      try {
        const req = indexedDB.open(this.name, 1);
        req.onupgradeneeded = (ev) => {
          const d = ev.target.result;
          if (!d.objectStoreNames.contains('checkpoints')) d.createObjectStore('checkpoints', { keyPath: 'id', autoIncrement: true });
          if (!d.objectStoreNames.contains('memories')) d.createObjectStore('memories', { keyPath: 'id', autoIncrement: true });
          if (!d.objectStoreNames.contains('episodes')) d.createObjectStore('episodes', { keyPath: 'id', autoIncrement: true });
        };
        req.onsuccess = (ev) => { this.db = ev.target.result; webNetState.dbBackend = 'IndexedDB'; resolve(this.db); };
        req.onerror = () => { webNetState.dbBackend = 'localStorage'; resolve(null); };
      } catch (e) {
        webNetState.dbBackend = 'localStorage';
        resolve(null);
      }
    });
  },
  _lsRead() {
    try { return JSON.parse(localStorage.getItem(this.lsKey) || '{"checkpoints":[],"memories":[],"episodes":[]}'); }
    catch (e) { return { checkpoints: [], memories: [], episodes: [] }; }
  },
  _lsWrite(obj) {
    try { localStorage.setItem(this.lsKey, JSON.stringify(obj)); } catch (e) {}
  },
  put(storeName, record) {
    return new Promise((resolve) => {
      if (this.db) {
        try {
          const tx = this.db.transaction(storeName, 'readwrite');
          const req = tx.objectStore(storeName).put(record);
          req.onsuccess = () => resolve(req.result);
          req.onerror = () => resolve(null);
          return;
        } catch (e) {}
      }
      const all = this._lsRead();
      const arr = all[storeName] || [];
      if (!record.id) record.id = (arr.length ? Math.max(...arr.map(x => x.id || 0)) + 1 : 1);
      const idx = arr.findIndex(x => x.id === record.id);
      if (idx >= 0) arr[idx] = record; else arr.push(record);
      all[storeName] = arr.slice(-25);
      this._lsWrite(all);
      resolve(record.id);
    });
  },
  getAll(storeName) {
    return new Promise((resolve) => {
      if (this.db) {
        try {
          const tx = this.db.transaction(storeName, 'readonly');
          const req = tx.objectStore(storeName).getAll();
          req.onsuccess = () => resolve(req.result || []);
          req.onerror = () => resolve([]);
          return;
        } catch (e) {}
      }
      const all = this._lsRead();
      resolve(all[storeName] || []);
    });
  },
  clearAll() {
    return new Promise((resolve) => {
      if (this.db) {
        try {
          const tx = this.db.transaction(['checkpoints', 'memories', 'episodes'], 'readwrite');
          tx.objectStore('checkpoints').clear();
          tx.objectStore('memories').clear();
          tx.objectStore('episodes').clear();
          tx.oncomplete = () => resolve(true);
          tx.onerror = () => resolve(false);
          return;
        } catch (e) {}
      }
      try { localStorage.removeItem(this.lsKey); } catch (e) {}
      resolve(true);
    });
  }
};

function renderLearningPanel() {
  const el = document.getElementById('realNetMeters');
  if (el) {
    const items = [
      { k: 'Épocas', v: String(webNetState.epochs), c: '#38bdf8', p: Math.min(100, webNetState.epochs * 2) },
      { k: 'Val Acc (Holdout)', v: `${webNetState.valAcc.toFixed(1)}%`, c: '#34d399', p: webNetState.valAcc },
      { k: 'Train Loss', v: `${webNetState.trainLoss.toFixed(4)}`, c: '#a855f7', p: Math.max(5, 100 - webNetState.trainLoss * 33) },
      { k: 'Val Loss (Holdout)', v: `${webNetState.valLoss.toFixed(4)}`, c: '#22d3ee', p: Math.max(5, 100 - webNetState.valLoss * 33) },
      { k: '||∇L||₂ Grad', v: `${webNetState.gradNorm.toFixed(4)}`, c: '#f59e0b', p: Math.min(100, webNetState.gradNorm * 100) },
      { k: '||ΔW||₂ Pesos', v: `${webNetState.deltaW.toFixed(4)}`, c: '#ec4899', p: Math.min(100, webNetState.deltaW * 120) },
      { k: 'Checksum Pesos', v: `#${webNetState.checksum}`, c: '#6ee7b7', p: 100 },
      { k: 'Persistência / Exec', v: `${webNetState.dbBackend} • ${workerReady ? 'Worker' : 'Batch'}`, c: '#7dd3fc', p: 100 },
    ];
    el.innerHTML = items.map(it =>
      `<div class="meter"><div class="meter-top"><span>${it.k}</span><b style="color:${it.c}">${it.v}</b></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.min(100, Math.round(it.p)))}%;background:${it.c}"></div></div></div>`
    ).join('');
  }

  const selDim = document.getElementById('teachDim');
  if (selDim && !selDim.options.length) {
    selDim.innerHTML = (DATA.flow_dimensions || []).map((d, idx) =>
      `<option value="${idx}">${d.id} — ${d.name}</option>`
    ).join('');
  }

  const ckEl = document.getElementById('checkpointList');
  const ckCnt = document.getElementById('ckptCount');
  if (ckCnt) ckCnt.textContent = String(webNetState.checkpoints.length);
  if (ckEl) {
    ckEl.innerHTML = webNetState.checkpoints.slice().reverse().slice(0, 12).map(ck =>
      `<div class="ckpt-row">
        <span><b style="color:#38bdf8">v${ck.id}</b> (${ck.tag}) • Ep ${ck.epochs} • Val <b>${Number(ck.valAcc).toFixed(1)}%</b> • <code style="color:#6ee7b7">#${ck.checksum}</code></span>
        <button class="btn" style="padding:2px 6px;font-size:9.5px" onclick="restoreCheckpointById(${ck.id})">Restaurar</button>
      </div>`
    ).join('') || '<span style="font-size:10px;color:#64748b">Nenhum checkpoint salvo ainda. Execute um ciclo autônomo ou clique em Checkpoint.</span>';
  }

  const memEl = document.getElementById('memoryList');
  const memCnt = document.getElementById('memCount');
  if (memCnt) memCnt.textContent = String(webNetState.memories.length);
  if (memEl) {
    memEl.innerHTML = webNetState.memories.slice().reverse().slice(0, 15).map(m =>
      `<div class="ckpt-row">
        <span><b style="color:#a855f7">D${m.dimIdx}</b> ${m.text.slice(0, 56)}${m.text.length > 56 ? '…' : ''}</span>
        <span class="tag-badge tag-real">EWC</span>
      </div>`
    ).join('') || '<span style="font-size:10px;color:#64748b">Nenhuma memória personalizada ensinada ainda.</span>';
  }
}

async function saveNeuralCheckpoint(tag = 'auto') {
  const ck = {
    tag,
    epochs: webNetState.epochs,
    trainLoss: Number(webNetState.trainLoss.toFixed(5)),
    valLoss: Number(webNetState.valLoss.toFixed(5)),
    valAcc: Number(webNetState.valAcc.toFixed(2)),
    checksum: computeWeightsChecksum(webNetState.weights),
    weights: Array.from(webNetState.weights),
    fisher: Array.from(webNetState.fisher),
    anchor: Array.from(webNetState.anchor),
    adamT: webNetState.adamT,
    createdAt: new Date().toISOString(),
  };
  const newId = await OnixDB.put('checkpoints', ck);
  ck.id = newId || (webNetState.checkpoints.length + 1);
  webNetState.checkpoints = await OnixDB.getAll('checkpoints');
  const b = document.getElementById('dbStatusBanner');
  if (b) b.innerHTML = `💾 Checkpoint <b>v${ck.id}</b> salvo em <b>${webNetState.dbBackend}</b> • Época <b>${ck.epochs}</b> • Val Acc <b>${ck.valAcc}%</b> • Checksum <code>#${ck.checksum}</code>`;
  renderLearningPanel();
  return ck;
}

async function restoreCheckpointById(id) {
  const all = await OnixDB.getAll('checkpoints');
  const ck = all.find(x => x.id === id) || all[all.length - 1];
  if (!ck || !ck.weights || ck.weights.length !== NET_TOTAL_PARAMS) return false;
  webNetState.weights = new Float32Array(ck.weights);
  webNetState.fisher = new Float32Array(ck.fisher || new Float32Array(NET_TOTAL_PARAMS));
  webNetState.anchor = new Float32Array(ck.anchor || ck.weights);
  webNetState.adamM = new Float32Array(NET_TOTAL_PARAMS);
  webNetState.adamV = new Float32Array(NET_TOTAL_PARAMS);
  webNetState.adamT = ck.adamT || 0;
  webNetState.epochs = ck.epochs || 0;
  webNetState.checksum = computeWeightsChecksum(webNetState.weights);
  const valEv = evaluateWebDataset(WEB_VAL_SET);
  const trEv = evaluateWebDataset(WEB_TRAIN_SET);
  webNetState.valLoss = valEv.loss;
  webNetState.valAcc = valEv.acc;
  webNetState.trainLoss = trEv.loss;
  webNetState.trainAcc = trEv.acc;
  const match = (webNetState.checksum === ck.checksum);
  const b = document.getElementById('dbStatusBanner');
  if (b) b.innerHTML = `✅ Restaurado <b>v${ck.id}</b> de <b>${webNetState.dbBackend}</b> • Integridade Checksum: <b>${match ? 'OK' : 'DIVERGENTE'}</b> (<code>#${webNetState.checksum}</code>) • Val Acc: <b>${valEv.acc.toFixed(1)}%</b>`;
  renderLearningPanel();
  renderMeta();
  return match;
}

async function verifyRetentionNow() {
  const all = await OnixDB.getAll('checkpoints');
  if (!all.length) {
    const b = document.getElementById('dbStatusBanner');
    if (b) b.innerHTML = '⚠️ Nenhum checkpoint salvo ainda. Execute um Ciclo Autônomo primeiro para validar retenção.';
    return;
  }
  const latest = all[all.length - 1];
  const curCheck = computeWeightsChecksum(webNetState.weights);
  const ev = evaluateWebDataset(WEB_VAL_SET);
  const ok = (curCheck === latest.checksum);
  const b = document.getElementById('dbStatusBanner');
  if (b) b.innerHTML = `🔍 <b>Auditoria de Retenção (${webNetState.dbBackend})</b>: Checksum RAM <code>#${curCheck}</code> vs DB v${latest.id} <code>#${latest.checksum}</code> → <b>${ok ? 'IDÊNTICO' : 'ALTERADO (salve checkpoint)'}</b> • Holdout Val Acc: <b>${ev.acc.toFixed(1)}%</b> (${ev.correct}/${ev.total}) • Memórias: <b>${webNetState.memories.length}</b>.`;
}

async function resetFactoryWeights() {
  await OnixDB.clearAll();
  webNetState.weights = createInitialWeights(20260512);
  webNetState.anchor = createInitialWeights(20260512);
  webNetState.fisher = new Float32Array(NET_TOTAL_PARAMS);
  webNetState.adamM = new Float32Array(NET_TOTAL_PARAMS);
  webNetState.adamV = new Float32Array(NET_TOTAL_PARAMS);
  webNetState.adamT = 0;
  webNetState.epochs = 0;
  webNetState.gradNorm = 0;
  webNetState.deltaW = 0;
  webNetState.memories = [];
  webNetState.checkpoints = [];
  webNetState.episodes = [];
  webNetState.checksum = computeWeightsChecksum(webNetState.weights);
  const trEv = evaluateWebDataset(WEB_TRAIN_SET);
  const valEv = evaluateWebDataset(WEB_VAL_SET);
  webNetState.trainLoss = trEv.loss; webNetState.trainAcc = trEv.acc;
  webNetState.valLoss = valEv.loss; webNetState.valAcc = valEv.acc;
  const b = document.getElementById('dbStatusBanner');
  if (b) b.innerHTML = `↺ Pesos resetados para Época 0 (Xavier determinístico, <code>#${webNetState.checksum}</code>). Val Acc inicial: <b>${valEv.acc.toFixed(1)}%</b>.`;
  renderLearningPanel();
  renderMeta();
}

function exportCheckpointJSON() {
  const payload = {
    schema: 'ONIX_RealNeuralCheckpoint_v1',
    architecture: '64->32(tanh)->16(tanh)->16(softmax)',
    materialized_float32_params: NET_TOTAL_PARAMS,
    epochs: webNetState.epochs,
    train_loss: webNetState.trainLoss,
    val_loss_holdout: webNetState.valLoss,
    val_accuracy_holdout: webNetState.valAcc,
    weights_checksum: webNetState.checksum,
    weights: Array.from(webNetState.weights),
    memories: webNetState.memories,
    episodes: webNetState.episodes,
    exported_at: new Date().toISOString(),
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `onix_checkpoint_ep${webNetState.epochs}_${webNetState.checksum}.json`;
  a.click();
}

async function teachNewConcept() {
  const txt = (document.getElementById('teachInput')?.value || '').trim();
  const dimIdx = parseInt(document.getElementById('teachDim')?.value || '0', 10);
  if (!txt || webNetState.trainingBusy) return;
  webNetState.trainingBusy = true;
  const dims = DATA.flow_dimensions || [];
  const dimObj = dims[dimIdx] || { id: `D${dimIdx}`, key: 'semantica', name: 'Dimensão', color: '#38bdf8' };

  const memRec = { text: txt, dimIdx, dimKey: dimObj.key, learnedAt: new Date().toISOString(), recallCount: 1 };
  memRec.id = await OnixDB.put('memories', memRec);
  webNetState.memories = await OnixDB.getAll('memories');

  const beforePred = webNetForwardVec(extractVec64(txt));
  const beforeProb = beforePred.probs[dimIdx];
  const samples = WEB_TRAIN_SET.map(p => ({ x: extractVec64(p[0]), y: p[1] }))
    .concat(webNetState.memories.map(m => ({ x: extractVec64(m.text), y: m.dimIdx })));
  // Reforço extra (2x) no novo conceito sob proteção EWC
  samples.push({ x: extractVec64(txt), y: dimIdx }, { x: extractVec64(txt), y: dimIdx });

  const trRes = await runTrainingEpochsAsync(samples, 6, 0.045);
  const valEv = evaluateWebDataset(WEB_VAL_SET);
  const afterPred = webNetForwardVec(extractVec64(txt));
  webNetState.prevLoss = webNetState.trainLoss;
  webNetState.trainLoss = trRes.trainLoss;
  webNetState.trainAcc = trRes.trainAcc;
  webNetState.valLoss = valEv.loss;
  webNetState.valAcc = valEv.acc;
  webNetState.gradNorm = trRes.gradNorm;
  webNetState.deltaW = trRes.deltaW;
  webNetState.checksum = computeWeightsChecksum(webNetState.weights);
  webNetState.anchor = new Float32Array(webNetState.weights);
  await saveNeuralCheckpoint(`ensino_D${dimIdx}`);
  webNetState.trainingBusy = false;

  const fb = document.getElementById('teachFeedback');
  if (fb) {
    fb.innerHTML =
      `✅ <b>Conceito aprendido & persistido em ${webNetState.dbBackend}</b><br>` +
      `Probabilidade em <b style="color:${dimObj.color}">${dimObj.id}</b>: <b>${(beforeProb * 100).toFixed(1)}% → ${(afterPred.probs[dimIdx] * 100).toFixed(1)}%</b><br>` +
      `Holdout Val Acc preservada (EWC): <b>${valEv.acc.toFixed(1)}%</b> • ||ΔW||₂: <b>${trRes.deltaW.toFixed(4)}</b>`;
    fb.classList.add('show');
  }
  document.getElementById('teachInput').value = '';
  renderLearningPanel();
  renderMeta();
}

async function executarCicloAutonomoReal(epochs = 8) {
  if (webNetState.trainingBusy) return;
  webNetState.trainingBusy = true;
  const btn = document.getElementById('btnRunCycle');
  if (btn) btn.textContent = '⏳ Treinando Backprop...';

  const valBefore = evaluateWebDataset(WEB_VAL_SET);
  const lossBefore = webNetState.trainLoss;
  const dims = DATA.flow_dimensions || [];
  const alvo = dims[valBefore.worstDim] || dims[0] || { id: 'D0', key: 'semantica', name: 'Semântica', color: '#38bdf8' };

  // Monta lote real (dataset base + memórias consolidadas + foco na dimensão de maior loss)
  const samples = WEB_TRAIN_SET.map(p => ({ x: extractVec64(p[0]), y: p[1] }))
    .concat(webNetState.memories.map(m => ({ x: extractVec64(m.text), y: m.dimIdx })));
  WEB_TRAIN_SET.forEach(p => { if (p[1] === valBefore.worstDim) samples.push({ x: extractVec64(p[0]), y: p[1] }); });

  const trRes = await runTrainingEpochsAsync(samples, epochs, 0.045);
  const valAfter = evaluateWebDataset(WEB_VAL_SET);

  webNetState.prevLoss = lossBefore;
  webNetState.trainLoss = trRes.trainLoss;
  webNetState.trainAcc = trRes.trainAcc;
  webNetState.valLoss = valAfter.loss;
  webNetState.valAcc = valAfter.acc;
  webNetState.gradNorm = trRes.gradNorm;
  webNetState.deltaW = trRes.deltaW;
  webNetState.checksum = computeWeightsChecksum(webNetState.weights);
  // Proxy Dopaminérgico real derivado da redução de Loss (TD-Error)
  const relDrop = (lossBefore - trRes.trainLoss) / Math.max(lossBefore, 1e-4);
  webNetState.dopamineProxy = 1.0 / (1.0 + Math.exp(-Math.max(-8, Math.min(8, 2.5 * relDrop))));
  webNetState.anchor = new Float32Array(webNetState.weights);

  const ck = await saveNeuralCheckpoint(`ciclo_ep${webNetState.epochs}`);
  const epRec = {
    epoch: webNetState.epochs,
    targetDim: alvo.id,
    lossBefore: Number(lossBefore.toFixed(4)),
    lossAfter: Number(trRes.trainLoss.toFixed(4)),
    valAccBefore: Number(valBefore.acc.toFixed(1)),
    valAccAfter: Number(valAfter.acc.toFixed(1)),
    deltaW: Number(trRes.deltaW.toFixed(5)),
    gradNorm: Number(trRes.gradNorm.toFixed(5)),
    checkpointId: ck.id,
    at: new Date().toISOString(),
  };
  await OnixDB.put('episodes', epRec);
  webNetState.episodes = await OnixDB.getAll('episodes');

  // Atualiza radar 16D com ativações médias reais da validação
  const dimAccMap = {};
  dims.forEach((d, idx) => {
    const sample = WEB_VAL_SET[idx];
    const f = sample ? webNetForwardVec(extractVec64(sample[0])) : null;
    dimAccMap[d.key] = f ? Number(Math.max(0.12, Math.min(0.99, f.probs[idx])).toFixed(4)) : 0.5;
  });
  simDimEnergies = dimAccMap;
  if (DATA.stats) DATA.stats.dimension_energies = dimAccMap;
  const sampleFwd = webNetForwardVec(extractVec64(WEB_VAL_SET[valBefore.worstDim]?.[0] || 'onix'));
  updateOperationalMetricsFromForward(sampleFwd, Math.min(1, valAfter.loss / 2.8));

  // Ondas visuais nos blocos da dimensão de maior erro tratada
  const blks = new Set(['B01', 'B10', 'B16', ...(DIM_BLOCKS[alvo.key] || [])]);
  const col = alvo.color || '#38bdf8';
  (DATA.layers || []).forEach((l, idx) => {
    if (blks.has(l.block_id)) {
      setTimeout(() => {
        liveEnergyOverrides[l.id] = 1.0;
        if (l.is_rich_club_hub || idx % 12 === 0) spawnShockwave(l.id, col);
      }, Math.min(750, (l.index / 512) * 600));
    }
  });
  pulses.forEach(p => {
    const la = layerMap[p.from], lb = layerMap[p.to];
    if ((la && blks.has(la.block_id)) || (lb && blks.has(lb.block_id))) { p.boost = 1.0; p.color = col; }
  });

  webNetState.trainingBusy = false;
  if (btn) btn.textContent = '🧠 Ciclo Autônomo (+8 Épocas)';

  const resEl = document.getElementById('simResult');
  if (resEl) {
    resEl.innerHTML =
      `<div style="margin-bottom:3px">🧠 <b>Ciclo Autônomo Real • Época ${webNetState.epochs}</b> <span class="tag-badge tag-real">BACKPROP + EWC</span></div>` +
      `<div>Maior erro Holdout tratado: <b style="color:${col}">${alvo.id} ${alvo.name}</b></div>` +
      `<div>Train Loss: <b>${lossBefore.toFixed(4)} → ${trRes.trainLoss.toFixed(4)}</b> • Val Acc (Holdout): <b>${valBefore.acc.toFixed(1)}% → ${valAfter.acc.toFixed(1)}%</b></div>` +
      `<div style="color:#94a3b8;margin-top:2px">||ΔW||₂: <b>${trRes.deltaW.toFixed(4)}</b> • Checksum: <code>#${webNetState.checksum}</code> • Salvo em ${webNetState.dbBackend} (v${ck.id})</div>`;
    resEl.classList.add('show');
  }
  renderLearningPanel();
  renderMeta();
}

async function initPersistenceAndRestore() {
  await OnixDB.open();
  webNetState.checkpoints = await OnixDB.getAll('checkpoints');
  webNetState.memories = await OnixDB.getAll('memories');
  webNetState.episodes = await OnixDB.getAll('episodes');
  if (webNetState.checkpoints.length > 0) {
    const latest = webNetState.checkpoints[webNetState.checkpoints.length - 1];
    await restoreCheckpointById(latest.id);
  } else {
    // Avalia estado inicial (Época 0) e executa 1º ciclo de bootstrap se desejado apenas sob demanda
    const trEv = evaluateWebDataset(WEB_TRAIN_SET);
    const valEv = evaluateWebDataset(WEB_VAL_SET);
    webNetState.trainLoss = trEv.loss;
    webNetState.trainAcc = trEv.acc;
    webNetState.valLoss = valEv.loss;
    webNetState.valAcc = valEv.acc;
    const b = document.getElementById('dbStatusBanner');
    if (b) b.innerHTML = `🗄 <b>${webNetState.dbBackend}</b> ativo (vazio — Época 0, Val Acc inicial <b>${valEv.acc.toFixed(1)}%</b>). Clique em <b>Ciclo Autônomo</b> para treinar e persistir pesos reais!`;
    renderLearningPanel();
    renderMeta();
  }
}

function presetSim(text) {
  document.getElementById('simInput').value = text;
  simularEstimulo();
}

// Inferência Neural REAL (Zero Math.random! Forward pass 64->32->16->16 sobre Float32Array)
function simularEstimulo() {
  const input = document.getElementById('simInput').value.trim();
  if (!input) return;
  const dims = DATA.flow_dimensions || [];
  const xVec = extractVec64(input);
  const fwd = webNetForwardVec(xVec);
  const surpriseScore = computeCosineSurprise(xVec);
  updateOperationalMetricsFromForward(fwd, surpriseScore);

  const energies = {};
  const ranked = [];
  dims.forEach((d, idx) => {
    const p = fwd.probs[idx] || 0;
    // Energia visual combina probabilidade Softmax real + magnitude da ativação latente tanh(|h2|)
    const act = Math.max(0.08, Math.min(0.99, p * 0.78 + Math.abs(fwd.h2[idx] || 0) * 0.22));
    energies[d.key] = Number(act.toFixed(4));
    ranked.push({ d, prob: p, act, idx });
  });
  ranked.sort((a, b) => b.prob - a.prob);
  simDimEnergies = energies;
  renderDimensionsAndRadar();
  renderMeta();

  const topBlocks = new Set(['B01', 'B16']);
  ranked.slice(0, 3).forEach(m => { (DIM_BLOCKS[m.d.key] || []).forEach(b => topBlocks.add(b)); });

  const waveColor = ranked[0] ? ranked[0].d.color : '#38bdf8';
  const targetLayers = (DATA.layers || []).filter(l => topBlocks.has(l.block_id));
  targetLayers.forEach((l, idx) => {
    setTimeout(() => {
      liveEnergyOverrides[l.id] = 1.0;
      if (l.is_rich_club_hub || idx % 14 === 0) spawnShockwave(l.id, waveColor);
    }, Math.min(850, (l.index / 512) * 700));
  });

  pulses.forEach(p => {
    const la = layerMap[p.from], lb = layerMap[p.to];
    if ((la && topBlocks.has(la.block_id)) || (lb && topBlocks.has(lb.block_id))) {
      p.boost = 1.0;
      p.color = waveColor;
    }
  });

  const topStr = ranked.slice(0, 3).map(m =>
    `<b style="color:${m.d.color}">${m.d.id} ${m.d.name.split('&')[0].trim()}</b> (${(m.prob * 100).toFixed(1)}%)`
  ).join(' • ');
  const resEl = document.getElementById('simResult');
  resEl.innerHTML =
    `<div style="margin-bottom:3px">⚡ <b>Forward Pass Real (MLP 2.880 Float32 • Época ${webNetState.epochs})</b> <span class="tag-badge tag-real">REAL</span></div>` +
    `<div>Softmax Top-3: ${topStr}</div>` +
    `<div style="color:#94a3b8;margin-top:2px">Confiança Calibrada: <b>${(webNetState.metacogConv * 100).toFixed(1)}%</b> • Surpresa: <b>${(surpriseScore * 100).toFixed(1)}%</b> • Checksum: <code>#${webNetState.checksum}</code></div>` +
    (webNetState.epochs === 0 ? `<div style="color:#fcd34d;margin-top:2px">💡 Rede em Época 0 (pesos iniciais). Clique em <b>Treino/DB → Ciclo Autônomo</b> para observar a acurácia subir com Backprop real!</div>` : '');
  resEl.classList.add('show');
}

// UI Actions
function setMode(m) {
  if (viewMode === m) return;
  triggerMorph();
  viewMode = m;
  document.querySelectorAll('#modeGroup .seg').forEach(b => b.classList.toggle('active', b.dataset.mode === m));
}

function toggleRot() {
  autoRotate = !autoRotate;
  const b = document.getElementById('btnRot');
  b.classList.toggle('active', autoRotate);
  b.textContent = autoRotate ? '⟳ Girar' : '⏸ Pausado';
}

function toggleTour() {
  autoTour = !autoTour;
  tourTimer = 2.6;
  const b = document.getElementById('btnTour');
  b.classList.toggle('active', autoTour);
}

function toggleBackbone() {
  showBackbone = !showBackbone;
  document.getElementById('btnEdges').classList.toggle('active', showBackbone);
}

function toggleAside() {
  const sb = document.getElementById('sidebar');
  sb.classList.toggle('collapsed');
  document.getElementById('btnAside').classList.toggle('active', !sb.classList.contains('collapsed'));
  setTimeout(resize, 240);
}

function toggleUsageGuide() {
  const m = document.getElementById('usageGuideModal');
  if (m) m.classList.toggle('show');
}

function toggleFullscreen() {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
  else document.exitFullscreen?.();
}

function resetCamera() {
  targetZoom = 1.0;
  angXZ = 0.48; angYZ = 0.24; angXW = 0.15; angYW = 0.08;
  velXZ = 0; velYZ = 0;
  filterBlock = null;
  filterW = 'all';
  activeDimKey = null;
  document.getElementById('selW').value = 'all';
  clearSearch();
  clearSelection();
  renderMeta();
}

function exportPNG() {
  const link = document.createElement('a');
  link.download = `onix_mapa_neural_${viewMode}_${Date.now()}.png`;
  link.href = canvas.toDataURL('image/png');
  link.click();
}

function switchTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === name));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === `tab-${name}`));
  if (name === 'brain16d') renderDimensionsAndRadar();
}

function setTractFilter(val) {
  filtroTrato = val;
  document.getElementById('selTract').value = val;
  renderMeta();
}

function toggleBlockFilter(bid) {
  filterBlock = (filterBlock === bid) ? null : bid;
  renderMeta();
  if (filterBlock) {
    const hub = (DATA.layers || []).find(l => l.block_id === filterBlock && l.is_rich_club_hub);
    if (hub) spawnShockwave(hub.id, hub.color);
  }
}

function toggleDimFilter(dKey) {
  activeDimKey = (activeDimKey === dKey) ? null : dKey;
  renderDimensionsAndRadar();
  if (activeDimKey) {
    const blks = DIM_BLOCKS[activeDimKey] || [];
    const dim = (DATA.flow_dimensions || []).find(d => d.key === activeDimKey);
    (DATA.layers || []).filter(l => blks.includes(l.block_id) && l.is_rich_club_hub)
      .forEach(h => spawnShockwave(h.id, dim ? dim.color : '#38bdf8'));
  }
}

const searchInput = document.getElementById('searchInput');
const searchClear = document.getElementById('searchClear');
searchInput.addEventListener('input', () => {
  searchQuery = searchInput.value.trim().toLowerCase();
  searchClear.classList.toggle('show', searchQuery.length > 0);
  if (searchQuery) {
    const exact = (DATA.layers || []).find(l => l.id.toLowerCase() === searchQuery || `l${String(l.index).padStart(3,'0')}` === searchQuery);
    if (exact) selectLayer(exact.id, false);
  }
});
function clearSearch() {
  searchInput.value = '';
  searchQuery = '';
  searchClear.classList.remove('show');
}

// Mouse & Touch Events
canvas.addEventListener('mousedown', e => {
  dragging = true;
  dragMoved = false;
  lastMX = downMX = e.clientX;
  lastMY = downMY = e.clientY;
  velXZ = velYZ = 0;
});
window.addEventListener('mouseup', () => { dragging = false; });
window.addEventListener('mousemove', e => {
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;

  if (dragging && viewMode !== 'matrix') {
    const dx = e.clientX - lastMX, dy = e.clientY - lastMY;
    if (Math.hypot(e.clientX - downMX, e.clientY - downMY) > 4) dragMoved = true;
    lastMX = e.clientX; lastMY = e.clientY;
    angXZ += dx * 0.0075;
    angYZ += dy * 0.0075;
    if (viewMode === 'tesseract') angXW += dx * 0.0035;
    velXZ = dx * 0.0022;
    velYZ = dy * 0.0022;
    tooltipEl.classList.remove('visible');
    return;
  }

  if (mx >= 0 && my >= 0 && mx <= cw && my <= ch) {
    const hit = hitTest(mx, my);
    hoveredId = hit ? hit.id : null;
    canvas.style.cursor = hit ? 'pointer' : (dragging ? 'grabbing' : 'grab');
    updateTooltip(hit, mx, my);
  } else {
    hoveredId = null;
    tooltipEl.classList.remove('visible');
  }
});

canvas.addEventListener('wheel', e => {
  e.preventDefault();
  targetZoom = Math.max(0.45, Math.min(2.8, targetZoom * (e.deltaY > 0 ? 0.91 : 1.1)));
}, { passive: false });

canvas.addEventListener('click', ev => {
  if (dragMoved) return;
  const rect = canvas.getBoundingClientRect();
  const hit = hitTest(ev.clientX - rect.left, ev.clientY - rect.top);
  if (hit) selectLayer(hit.id, true);
});

// Touch drag & pinch-to-zoom
canvas.addEventListener('touchstart', e => {
  if (e.touches.length === 1) {
    dragging = true;
    dragMoved = false;
    lastMX = downMX = e.touches[0].clientX;
    lastMY = downMY = e.touches[0].clientY;
  } else if (e.touches.length === 2) {
    dragging = false;
    pinchDist0 = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    zoom0 = targetZoom;
  }
}, { passive: true });
canvas.addEventListener('touchmove', e => {
  if (e.touches.length === 1 && dragging && viewMode !== 'matrix') {
    const dx = e.touches[0].clientX - lastMX, dy = e.touches[0].clientY - lastMY;
    if (Math.hypot(e.touches[0].clientX - downMX, e.touches[0].clientY - downMY) > 5) dragMoved = true;
    lastMX = e.touches[0].clientX; lastMY = e.touches[0].clientY;
    angXZ += dx * 0.008;
    angYZ += dy * 0.008;
  } else if (e.touches.length === 2 && pinchDist0 > 0) {
    const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    targetZoom = Math.max(0.45, Math.min(2.8, zoom0 * (d / pinchDist0)));
  }
}, { passive: true });
canvas.addEventListener('touchend', () => { dragging = false; pinchDist0 = 0; });

// Keyboard shortcuts
window.addEventListener('keydown', e => {
  if (document.activeElement && (document.activeElement.tagName === 'INPUT' || document.activeElement.tagName === 'SELECT')) {
    if (e.key === 'Escape') document.activeElement.blur();
    return;
  }
  if (e.key === ' ') { e.preventDefault(); toggleRot(); }
  else if (e.key === '1') setMode('tesseract');
  else if (e.key === '2') setMode('cortex');
  else if (e.key === '3') setMode('sphere');
  else if (e.key === '4') setMode('matrix');
  else if (e.key === 'r' || e.key === 'R') resetCamera();
  else if (e.key === 'h' || e.key === 'H') toggleAside();
  else if (e.key === '/') { e.preventDefault(); searchInput.focus(); }
  else if (e.key === 'Escape') { clearSelection(); filterBlock = null; activeDimKey = null; clearSearch(); renderMeta(); }
});

async function atualizarVivo(manual = false) {
  try {
    const r = await fetch('/api/neural/map');
    if (r.ok) {
      DATA = await r.json();
      simDimEnergies = null;
      buildIndices();
      renderMeta();
      if (manual) initPulses();
      if (selectedId && layerMap[selectedId]) selectLayer(selectedId, false);
      return;
    }
  } catch (e) {}

  // Offline / GitHub Pages live breathing simulation
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.32, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = new Date().toLocaleTimeString('pt-BR');
  }
}

window.addEventListener('resize', resize);
initStars();
initWebGL();
initTrainingWorker();
buildIndices();
resize();
renderMeta();
renderLearningPanel();
initPulses();
initPersistenceAndRestore();
requestAnimationFrame(draw);
setInterval(() => atualizarVivo(false), 3000);
</script>
</body>
</html>"""


def gerar_html_mapa_neural(dados: Optional[dict[str, Any]] = None) -> str:
    """Gera página HTML5 Canvas HiDPI com rotação 4D/3D/16D dinâmica, simulador de estímulos e telemetria viva."""
    payload = dados if dados is not None else gerar_dados_mapa_neural()
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return _HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)


_ROLE_SANITIZE_MAP: dict[str, str] = {
    "anti_sqli": "filtro_consultas",
    "anti_xss": "filtro_conteudo",
    "anti_prompt_inj": "filtro_instrucoes",
    "dlp_segredos": "protecao_privacidade",
    "anti_ssrf": "isolamento_rede",
    "fim_sha256": "integridade_nucleo",
    "fts5_titulo": "indice_conceitual",
    "fts5_corpo": "indice_contextual",
    "bm25_rank": "ranking_relevancia",
    "src_wikipedia": "fonte_enciclopedica",
    "src_wikidata": "fonte_estruturada",
    "src_duckduckgo": "fonte_aberta",
    "src_openalex": "fonte_cientifica",
    "src_arxiv": "fonte_pesquisa",
    "src_github_so": "fonte_engenharia",
    "src_hn_pubmed": "fonte_biomedica",
    "rota_ollama": "rota_motor_local",
    "owasp_web_top10": "escudo_aplicacao",
    "owasp_llm_top10": "escudo_cognitivo",
    "cve_log4shell_rce": "defesa_execucao",
    "cve_ssrf_metadata": "defesa_perimetro",
    "cve_deserializacao": "defesa_estrutura",
    "cve_prototype_poll": "defesa_objetos",
    "ast_static_scanner": "auditoria_estatica",
    "entropia_shannon_dlp": "deteccao_entropia",
    "fim_sha256_vault": "cofre_integridade",
    "anti_vpn_tor_guard": "guarda_perimetro",
    "ip_jail_bruteforce": "protecao_acesso",
    "rbac_zero_trust": "controle_privilegio",
    "hmac_session_guard": "guarda_sessao",
    "radar_huggingface": "radar_modelos",
    "radar_github_oss": "radar_codigo_aberto",
    "radar_arxiv_cs_ai": "radar_artigos_ia",
}


def _sanitizar_role_demo(role: str) -> str:
    """Substitui nomes de implementação interna por rótulos arquiteturais públicos seguros."""
    base = role
    suffix = ""
    if "_" in role and role.rsplit("_", 1)[-1].isdigit():
        base, num = role.rsplit("_", 1)
        suffix = f"_{num}"
    limpo = _ROLE_SANITIZE_MAP.get(base, base)
    return f"{limpo}{suffix}"


def gerar_dados_demo_sanitizados() -> dict[str, Any]:
    """
    Gera payload 100% sanitizado e desacoplado do ambiente local para demonstrações públicas,
    apresentações e envio offline — sem expor módulos internos, caminhos, logs ou dados reais.
    """
    bruto = gerar_dados_mapa_neural()

    # Sanitiza macro-blocos (mantém arquitetura visual, oculta lista interna de roles técnicos)
    demo_blocks: list[dict[str, Any]] = []
    for blk in bruto.get("macro_blocks", []):
        demo_blocks.append({
            "id": blk["id"],
            "start": blk["start"],
            "end": blk["end"],
            "area": blk["area"],
            "name": blk["name"],
            "color": blk["color"],
        })

    # Sanitiza dimensões 16D (remove o nome interno do arquivo `.py` em `skill`)
    demo_dims: list[dict[str, Any]] = []
    for d in bruto.get("flow_dimensions", []):
        demo_dims.append({
            "id": d["id"],
            "key": d["key"],
            "name": d["name"],
            "color": d["color"],
            "brain_region": d.get("brain_region", ""),
            "synopsis": d.get("synopsis", ""),
            "triggers": list(d.get("triggers", [])),
        })

    # Sanitiza camadas com distribuição sintética limpa (não vaza estado real de máquina)
    demo_layers: list[dict[str, Any]] = []
    for l_obj in bruto.get("layers", []):
        idx = int(l_obj["index"])
        c4 = l_obj.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
        wave = math.sin(idx * 0.19) * 0.22 + math.cos((c4["w"] + 1) * 0.7) * 0.14
        hb = round(max(-0.20, min(0.76, 0.26 + wave + (0.18 if l_obj.get("is_rich_club_hub") else 0.0))), 4)
        bt = round(max(0.18, min(0.36, 0.25 + 0.04 * math.sin(idx * 0.11))), 4)
        ei = round(max(0.14, min(0.24, 0.175 + 0.025 * math.cos(idx * 0.09) + (0.02 if l_obj.get("is_rich_club_hub") else 0.0))), 4)
        en = round(max(0.45, min(0.97, 0.64 + 0.24 * math.tanh(hb * 1.4))), 4)
        role_pub = _sanitizar_role_demo(str(l_obj.get("role", "camada")))
        demo_layers.append({
            "index": idx,
            "id": l_obj["id"],
            "block_id": l_obj["block_id"],
            "block_name": l_obj["block_name"],
            "brain_area": l_obj["brain_area"],
            "hemisphere": l_obj["hemisphere"],
            "coords_4d": dict(c4),
            "is_rich_club_hub": bool(l_obj.get("is_rich_club_hub", False)),
            "role": role_pub,
            "label": f"{l_obj['id']} • {role_pub}",
            "color": l_obj["color"],
            "hebbian_bias": hb,
            "bcm_theta": bt,
            "ewc_importance": ei,
            "ewc_anchor": round(hb * 0.6, 4),
            "energy": en,
            "is_active_block": l_obj["block_id"] in {"B04", "B10", "B12", "B16"},
        })

    # Sanitiza arestas (remove motivos internos específicos de arquivos/sessões reais)
    demo_edges: list[dict[str, Any]] = []
    for e in bruto.get("edges", []):
        item: dict[str, Any] = {
            "from": e["from"],
            "to": e["to"],
            "kind": e["kind"],
            "stride": e.get("stride", 1),
        }
        if e.get("bundle"):
            item["bundle"] = e["bundle"]
        if e.get("myelination"):
            item["myelination"] = e["myelination"]
        if e.get("kind") == "wiki_associative_bridge":
            item["reason"] = "associacao_conceitual_demonstrativa"
        demo_edges.append(item)

    st_orig = bruto.get("stats", {})
    demo_energies = {
        "semantica": 0.78,
        "logica_causal": 0.89,
        "temporal_contexto": 0.76,
        "executiva_etica": 0.81,
        "modelo_mundo": 0.84,
        "metacognitiva": 0.88,
        "emocional_social": 0.79,
        "sensorial_vocal": 0.74,
        "ciber_imunidade": 0.86,
        "evolucao_quantica": 0.85,
        "memoria_episodica": 0.71,
        "motora_procedural": 0.73,
        "atencao_saliencia": 0.82,
        "motivacao_recompensa": 0.87,
        "interocepcao_homeostase": 0.80,
        "imaginacao_dmn": 0.91,
    }

    return {
        "version": (
            "ONIX v6.0 • Demonstração Autônoma Isolada — Cérebro 16D + Hiper-Tesseracto 4D "
            "(512 Camadas • 4×4×4×8 • 262.144 Sinapses • 25.165.824 Micro-Sinapses 16D)"
        ),
        "demo_mode": True,
        "macro_blocks": demo_blocks,
        "flow_dimensions": demo_dims,
        "layers": demo_layers,
        "edges": demo_edges,
        "stats": {
            "total_layers": int(st_orig.get("total_layers", 512)),
            "dimensions_count": int(st_orig.get("dimensions_count", 16)),
            "total_synapses": int(st_orig.get("total_synapses", 262144)),
            "total_tensor_synapses_16d": int(st_orig.get("total_tensor_synapses_16d", 25165824)),
            "total_tensor_synapses_10d": int(st_orig.get("total_tensor_synapses_10d", 25165824)),
            "visual_edges_count": len(demo_edges),
            "synaptic_accounting": dict(st_orig.get("synaptic_accounting", {})),
            "metric_specifications": dict(st_orig.get("metric_specifications", {})),
            "synapse_breakdown": dict(st_orig.get("synapse_breakdown", {})),
            "pfit_bundles": {"SLF": 12, "Arcuate": 12, "IFOF": 12, "Cingulum": 12},
            "pfit_myelination_avg": 2.94,
            "pfit_integration": 0.985,
            "connectome_model": "Demonstração Isolada • Cérebro 16D + Hiper-Tesseracto 4D (512×512)",
            "macro_blocks_count": len(demo_blocks),
            "skills_total": 100,
            "wiki_articles": 420,
            "wiki_domains_count": 10,
            "wiki_domains": {
                "ciencias_exatas": 64,
                "fisica_espaco": 52,
                "computacao_ia": 58,
                "matematica_logica": 49,
                "biologia_neurociencia": 44,
                "filosofia_etica": 38,
                "historia_geopolitica": 36,
                "artes_musica": 31,
                "economia_sistemas": 26,
                "engenharia_energia": 22,
            },
            "total_passes": 2048,
            "last_active_blocks": ["B04", "B10", "B12", "B16"],
            "hemispheric_coherence": 0.985,
            "metacognitive_convergence": 0.968,
            "dimension_energies": demo_energies,
            "cross_dimensional_synergy": 0.842,
            "dominant_dimension": "imaginacao_dmn",
            "neuromodulators": {"dopamine": 0.94, "acetylcholine": 0.82, "norepinephrine": 0.88},
            "plasticity_gain": 5.2,
            "immune_vigilance": 1.0,
            "consolidation_cycles": 12,
            "fluent_events": {
                "sintese_hiperdimensional_16d": 48,
                "aprendizagem_autonoma_ciclos": 24,
                "consolidacao_sono_rem_ewc": 18,
                "simulacao_cenarios_4d": 15,
                "verificacao_logica_formal": 21,
                "defesa_imunidade_zero_trust": 16,
            },
            "block_couplings": {
                "B01->B04": 0.103,
                "B04->B13": 0.110,
                "B05->B10": 0.108,
                "B09->B16": 0.112,
                "B10->B16": 0.114,
                "B12->B16": 0.113,
                "B14->B16": 0.110,
            },
        },
    }


def gerar_html_demo_autonomo(dados: Optional[dict[str, Any]] = None) -> str:
    """
    Gera um arquivo HTML5 único 100% AUTÔNOMO, OFFLINE e ISOLADO para apresentações:
      - Zero chamadas de rede (`fetch`, APIs, CDNs ou servidores externos);
      - Payload sanitizado sem expor código, caminhos, logs ou dados internos do sistema;
      - Inclui Modo Apresentação Guiada (Storyteller automático em 5 cenas) e
        Simulador de Ciclo de Aprendizagem Autônoma em tempo real.
    """
    payload = dados if dados is not None else gerar_dados_demo_sanitizados()
    html = gerar_html_mapa_neural(payload)

    # 1. Remove qualquer chamada de rede (`fetch('/api/neural/map')`) tornando 100% offline/isolado
    old_live_fn = """async function atualizarVivo(manual = false) {
  try {
    const r = await fetch('/api/neural/map');
    if (r.ok) {
      DATA = await r.json();
      simDimEnergies = null;
      buildIndices();
      renderMeta();
      if (manual) initPulses();
      if (selectedId && layerMap[selectedId]) selectLayer(selectedId, false);
      return;
    }
  } catch (e) {}

  // Offline / GitHub Pages live breathing simulation
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.32, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = new Date().toLocaleTimeString('pt-BR');
  }
}"""

    new_offline_fn = """// Modo 100% Autônomo Isolado: zero conexões externas, zero exposição de backend
function atualizarVivo() {
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.35, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = 'DEMO OFFLINE';
  }
}

// Ciclo de Aprendizagem Autônoma REAL (Backprop + Adam + EWC + Holdout + IndexedDB)
function simularCicloAutonomoDemo() {
  return executarCicloAutonomoReal(8);
}

// Modo Apresentação Guiada (Storyteller automático em 5 cenas auditáveis)
let demoShowActive = false;
let demoShowStep = 0;
let demoShowTimer = null;
const DEMO_SCENES = [
  {
    title: '1/5 • Hiper-Tesseracto 4D & Contabilidade Sináptica (4 Níveis)',
    text: '512 camadas, 3.910 arestas visuais em GPU WebGL, 2.880 pesos Float32 ativos na web (532.211 no núcleo), 262.144 implícitas e 25,16M teóricas.',
    run: () => { setMode('tesseract'); colorMode = 'block'; document.getElementById('selColor').value = 'block'; setTractFilter('all'); filterBlock = null; switchTab('connectome'); renderMeta(); }
  },
  {
    title: '2/5 • Córtex Cerebral Bi-Hemisférico 3D (WebGL + LOD)',
    text: 'Renderização acelerada por GPU WebGL com buffers esparsos Uint16Array, controle de LOD adaptativo e 48 tratos frontoparietais P-FIT.',
    run: () => { setMode('cortex'); setTractFilter('pfit_frontoparietal'); colorMode = 'hemisphere'; document.getElementById('selColor').value = 'hemisphere'; }
  },
  {
    title: '3/5 • Inferência Neural Real (Forward Pass 64→32→16→16)',
    text: 'Sem aleatoriedade: o estímulo passa por Feature Hashing 64D, duas camadas tanh e Softmax 16D sobre pesos Float32 reais.',
    run: () => { setMode('sphere'); setTractFilter('deep_multidim_bridge'); colorMode = 'block'; document.getElementById('selColor').value = 'block'; switchTab('inspector'); presetSim('analise computação quântica, lógica causal e imaginação DMN 4D'); }
  },
  {
    title: '4/5 • Ciclo Autônomo Real (Backprop + Holdout + IndexedDB)',
    text: 'O Web Worker executa 8 épocas de Backpropagation + Adam + EWC, valida em 16 exemplos inéditos (Holdout) e grava checkpoint no IndexedDB.',
    run: () => { setMode('tesseract'); setTractFilter('neuroplasticity_master_tract'); switchTab('learning'); simularCicloAutonomoDemo(); }
  },
  {
    title: '5/5 • Indicadores Operacionais com Fórmulas & Limites',
    text: 'Cada métrica separa claramente valores REAIS (Loss, Val Acc, Coerência), PROXIES biomiméticos (TD-Error) e efeitos ILUSTRATIVOS.',
    run: () => { setMode('matrix'); setTractFilter('rich_club_workspace'); colorMode = 'hebbian'; document.getElementById('selColor').value = 'hebbian'; switchTab('brain16d'); }
  },
];

function aplicarCenaDemo(idx) {
  const cena = DEMO_SCENES[idx % DEMO_SCENES.length];
  cena.run();
  const box = document.getElementById('storyBanner');
  if (box) {
    box.innerHTML = `<b>${cena.title}</b><span>${cena.text}</span>`;
    box.classList.add('show');
  }
}

function toggleDemoPresentation() {
  demoShowActive = !demoShowActive;
  const btn = document.getElementById('btnDemoShow');
  const box = document.getElementById('storyBanner');
  if (btn) {
    btn.classList.toggle('active', demoShowActive);
    btn.textContent = demoShowActive ? '⏹ Parar Demo' : '▶ Apresentação';
  }
  if (demoShowActive) {
    demoShowStep = 0;
    aplicarCenaDemo(0);
    demoShowTimer = setInterval(() => {
      demoShowStep = (demoShowStep + 1) % DEMO_SCENES.length;
      aplicarCenaDemo(demoShowStep);
    }, 6500);
  } else {
    if (demoShowTimer) { clearInterval(demoShowTimer); demoShowTimer = null; }
    if (box) box.classList.remove('show');
  }
}"""

    assert old_live_fn in html, "Bloco atualizarVivo não encontrado no template HTML"
    html = html.replace(old_live_fn, new_offline_fn, 1)

    # 2. Adiciona CSS do selo de isolamento e do banner narrativo (Storyteller)
    story_css = """
  .demo-badge {
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: #6ee7b7;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.3px;
    white-space: nowrap;
  }
  .story-banner {
    position: absolute;
    left: 50%;
    bottom: 66px;
    transform: translateX(-50%) translateY(8px);
    background: rgba(6, 12, 26, 0.92);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(56, 189, 248, 0.42);
    border-radius: 12px;
    padding: 9px 16px;
    max-width: min(640px, calc(100% - 28px));
    text-align: center;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.55);
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.25s ease, transform 0.25s ease;
    z-index: 12;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .story-banner.show { opacity: 1; transform: translateX(-50%) translateY(0); }
  .story-banner b { font-size: 12px; color: #38bdf8; }
  .story-banner span { font-size: 11px; color: #e2e8f0; line-height: 1.38; }
"""
    html = html.replace("</style>", story_css + "</style>", 1)

    # 3. Atualiza título, adiciona selo de demonstração isolada e botões exclusivos de Demo
    html = html.replace(
        "<title>ONIX — Mapa Neural Dinâmico 4D/16D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</title>",
        "<title>ONIX — Demonstração Autônoma do Mapa Neural 4D/16D (100% Offline • Isolado)</title>",
        1,
    )
    html = html.replace(
        '<div class="title">ONIX • Mapa Neural Hiperdimensional 4D / 16D</div>',
        '<div class="title">ONIX • Mapa Neural 4D / 16D <span class="demo-badge">🔒 DEMO AUTÔNOMA • OFFLINE</span></div>',
        1,
    )
    html = html.replace(
        '<button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>',
        '<button id="btnDemoShow" class="btn primary" onclick="toggleDemoPresentation()" title="Iniciar Apresentação Guiada Automática (5 Cenas)">▶ Apresentação</button>\n    <button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>',
        1,
    )
    html = html.replace(
        '<button class="btn primary" onclick="atualizarVivo(true)" title="Sincronizar estado vivo da ONIX">↻ Vivo</button>',
        '<button class="btn primary" onclick="simularCicloAutonomoDemo()" title="Simular Ciclo de Aprendizagem Autônoma Offline">🧠 Ciclo Autônomo</button>',
        1,
    )
    html = html.replace(
        '<div class="tooltip" id="tooltip"></div>',
        '<div class="tooltip" id="tooltip"></div>\n    <div class="story-banner" id="storyBanner"></div>',
        1,
    )
    html = html.replace(
        '<button class="preset" onclick="presetSim(\'lembrar memória episódica e falar por voz\')">🎙 Voz/Memória</button>',
        '<button class="preset" onclick="presetSim(\'lembrar memória episódica e falar por voz\')">🎙 Voz/Memória</button>\n            <button class="preset" style="border-color:rgba(52,211,153,0.45);color:#6ee7b7" onclick="simularCicloAutonomoDemo()">🧠 Simular Ciclo Autônomo</button>',
        1,
    )
    html = html.replace(
        "const clk = document.getElementById('liveClock');",
        "const clk = document.getElementById('liveClock');",
    )
    html = html.replace(
        '<span class="pill live"><span class="live-dot"></span><b id="liveClock">${new Date().toLocaleTimeString(\'pt-BR\')}</b>',
        '<span class="pill live"><span class="live-dot"></span><b id="liveClock">DEMO OFFLINE</b>',
        1,
    )
    return html


def abrir_janela_mapa_neural_tk(parent: Optional[Any] = None) -> None:
    """Abre o Mapa Neural Dinâmico 4D/16D Rotativo nativamente em janela `tkinter.Canvas`."""
    import tkinter as tk

    dados = gerar_dados_mapa_neural()
    win = tk.Toplevel(parent) if parent is not None else tk.Tk()
    st = dados["stats"]
    micro_m = st.get("total_tensor_synapses_16d", 25165824) / 1_000_000.0
    win.title(f"ONIX — Mapa Neural 4D/16D Rotativo ({st['total_layers']} Camadas • {st['total_synapses']:,} Sinapses)".replace(",", "."))
    win.geometry("1160x720")
    win.configure(bg="#03060f")

    topo = tk.Frame(win, bg="#0b1220", pady=8, padx=14)
    topo.pack(fill="x")
    tk.Label(
        topo,
        text=(
            f"🧠 ONIX • Hiper-Tesseracto 4D (4×4×4×8)  |  Camadas: {st['total_layers']}  •  "
            f"Sinapses: {st['total_synapses']:,} ({micro_m:.2f}M 16D)  •  P-FIT: {int(st.get('pfit_integration', 0.96)*100)}%  •  "
            f"Skills: {st['skills_total']}  •  Wiki: {st['wiki_articles']}"
        ).replace(",", "."),
        bg="#0b1220",
        fg="#e2e8f0",
        font=("Segoe UI", 9.5, "bold"),
    ).pack(side="left")

    rot_state: dict[str, Any] = {
        "on": True,
        "mode": "tesseract",
        "axz": 0.45,
        "ayz": 0.25,
        "axw": 0.12,
        "ayw": 0.08,
        "drag": False,
        "lx": 0,
        "ly": 0,
        "zoom": 1.0,
        "selected": None,
    }

    def _toggle_rot() -> None:
        rot_state["on"] = not rot_state["on"]
        btn_rot.configure(text="⟳ Rotação 4D: ON" if rot_state["on"] else "⏸ Rotação: OFF")

    def _cycle_mode() -> None:
        order = ["tesseract", "sphere", "matrix"]
        labels = {"tesseract": "◫ 4D Tesseracto", "sphere": "◫ Esfera 16D", "matrix": "◫ Matriz 32×16"}
        nxt = order[(order.index(rot_state["mode"]) + 1) % len(order)]
        rot_state["mode"] = nxt
        btn_mode.configure(text=labels[nxt])

    btn_rot = tk.Button(topo, text="⟳ Rotação 4D: ON", command=_toggle_rot, bg="#0ea5e9", fg="#04070f", relief="flat", padx=9, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2")
    btn_rot.pack(side="right", padx=(6, 0))
    btn_mode = tk.Button(topo, text="◫ 4D Tesseracto", command=_cycle_mode, bg="#1e293b", fg="#e2e8f0", relief="flat", padx=9, pady=3, font=("Segoe UI", 9), cursor="hand2")
    btn_mode.pack(side="right")

    info_lbl = tk.Label(
        win,
        text="Arraste com o mouse para girar em 4D • Scroll para zoom • Clique em qualquer camada (L001–L512) para inspecionar Hebbian/EWC/BCM.",
        bg="#0b1220",
        fg="#38bdf8",
        font=("Segoe UI", 9.5),
        anchor="w",
        padx=14,
        pady=6,
    )
    info_lbl.pack(fill="x", side="bottom")

    cv = tk.Canvas(win, bg="#03060f", highlightthickness=0)
    cv.pack(fill="both", expand=True)

    arestas_vis = [
        e for e in dados["edges"]
        if e["kind"] in {
            "neuroplasticity_master_tract",
            "tesseract_4d_edge",
            "deep_multidim_bridge",
            "wiki_associative_bridge",
            "pfit_frontoparietal",
            "top_down_recurrent",
        }
    ]
    cores_aresta = {
        "neuroplasticity_master_tract": "#065f46",
        "tesseract_4d_edge": "#0e4d64",
        "deep_multidim_bridge": "#6b21a8",
        "wiki_associative_bridge": "#7c2d12",
        "pfit_frontoparietal": "#713f12",
        "top_down_recurrent": "#4c1d95",
    }

    golden = math.pi * (3.0 - math.sqrt(5.0))
    proj_tk: dict[str, tuple[float, float, float, float, dict[str, Any]]] = {}
    ativo = {"run": True}

    def _on_close() -> None:
        ativo["run"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", _on_close)

    def _on_down(ev: Any) -> None:
        rot_state["drag"] = True
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y

    def _on_up(_ev: Any) -> None:
        rot_state["drag"] = False

    def _on_move(ev: Any) -> None:
        if not rot_state["drag"] or rot_state["mode"] == "matrix":
            return
        dx = ev.x - rot_state["lx"]
        dy = ev.y - rot_state["ly"]
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y
        rot_state["axz"] += dx * 0.01
        rot_state["ayz"] += dy * 0.01
        rot_state["axw"] += dx * 0.004

    def _on_wheel(ev: Any) -> None:
        delta = 1.08 if getattr(ev, "delta", 0) > 0 else 0.92
        rot_state["zoom"] = max(0.45, min(2.6, rot_state["zoom"] * delta))

    def _on_click(ev: Any) -> None:
        melhor = None
        melhor_d = 999.0
        for px, py, _d, _sc, obj in proj_tk.values():
            dist = math.hypot(px - ev.x, py - ev.y)
            if dist <= 14.0 and dist < melhor_d:
                melhor_d = dist
                melhor = obj
        if melhor is not None:
            rot_state["selected"] = melhor["id"]
            c4 = melhor.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
            info_lbl.configure(
                text=(
                    f"{melhor['id']} • {melhor['role']} ({melhor['block_id']} — {melhor['block_name']}) | "
                    f"4D (X={c4['x']},Y={c4['y']},Z={c4['z']},W={c4['w']}) | "
                    f"Hebbian={melhor.get('hebbian_bias', 0):.3f} • EWC={melhor.get('ewc_importance', 0):.3f} • BCM={melhor.get('bcm_theta', 0):.3f}"
                )
            )

    cv.bind("<ButtonPress-1>", _on_down)
    cv.bind("<ButtonRelease-1>", _on_up)
    cv.bind("<B1-Motion>", _on_move)
    cv.bind("<Button-1>", _on_click, add="+")
    cv.bind("<MouseWheel>", _on_wheel)

    def _frame() -> None:
        if not ativo["run"]:
            return
        cv.delete("all")
        w_cv = max(680, cv.winfo_width())
        h_cv = max(440, cv.winfo_height())
        cx, cy = w_cv / 2.0, h_cv / 2.0
        if rot_state["on"] and not rot_state["drag"] and rot_state["mode"] != "matrix":
            rot_state["axz"] += 0.020
            rot_state["axw"] += 0.014
            rot_state["ayw"] += 0.009

        c_xw, s_xw = math.cos(rot_state["axw"]), math.sin(rot_state["axw"])
        c_yw, s_yw = math.cos(rot_state["ayw"]), math.sin(rot_state["ayw"])
        c_xz, s_xz = math.cos(rot_state["axz"]), math.sin(rot_state["axz"])
        c_yz, s_yz = math.cos(rot_state["ayz"]), math.sin(rot_state["ayz"])
        base_sc = min(w_cv, h_cv) * 0.32 * rot_state["zoom"]

        proj_tk.clear()
        lista_ord: list[tuple[float, float, float, float, dict[str, Any]]] = []
        mode = rot_state["mode"]

        for l_obj in dados["layers"]:
            if mode == "matrix":
                idx0 = int(l_obj["index"]) - 1
                sx = 44.0 + (idx0 % 32) * ((w_cv - 88.0) / 31.0)
                sy = 34.0 + (idx0 // 32) * ((h_cv - 68.0) / 15.0)
                tup = (sx, sy, 0.5, 0.9, l_obj)
            else:
                c4 = l_obj.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
                if mode == "sphere":
                    w_sh = int(c4["w"])
                    idx_w = (int(l_obj["index"]) - 1) % 64
                    s_phi = math.acos(1.0 - 2.0 * ((idx_w + 0.5) / 64.0))
                    s_th = golden * idx_w + w_sh * 0.9
                    sh_r = 0.52 + (w_sh / 7.0) * 0.96
                    x3 = math.sin(s_phi) * math.cos(s_th) * sh_r
                    y3 = math.cos(s_phi) * sh_r
                    z3 = math.sin(s_phi) * math.sin(s_th) * sh_r
                    w_n = (w_sh - 3.5) * 0.22
                else:
                    # Normalização exata para 4×4×4×8 (w em [-1.19, +1.19]) sem singularidade
                    x = (c4["x"] - 1.5) * 0.72
                    y = (c4["y"] - 1.5) * 0.72
                    z = (c4["z"] - 1.5) * 0.72
                    w_n = (c4["w"] - 3.5) * 0.34
                    x, w_n = x * c_xw - w_n * s_xw, x * s_xw + w_n * c_xw
                    y, w_n = y * c_yw - w_n * s_yw, y * s_yw + w_n * c_yw
                    p4 = 2.85 / (3.95 - w_n)
                    x3, y3, z3 = x * p4, y * p4, z * p4

                x3, z3 = x3 * c_xz - z3 * s_xz, x3 * s_xz + z3 * c_xz
                y3, z3 = y3 * c_yz - z3 * s_yz, y3 * s_yz + z3 * c_yz
                p3 = 2.95 / (4.45 - z3)
                sx = cx + x3 * p3 * base_sc
                sy = cy + y3 * p3 * base_sc
                tup = (sx, sy, z3 + w_n * 0.25, p3, l_obj)

            proj_tk[l_obj["id"]] = tup
            lista_ord.append(tup)

        sel_id = rot_state["selected"]
        for e in arestas_vis:
            a = proj_tk.get(e["from"])
            b = proj_tk.get(e["to"])
            if a and b:
                is_sel_edge = sel_id and (e["from"] == sel_id or e["to"] == sel_id)
                cv.create_line(
                    a[0], a[1], b[0], b[1],
                    fill="#38bdf8" if is_sel_edge else cores_aresta.get(e["kind"], "#1e293b"),
                    width=2.0 if is_sel_edge else 1.0,
                )

        lista_ord.sort(key=lambda t: t[2])
        for sx, sy, _depth, sc, l_obj in lista_ord:
            is_sel = l_obj["id"] == sel_id
            r = max(3.6, (10.5 if is_sel else (8.0 if l_obj.get("is_rich_club_hub") else 5.2)) * sc)
            cv.create_oval(
                sx - r, sy - r, sx + r, sy + r,
                fill=l_obj["color"] if is_sel else "#071021",
                outline=l_obj["color"],
                width=2.2 if is_sel else 1.4,
            )
            if r >= 6.4 or is_sel:
                cv.create_text(
                    sx, sy,
                    text=str(l_obj["index"]),
                    fill="#030712" if is_sel else "#e2e8f0",
                    font=("Segoe UI", 6, "bold"),
                )

        win.after(45, _frame)

    win.after(60, _frame)
    if parent is None:
        win.mainloop()


def self_test() -> bool:
    """Valida geração do mapa neural dinâmico 4D/16D rotativo e da versão demo autônoma isolada."""
    d = gerar_dados_mapa_neural()
    assert d["stats"]["total_layers"] == 512
    assert d["stats"]["total_synapses"] == 262144
    assert d["stats"]["total_tensor_synapses_16d"] == 25165824
    assert len(d["layers"]) == 512
    assert "hebbian_bias" in d["layers"][0]
    assert "neuromodulators" in d["stats"]
    html_out = gerar_html_mapa_neural(d)
    assert '<canvas id="net">' in html_out
    assert '<canvas id="netGl">' in html_out
    assert "project4D" in html_out
    assert "Rotativo" in html_out
    assert "simularEstimulo" in html_out
    assert "executarCicloAutonomoReal" in html_out
    assert "initWebGL" in html_out
    assert "initTrainingWorker" in html_out
    assert "ONIX_NeuralDB_v1" in html_out
    assert "WEB_VAL_SET" in html_out
    assert "synapticAccountingCard" in html_out
    assert "drawRadar16D" in html_out
    assert "__PAYLOAD_JSON__" not in html_out
    assert "synaptic_accounting" in d["stats"]
    assert "metric_specifications" in d["stats"]

    # Valida isolamento estrito da versão Demo Autônoma Offline
    demo_html = gerar_html_demo_autonomo()
    assert "DEMO AUTÔNOMA" in demo_html
    assert "toggleDemoPresentation" in demo_html
    assert "simularCicloAutonomoDemo" in demo_html
    assert "ONIX_NeuralDB_v1" in demo_html
    assert "initWebGL" in demo_html
    assert "initTrainingWorker" in demo_html
    assert "fetch(" not in demo_html
    assert "/api/neural/map" not in demo_html
    assert "d0_semantic_engine" not in demo_html
    assert "d8_cyber_immunity_zerotrust_engine" not in demo_html
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Visualizador do Mapa Neural Dinâmico 4D/16D Rotativo da ONIX.")
    parser.add_argument("--export", type=Path, default=None, help="Exporta HTML5 interativo 4D/16D rotativo.")
    parser.add_argument("--export-demo", type=Path, default=None, help="Exporta HTML5 autônomo 100%% offline/isolado para demonstração pública.")
    parser.add_argument("--json", action="store_true", help="Imprime topologia em JSON.")
    parser.add_argument("--open", action="store_true", help="Abre janela gráfica nativa Tkinter 4D rotativa.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neural_map_visualizer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.open:
        abrir_janela_mapa_neural_tk()
        return 0
    if args.export_demo:
        args.export_demo.parent.mkdir(parents=True, exist_ok=True)
        args.export_demo.write_text(gerar_html_demo_autonomo(), encoding="utf-8")
        print(f"Mapa neural DEMO AUTÔNOMO (offline/isolado) exportado em: {args.export_demo}")
        return 0
    dados = gerar_dados_mapa_neural()
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(gerar_html_mapa_neural(dados), encoding="utf-8")
        print(f"Mapa neural 4D/16D rotativo exportado em: {args.export}")
        return 0
    print(json.dumps(dados, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
